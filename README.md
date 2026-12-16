# Beaver Habit Tracker — личный форк

[Оригинальный проект](https://github.com/daya0576/beaverhabits) · лицензия BSD-3-Clause (файл `LICENSE`).

Self-hosted трекер привычек без «целей». Форк для личного использования.

## Запуск

```sh
uv venv && uv sync
uv run uvicorn beaverhabits.main:app --port 9001
```

Открыть http://127.0.0.1:9001

### Локальный режим (один пользователь, без логина)

```sh
LOCAL_MODE=true uv run uvicorn beaverhabits.main:app --host 0.0.0.0 --port 9001
```

- `LOCAL_MODE=true` — вход не нужен: всегда один постоянный пользователь
  `local@example.com` (меняется через `LOCAL_USER_EMAIL`), страницы `/login`
  и `/register` редиректят на главную, auth-API отключён.
- Данные хранятся в `.user/habits.db` (SQLite через `DATABASE_URL` по
  умолчанию) и сохраняются между запусками/браузерами.
- Стартовые привычки при первом запуске: `гимнастика`, `нарзан`
  (меняются через `LOCAL_START_HABITS`, формат JSON-массива).
- `--host 0.0.0.0` — доступ по локальной сети с других устройств.

### Быстрый запуск (Windows)

Двойной клик по `run.bat` — запустит сервер на http://127.0.0.1:9001 и откроет браузер.

```
run.bat            запуск (без автоперезагрузки)
run.bat dev        запуск с автоперезагрузкой при изменении кода
run.bat stop       остановить сервер
```

То же из PowerShell: `.\run.ps1`, `.\run.ps1 dev`, `.\run.ps1 stop`.
Скрипты включают `LOCAL_MODE=true` (вход без логина, данные в `.user\habits.db`)
и слушают `0.0.0.0:9001`, чтобы приложение было доступно по локальной сети:
`run.ps1` печатает LAN-адреса, для `run.bat` посмотрите `ipconfig`.

## Структура

- `beaverhabits/` — приложение (FastAPI + NiceGUI)
- `tests/` — тесты (`uv run pytest`)
- `docker/` — файлы для деплоя (не используются в личном форке)
- `statics/` — статика UI
