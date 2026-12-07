# Kittygram: контейнеры и CI/CD

Форк учебного шаблона yandex-praktikum/kittygram_final-org.
Социальный сервис: регистрация, вход по токену, карточки котиков, картинки и достижения.

## Архитектура

- backend: Django 5.2, DRF, Djoser, Gunicorn; внутренний порт 8000.
- db: PostgreSQL 16, данные в pg_data.
- frontend: React, сборка Node.js 24; одноразовый контейнер копирует сборку в static.
- gateway: Nginx, порт 9000 на хосте, маршрутизация SPA, /api/, /admin/, /static/, /media/.
- volumes static и media общие для соответствующих контейнеров.

Версии исходного шаблона обновлены для Python 3.12. PostgreSQL обновлена с 13 до 16,
потому что Django 5.2 поддерживает PostgreSQL 14 и новее.

## Запуск в Docker

Нужен Docker Engine/Desktop с Docker Compose v2.

1. Скопируйте .env.example в .env.
2. Замените SECRET_KEY и POSTGRES_PASSWORD на случайные значения.
3. Выполните:

```bash
docker compose up --build --wait --wait-timeout 240
docker compose exec backend python manage.py createsuperuser
```

Сайт: http://localhost:9000 . Админка: http://localhost:9000/admin/ .
Миграции и collectstatic выполняются при старте backend автоматически.
На подготовленном Windows-компьютере опубликованные образы можно запустить
двойным щелчком по `scripts/start-local.cmd`, когда Docker Desktop показывает Engine running.
Данные базы, картинки и статика сохраняются в Docker volumes.
Для остановки без удаления данных: `docker compose down`.
Пароли, .env, пользовательские картинки и локальное окружение не коммитятся.

## Проверки

```bash
docker compose exec backend python manage.py test cats
python scripts/smoke_test.py --state smoke-state.json
docker compose restart backend gateway
docker compose up --wait --wait-timeout 120
python scripts/smoke_test.py --state smoke-state.json --check-existing
```

Smoke-проверка создаёт отдельного пользователя и котика с PNG, проверяет SPA, API,
статику админки и изображение. Второй запуск проверяет сохранность того же объекта.
Файл smoke-state.json содержит временный токен тестового пользователя: не публикуйте его.

Проверки Python без контейнера (нужна доступная PostgreSQL):

```bash
python -m venv .venv
# Windows: .venv/Scripts/python; Linux/macOS: .venv/bin/python
.venv/Scripts/python -m pip install -r backend/requirements.txt
.venv/Scripts/python backend/manage.py test cats
.venv/Scripts/python -m ruff check backend scripts
.venv/Scripts/python -m ruff format --check backend scripts
```

В .env укажите DB_HOST и DB_PORT доступной PostgreSQL. В контейнерах DB_HOST=db и DB_PORT=5432.

## GitHub Actions

Файл .github/workflows/main.yml и его обязательная копия kittygram_workflow.yml:

1. При push в любую ветку и при pull request: Ruff, миграции, тесты backend и frontend, сборка frontend.
2. Если тесты успешны: настоящая сборка и запуск Docker Compose на runner,
   HTTP-проверки всех компонентов и проверка persistence после перезапуска.
3. Только main: публикация трёх образов в Docker Hub с тегами latest и SHA коммита.
4. После публикации: загрузка образов с тегом SHA из Docker Hub, запуск production Compose
   и повторная проверка API, картинок, статики и сохранности данных.
5. Только после проверки опубликованного выпуска: уведомление в Telegram со ссылкой на коммит.

В форке разрешите запуск workflow в разделе Actions, если GitHub просит это подтвердить.
В Settings → Secrets and variables → Actions добавьте Repository secrets:

| Имя | Значение |
| --- | --- |
| DOCKER_USERNAME | Логин Docker Hub |
| DOCKER_PASSWORD | Docker Hub access token с правом записи образов |
| TELEGRAM_TOKEN | Токен вашего Telegram-бота |
| TELEGRAM_TO | ID чата для уведомления; сначала напишите боту /start |

Токены вводятся только в GitHub Secrets. Не добавляйте их в файлы репозитория.
При отсутствии секретов тесты выполняются, но публикация/уведомление завершатся ошибкой
с явным сообщением о недостающей настройке. Это не считается полностью завершённым CI/CD.
После заполнения секретов повторите workflow через Actions → Run workflow.

## Запуск опубликованных образов

Укажите DOCKERHUB_USERNAME в .env и выполните:

```bash
docker compose -f docker-compose.production.yml pull
docker compose -f docker-compose.production.yml up --wait --wait-timeout 240
```

Production Compose не содержит build. Для воспроизводимого выпуска можно указать
IMAGE_TAG равным полному SHA коммита. На сервере настройте внешний Nginx и HTTPS,
а домены добавьте в ALLOWED_HOSTS и CSRF_TRUSTED_ORIGINS. По умолчанию порт доступен
только локально: внешний Nginx на том же сервере проксирует на 127.0.0.1:9000.

## Тесты исходного шаблона

`pytest tests/test_files.py -k "not deploy_info_file_content"` проверяет подготовленные файлы.
Другие исходные тесты требуют реальные публичные образы Docker Hub и HTTPS-адреса
Kittygram и Taski на одном сервере. Для них заполните tests.yml по образцу tests.yml.example,
затем выполните `pytest`. Не подставляйте вымышленные адреса: локальная проверка Docker
и внешние проверки сервера подтверждают разные вещи.

В чек-листе ассоциированной программы (спринт 13) обязательный критерий сформулирован
как запуск контейнеров на localhost. Внешний сервер и Taski нужны для серверного сценария
из общих автотестов шаблона; они не подменяются локальными адресами в tests.yml.

Папка на текущем компьютере: D:/Codex/kittygram_final.
Переносимая PostgreSQL для разработки находится отдельно; локальная база нужна только
для проверки Python-кода. Она не заменяет финальную проверку запуска Docker-контейнеров.
