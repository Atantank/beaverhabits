"""Tests for the single-user JSON storage (no login, persistent habits)."""

import datetime
import json

import pytest

from beaverhabits import views
from beaverhabits.configs import settings
from beaverhabits.storage.local import LocalStorage


@pytest.fixture
def local_storage_env(tmp_path, monkeypatch):
    storage = LocalStorage(tmp_path)
    monkeypatch.setattr(views, "local_storage", storage)
    monkeypatch.setattr(settings, "LOCAL_START_HABITS", ["гимнастика", "нарзан"])
    return storage


async def test_local_habit_list_is_created_with_starter_habits(
    local_storage_env, tmp_path
):
    habit_list = await views.get_or_create_habit_list()
    assert [h.name for h in habit_list.habits] == settings.LOCAL_START_HABITS
    assert all(h.records == [] for h in habit_list.habits)

    habits_file = tmp_path / "habits.json"
    assert habits_file.exists()
    data = json.loads(habits_file.read_text(encoding="utf-8"))
    assert [h["name"] for h in data["habits"]] == settings.LOCAL_START_HABITS


async def test_local_habit_list_is_single_and_persistent(
    local_storage_env, tmp_path, monkeypatch
):
    habit_list = await views.get_or_create_habit_list()
    habit = habit_list.habits[0]

    today = datetime.date.today()
    await habit.tick(today, True, "note")
    await local_storage_env.flush()

    # Simulate a restart with a fresh storage instance reading the same folder.
    monkeypatch.setattr(views, "local_storage", LocalStorage(tmp_path))
    fresh = await views.get_or_create_habit_list()
    fresh_habit = await fresh.get_habit_by(habit.id)
    assert fresh_habit is not None
    records = {r.day: r for r in fresh_habit.records}
    assert today in records
    assert records[today].done is True
    assert records[today].text == "note"


async def test_configs_persist_to_json(local_storage_env, tmp_path, monkeypatch):
    await views.update_custom_css("body { color: red; } <script>")
    await views.update_default_chips(["yes", "no", "skip"], {"skip": "#amber"})

    assert (tmp_path / "configs.json").exists()

    monkeypatch.setattr(views, "local_storage", LocalStorage(tmp_path))
    configs = views.get_configs()
    assert configs.custom_css == "body { color: red; } "
    assert views.get_default_chips() == ["yes", "no", "skip"]
    assert views.get_default_chips_mapping() == {"skip": "#amber"}


def test_default_habit_list_uses_configured_names():
    habit_list = views.default_habit_list()
    assert [h.name for h in habit_list.habits] == settings.LOCAL_START_HABITS
    for habit in habit_list.habits:
        assert habit.id
        assert habit.records == []
