import csv
import json
from io import StringIO

from nicegui import events, ui

from beaverhabits import const, views
from beaverhabits.frontend import icons
from beaverhabits.frontend.layout import layout
from beaverhabits.logger import logger
from beaverhabits.storage.dict import DictHabitList
from beaverhabits.storage.storage import HabitList, HabitListBuilder, HabitStatus


async def import_from_json(text: str) -> HabitList:
    """Import from JSON

    Example:
    {
        "habits": [
            {
                "name": "habit1",
                "records": [
                    {"day": "2021-01-01", "done": true},
                    {"day": "2021-01-02", "done": false}
                ]
            },
            ...
    """
    habit_list = DictHabitList(json.loads(text))
    if not habit_list.habits:
        raise ValueError("Не найдено ни одной привычки")
    return habit_list


async def import_from_csv(text: str) -> HabitList:
    """Import from CSV

    Example:
    Date,a,b,c,d,e,
    2024-01-22,-1,-1,-1,-1,
    2024-01-21,2,-1,-1,-1,
    """
    data = []
    reader = csv.DictReader(StringIO(text))
    for row in reader:
        data.append(row)

    headers = list(data[0].keys())

    habits = []
    for habit_name in headers[1:]:
        if not habit_name:
            continue
        habit = {"name": habit_name, "records": []}
        for row in data:
            day = row["Date"]
            done = True if row[habit_name] and int(row[habit_name]) > 0 else False
            habit["records"].append({"day": day, "done": done})
        habits.append(habit)

    output = {"habits": habits}
    return DictHabitList(output)


def import_ui_page():
    async def handle_upload(e: events.UploadEventArguments):
        try:
            text = await e.file.text()
            if e.file.name.endswith(".json"):
                other = await import_from_json(text)
            elif e.file.name.endswith(".csv"):
                other = await import_from_csv(text)
            else:
                raise ValueError("Неподдерживаемый формат")

            habit_list = await views.get_or_create_habit_list()
            habits = HabitListBuilder(habit_list).status(HabitStatus.ACTIVE).build()

            added = set(other.habits) - set(habits)
            merged = set(other.habits) & set(habits)
            unchanged = set(habits) - set(other.habits)
            logger.info(f"added: {added}")
            logger.info(f"merged: {merged}")
            logger.info(f"unchanged: {unchanged}")

            with ui.dialog() as dialog, ui.card().classes("w-64"):
                ui.label(
                    "Вы уверены? "
                    + f"Будет добавлено привычек: {len(added)}, "
                    + f"объединено: {len(merged)}.",
                )
                with ui.row():
                    ui.button("Да", on_click=lambda: dialog.submit(True))
                    ui.button("Нет", on_click=lambda: dialog.submit(False))
            result = await dialog
            if not result:
                return

            # 1. Merge habtis with same habit id
            # 2. Add new habits
            await habit_list.merge(other)

            ui.notify(
                f"Импортировано привычек: {len(added) + len(merged)}",
                position="top",
                color="positive",
            )
        except json.JSONDecodeError:
            ui.notify(
                "Ошибка импорта: некорректный JSON", color="negative", position="top"
            )
        except Exception as error:
            logger.exception("Import failed")
            ui.notify(str(error), color="negative", position="top")

    with layout(title="Импорт"):
        with ui.column().classes("gap-2"):
            # Upload: https://nicegui.io/documentation/upload
            upload = ui.upload(on_upload=handle_upload, max_files=1)
            upload.props('accept=.json,.csv color="grey-10" flat')
            upload.classes("max-w-full")

            # Note
            with ui.row().classes("gap-1"):
                ui.label("Восстановите существующие данные и продолжите")
                with ui.link(target=const.HOME_PAGE, new_tab=True):
                    ui.icon(icons.HELP)
