# Botress

Проект разделен на 3 слоя:

- `bot/` — Telegram-бот
- `database/` — SQLite-репозиторий и миграция из `data/catalog.json`
- `server/` — FastAPI-сервер для Render и healthcheck

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
. .env
python3 -m bot.main
```

Сервер:

```bash
. .env
uvicorn server.app:app --host 0.0.0.0 --port 10000
```

## Render

- web service: `uvicorn server.app:app --host 0.0.0.0 --port $PORT`
- worker service: `python -m bot.main`
- для worker нужен persistent disk на `/opt/render/project/src/data`
- `DATABASE_PATH=/opt/render/project/src/data/bot.sqlite3`

## Данные

- основное хранилище: `data/bot.sqlite3`
- первый импорт берется из `data/catalog.json`, если база пустая

## Админ

Админ может открыть любой ID без привязки:

- `@vckoll`
- `7106053083`
