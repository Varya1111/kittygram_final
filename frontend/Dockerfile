FROM node:24-alpine AS builder
WORKDIR /app

COPY package.json package.json
COPY package-lock.json package-lock.json

RUN npm ci

COPY . .
RUN npm run build
FROM alpine:3.23
WORKDIR /app
COPY --from=builder /app/build ./build
CMD ["sh", "-c", "cp -r /app/build/. /static/"]
