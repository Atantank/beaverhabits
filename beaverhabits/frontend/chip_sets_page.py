from nicegui import ui

from beaverhabits import views
from beaverhabits.frontend.layout import layout


def _mapping_to_chips(mapping: dict[str, str]) -> list[str]:
    """Convert {"yes": "red"} to ["yes:red"]"""
    return [f"{k}:{v}" for k, v in mapping.items()]


def _chips_to_mapping(chips: list[str]) -> dict[str, str]:
    """Convert ["yes:red"] to {"yes": "red"}"""
    mapping = {}
    for chip in chips:
        if ":" in chip:
            k, v = chip.split(":", 1)
            if k.strip() and v.strip():
                mapping[k.strip()] = v.strip()
    return mapping


async def chip_sets_page():
    current_chips = views.get_default_chips()
    current_mapping = views.get_default_chips_mapping()

    with layout():
        with ui.column().classes("w-full max-w-[600px] px-4 gap-4"):
            # Header
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Статусы выполнения").classes("text-lg font-medium")

            ui.separator().classes("opacity-30")

            # Section 1: Default status
            with ui.column().classes("w-full gap-1"):
                ui.label("Статусы по умолчанию").classes("text-sm font-medium opacity-80")
                ui.label(
                    "Кнопки статусов по умолчанию в окне заметки (например, да, нет, пропуск)."
                ).classes("text-xs opacity-50")
                chips_input = ui.input_chips(
                    "напр. да, нет, пропуск",
                    value=current_chips,
                    new_value_mode="add-unique",
                ).classes("w-full")

            ui.separator().classes("opacity-30")

            # Section 2: Custom status
            with ui.column().classes("w-full gap-1"):
                ui.label("Пользовательские статусы").classes(
                    "text-sm font-medium opacity-80"
                )
                ui.label(
                    "Привяжите статус к тегам, которые автоматически добавятся к заметке при нажатии."
                ).classes("text-xs opacity-50")
                mapping_input = ui.input_chips(
                    "напр. пропуск:#amber #пропуск",
                    value=_mapping_to_chips(current_mapping),
                    new_value_mode="add-unique",
                ).classes("w-full")

            async def save_chips():
                mapping = _chips_to_mapping(mapping_input.value)
                await views.update_default_chips(chips_input.value, mapping)
                ui.notify("Сохранено", color="positive")

            ui.button("Сохранить", on_click=save_chips).props("flat dense")
