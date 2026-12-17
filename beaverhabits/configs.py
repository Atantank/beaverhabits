import calendar
import logging
from enum import Enum

import dotenv
import pytz
from pydantic import field_validator
from pydantic_settings import BaseSettings

logging.getLogger("niceGUI").setLevel(logging.INFO)
dotenv.load_dotenv()

USER_DATA_FOLDER = ".user"

DEFAULT_START_HABITS = ("гимнастика", "нарзан")


class TagSelectionMode(Enum):
    SINGLE = "SINGLE"
    MULTI = "MULTI"


class Settings(BaseSettings):
    ENV: str = "dev"
    DEBUG: bool = False

    # Observability
    SENTRY_DSN: str = ""
    UMAMI_ANALYTICS_ID: str = ""
    UMAMI_SCRIPT_URL: str = "https://cloud.umami.is/script.js"

    # NiceGUI
    NICEGUI_STORAGE_SECRET: str = "dev"
    NICEGUI_SESSION_MAX_AGE_SECONDS: int = 365 * 24 * 60 * 60  # 365 days
    NICEGUI_SESSION_HTTPS_ONLY: bool = False
    DARK_MODE: bool | None = None

    # Starter habits for a fresh install
    LOCAL_START_HABITS: list[str] = list(DEFAULT_START_HABITS)

    # Timezone: if set, overrides the browser-detected timezone.
    # Use standard IANA timezone names, e.g. "America/New_York", "Europe/London", "Asia/Tokyo".
    # When not set, timezone is detected from the user's browser.
    TIME_ZONE: str = ""

    # Customization
    FIRST_DAY_OF_WEEK: int = calendar.MONDAY
    # Set to 0-6 to align today to specific day of week, e.g., 0 for Monday
    ALIGN_TODAY_TO_DAY_OF_WEEK: int | None = None
    ENABLE_IOS_STANDALONE: bool = True
    TAG_SELECTION_MODE: TagSelectionMode = TagSelectionMode.MULTI
    ENABLE_TAG_FILTERS: bool = True

    INDEX_SHOW_HABIT_COUNT: bool = False
    INDEX_SHOW_HABIT_STREAK: bool = False
    INDEX_HABIT_NAME_COLUMNS: int = 5
    INDEX_HABIT_DATE_COLUMNS: int = 5
    INDEX_HABIT_DATE_REVERSE: bool = False

    HABIT_SHOW_EVERY_DAY_STREAKS: bool = False

    DAILY_NOTE_MAX_LENGTH: int = 1024
    DEFAULT_COMPLETION_STATUS_LIST: list[str] = ["Да", "Нет"]

    # Backup inverval(in seconds), default is oneday
    ENABLE_DAILY_BACKUP: bool = False
    DAILY_BACKUP_INTERVAL: int = 60 * 60 * 24

    def is_dev(self):
        return self.ENV == "dev"

    @field_validator("TIME_ZONE")
    @classmethod
    def validate_time_zone(cls, v: str) -> str:
        if v and v not in pytz.all_timezones_set:
            raise ValueError(
                f"Invalid TIME_ZONE '{v}'. Must be a valid IANA timezone name "
                f"(e.g. 'America/New_York', 'Europe/London', 'Asia/Tokyo')."
            )
        return v


settings = Settings()
