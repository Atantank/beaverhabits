import pytest
from nicegui import ui
from nicegui.testing import User

from beaverhabits import views
from beaverhabits.storage.dict import DictHabitList
from beaverhabits.storage.images import FileImageStorage
from beaverhabits.storage.local import LocalStorage
from beaverhabits.utils import dummy_days


async def test_user_session(user: User):
    @ui.page("/")
    async def page():
        days = await dummy_days(5)
        habit_list = views.get_or_create_session_habit_list(days)
        assert habit_list is not None

    await user.open("/")


async def test_local_storage_habit_list_roundtrip(tmp_path):
    storage = LocalStorage(tmp_path)
    await storage.init_habit_list(
        DictHabitList({"habits": [{"id": "h1", "name": "Read", "records": []}]})
    )

    loaded = await storage.get_habit_list()
    assert loaded.habits[0].name == "Read"
    loaded.habits[0].name = "Read more"
    await storage.flush()

    fresh = LocalStorage(tmp_path)
    reloaded = await fresh.get_habit_list()
    assert reloaded.habits[0].name == "Read more"

    with pytest.raises(Exception):
        await fresh.init_habit_list(DictHabitList({"habits": []}))


async def test_local_storage_configs_roundtrip(tmp_path):
    storage = LocalStorage(tmp_path)
    assert storage.get_configs() == {}

    await storage.update_configs({"css": "body{}"})
    await storage.update_configs({"default_chips": ["yes", "no"]})

    fresh = LocalStorage(tmp_path)
    assert fresh.get_configs() == {
        "css": "body{}",
        "default_chips": ["yes", "no"],
    }


async def test_file_image_storage_roundtrip(tmp_path):
    storage = FileImageStorage(tmp_path)

    saved = await storage.save(b"png-bytes")
    assert saved.id
    assert saved.url == f"/assets/{saved.id}"
    assert (tmp_path / "images" / saved.id).read_bytes() == b"png-bytes"

    loaded = await storage.get(saved.id)
    assert loaded is not None
    assert loaded.blob == b"png-bytes"
    assert await storage.get("not-a-uuid") is None
    assert await storage.get("00000000-0000-0000-0000-000000000000") is None
