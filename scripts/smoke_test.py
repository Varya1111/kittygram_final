"""Check the complete Docker stack over HTTP, including uploaded images."""

import argparse
import base64
import json
import struct
import urllib.request
import uuid
import zlib
from pathlib import Path


def png_image():
    def chunk(kind, value):
        return (
            struct.pack("!I", len(value))
            + kind
            + value
            + struct.pack("!I", zlib.crc32(kind + value))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress((b"\0" + b"\x80\x90\xa0" * 16) * 16))
        + chunk(b"IEND", b"")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:9000")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--check-existing", action="store_true")
    args = parser.parse_args()
    base = args.url.rstrip("/")

    def request(path, data=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Token {token}"
        req = urllib.request.Request(
            base + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()

    assert b"Kittygram" in request("/")[1]
    assert request("/admin/login/")[0] == 200
    assert request("/static/admin/css/base.css")[0] == 200
    if args.check_existing:
        state = json.loads(args.state.read_text())
    else:
        username = "smoke_" + uuid.uuid4().hex[:16]
        credentials = {"username": username, "password": "SmokeKitty2026!Test"}
        assert request("/api/users/", credentials)[0] == 201
        token = json.loads(request("/api/token/login/", credentials)[1])["auth_token"]
        payload = {
            "name": "CI Kitty",
            "color": "#000000",
            "birth_year": 2020,
            "image": "data:image/png;base64," + base64.b64encode(png_image()).decode(),
        }
        status, result = request("/api/cats/", payload, token)
        assert status == 201
        cat = json.loads(result)
        state = {"token": token, "cat_id": cat["id"], "image_url": cat["image_url"]}
        args.state.write_text(json.dumps(state))
    cat = json.loads(request(f"/api/cats/{state['cat_id']}/", token=state["token"])[1])
    assert cat["name"] == "CI Kitty"
    image_path = state["image_url"]
    if image_path.startswith(base):
        image_path = image_path[len(base) :]
    assert image_path.startswith("/media/")
    assert request(image_path)[1].startswith(b"\x89PNG")
    print(
        "Smoke test passed: SPA, API, admin static, database and media are available."
    )


if __name__ == "__main__":
    main()
