from typing import Optional

import nicegui
from cachetools import TTLCache

from beaverhabits.logger import logger

from .dict import DictHabitList
from .storage import SessionStorage

KEY_NAME = "user_habit_list"
MAX_SIZE = 128


def get_session_id() -> str:
    request = nicegui.storage.request_contextvar.get()
    if request is None:
        raise RuntimeError("Request context is not available")

    return request.session["id"]


class SessionDictStorage(SessionStorage[DictHabitList]):
    def __init__(self) -> None:
        self._sessions = TTLCache(maxsize=MAX_SIZE, ttl=60 * 60)

    def get_habit_list(self) -> Optional[DictHabitList]:
        session_id = get_session_id()
        return self._sessions.get(session_id)

    def save_habit_list(self, habit_list: DictHabitList) -> None:
        session_id = get_session_id()
        self._sessions[session_id] = habit_list
        logger.info(f"Cache size: {len(self._sessions)}/{MAX_SIZE}")
