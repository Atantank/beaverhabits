"""Tests for the single-user local mode (no login, persistent habits)."""

import asyncio
import datetime
import uuid

import pytest

from beaverhabits import views
from beaverhabits.app.db import create_db_and_tables, engine
from beaverhabits.configs import settings
from beaverhabits.storage import user_file
from beaverhabits.storage.user_file import UserDiskStorage


@pytest.fixture
async def local_user_env(tmp_path, monkeypatch):
    await create_db_and_tables()
    monkeypatch.setattr(user_file, "USER_DATA_FOLDER", str(tmp_path))
    monkeypatch.setattr(views, "user_storage", UserDiskStorage())
    monkeypatch.setattr(
        settings, "LOCAL_USER_EMAIL", f"local_{uuid.uuid4().hex}@test.com"
    )
    monkeypatch.setattr(settings, "LOCAL_START_HABITS", ["гимнастика", "нарзан"])
    yield
    await asyncio.sleep(0.05)
    await engine.dispose()


async def test_local_user_is_single_and_persistent(local_user_env):
    user1 = await views.get_or_create_local_user()
    user2 = await views.get_or_create_local_user()
    assert user1.id == user2.id
    assert user1.email == settings.local_email()

    habit_list = await views.get_user_habit_list(user1)
    names = [h.name for h in habit_list.habits]
    assert names == settings.LOCAL_START_HABITS


async def test_local_user_starter_habits_have_no_fake_history(local_user_env):
    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    for habit in habit_list.habits:
        assert habit.records == []


async def test_local_user_keeps_changes_between_requests(local_user_env):
    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    habit = habit_list.habits[0]

    today = datetime.date.today()
    await habit.tick(today, True, "note")

    fresh = await views.get_user_habit_list(user)
    fresh_habit = await fresh.get_habit_by(habit.id)
    assert fresh_habit is not None
    assert today in [r.day for r in fresh_habit.records if r.done]


def test_default_habit_list_uses_configured_names():
    habit_list = views.default_habit_list()
    assert [h.name for h in habit_list.habits] == settings.LOCAL_START_HABITS
    for habit in habit_list.habits:
        assert habit.id
        assert habit.records == []
