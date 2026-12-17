import asyncio
import random

from nicegui import ui

from beaverhabits.configs import settings
from beaverhabits.storage.storage import HabitList, HabitStatus


async def checkout():
    ui.run_javascript("openCheckout('')")


def redirect_pricing(msg: str):
    ui.notify(msg, color="negative")
    ui.timer(1.5, lambda: ui.navigate.to("/pricing#pricing"), once=True)


async def check_pro() -> bool:
    # Single-user app without accounts or billing: all features are available.
    return True


# decorator to check if user is pro, e.g. @pro_required("Max user reached")
def pro_required(msg: str, rate: float = 1.0):
    if not (0 < rate <= 1):
        raise ValueError("Rate must be between 0 and 1")

    def decorator(func):
        async def wrapper_sync(*args, **kwargs):
            if await check_pro() and random.random() <= rate:
                return func(*args, **kwargs)
            else:
                redirect_pricing(msg)

        async def wrapper_async(*args, **kwargs):
            if await check_pro() and random.random() <= rate:
                return await func(*args, **kwargs)
            else:
                redirect_pricing(msg)

        if asyncio.iscoroutinefunction(func):
            return wrapper_async
        return wrapper_sync

    return decorator


async def habit_limit_reached(habit_list: HabitList) -> bool:
    if await check_pro():
        return False

    active_habits_count = len(
        [h for h in habit_list.habits if h.status == HabitStatus.ACTIVE]
    )

    if active_habits_count > settings.MAX_HABIT_COUNT:
        redirect_pricing("Max habit count reached!")
        return True

    return False
