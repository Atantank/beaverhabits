from nicegui import ui

from beaverhabits import const, views
from beaverhabits.frontend.components import compat_card, habit_backup_dialog
from beaverhabits.frontend.layout import layout
from beaverhabits.storage.storage import HabitList


def backup_panel(habit_list: HabitList):
    backup = lambda: habit_backup_dialog(habit_list).open()

    ui.label("Ежедневный бэкап привычек в JSON в полночь.")
    btn = ui.button("Бэкап", icon="sym_r_backup", color=None)
    btn.on("click", backup)
    btn.props("outline")


def export_panel(habit_list: HabitList):
    export_json = lambda: views.export_habit_list(habit_list)

    ui.label(
        "Экспорт в JSON, чтобы удобно делиться привычками и импортировать их обратно."
    )
    btn = ui.button("Экспорт JSON", icon="sym_r_download", color=None)
    btn.on("click", export_json)
    btn.props("outline")


async def export_page(habit_list: HabitList):
    ui.colors(primary=const.DARK_COLOR)

    with layout(title="Экспорт"):
        with ui.column().classes("w-80"):
            with compat_card().classes("w-full"):
                export_panel(habit_list)
            with compat_card().classes("w-full"):
                backup_panel(habit_list)
