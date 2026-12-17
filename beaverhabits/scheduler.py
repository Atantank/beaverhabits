import asyncio
import datetime

from loguru import logger

from beaverhabits import views
from beaverhabits.configs import settings


async def daily_backup_task():
    logger.info("Starting daily backup task")
    while True:
        now = datetime.datetime.now()

        # Default to run at midnight
        next_run = (now + datetime.timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        wait_time = (next_run - now).total_seconds()

        if settings.DAILY_BACKUP_INTERVAL:
            # If the backup interval is set, adjust the next run time
            wait_time = settings.DAILY_BACKUP_INTERVAL

        await asyncio.sleep(wait_time)

        # Back up the single local habit list
        try:
            await views.backup_local_habit_list()
        except Exception:
            logger.exception("Error during daily backup task")
