"""Presses during the eclipse that the browser answers in its own way: a finger
on an open menu, a list of choices, and a mode set from outside the switch."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from conftest import chromium_binary, chromium_skip_reason
from test_webui_eclipse_rules import MENU_SWITCH, Page, _checked, browser, tab, urls

__all__ = ["browser", "tab", "urls"]

pytestmark = pytest.mark.skipif(
    not chromium_binary(), reason=chromium_skip_reason("Chromium/Chrome is required for WebUI E2E")
)


def _tap(page: Page, selector: str) -> None:
    box = page.box(selector)
    spot = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
    page.call("Input.dispatchTouchEvent", type="touchStart", touchPoints=[spot])
    page.call("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


@pytest.fixture
def phone(tab: Page, urls: dict[str, str]) -> Iterator[Page]:
    tab.call("Emulation.setTouchEmulationEnabled", enabled=True)
    tab.visit_menu(urls["menu"], "light")
    yield tab
    tab.call("Emulation.setTouchEmulationEnabled", enabled=False)


def _tap_during_change(phone: Page, target: str) -> None:
    _tap(phone, MENU_SWITCH)
    phone.until("eclipseTest.look().edge?.[0] > 50")
    _tap(phone, target)
    phone.settle("dark")


def test_e4_a_tap_on_another_menu_switch_flips_it_and_keeps_the_menu(phone: Page) -> None:
    before = phone.ask("document.querySelector('#menu-shows').getAttribute('aria-checked')")
    _tap_during_change(phone, "#menu-shows")
    assert phone.ask("document.querySelector('#menu-shows').getAttribute('aria-checked')") != before
    assert phone.look()["menu"] is True


def test_e4_a_tap_on_the_menu_button_closes_the_menu(phone: Page) -> None:
    _tap_during_change(phone, "#menu-open")
    assert phone.look()["menu"] is False


def test_e4_a_press_on_a_list_opens_it(tab: Page, urls: dict[str, str]) -> None:
    tab.visit(urls["menu"], {"theme": "light"})
    tab.ask("ThycaRouter.navigate('memories')")
    tab.until("document.querySelector('#memory-kind')?.checkVisibility()")
    tab.open_menu()
    tab.begin_change()
    tab.press("#memory-kind")
    tab.until("document.querySelector('#memory-kind').matches(':open')", timeout=3)
    tab.ask("document.querySelector('#memory-kind').blur()")
    tab.settle("dark")


def test_e1_a_mode_set_from_outside_during_a_change_wins_everywhere(tab: Page, urls: dict[str, str]) -> None:
    tab.visit_menu(urls["menu"], "dark")
    tab.begin_change()
    tab.ask("ThycaShell.setTheme('dark')")
    tab.settle("dark")
    look = tab.look()
    assert look["switches"] == _checked("dark") and look["stars"] is True
