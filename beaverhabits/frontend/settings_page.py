from nicegui import ui

from beaverhabits import views
from beaverhabits.frontend.layout import layout
from beaverhabits.utils import set_user_dark_mode

EDIT_ME = """\
/* Редактируйте этот CSS, чтобы изменить тему */
/* body {
    background-color: #ddd !important;
} */
"""


async def settings_page():
    configs = views.get_configs()

    async def update_custom_css(e):
        await views.update_custom_css(e.value)
        views.apply_theme_style()

    def toggle_dark_mode(value: bool):
        set_user_dark_mode(value)
        if value:
            ui.dark_mode().enable()
        else:
            ui.dark_mode().disable()

    with layout(title="Настройки"):
        with ui.column().classes("w-[600px]"):
            # ui.label("Darkmode").classes("text-lg font-bold")
            # with ui.row():
            #     ui.button("Dark", on_click=lambda: toggle_dark_mode(True))
            #     ui.button("Light", on_click=lambda: toggle_dark_mode(False))

            ui.label("Пользовательский CSS").classes("text-lg font-bold")
            editor = ui.codemirror(
                configs.custom_css or EDIT_ME, language="CSS", theme="githubDark"
            ).classes("h-96")
            editor.on_value_change(update_custom_css)
