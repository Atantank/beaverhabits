import asyncio
import uuid

import pytest
from nicegui import ui
from nicegui.testing import User

from beaverhabits import views
from beaverhabits.app.db import create_db_and_tables, engine
from beaverhabits.configs import settings
from beaverhabits.storage import user_file
from beaverhabits.storage.user_db import UserDatabaseStorage
from beaverhabits.storage.user_file import UserDiskStorage
from beaverhabits.utils import dummy_days


async def test_user_session(user: User):
    @ui.page("/")
    async def page():
        days = await dummy_days(5)
        habit_list = views.get_or_create_session_habit_list(days)
        assert habit_list is not None

    await user.open("/")


@pytest.fixture
async def db():
    await create_db_and_tables()
    yield
    await engine.dispose()


async def test_user_disk(db, tmp_path, monkeypatch):
    monkeypatch.setattr(user_file, "USER_DATA_FOLDER", str(tmp_path))
    monkeypatch.setattr(views, "user_storage", UserDiskStorage())
    monkeypatch.setattr(
        settings, "LOCAL_USER_EMAIL", f"disk_{uuid.uuid4().hex}@test.com"
    )

    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    assert habit_list is not None
    assert habit_list.habits
    await asyncio.sleep(0.05)


async def test_user_db(db, monkeypatch):
    monkeypatch.setattr(views, "user_storage", UserDatabaseStorage())
    monkeypatch.setattr(
        settings, "LOCAL_USER_EMAIL", f"db_{uuid.uuid4().hex}@test.com"
    )

    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    assert habit_list is not None
    assert habit_list.habits
