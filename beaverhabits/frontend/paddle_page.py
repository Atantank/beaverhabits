from nicegui import ui

TERMS = """\
## Terms of Service

Личный форк Beaver Habit Tracker для личного использования.
Оригинальный проект: https://github.com/daya0576/beaverhabits

Приложение предоставляется «как есть», без каких-либо гарантий.
"""

PRIVACY = """\
## Privacy Policy

Личный форк Beaver Habit Tracker для личного использования.
Все данные хранятся локально, наружу ничего не передаётся.
Оригинальный проект: https://github.com/daya0576/beaverhabits
"""


def markdown(text: str):
    with ui.card().classes("max-w-2xl mx-auto").props("flat bordered"):
        ui.markdown(text).classes("text-wrap pt-0")
