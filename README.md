# Beaver Habit Tracker — личный форк

[Оригинальный проект](https://github.com/daya0576/beaverhabits) · лицензия BSD-3-Clause (файл `LICENSE`).

Self-hosted трекер привычек без «целей». Личный однопользовательский форк:
без логина, регистрации, профилей, API-токенов и биллинга.

## Запуск

```sh
uv venv && uv sync
uv run uvicorn beaverhabits.main:app --host 127.0.0.1 --port 9001
```

Открыть http://127.0.0.1:9001

- Авторизации нет: приложение сразу открывает единственный локальный профиль.
- `--host 0.0.0.0` — доступ по локальной сети с других устройств. Учтите, что
  при этом приложение без пароля доступно всем в сети.
- Стартовые привычки при первом запуске: `гимнастика`, `нарзан`
  (меняются через `LOCAL_START_HABITS`, формат JSON-массива).

### Данные

Всё хранится локально в `.user/` (папка в `.gitignore`). При запуске в Docker эта
папка находится в named volume `beaverhabits_data` (см. раздел ниже):

- `.user/habits.json` — привычки, отметки и заметки;
- `.user/configs.json` — кастомный CSS и статусы completion;
- `.user/images/` — картинки заметок.

### Быстрый запуск (Windows)

Двойной клик по `run.bat` — запустит сервер на http://127.0.0.1:9001 и откроет браузер.

```
run.bat            запуск (без автоперезагрузки)
run.bat dev        запуск с автоперезагрузкой при изменении кода
run.bat stop       остановить сервер
```

То же из PowerShell: `.\run.ps1`, `.\run.ps1 dev`, `.\run.ps1 stop`.
Скрипты слушают `0.0.0.0:9001`, чтобы приложение было доступно по локальной сети:
`run.ps1` печатает LAN-адреса, для `run.bat` посмотрите `ipconfig`.

## Запуск в Docker (Docker Compose)

Нужен запущенный Docker Desktop (WSL2). Приложение доступно на
http://127.0.0.1:9001. По умолчанию контейнер слушает только localhost и работает
в часовом поясе `Asia/Yekaterinburg`.

### Первый запуск

1. Создайте локальный `.env` из шаблона (он в `.gitignore`):

   ```powershell
   Copy-Item .env.example .env
   ```

2. Замените `NICEGUI_STORAGE_SECRET=change-me` на случайную строку:

   ```powershell
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. Соберите и запустите:

   ```powershell
   docker compose up -d --build
   ```

4. Проверьте:

   ```powershell
   docker compose ps
   Invoke-WebRequest http://127.0.0.1:9001/health -UseBasicParsing
   ```

   Статус `healthy` появляется после первого healthcheck (обычно до 30–90 секунд).

Если локальный сервер уже запущен на 9001 (`run.bat`/`run.ps1`), остановите его
(`run.bat stop`) или поменяйте `HOST_PORT` в `.env`.

### Управление

```powershell
docker compose logs -f       # логи
docker compose restart       # перезапуск
docker compose stop          # остановить (volume сохраняется)
docker compose down          # остановить и удалить контейнер (volume сохраняется)
docker compose down -v       # ВНИМАНИЕ: удаляет volume вместе с данными
```

### Настройки (`.env`)

- `NICEGUI_STORAGE_SECRET` — обязательный секрет сессий; `.env` не коммитьте.
- `BIND_IP` — `127.0.0.1` по умолчанию; `0.0.0.0` открывает доступ по локальной сети.
- `HOST_PORT` — внешний порт (по умолчанию `9001`); внутри контейнера всегда `8080`.
- `TZ` и `TIME_ZONE` — по умолчанию `Asia/Yekaterinburg`. `TZ` задаёт системное
  время контейнера и планировщика бэкапа, `TIME_ZONE` — пояс приложения (если
  очистить, определяется браузером).
- `LOCAL_START_HABITS` — стартовые привычки для первого запуска, JSON-массив.

### Данные, миграция и бэкап

Данные лежат в named volume `beaverhabits_data`, подключённом в `/app/.user`
(`habits.json`, `configs.json`, `images/`, `.nicegui/`). Volume живёт внутри Docker
Desktop и не синхронизируется с Яндекс.Диском.

Перенести текущие данные из локальной папки `.user`:

```powershell
docker compose up -d --build
docker compose stop
docker compose cp .user/. beaverhabits:/app/.user/
docker compose start
docker compose exec -u root beaverhabits chown -R nobody:nogroup /app/.user
docker compose restart
```

Бэкап:

```powershell
docker compose cp beaverhabits:/app/.user ./backup-user
```

Восстановление:

```powershell
docker compose stop
docker compose cp .\backup-user\. beaverhabits:/app/.user/
docker compose start
docker compose exec -u root beaverhabits chown -R nobody:nogroup /app/.user
docker compose restart
```

### Безопасность и ограничения

- Авторизации нет: не публикуйте порт в интернет. Для доступа с телефона по
  домашней сети поставьте `BIND_IP=0.0.0.0` (и при необходимости разрешите порт в
  брандмауэре Windows), только в доверенной сети. Для внешнего доступа — VPN
  (Tailscale/WireGuard) или reverse proxy с TLS и авторизацией.
- Контейнер работает под пользователем `nobody`.
- Приложение использует in-process WebSocket/pubsub и планировщик, поэтому
  запускается в один worker; не масштабируйте сервис через `replicas > 1`.
- Для разработки удобнее локальный запуск через `run.bat`/`run.ps1`; Docker — для
  стабильной работы.

## Тесты

```sh
uv run --group dev pytest -q
```

## Структура

- `beaverhabits/` — приложение (FastAPI + NiceGUI), хранилище в `storage/local.py`
- `tests/` — тесты (`uv run --group dev pytest -q`)
- `compose.yaml`, `.env.example`, `docker/`, `start.sh` — запуск в Docker
- `statics/` — статика UI
