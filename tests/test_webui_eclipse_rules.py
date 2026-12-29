"""The dark mode switch, rules E1 to E7 of the eclipse decision, on the real page.

Every press is real mouse input sent through the browser, because a scripted
``click()`` skips what the browser holds back while the page is changing.
"""
from __future__ import annotations

import base64
import json
import math
import os
import socket
import subprocess
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

import pytest
from conftest import chromium_binary, chromium_env, chromium_skip_reason, cleanup_chromium_profile
from test_webui_setup_gate_source_e2e import _free_port
from test_webui_spa_frontend import CDP_REQUEST_TIMEOUT, _cdp_frame, _cdp_recv, _wait_cdp_ready

from thyca.app.chat_app import ChatApp
from thyca.configs import Config, ModelCfg, ProviderEntry, save
from thyca.memories.facade import MemoryFacade
from thyca.serve.server import default_webui, make_server
from thyca.vault import VaultService

pytestmark = pytest.mark.skipif(
    not chromium_binary(), reason=chromium_skip_reason("Chromium/Chrome is required for WebUI E2E")
)

MENU_SWITCH = "#theme-toggle"
GATE_SWITCH = "#vault-gate-theme-toggle"
PLACES = {"menu": MENU_SWITCH, "gate": GATE_SWITCH}
MODES = ("light", "dark")
OTHER = {"light": "dark", "dark": "light"}
WIDTH, HEIGHT = 1280, 800
AT_ONCE_MS = 300

GLINTS = "document.querySelector('.eclipse-sky').getAnimations({ subtree: true })"
STAR_PIXELS = "document.querySelector('.eclipse-sky canvas').toDataURL()"
SHEET_COVER = """(() => {
  const paint = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d');
  paint.fillStyle = getComputedStyle(document.querySelector('#thyca-page-host')).backgroundColor;
  paint.fillRect(0, 0, 1, 1);
  return paint.getImageData(0, 0, 1, 1).data[3] / 255;
})()"""
UNDER_THE_STARS = """(() => {
  const open = document.head.appendChild(document.createElement('style'));
  open.textContent = '* { pointer-events: auto !important; }';
  const sky = document.querySelector('.eclipse-sky'), under = new Set();
  for (let x = 20; x < innerWidth; x += 40) for (let y = 20; y < innerHeight; y += 40) {
    const pile = document.elementsFromPoint(x, y), depth = pile.indexOf(sky);
    if (depth < 0) under.add('no stars at ' + x + ',' + y);
    pile.slice(depth + 1).filter(el => !el.contains(sky)).forEach(el => under.add(el.tagName + '#' + el.id));
  }
  open.remove();
  return [...under];
})()"""

WATCH = r"""(() => {
  const one = selector => document.querySelector(selector), root = document.documentElement;
  const drawn = selector => {
    const layer = one(selector), canvas = layer && (layer.matches('canvas') ? layer : layer.querySelector('canvas'));
    return Boolean(canvas?.width) && canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data.some(Boolean);
  };
  const look = () => {
    const edge = getComputedStyle(root, '::view-transition-new(root)').clipPath.match(/circle\(([\d.e-]+)px at ([\d.]+)px ([\d.]+)px/);
    return {
      at: performance.now(), sheet: getComputedStyle(one('#thyca-page-host')).backgroundColor, mode: root.dataset.theme, menu: one('#menu').matches(':popover-open'),
      switches: ['#theme-toggle', '#vault-gate-theme-toggle'].map(id => one(id).getAttribute('aria-checked')),
      spreading: document.getAnimations().some(({ effect }) => effect.pseudoElement?.startsWith('::view-transition')),
      edge: edge && edge.slice(1).map(Number), streaks: Boolean(one('.eclipse-streaks')), stars: Boolean(one('.eclipse-sky')),
    };
  };
  const rested = () => { const { spreading, streaks } = look(); return !spreading && !streaks; };
  const kit = window.eclipseTest = { look, drawn, rested, frames: [], flips: 0, pressed: 0 };
  addEventListener('pointerdown', () => { kit.pressed = performance.now(); }, true);
  (function frame() { kit.frames.push(look()); requestAnimationFrame(frame); })();
})()"""


class Page:
    """One browser tab, driven from outside: questions to the page and real input."""

    def __init__(self, sock: socket.socket) -> None:
        self._sock = sock
        self._sequence = 0
        self.errors: list[str] = []

    def call(self, method: str, **params: object) -> dict:
        self._sequence += 1
        command = {"id": self._sequence, "method": method, "params": params}
        _cdp_frame(self._sock, json.dumps(command).encode())
        while True:
            message = _cdp_recv(self._sock)
            if message.get("method") == "Runtime.exceptionThrown":
                self.errors.append(json.dumps(message["params"]["exceptionDetails"]))
            if message.get("id") == self._sequence:
                assert "error" not in message, f"{method}: {message['error']}"
                return message["result"]

    def ask(self, expression: str) -> object:
        answer = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        assert "exceptionDetails" not in answer, answer["exceptionDetails"]
        return answer["result"].get("value")

    def until(self, expression: str, timeout: float = 10) -> None:
        end = time.monotonic() + timeout
        while not self.ask(f"Boolean({expression})"):
            assert time.monotonic() < end, f"never happened: {expression}"
            time.sleep(0.01)

    def box(self, selector: str) -> dict:
        return self.ask(f"document.querySelector({json.dumps(selector)}).getBoundingClientRect().toJSON()")

    def press(self, selector: str) -> None:
        """A real click of the left mouse button in the middle of an element."""
        box = self.box(selector)
        spot = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
        self.call("Input.dispatchMouseEvent", type="mouseMoved", **spot)
        for kind, buttons in (("mousePressed", 1), ("mouseReleased", 0)):
            self.call("Input.dispatchMouseEvent", type=kind, button="left", buttons=buttons, clickCount=1, **spot)

    def look(self) -> dict:
        return self.ask("eclipseTest.look()")

    def frames(self) -> list[dict]:
        """Everything the page showed, frame by frame, since the last call."""
        return self.ask("eclipseTest.frames.splice(0)")

    def visit(self, url: str, prefs: dict | None = None) -> None:
        """A first visit: nothing is remembered except ``prefs``."""
        self.call("Page.navigate", url=f"{url}api/config/status")
        self.until(f"location.href === {json.dumps(url + 'api/config/status')}")
        self.ask("localStorage.clear()")
        if prefs is not None:
            self.ask(f"localStorage.setItem('thyca.ui.preferences', {json.dumps(json.dumps(prefs))})")
        self.call("Page.navigate", url=url)
        self._ready()

    def reload(self) -> None:
        self.ask("window.beforeReload = true")
        self.call("Page.reload")
        self.until("!window.beforeReload")
        self._ready()

    def _ready(self) -> None:
        self.until("window.ThycaRouter?.setupState() === 'ready' || (window.ThycaRouter?.setupState() === 'vault_locked'"
                   " && document.querySelector('#vault-unlock-gate').checkVisibility())")
        self.ask(WATCH)

    def open_menu(self) -> None:
        self.press("#menu-open")
        self.until("eclipseTest.look().menu && !document.querySelector('#menu').getAnimations().length")

    def visit_menu(self, url: str, mode: str) -> None:
        """A visit that opens in ``mode``, with the menu open."""
        self.visit(url, {"theme": mode})
        self.open_menu()
        assert self.look()["mode"] == mode
        self.frames()

    def settle(self, mode: str) -> None:
        self.until(f"eclipseTest.look().mode === {json.dumps(mode)} && eclipseTest.rested()")

    def begin_change(self, switch: str = MENU_SWITCH, edge: int = 50) -> None:
        """Press the switch and return while the new mode covers a part of the page."""
        self.press(switch)
        self.until(f"eclipseTest.look().edge?.[0] > {edge}")

    def picture(self, selector: str, sky: str) -> str:
        """What a part of the page looks like with the star layer ``visible`` or ``hidden``."""
        self.ask(f"void (document.querySelector('.eclipse-sky').style.visibility = '{sky}')")
        box = self.box(selector)
        clip = {key: box[key] for key in ("x", "y", "width", "height")} | {"scale": 1}
        return self.call("Page.captureScreenshot", format="png", clip=clip)["data"]


@contextmanager
def _served(root: Path, *, locked: bool) -> Iterator[str]:
    vault = VaultService(root, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock("thyca")
    provider = ProviderEntry(api="openai_chat", baseUrl="http://127.0.0.1:9/v1", apiKey="eclipse-test-key")
    cfg = Config(defaultProvider="local", defaultModel="fixture-model", providers={"local": provider},
                 models={"fixture-model": ModelCfg(provider="local")})
    save(cfg, root / "config.json", vault=vault)
    app = ChatApp(root, cfg, vault=vault)
    if locked:
        vault.lock()
    httpd = make_server(host="127.0.0.1", port=0, webui=default_webui(), facade=MemoryFacade(root),
                        chat=app, config_file=root / "config.json", vault=vault)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}/"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
        app.shutdown()


@pytest.fixture(scope="module")
def urls(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, str]]:
    """Two servers: one ready to use, with the menu, and one locked, with the vault gate."""
    make = tmp_path_factory.mktemp
    with _served(make("open"), locked=False) as menu, _served(make("locked"), locked=True) as gate:
        yield {"menu": menu, "gate": gate}


def _connect(port: int) -> socket.socket:
    request = Request(f"http://127.0.0.1:{port}/json/new?{quote('about:blank', safe=':')}", method="PUT")
    with urlopen(request, timeout=CDP_REQUEST_TIMEOUT) as response:
        ws = urlsplit(json.loads(response.read())["webSocketDebuggerUrl"])
    sock = socket.create_connection((ws.hostname, ws.port), timeout=15)
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall(
        f"GET {ws.path} HTTP/1.1\r\nHost: {ws.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode()
    )
    header = b""
    while not header.endswith(b"\r\n\r\n"):
        header += sock.recv(1)
    return sock


@pytest.fixture(scope="module")
def browser(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Page]:
    chrome = str(chromium_binary())
    user_data, port = tmp_path_factory.mktemp("eclipse-chrome"), _free_port()
    process = subprocess.Popen(
        [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
         "--no-first-run", "--no-default-browser-check", "--no-proxy-server",
         f"--remote-debugging-port={port}", f"--user-data-dir={user_data}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=chromium_env(chrome),
    )
    try:
        _wait_cdp_ready(process, port)
        page = Page(_connect(port))
        page.call("Page.enable")
        page.call("Runtime.enable")
        page.call("Emulation.setDeviceMetricsOverride", width=WIDTH, height=HEIGHT, deviceScaleFactor=1, mobile=False)
        yield page
        page.call("Browser.close")
        process.wait(timeout=10)
    finally:
        process.kill()
        process.wait()
        cleanup_chromium_profile(chrome, user_data)


@pytest.fixture
def tab(browser: Page) -> Iterator[Page]:
    browser.errors.clear()
    yield browser
    browser.call("Emulation.setEmulatedMedia", features=[])
    assert browser.errors == []


def _checked(mode: str) -> list[str]:
    return ["true" if mode == "dark" else "false"] * 2


def _spread(frames: list[dict]) -> list[float]:
    """How far the new mode reached in each frame: 1 covers the farthest corner of the page."""
    return [radius / math.hypot(max(x, WIDTH - x), max(y, HEIGHT - y))
            for radius, x, y in (frame["edge"] for frame in frames if frame["edge"])]


def _count_flips(tab: Page, selector: str, attribute: str) -> None:
    tab.ask("new MutationObserver(list => { eclipseTest.flips += list.length; })"
            f".observe(document.querySelector('{selector}'), {{ attributeFilter: ['{attribute}'] }})")


def _press_during_change(tab: Page, target: str, mode: str, switch: str = MENU_SWITCH) -> None:
    """Press ``target`` while the page changes to ``mode``: the spreading stops there and
    then, far from the edge of the page, and the page is in ``mode``."""
    tab.begin_change(switch)
    tab.press(target)
    tab.settle(mode)
    frames, pressed = tab.frames(), tab.ask("eclipseTest.pressed")
    assert max(_spread(frames)) < 0.95
    late = max(frame["at"] - pressed for frame in frames if frame["edge"])
    assert late < AT_ONCE_MS, f"the change went on for {late:.0f} ms after the press"
    assert {frame["mode"] for frame in frames if frame["at"] - pressed > AT_ONCE_MS} == {mode}
    assert tab.look()["switches"] == _checked(mode)


@pytest.fixture
def place(request: pytest.FixtureRequest, tab: Page, urls: dict[str, str]) -> str:
    """The switch to press, on a fresh page that shows it: in the menu or on the gate."""
    tab.visit(urls[request.param])
    if request.param == "menu":
        tab.open_menu()
    return PLACES[request.param]


@pytest.mark.parametrize("place", PLACES, indirect=True)
def test_e1_both_switches_always_show_the_same_state(tab: Page, place: str) -> None:
    """E1: whichever switch is pressed, both say the same in every frame."""
    assert tab.look()["switches"] == _checked("light")
    for mode in ("dark", "light"):
        tab.press(place)
        assert tab.look()["switches"] == _checked(mode)
        tab.settle(mode)
    assert tab.look()["switches"] == _checked("light")
    frames = tab.frames()
    assert {frame["mode"] for frame in frames} == set(MODES)
    assert [frame for frame in frames if len(set(frame["switches"])) != 1] == []


@pytest.mark.parametrize("place", PLACES, indirect=True)
def test_e2_a_change_spreads_from_the_pressed_switch_and_ends_clean(tab: Page, place: str) -> None:
    """E2: the new mode grows from the pressed switch over the whole page while
    streaks fly. Dark ends with stars, light without; no streak stays."""
    box = tab.box(place)
    tab.frames()
    for mode in ("dark", "light"):
        tab.press(place)
        tab.until("eclipseTest.look().spreading && eclipseTest.drawn('.eclipse-streaks')")
        tab.settle(mode)
        frames = tab.frames()
        spread = _spread(frames)
        assert spread == sorted(spread)
        assert len(set(spread)) > 3 and spread[0] < 0.5 and spread[-1] > 0.95
        for _, x, y in (frame["edge"] for frame in frames if frame["edge"]):
            assert box["left"] <= x <= box["right"] and box["top"] <= y <= box["bottom"]
        end = tab.look()
        assert (end["mode"], end["stars"], end["streaks"]) == (mode, mode == "dark", False)
        assert tab.ask("eclipseTest.drawn('.eclipse-sky')") is (mode == "dark")


@pytest.mark.parametrize("first", MODES)
def test_e3_a_second_press_turns_the_change_round(tab: Page, urls: dict[str, str], first: str) -> None:
    """E3: the change runs back from where it is, never from the start again,
    to the mode it came from; the menu stays open and the first mode is kept."""
    tab.visit_menu(urls["menu"], first)
    tab.begin_change(edge=300)
    assert tab.look()["switches"] == _checked(OTHER[first])
    tab.press(MENU_SWITCH)
    assert tab.look()["switches"] == _checked(first)
    tab.settle(first)
    frames = tab.frames()
    spread = _spread(frames)
    peak = spread.index(max(spread))
    back = spread[peak:]
    assert 0 < spread[peak] < 0.95
    assert spread[: peak + 1] == sorted(spread[: peak + 1])
    assert back == sorted(back, reverse=True)
    assert len(set(back)) > 3 and back[-1] < 0.5 * spread[peak]
    assert all(frame["menu"] for frame in frames)
    assert tab.look()["stars"] is (first == "dark")
    tab.reload()
    assert tab.look()["mode"] == first


@pytest.mark.parametrize("first", MODES)
def test_e4_a_press_on_another_menu_switch_counts_once(tab: Page, urls: dict[str, str], first: str) -> None:
    """E4: the press flips the other switch exactly once and ends the change."""
    tab.visit_menu(urls["menu"], first)
    _count_flips(tab, "#menu-shows", "aria-checked")
    shows = "document.querySelector('#menu-shows').getAttribute('aria-checked')"
    before = tab.ask(shows)
    _press_during_change(tab, "#menu-shows", OTHER[first])
    assert {before, tab.ask(shows)} == {"true", "false"}
    assert tab.ask("[eclipseTest.flips, eclipseTest.look().menu]") == [1, True]


def test_e4_a_press_on_a_page_link_opens_that_page_once(tab: Page, urls: dict[str, str]) -> None:
    """E4: a page link pressed during the change opens its page, one step in the history."""
    tab.visit_menu(urls["menu"], "light")
    steps = tab.ask("history.length")
    _press_during_change(tab, '[data-page-link="memories"]', "dark")
    tab.until("ThycaRouter.currentPage() === 'memories'")
    assert tab.ask("history.length") == steps + 1


def test_e4_a_press_outside_the_menu_closes_it_and_reaches_the_page(tab: Page, urls: dict[str, str]) -> None:
    """E4: a press on the message box closes the menu and puts the cursor there."""
    tab.visit_menu(urls["menu"], "light")
    where = "[eclipseTest.look().menu, document.activeElement.id === 'message']"
    assert tab.ask(where) == [True, False]
    _press_during_change(tab, "#message", "dark")
    assert tab.ask(where) == [False, True]


def test_e4_a_press_on_the_vault_gate_reaches_its_target_once(tab: Page, urls: dict[str, str]) -> None:
    """E4: the same promise on the gate: the button that shows the password flips once."""
    tab.visit(urls["gate"])
    _count_flips(tab, "#vault-passphrase-toggle", "aria-pressed")
    _press_during_change(tab, "#vault-passphrase-toggle", "dark", GATE_SWITCH)
    assert tab.ask("[eclipseTest.flips, document.querySelector('#vault-passphrase').type]") == [1, "text"]


def test_e5_a_few_stars_glint_three_times_and_then_all_stand_still(tab: Page, urls: dict[str, str]) -> None:
    """E5: every movement in the star layer ends after three rounds, both after a
    change and on a page that opens dark; then nothing moves and the stars stay."""
    tab.visit_menu(urls["menu"], "light")
    tab.press(MENU_SWITCH)
    tab.settle("dark")
    for prepare in (tab.look, tab.reload):
        prepare()
        tab.until(f"{GLINTS}.length")
        times = f"{GLINTS}.map(({{ effect }}) => effect.getComputedTiming())"
        assert tab.ask(f"{times}.every(time => time.iterations === 3 && Number.isFinite(time.endTime))")
        tab.ask(f"{GLINTS}.forEach(glint => glint.finish())")
        still = tab.ask(STAR_PIXELS)
        tab.ask("new Promise(done => setTimeout(done, 400))")
        assert tab.ask(f"[{STAR_PIXELS}, {GLINTS}.filter(({{ playState }}) => playState === 'running').length]") == [still, 0]
        assert tab.ask("eclipseTest.drawn('.eclipse-sky')") is True


def test_e5_stars_lie_behind_everything_and_show_through_the_dark_sheet(tab: Page, urls: dict[str, str]) -> None:
    """E5: nothing on the page lies under the stars. The sheet is slightly
    see-through in dark mode only, so taking the stars away changes its picture."""
    tab.visit(urls["menu"], {"theme": "light", "reduceMotion": True})
    assert (tab.ask(SHEET_COVER), tab.look()["stars"]) == (1, False)
    tab.open_menu()
    tab.press(MENU_SWITCH)
    tab.reload()
    tab.until("document.querySelector('#hello')?.checkVisibility()")
    tab.until("!document.querySelector('#thyca-page-host').getAnimations().length")
    assert 0.5 < tab.ask(SHEET_COVER) < 1
    assert tab.ask(UNDER_THE_STARS) == []
    end = time.monotonic() + 10
    before = without = after = ""
    while not before or before != after:
        assert time.monotonic() < end, "the sheet never stands still"
        before, without, after = (tab.picture("#thyca-page-host", sky) for sky in ("visible", "hidden", "visible"))
    assert without != before


@pytest.fixture(params=["app", "system", "no view transitions"])
def calm(request: pytest.FixtureRequest, tab: Page, urls: dict[str, str]) -> Iterator[Page]:
    """The page with its menu open, calm for one of the three reasons."""
    old_browser, script = "delete Document.prototype.startViewTransition", None
    if request.param == "system":
        tab.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    if request.param == "no view transitions":
        script = tab.call("Page.addScriptToEvaluateOnNewDocument", source=old_browser)["identifier"]
    tab.visit(urls["menu"], {"reduceMotion": True} if request.param == "app" else None)
    assert tab.ask("'startViewTransition' in document") is (script is None)
    tab.open_menu()
    tab.frames()
    yield tab
    if script is not None:
        tab.call("Page.removeScriptToEvaluateOnNewDocument", identifier=script)


def test_e6_a_calm_page_changes_at_once_and_its_stars_stand_still(calm: Page) -> None:
    """E6: no spreading, no streak and no glint in any frame, in both directions and
    on the next visit, for calm motion in the app, in the system, and in an old browser."""
    for mode in ("dark", "light", "dark"):
        calm.press(MENU_SWITCH)
        now = calm.look()
        assert (now["mode"], now["switches"]) == (mode, _checked(mode))
        assert (now["stars"], now["streaks"], now["spreading"]) == (mode == "dark", False, False)
    for prepare in (calm.look, calm.reload):
        prepare()
        assert calm.ask("eclipseTest.drawn('.eclipse-sky')") is True
        still = calm.ask(STAR_PIXELS)
        calm.ask("new Promise(done => setTimeout(done, 400))")
        assert calm.ask(STAR_PIXELS) == still
        assert calm.ask(f"{GLINTS}.length") == 0
        assert [frame for frame in calm.frames() if frame["streaks"] or frame["spreading"]] == []


def test_e6_the_sheet_of_a_calm_page_changes_at_once_too(calm: Page) -> None:
    """E6: the sheet, the biggest part of the page, does not fade slowly to its new colour."""
    calm.press(MENU_SWITCH)
    calm.ask("new Promise(done => setTimeout(done, 900))")
    frames, pressed = calm.frames(), calm.ask("eclipseTest.pressed")
    assert frames[0]["sheet"] != frames[-1]["sheet"]
    late = max(frame["at"] - pressed for frame in frames if frame["sheet"] != frames[-1]["sheet"])
    assert late < AT_ONCE_MS, f"the sheet still changed its colour {late:.0f} ms after the press"


def test_e7_the_chosen_mode_is_kept_for_the_next_visit(tab: Page, urls: dict[str, str]) -> None:
    """E7: after a reload the page is in the chosen mode, with its switches and stars."""
    tab.visit(urls["menu"])
    for mode in ("dark", "light"):
        tab.open_menu()
        tab.press(MENU_SWITCH)
        tab.until("eclipseTest.look().spreading")
        tab.until("!eclipseTest.look().spreading")
        tab.reload()
        again = tab.look()
        assert (again["mode"], again["switches"]) == (mode, _checked(mode))
        assert (again["stars"], again["streaks"]) == (mode == "dark", False)
