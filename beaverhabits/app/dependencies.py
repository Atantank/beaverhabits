from beaverhabits import views
from beaverhabits.app.db import User


async def current_active_user() -> User:
    """Return the single local user (no authentication)."""
    return await views.get_or_create_local_user()
