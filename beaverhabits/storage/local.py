import asyncio
import json
import os
from pathlib import Path

from nicegui import observables

from beaverhabits.configs import USER_DATA_FOLDER
from beaverhabits.logger import logger
from beaverhabits.storage.dict import DictHabitList
from beaverhabits.storage.storage import HabitListNotFoundError


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.exception(f"Failed to read {path}")
        return {}
    return data if isinstance(data, dict) else {}


class JsonPersistentDict(observables.ObservableDict):
    """Observable dict mirrored to a JSON file on every change."""

    def __init__(self, filepath: Path, data: dict | None = None) -> None:
        self.filepath = filepath
        self._io_lock = asyncio.Lock()
        self._pending: set[asyncio.Task] = set()
        super().__init__(data or {}, on_change=self._schedule_save)

    def _schedule_save(self) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._write_now()
            return
        task = loop.create_task(self._save())
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def _save(self) -> None:
        async with self._io_lock:
            await asyncio.to_thread(self._write_now)

    async def flush(self) -> None:
        if self._pending:
            await asyncio.gather(*list(self._pending), return_exceptions=True)
        async with self._io_lock:
            await asyncio.to_thread(self._write_now)

    def _write_now(self) -> None:
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.filepath.with_name(self.filepath.name + ".tmp")
        tmp.write_text(json.dumps(dict(self), indent=2), encoding="utf-8")
        os.replace(tmp, self.filepath)


class LocalStorage:
    """Single-user JSON file storage for habits and app configs."""

    def __init__(self, folder: str | Path | None = None) -> None:
        self.folder = Path(folder if folder is not None else USER_DATA_FOLDER)
        self.habits_path = self.folder / "habits.json"
        self.configs_path = self.folder / "configs.json"
        self.images_folder = self.folder / "images"
        self._habits: JsonPersistentDict | None = None
        self._configs: JsonPersistentDict | None = None

    def _habits_dict(self) -> JsonPersistentDict:
        if self._habits is None:
            self._habits = JsonPersistentDict(
                self.habits_path, _read_json(self.habits_path)
            )
        return self._habits

    def _configs_dict(self) -> JsonPersistentDict:
        if self._configs is None:
            self._configs = JsonPersistentDict(
                self.configs_path, _read_json(self.configs_path)
            )
        return self._configs

    async def get_habit_list(self) -> DictHabitList:
        if not self.habits_path.exists():
            raise HabitListNotFoundError(
                f"Habit list not found at {self.habits_path}"
            )
        data = self._habits_dict()
        if "habits" not in data:
            raise HabitListNotFoundError(
                f"Habit list at {self.habits_path} is missing 'habits'"
            )
        return DictHabitList(data)

    async def init_habit_list(self, habit_list: DictHabitList) -> None:
        if self.habits_path.exists():
            raise Exception(f"Habit list already exists at {self.habits_path}")
        self._habits = JsonPersistentDict(self.habits_path, habit_list.data)
        await self._habits.flush()

    def get_configs(self) -> dict:
        return dict(self._configs_dict())

    async def update_configs(self, updates: dict) -> None:
        data = self._configs_dict()
        data.update(updates)
        await data.flush()

    async def flush(self) -> None:
        for data in (self._habits, self._configs):
            if data is not None:
                await data.flush()
