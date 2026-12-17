"""
Test suite for Beaver Habits API.
The app is single-user: endpoints work without authentication headers.
"""

import asyncio
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from beaverhabits import views
from beaverhabits.configs import settings
from beaverhabits.main import app
from beaverhabits.routes.api import _habit_list_export_data
from beaverhabits.routes import routes as gui_routes
from beaverhabits.storage.dict import DictHabitList
from beaverhabits.storage.images import FileImageStorage
from beaverhabits.storage.local import LocalStorage


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
async def isolated_storage(tmp_path, monkeypatch):
    """Give every test isolated JSON storage and no starter habits."""
    monkeypatch.setattr(views, "local_storage", LocalStorage(tmp_path))
    monkeypatch.setattr(gui_routes, "image_storage", FileImageStorage(tmp_path))
    monkeypatch.setattr(settings, "LOCAL_START_HABITS", [])
    yield
    # Let background file writes finish before tmp_path is removed.
    await asyncio.sleep(0.05)


@pytest.fixture(name="client", scope="module")
async def client_fixture():
    with TestClient(app, raise_server_exceptions=True) as client:
        yield client


@pytest.fixture
def sample_habit(client: TestClient):
    response = client.post("/api/v1/habits", json={"name": "Test Habit"})
    assert response.status_code == 200
    return response.json()


# ============================================================================
# Authentication removal
# ============================================================================


def test_api_works_without_authentication(client: TestClient):
    response = client.get("/api/v1/habits")
    assert response.status_code == 200
    assert response.json() == []


def test_invalid_authorization_header_is_ignored(client: TestClient):
    response = client.get(
        "/api/v1/habits",
        headers={"Authorization": "Bearer totally_invalid_token"},
    )
    assert response.status_code == 200


def test_auth_endpoints_are_removed(client: TestClient):
    requests = [
        ("POST", "/auth/register", {"email": "a@test.com", "password": "secret"}),
        ("POST", "/auth/login", {"username": "a@test.com", "password": "secret"}),
        ("POST", "/auth/forgot-password", {"email": "a@test.com"}),
        ("POST", "/auth/reset-password", {"token": "x", "password": "secret"}),
        ("GET", "/users/me", None),
        ("DELETE", "/api/v1/account", None),
    ]
    for method, path, body in requests:
        response = client.request(method, path, json=body)
        assert response.status_code in {404, 405}, f"{method} {path}"


def test_removed_pages(client: TestClient):
    for path in (
        "/login",
        "/register",
        "/reset-password",
        "/gui/tokens",
        "/privacy",
        "/terms",
        "/pricing",
    ):
        assert client.get(path).status_code == 404, path


def test_sync_websocket_connects_without_token(client: TestClient):
    with client.websocket_connect("/api/v1/sync/ws") as websocket:
        websocket.send_json({"type": "noop"})


def test_assets_upload_and_download_without_auth(client: TestClient):
    response = client.post(
        "/assets",
        files={"file": ("note.png", b"png-bytes", "image/png")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["url"].startswith("/assets/")

    image = client.get(data["url"])
    assert image.status_code == 200
    assert image.content == b"png-bytes"
    assert client.get("/assets/not-a-uuid").status_code == 404


# ============================================================================
# Habit export helper
# ============================================================================


def test_habit_export_uses_web_group_order_without_duplicates():
    habit_list = DictHabitList(
        {
            "habits": [
                {
                    "id": "exercise",
                    "name": "Exercise",
                    "tags": ["daily"],
                    "records": [],
                },
                {"id": "paipai", "name": "paipai", "tags": [], "records": []},
                {"id": "reading", "name": "Reading", "tags": ["daily"], "records": []},
                {
                    "id": "table",
                    "name": "Table Tennis",
                    "tags": ["sport"],
                    "records": [],
                },
                {"id": "rubber", "name": "Rubber", "tags": ["sport"], "records": []},
                {"id": "life", "name": "Daily Life", "tags": [], "records": []},
            ],
            "order": ["exercise", "paipai", "reading", "table", "rubber", "life"],
            "order_by": 3,
        }
    )

    exported = _habit_list_export_data(habit_list)
    expected = ["exercise", "reading", "table", "rubber", "paipai", "life"]

    assert [habit["id"] for habit in exported["habits"]] == expected
    assert exported["order"] == expected
    assert len(exported["habits"]) == len(habit_list.habits)


# ============================================================================
# List habits
# ============================================================================


def test_list_all_habits(client: TestClient):
    response = client.post("/api/v1/habits", json={"name": "Order pizza"})
    assert response.status_code == 200
    response = client.post("/api/v1/habits", json={"name": "Running"})
    assert response.status_code == 200

    response = client.get("/api/v1/habits")
    assert response.status_code == 200
    habits = response.json()
    assert isinstance(habits, list)
    assert [habit["name"] for habit in habits] == ["Order pizza", "Running"]
    for habit in habits:
        assert "id" in habit
        assert "name" in habit


def test_list_habits_filter_by_status(sample_habit, client: TestClient):
    response = client.get("/api/v1/habits?status=active")
    assert response.status_code == 200
    assert [h["id"] for h in response.json()] == [sample_habit["id"]]

    response = client.put(
        f"/api/v1/habits/{sample_habit['id']}", json={"status": "archive"}
    )
    assert response.status_code == 200

    response = client.get("/api/v1/habits?status=archive")
    assert response.status_code == 200
    assert [h["id"] for h in response.json()] == [sample_habit["id"]]

    response = client.get("/api/v1/habits?status=active")
    assert response.status_code == 200
    assert response.json() == []


def test_export_habit_list(client: TestClient, sample_habit):
    response = client.get("/api/v1/habits/export")
    assert response.status_code == 200
    data = response.json()
    assert any(habit["id"] == sample_habit["id"] for habit in data["habits"])


# ============================================================================
# Habit CRUD
# ============================================================================


def test_create_habit(client: TestClient):
    response = client.post("/api/v1/habits", json={"name": "Morning Exercise"})
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["name"] == "Morning Exercise"


def test_get_habit_detail(sample_habit, client: TestClient):
    response = client.get(f"/api/v1/habits/{sample_habit['id']}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_habit["id"]
    assert data["name"] == sample_habit["name"]
    assert "star" in data
    assert "records" in data
    assert "status" in data
    assert "tags" in data


def test_update_habit(sample_habit, client: TestClient):
    response = client.put(
        f"/api/v1/habits/{sample_habit['id']}",
        json={
            "name": "Updated Habit Name",
            "star": True,
            "tags": ["health", "fitness"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Habit Name"
    assert data["star"] is True
    assert "health" in data["tags"]


def test_update_habit_period(sample_habit, client: TestClient):
    response = client.put(
        f"/api/v1/habits/{sample_habit['id']}",
        json={"period": {"period_type": "W", "period_count": 1, "target_count": 3}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["period"] is not None
    assert data["period"]["period_type"] == "W"
    assert data["period"]["target_count"] == 3


def test_delete_habit(sample_habit, client: TestClient):
    response = client.delete(f"/api/v1/habits/{sample_habit['id']}")
    assert response.status_code == 200

    response = client.get(f"/api/v1/habits/{sample_habit['id']}")
    assert response.status_code == 404


# ============================================================================
# Completions
# ============================================================================


def test_complete_habit(sample_habit, client: TestClient):
    today = date.today()
    date_str = today.strftime("%d-%m-%Y")

    response = client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={"date_fmt": "%d-%m-%Y", "date": date_str, "done": True},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["day"] == date_str
    assert data["done"] is True


def test_uncomplete_habit(sample_habit, client: TestClient):
    today = date.today()
    date_str = today.strftime("%d-%m-%Y")

    client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={"date_fmt": "%d-%m-%Y", "date": date_str, "done": True},
    )
    response = client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={"date_fmt": "%d-%m-%Y", "date": date_str, "done": False},
    )
    assert response.status_code == 200
    assert response.json()["done"] is False


def test_complete_habit_with_note(sample_habit, client: TestClient):
    today = date.today()
    date_str = today.strftime("%d-%m-%Y")

    response = client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={
            "date_fmt": "%d-%m-%Y",
            "date": date_str,
            "done": True,
            "text": "Completed 30 minutes of running",
        },
    )
    assert response.status_code == 200


def test_complete_habit_invalid_date_format(sample_habit, client: TestClient):
    response = client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={
            "date_fmt": "%d-%m-%Y",
            "date": "2024-12-16",
            "done": True,
        },
    )
    assert response.status_code == 400


def test_show_recent_completions(sample_habit, client: TestClient):
    dates_to_complete = [
        date(2024, 12, 10),
        date(2024, 12, 12),
        date(2024, 12, 16),
    ]
    for completion_date in dates_to_complete:
        client.post(
            f"/api/v1/habits/{sample_habit['id']}/completions",
            json={
                "date_fmt": "%d-%m-%Y",
                "date": completion_date.strftime("%d-%m-%Y"),
                "done": True,
            },
        )

    response = client.get(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        params={
            "date_fmt": "%d-%m-%Y",
            "date_start": "01-12-2024",
            "date_end": "30-12-2024",
            "status": "PERIOD_DONE,DONE",
            "sort": "asc",
        },
    )
    assert response.status_code == 200
    completions = response.json()
    assert isinstance(completions, list)
    assert len(completions) >= 3
    assert "10-12-2024" in completions
    assert "12-12-2024" in completions
    assert "16-12-2024" in completions


def test_completions_sorted_descending(sample_habit, client: TestClient):
    client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={"date_fmt": "%d-%m-%Y", "date": "10-12-2024", "done": True},
    )
    client.post(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        json={"date_fmt": "%d-%m-%Y", "date": "20-12-2024", "done": True},
    )

    response = client.get(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        params={
            "date_fmt": "%d-%m-%Y",
            "date_start": "01-12-2024",
            "date_end": "31-12-2024",
            "sort": "desc",
        },
    )
    assert response.status_code == 200
    completions = response.json()
    if len(completions) >= 2:
        first = datetime.strptime(completions[0], "%d-%m-%Y")
        last = datetime.strptime(completions[-1], "%d-%m-%Y")
        assert first >= last


def test_completions_with_limit(sample_habit, client: TestClient):
    for day in range(1, 11):
        client.post(
            f"/api/v1/habits/{sample_habit['id']}/completions",
            json={"date_fmt": "%d-%m-%Y", "date": f"{day:02d}-12-2024", "done": True},
        )

    response = client.get(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        params={
            "date_fmt": "%d-%m-%Y",
            "date_start": "01-12-2024",
            "date_end": "31-12-2024",
            "limit": 5,
        },
    )
    assert response.status_code == 200
    assert len(response.json()) <= 5


def test_completions_date_range_validation(sample_habit, client: TestClient):
    response = client.get(
        f"/api/v1/habits/{sample_habit['id']}/completions",
        params={
            "date_fmt": "%d-%m-%Y",
            "date_start": "01-12-2024",
            "date_end": "01-11-2024",
        },
    )
    assert response.status_code == 400


# ============================================================================
# Edge cases
# ============================================================================


def test_get_nonexistent_habit(client: TestClient):
    response = client.get("/api/v1/habits/nonexistent123")
    assert response.status_code == 404


def test_complete_nonexistent_habit(client: TestClient):
    response = client.post(
        "/api/v1/habits/nonexistent123/completions",
        json={"date_fmt": "%d-%m-%Y", "date": "16-12-2024", "done": True},
    )
    assert response.status_code == 404
