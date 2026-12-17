import datetime
import json
import random
import re
from dataclasses import dataclass

from fastapi import HTTPException
from nicegui import app, ui

from beaverhabits.app import crud
from beaverhabits.app.crud import create_local_user, get_user_by_email
from beaverhabits.app.db import User
from beaverhabits.configs import settings
from beaverhabits.core.backup import backup_to_telegram
from beaverhabits.logger import logger
from beaverhabits.storage import get_user_dict_storage, session_storage
from beaverhabits.storage.dict import DAY_MASK, DictHabitList
from beaverhabits.storage.storage import Habit, HabitList, HabitListBuilder, HabitStatus
from beaverhabits.utils import generate_short_hash

user_storage = get_user_dict_storage()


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
        for name in ("Order pizz", "Running", "Table Tennis", "Clean", "Call mom")
    ]
    return DictHabitList({"habits": items})


def default_habit_list() -> DictHabitList:
    """Starter habits for the permanent local user: no fake history, just names."""
    items = [
        {"id": generate_short_hash(name), "name": name, "records": []}
        for name in settings.LOCAL_START_HABITS
        if name.strip()
    ]
    return DictHabitList({"habits": items})


def get_session_habit_list() -> HabitList | None:
    return session_storage.get_user_habit_list()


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

    session_storage.save_user_habit_list(dummy_habit_list(days))

    habit_list = get_session_habit_list()
    if habit_list is None:
        raise Exception("Panic! Failed to load habit list")
    return habit_list


async def get_or_create_local_user(email: str | None = None) -> User:
    """Return the single permanent local user, creating it on first run.

    The app is single-user: the same local user is reused on every request.
    Once created, its data (habits, records) survives restarts.
    """
    email = email or settings.local_email()
    user = await get_user_by_email(email)
    if user is None:
        logger.info(f"Creating local user {email}...")
        try:
            user = await create_local_user(email=email)
        except Exception:
            # Concurrent first requests may race on the same email.
            user = await get_user_by_email(email)
            if user is None:
                raise
    # Self-heal installs created before starter habits: fill an empty list once.
    try:
        habit_list = await user_storage.get_user_habit_list(user)
    except Exception:
        habit_list = None
    if habit_list is None:
        await get_or_create_user_habit_list(user, default_habit_list())
        logger.info(f"Local user {email} initialized with starter habits")
    return user


async def get_user_habit_list(user: User) -> HabitList:
    try:
        return await user_storage.get_user_habit_list(user)
    except Exception:
        raise HTTPException(
            status_code=404,
            detail="The habit list data may be broken or missing, please contact the administrator.",
        )


async def get_user_habit(user: User, habit_id: str) -> Habit:
    habit_list = await get_user_habit_list(user)

    habit = await habit_list.get_habit_by(habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")

    return habit


async def remove_user_habit(user: User, habit: Habit) -> None:
    habit_list = await get_user_habit_list(user)
    await habit_list.remove(habit)


async def get_or_create_user_habit_list(user: User, habit_list: HabitList) -> HabitList:
    try:
        return await get_user_habit_list(user)
    except HTTPException:
        logger.warning(f"Failed to load habit list for user {user.email}")

    logger.info(f"Creating dummy habit list for user {user.email}")
    await user_storage.init_user_habit_list(user, habit_list)

    return await get_user_habit_list(user)


async def export_user_habit_list(habit_list: HabitList, user_identify: str) -> bool:
    habits = HabitListBuilder(habit_list).status(HabitStatus.ACTIVE).build()

    # json to binary
    now = datetime.datetime.now()
    if not isinstance(habit_list, DictHabitList):
        return False

    export_d = {
        "user_email": user_identify,
        "exported_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "habits": [habit.to_dict() for habit in habits],
    }
    binary_data = json.dumps(export_d).encode()
    file_name = f"beaverhabits_{now.strftime('%Y_%m_%d')}.json"
    ui.download(binary_data, file_name)
    return True


async def backup_local_habit_list():
    user = await get_or_create_local_user()
    logger.info(f"Backing up habit list for local user {user.email}...")
    habit_list = await get_user_habit_list(user)
    if habit_list is None:
        logger.warning("Failed to load local habit list for backup")
        return

    backup = habit_list.backup
    if not backup.telegram_bot_token or not backup.telegram_chat_id:
        logger.warning("Local user has no backup settings")
        return

    try:
        backup_to_telegram(
            backup.telegram_bot_token, backup.telegram_chat_id, habit_list
        )
    except Exception as e:
        logger.error(f"Failed to backup local habit list: {e}")
    else:
        logger.info("Successfully backed up local habit list")


@dataclass
class UserConfigs:
    custom_css: str | None = None
    default_chips: list[str] | None = None
    default_chips_mapping: dict[str, str] | None = None


async def get_user_configs(user: User) -> UserConfigs:
    configs = await crud.get_user_configs(user) or {}
    return UserConfigs(
        custom_css=configs.get("css", None),
        default_chips=configs.get("default_chips", None),
        default_chips_mapping=configs.get("default_chips_mapping", None),
    )


def sanitize_css(css: str) -> str:
    """Strip any HTML tags from user-supplied CSS to prevent XSS via </style> injection."""
    return re.sub(r"<[^>]*>", "", css)


async def update_custom_css(user: User, css: str) -> None:
    css = sanitize_css(css)
    app.storage.user["custom_css"] = css

    await crud.update_user_configs(
        user,
        {
            "css": css,
        },
    )


def get_default_chips() -> list[str]:
    return app.storage.user.get(
        "default_chips", settings.DEFAULT_COMPLETION_STATUS_LIST
    )


def get_default_chips_mapping() -> dict[str, str]:
    return app.storage.user.get("default_chips_mapping", {})


async def update_default_chips(
    user: User | None, chips: list[str], mapping: dict[str, str]
) -> None:
    app.storage.user["default_chips"] = chips
    app.storage.user["default_chips_mapping"] = mapping

    if user:
        await crud.update_user_configs(
            user,
            {
                "default_chips": chips,
                "default_chips_mapping": mapping,
            },
        )


def apply_theme_style() -> None:
    try:
        custom_css = app.storage.user.get("custom_css", "")
    except Exception as e:
        logger.error(f"Failed to get custom CSS: {e}")
        return None

    if custom_css:
        ui.add_head_html(f"<style>{sanitize_css(custom_css)}</style>")
        logger.info(f"Applied custom CSS...")


async def set_user_cookies(user: User) -> None:
    """Set user-related cookies for cross-app usage via JavaScript."""
    if settings.ENABLE_PLAN is False:
        return

    async def set_cookies_task():
        # Set email cookie (add more properties as needed)
        ui.run_javascript(
            f'document.cookie = "email={user.email}; path=/; SameSite=Lax";'
        )

        customer = await crud.get_user_identity(user.email)
        is_pro = customer.activated if customer else False
        ui.run_javascript(
            f'document.cookie = "is_pro={str(is_pro).lower()}; path=/; SameSite=Lax";'
        )

    ui.timer(0.1, set_cookies_task, once=True)
