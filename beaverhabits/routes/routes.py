import io
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from nicegui import app, ui

from beaverhabits import const, views
from beaverhabits.app.db import User
from beaverhabits.app.dependencies import current_active_user
from beaverhabits.configs import settings
from beaverhabits.frontend.add_page import add_page_ui
from beaverhabits.frontend.export_page import export_page
from beaverhabits.frontend.habit_page import habit_page_ui
from beaverhabits.frontend.import_page import import_ui_page
from beaverhabits.frontend.index_page import (
    index_page_ui,
    refresh_habit_list_when_today_changes,
)
from beaverhabits.frontend.layout import redirect
from beaverhabits.frontend.chip_sets_page import chip_sets_page
from beaverhabits.frontend.order_page import order_page_ui
from beaverhabits.frontend.settings_page import settings_page
from beaverhabits.frontend.stats_page import stats_page_ui
from beaverhabits.frontend.streaks import heatmap_page
from beaverhabits.storage import image_storage
from beaverhabits.utils import dummy_days, fetch_user_dark_mode, get_user_today_date

@ui.page("/demo", title="Live Demo - Beaver Habit Tracker")
async def demo_index_page() -> None:
    days = await dummy_days(settings.INDEX_HABIT_DATE_COLUMNS)
    habit_list = views.get_or_create_session_habit_list(days)
    index_page_ui(days, habit_list)
    refresh_habit_list_when_today_changes(days, habit_list)


@ui.page("/demo/add")
async def demo_add_page() -> None:
    days = await dummy_days(settings.INDEX_HABIT_DATE_COLUMNS)
    habit_list = views.get_or_create_session_habit_list(days)
    add_page_ui(habit_list)


@ui.page("/demo/stats")
async def demo_stats_page() -> None:
    days = await dummy_days(settings.INDEX_HABIT_DATE_COLUMNS)
    habit_list = views.get_or_create_session_habit_list(days)
    today = await get_user_today_date()
    stats_page_ui(today, habit_list)


@ui.page("/demo/order")
async def demo_order_page() -> None:
    days = await dummy_days(settings.INDEX_HABIT_DATE_COLUMNS)
    habit_list = views.get_or_create_session_habit_list(days)
    order_page_ui(habit_list)


@ui.page("/demo/habits/{habit_id}")
async def demo_habit_page(habit_id: str) -> None:
    today = await get_user_today_date()
    habit = await views.get_session_habit(habit_id)
    if habit is None:
        redirect("")
        return
    habit_page_ui(today, habit)


@ui.page("/demo/habits/{habit_id}/streak")
@ui.page("/demo/habits/{habit_id}/heatmap")
async def demo_habit_page_heatmap(habit_id: str) -> None:
    today = await get_user_today_date()
    habit = await views.get_session_habit(habit_id)
    if habit is None:
        redirect("")
        return
    heatmap_page(today, habit)


@ui.page("/demo/completion-status")
async def demo_chip_sets() -> None:
    await chip_sets_page()


@ui.page("/demo/export")
async def demo_export() -> None:
    habit_list = views.get_session_habit_list()
    if not habit_list:
        ui.notify("No habits to export", color="negative")
        return
    await views.export_user_habit_list(habit_list, "demo")


@ui.page("/gui")
@ui.page("/")
async def index_page(
    user: User = Depends(current_active_user),
) -> None:
    days = await dummy_days(settings.INDEX_HABIT_DATE_COLUMNS)
    habit_list = await views.get_user_habit_list(user)
    index_page_ui(days, habit_list)
    refresh_habit_list_when_today_changes(days, habit_list)

    await views.set_user_cookies(user)


@ui.page("/gui/add")
async def add_page(user: User = Depends(current_active_user)) -> None:
    habit_list = await views.get_user_habit_list(user)
    add_page_ui(habit_list)


@ui.page("/gui/stats")
async def stats_page(user: User = Depends(current_active_user)) -> None:
    habit_list = await views.get_user_habit_list(user)
    today = await get_user_today_date()
    stats_page_ui(today, habit_list)


@ui.page("/gui/order")
async def order_page(user: User = Depends(current_active_user)) -> None:
    habit_list = await views.get_user_habit_list(user)
    order_page_ui(habit_list)


@ui.page("/gui/habits/{habit_id}")
async def habit_page(habit_id: str, user: User = Depends(current_active_user)) -> None:
    today = await get_user_today_date()
    habit = await views.get_user_habit(user, habit_id)
    habit_page_ui(today, habit)


@ui.page("/gui/habits/{habit_id}/streak")
@ui.page("/gui/habits/{habit_id}/heatmap")
async def gui_habit_page_heatmap(
    habit_id: str, user: User = Depends(current_active_user)
) -> None:
    habit = await views.get_user_habit(user, habit_id)
    today = await get_user_today_date()
    heatmap_page(today, habit)


@ui.page("/gui/export")
async def gui_export(user: User = Depends(current_active_user)) -> None:
    habit_list = await views.get_user_habit_list(user)
    if not habit_list:
        ui.notify("No habits to export", color="negative")
        return
    await export_page(habit_list)


@ui.page("/gui/import")
async def gui_import(user: User = Depends(current_active_user)) -> None:
    import_ui_page(user)


@ui.page("/settings")
@ui.page("/gui/settings")
async def gui_settings(user: User = Depends(current_active_user)) -> None:
    await settings_page(user)


@ui.page("/gui/completion-status")
async def gui_chip_sets(user: User = Depends(current_active_user)) -> None:
    await chip_sets_page(user)


@app.post("/assets")
async def upload_note_image(
    file: Annotated[bytes, File()], user: User = Depends(current_active_user)
):
    if not file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided"
        )

    return await image_storage.save(file, user)


@app.get("/assets/{image_id}")
async def get_note_image(image_id: str, user: User = Depends(current_active_user)):
    img = await image_storage.get(image_id, user)
    if not (img and img.blob):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
        )
    return StreamingResponse(io.BytesIO(img.blob), media_type="image/png")


def init_gui_routes(fastapi_app: FastAPI):
    def handle_exception(exception: Exception):
        if isinstance(exception, HTTPException):
            if exception.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
                ui.notify(f"An error occurred: {exception}", type="negative")

    @app.middleware("http")
    async def StaticFilesCacheMiddleware(request: Request, call_next):
        response = await call_next(request)

        path = request.url.path
        if path.startswith("/_nicegui/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response

    oneyear = 365 * 24 * 60 * 60
    app.add_static_files("/statics", "statics", max_cache_age=oneyear)
    app.on_exception(handle_exception)
    app.on_connect(fetch_user_dark_mode)
    # app.on_connect(views.apply_theme_style)

    session_middleware_kwargs = {
        "max_age": settings.NICEGUI_SESSION_MAX_AGE_SECONDS,
        "https_only": settings.NICEGUI_SESSION_HTTPS_ONLY,
    }
    ui.run_with(
        fastapi_app,
        title=const.PAGE_TITLE,
        storage_secret=settings.NICEGUI_STORAGE_SECRET,
        session_middleware_kwargs=session_middleware_kwargs,
        favicon="statics/images/favicon.svg",
        dark=settings.DARK_MODE,
        reconnect_timeout=10,
        # Viewport Settings for Web Applications
        # https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/UsingtheViewport/UsingtheViewport.html#//apple_ref/doc/uid/TP40006509-SW19
        viewport="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no",
    )
