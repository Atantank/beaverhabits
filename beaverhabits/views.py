import datetime
import json
import random
import re
from dataclasses import dataclass

from fastapi import HTTPException
from nicegui import ui

from beaverhabits.configs import settings
from beaverhabits.core.backup import backup_to_telegram
from beaverhabits.logger import logger
from beaverhabits.storage import local_storage, session_storage
from beaverhabits.storage.dict import DAY_MASK, DictHabitList
from beaverhabits.storage.storage import (
    Habit,
    HabitList,
    HabitListBuilder,
    HabitListNotFoundError,
    HabitStatus,
)
from beaverhabits.utils import generate_short_hash


def dummy_empty_habit_list() -> DictHabitList:
    return DictHabitList({"habits": []})


def dummy_habit_list(days: list[datetime.date]):
    pick = lambda: random.randint(0, 4) == 0
    items = [
        {
            "id": generate_short_hash(name),
            "name": name,
            "records": [
                {"day": day.strftime(DAY_MASK), "done": True} for day in days if pick()
            ],
        }
        for name in (
            "Заказать пиццу",
            "Бег",
            "Настольный теннис",
            "Уборка",
            "Позвонить маме",
        )
    ]
    return DictHabitList({"habits": items})


def default_habit_list() -> DictHabitList:
    """Starter habits for a fresh install: no fake history, just names."""
    items = [
        {"id": generate_short_hash(name), "name": name, "records": []}
        for name in settings.LOCAL_START_HABITS
        if name.strip()
    ]
    return DictHabitList({"habits": items})


def get_session_habit_list() -> HabitList | None:
    return session_storage.get_habit_list()


async def get_session_habit(habit_id: str) -> Habit | None:
    habit_list = get_session_habit_list()
    if habit_list is None:
        return None

    habit = await habit_list.get_habit_by(habit_id)
    if habit is None:
        return None

    return habit


def get_or_create_session_habit_list(days: list[datetime.date]) -> HabitList:
    if (habit_list := get_session_habit_list()) is not None:
        return habit_list

    session_storage.save_habit_list(dummy_habit_list(days))

    habit_list = get_session_habit_list()
    if habit_list is None:
        raise Exception("Panic! Failed to load habit list")
    return habit_list


async def get_habit_list() -> HabitList:
    try:
        return await local_storage.get_habit_list()
    except Exception:
        raise HTTPException(
            status_code=404,
            detail="The habit list data may be broken or missing.",
        )


async def get_or_create_habit_list(habit_list: HabitList | None = None) -> HabitList:
    try:
        return await local_storage.get_habit_list()
    except HabitListNotFoundError:
        logger.info("Creating starter habit list")
        await local_storage.init_habit_list(
            habit_list if habit_list is not None else default_habit_list()
        )
        return await local_storage.get_habit_list()


async def get_habit(habit_id: str) -> Habit:
    habit_list = await get_or_create_habit_list()

    habit = await habit_list.get_habit_by(habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")

    return habit


async def remove_habit(habit: Habit) -> None:
    habit_list = await get_or_create_habit_list()
    await habit_list.remove(habit)


async def export_habit_list(habit_list: HabitList) -> bool:
    habits = HabitListBuilder(habit_list).status(HabitStatus.ACTIVE).build()

    # json to binary
    now = datetime.datetime.now()
    if not isinstance(habit_list, DictHabitList):
        return False

    export_d = {
        "exported_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "habits": [habit.to_dict() for habit in habits],
    }
    binary_data = json.dumps(export_d).encode()
    file_name = f"beaverhabits_{now.strftime('%Y_%m_%d')}.json"
    ui.download(binary_data, file_name)
    return True


async def backup_habit_list():
    logger.info("Backing up habit list...")
    try:
        habit_list = await local_storage.get_habit_list()
    except HabitListNotFoundError:
        logger.warning("No habit list found for backup")
        return

    backup = habit_list.backup
    if not backup.telegram_bot_token or not backup.telegram_chat_id:
        logger.warning("No backup settings configured")
        return

    try:
        backup_to_telegram(
            backup.telegram_bot_token, backup.telegram_chat_id, habit_list
        )
    except Exception as e:
        logger.error(f"Failed to backup habit list: {e}")
    else:
        logger.info("Successfully backed up habit list")


@dataclass
class AppConfigs:
    custom_css: str | None = None
    default_chips: list[str] | None = None
    default_chips_mapping: dict[str, str] | None = None


def get_configs() -> AppConfigs:
    configs = local_storage.get_configs()
    return AppConfigs(
        custom_css=configs.get("css", None),
        default_chips=configs.get("default_chips", None),
        default_chips_mapping=configs.get("default_chips_mapping", None),
    )


def sanitize_css(css: str) -> str:
    """Strip any HTML tags from user-supplied CSS to prevent XSS via </style> injection."""
    return re.sub(r"<[^>]*>", "", css)


async def update_custom_css(css: str) -> None:
    css = sanitize_css(css)
    await local_storage.update_configs({"css": css})


def get_default_chips() -> list[str]:
    chips = local_storage.get_configs().get("default_chips")
    return chips if chips is not None else settings.DEFAULT_COMPLETION_STATUS_LIST


def get_default_chips_mapping() -> dict[str, str]:
    return local_storage.get_configs().get("default_chips_mapping") or {}


async def update_default_chips(chips: list[str], mapping: dict[str, str]) -> None:
    await local_storage.update_configs(
        {
            "default_chips": chips,
            "default_chips_mapping": mapping,
        }
    )


def apply_theme_style() -> None:
    try:
        custom_css = local_storage.get_configs().get("css", "")
    except Exception as e:
        logger.error(f"Failed to get custom CSS: {e}")
        return None

    if custom_css:
        ui.add_head_html(f"<style>{sanitize_css(custom_css)}</style>")
        logger.info("Applied custom CSS...")
