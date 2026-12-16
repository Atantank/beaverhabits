"""Tests for the single-user local mode (no login, persistent habits)."""

import datetime

import pytest

from beaverhabits import views
from beaverhabits.app import crud
from beaverhabits.app.db import create_db_and_tables, engine
from beaverhabits.configs import DEFAULT_LOCAL_EMAIL, settings


@pytest.fixture
async def db():
    await create_db_and_tables()
    yield
    await engine.dispose()


async def test_local_user_is_single_and_persistent(db):
    email = settings.local_email()
    assert email == DEFAULT_LOCAL_EMAIL

    user1 = await views.get_or_create_local_user()
    user2 = await views.get_or_create_local_user()
    assert user1.id == user2.id
    assert user1.email == email

    habit_list = await views.get_user_habit_list(user1)
    names = [h.name for h in habit_list.habits]
    assert names == settings.LOCAL_START_HABITS


async def test_local_user_starter_habits_have_no_fake_history(db):
    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    for habit in habit_list.habits:
        assert habit.records == []


async def test_local_user_keeps_changes_between_requests(db):
    user = await views.get_or_create_local_user()
    habit_list = await views.get_user_habit_list(user)
    habit = habit_list.habits[0]

    today = datetime.date.today()
    await habit.tick(today, True, "note")
    await crud.update_user_habit_list(user, habit_list.data)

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
