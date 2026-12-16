# Beaver Habit Tracker — личный форк

[Оригинальный проект](https://github.com/daya0576/beaverhabits) · лицензия BSD-3-Clause (файл `LICENSE`).

Self-hosted трекер привычек без «целей». Форк для личного использования.

## Запуск

```sh
uv venv && uv sync
uv run uvicorn beaverhabits.main:app --port 9001
```

Открыть http://127.0.0.1:9001

Для локального запуска без логина:

```sh
TRUSTED_LOCAL_EMAIL=you@example.com uv run uvicorn beaverhabits.main:app --port 9001
```

### Быстрый запуск (Windows)

Двойной клик по `run.bat` — запустит сервер на http://127.0.0.1:9001 и откроет браузер.

```
run.bat            запуск (без автоперезагрузки)
run.bat dev        запуск с автоперезагрузкой при изменении кода
run.bat stop       остановить сервер
```

То же из PowerShell: `.\run.ps1`, `.\run.ps1 dev`, `.\run.ps1 stop`.
Скрипты сами подставляют `TRUSTED_LOCAL_EMAIL=local@example.com` (вход без логина).

## Структура

- `beaverhabits/` — приложение (FastAPI + NiceGUI)
- `tests/` — тесты (`uv run pytest`)
- `docker/` — файлы для деплоя (не используются в личном форке)
- `statics/` — статика UI
