from loguru import logger
from nicegui import ui

PREVENT_CONTEXT_MENU = """\
document.body.style.webkitTouchCallout='none';

document.addEventListener('contextmenu', function(event) {
    event.preventDefault();
    event.stopPropagation();
    event.stopImmediatePropagation();
    return false;
});
"""

UNHOVER_CHECKBOXES = """\
const elements = document.querySelectorAll('.q-checkbox');

elements.forEach(element => {
  const mouseOutEvent = new Event('mouseout');
  element.addEventListener('mouseout', () => {
    element.dispatchEvent(mouseOutEvent);
  });
});
"""

def prevent_context_menu():
    logger.info("Run javascript to prevent context menu for iOS")
    ui.run_javascript(PREVENT_CONTEXT_MENU)


def unhover_checkboxes():
    ui.run_javascript(UNHOVER_CHECKBOXES)


def show_icons():
    logger.info("Showing icons in the menu")
    ui.run_javascript(
        """
        const icons = document.querySelectorAll('.theme-icon-lazy');
        icons.forEach(icon => {
            icon.classList.remove("invisible");
        });
        """
    )


async def force_checkbox_blur():
    # Resolve ripple issue
    # https://github.com/quasarframework/quasar/blob/dev/ui/src/components/checkbox/QCheckbox.sass
    await ui.run_javascript(
        """
       const checkboxes = document.querySelectorAll('.q-checkbox');
       checkboxes.forEach(checkbox => {checkbox.blur()});
       """
    )
