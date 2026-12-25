"""The 2.5D characters on the real page, in a real browser.

The other WebUI tests replace the drawing by recorders. Here nothing is
replaced: a server with a whole team (ten bots, one for every planet) serves
the page and Chrome draws it. Animation frames come from a clock the test
steps by hand, so a busy computer sees the same poses as a fast one.
"""
from __future__ import annotations

import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from conftest import chromium_binary, chromium_skip_reason
from test_webui_setup_gate_source_e2e import _browser_e2e

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.configs import Config, ModelCfg, ProviderEntry, save
from thyca.conversations.runtime.manager import ConversationManager
from thyca.core.protocol import Message
from thyca.memories.facade import MemoryFacade
from thyca.serve.server import default_webui, make_server
from thyca.vault import VaultService

pytestmark = pytest.mark.skipif(
    chromium_binary() is None,
    reason=chromium_skip_reason("Chromium/Chrome is required for WebUI E2E"),
)

TEAM = {
    "thyca": "sun",
    "researcher": "mercury",
    "march": "venus",
    "coder": "earth",
    "debugger": "mars",
    "architect": "jupiter",
    "designer": "saturn",
    "ops": "uranus",
    "scribe": "neptune",
    "security": "pluto",
}

KIT = r"""
const errors = [];
addEventListener('error', event => errors.push(String(event.message)));
addEventListener('unhandledrejection', event => errors.push(String(event.reason)));

let clock = 0, frames = [], seed = 7;
window.requestAnimationFrame = run => frames.push(run);
window.cancelAnimationFrame = () => {};
Math.random = () => (seed = seed * 16807 % 2147483647) / 2147483647;

const step = (seconds, dt = 1 / 30) => {
  const end = clock + seconds * 1000;
  while (clock < end - 1e-6) { clock += Math.min(dt * 1000, end - clock); const due = frames; frames = []; due.forEach(run => run(clock)); }
};
const until = async (test, what = String(test), ms = 15000) => {
  for (const stop = Date.now() + ms; Date.now() < stop; await new Promise(done => setTimeout(done, 20))) { step(1 / 30); if (test()) return; }
  throw Error('timeout ' + what);
};
/* Lets the browser answer the test driver between two long pieces of drawing. */
const breathe = () => new Promise(done => setTimeout(done, 5));
const BROKEN = /NaN|undefined|Infinity/;
const one = (selector, root = document) => root.querySelector(selector), all = (selector, root = document) => [...root.querySelectorAll(selector)];
const onBar = id => one(`#dock button[data-bot-id="${id}"]`), order = () => all('#dock button').map(button => button.dataset.botId);
const box = el => el.getBoundingClientRect(), middle = el => box(el).x + box(el).width / 2;
const ball = item => one('[data-part=body] > path[data-outline]:not([data-air])', item), face = item => one('[data-part=face]', item);
/* Where the face sits on its ball: 0 is straight ahead, plus is turned to the right. */
const facing = item => (middle(face(item)) - middle(ball(item))) / box(ball(item)).width;
const heads = () => Object.fromEntries(order().map(id => [id, { x: middle(ball(onBar(id))), size: box(ball(onBar(id))).width, facing: facing(onBar(id)) }]));
/* Lets everybody on the bar arrive: springs by the stepped clock, CSS transitions at once. */
function settle() {
  step(2);
  one('#dock').getAnimations({ subtree: true }).filter(animation => animation instanceof CSSTransition).forEach(animation => animation.finish());
}
async function choose(id) {
  onBar(id).click();
  await until(() => onBar(id).getAttribute('aria-current') === 'true', id + ' is chosen');
  settle();
}
/* Everything a scene may leave on the bar after it ended. */
const leftovers = () => ({
  playing: dock.playing,
  parts: all('.dock-fx, .dock-talk').reduce((total, layer) => total + layer.childElementCount, 0),
  aloft: all('#dock .is-aloft, #dock.is-playing').length,
  moved: all('#dock svg.planet25d').filter(svg => svg.style.transform).length,
  shaken: one('.dock-crew').style.transform,
  dark: Number(one('#night').style.opacity),
  worn: all('#dock :is([data-part=fxFront], [data-part=fxBack], [data-part=fxBody], [data-part=coat])').reduce((total, layer) => total + layer.childElementCount, 0),
});
"""

CLEAN = {"playing": None, "parts": 0, "aloft": 0, "moved": 0, "shaken": "", "dark": 0, "worn": 0}


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    root = tmp_path_factory.mktemp("planets")
    vault = VaultService(root, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock("thyca")
    cfg = Config(
        defaultProvider="local",
        defaultModel="fixture-model",
        providers={
            "local": ProviderEntry(api="openai_chat", baseUrl="http://127.0.0.1:9/v1", apiKey="planet-test-key")
        },
        models={"fixture-model": ModelCfg(provider="local")},
    )
    save(cfg, root / "config.json", vault=vault)
    app = ChatApp(root, cfg, vault=vault)
    for bot_id, planet in list(TEAM.items())[1:]:
        app._bots.create(BotCard(bot_id=bot_id, name=bot_id, role=f"Vai của {bot_id}", description=bot_id, avatar=planet,
                                 schedule="0 9 * * *" if bot_id == "coder" else None))
    facade = MemoryFacade(root)
    for number, title in enumerate(("Dọn mã", "Nén mọi ảnh bìa của trang cá nhân xuống dưới 300 KB", "Tải chữ sau khung trang")):
        facade.remember(title, "Đang làm dở", task=f"task-{number:08x}", kind="checkpoint", status="open", bots=["coder"])
    group = app.create(bots=["thyca", "coder", "designer", "security"], title="Dọn trang cá nhân")
    talk = ConversationManager(root / "sessions")
    talk.load(group["conversation_id"])
    talk.append(Message(role="user", content="Mọi người báo lại phần của mình nhé"))
    httpd = make_server(
        host="127.0.0.1",
        port=0,
        webui=default_webui(),
        facade=facade,
        chat=app,
        config_file=root / "config.json",
        vault=vault,
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}/"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
        app.shutdown()


def _play(page: str, tmp_path: Path, body: str, *, width: int = 1280, height: int = 800, mobile: bool = False) -> dict:
    """Open the page, wait for the whole team on the bar, run ``body`` there and return its answer."""
    chrome = chromium_binary()
    assert chrome is not None
    script = f"""(() => {{
{KIT}
addEventListener('DOMContentLoaded', async () => {{
  let out;
  try {{
    await until(() => ThycaRouter.setupState() === 'ready' && order().length === {len(TEAM)}, 'the team is on the bar');
    out = await (async () => {{
{body}
    }})();
  }} catch (error) {{ out = {{ failed: String(error.stack || error) }}; }}
  document.body.dataset.sourceE2eResult = JSON.stringify({{ ...out, errors }});
}});
}})();"""
    out = _browser_e2e(chrome, page, tmp_path / "chrome", script, None, width=width, height=height, mobile=mobile)
    assert "failed" not in out, out["failed"]
    assert out.pop("errors") == []
    return out


@pytest.mark.parametrize("part", range(5))
def test_every_planet_draws_clean_in_every_size_and_mood(page: str, tmp_path: Path, part: int) -> None:
    """Each planet wears each mood and each effect in each size without a broken
    number, stands still while held, moves again afterwards, and leaves nothing."""
    out = _play(page, tmp_path, f"""
      window.IntersectionObserver = class {{ constructor(run) {{ this.run = run; }} observe() {{ this.run([{{ isIntersecting: true }}]); }} disconnect() {{}} }};
      const stand = document.body.appendChild(document.createElement('div')), wrong = [], planets = SOLAR_PLANETS.map(({{ id }}) => id).filter((_, i) => i % 5 === {part});
      const drawn = () => stand.innerHTML;
      let poses = 0;
      const pose = async name => {{ step(0.4, 1 / 20); poses += 1; if (BROKEN.test(drawn())) wrong.push(name); await breathe(); }};
      for (const planet of planets) for (const variant of ['mini', 'compact', 'hero']) {{
        const name = planet + ' ' + variant, cat = Planet25D.mount(stand, {{ planet, variant }});
        for (const mood of Object.keys(EXPRESSIONS.LIST)) {{ cat.express(mood); await pose(name + ' ' + mood); }}
        cat.express('happy');
        for (const effect of Object.keys(EFFECTS.LIST)) {{ cat.affect(effect, 1); await pose(name + ' +' + effect); }}
        cat.affect(null);
        step(0.8);
        const parts = all('[data-part=fxFront] > *, [data-part=fxBack] > *, [data-part=fxBody] > *, [data-part=coat] > *', stand).length;
        if (parts) wrong.push(name + ' keeps ' + parts + ' effect parts');
        cat.hold(true);
        const held = drawn();
        cat.jump();
        step(0.5);
        if (drawn() !== held) wrong.push(name + ' moves while held');
        cat.hold(false);
        step(0.4);
        if (drawn() === held) wrong.push(name + ' stays asleep');
        cat.destroy();
        if (stand.childElementCount) wrong.push(name + ' is still there');
      }}
      return {{ planets, wrong, poses, moods: Object.keys(EXPRESSIONS.LIST).length, effects: Object.keys(EFFECTS.LIST).length }};
    """)
    assert out["wrong"] == []
    assert len(out["planets"]) == 2
    assert out["poses"] == len(out["planets"]) * 3 * (out["moods"] + out["effects"])


def test_a_face_keeps_its_proportions_in_every_size(page: str, tmp_path: Path) -> None:
    """Eyes and mouth have the same size and place on the small, the middle and the
    big drawing of a planet; ids stay unique and every reference finds its target."""
    out = _play(page, tmp_path, """
      const stand = document.body.appendChild(document.createElement('div')), wrong = [], spans = [];
      for (const { id: planet } of SOLAR_PLANETS) for (const expression of ['happy', 'writing', 'excited', 'offline']) {
        const [hero, ...rest] = ['hero', 'compact', 'mini'].map(variant => {
          const cat = Planet25D.mount(stand, { planet, variant, expression });
          cat.hold(true);
          const { x, y, width, height } = face(stand).getBBox();
          cat.destroy();
          return [x, y, width, height];
        });
        spans.push(hero[2]);
        const off = Math.max(...rest.flatMap(small => small.map((value, i) => Math.abs(value - hero[i]))));
        if (off > 0.05) wrong.push([planet, expression, off]);
      }
      const cats = SOLAR_PLANETS.flatMap(({ id: planet }) => ['mini', 'compact', 'hero'].map(variant => Planet25D.mount(stand.appendChild(document.createElement('span')), { planet, variant })));
      step(0.2);
      const ids = all('[id]', stand).map(el => el.id), page = new Set(all('[id]').map(el => el.id));
      const links = [...stand.innerHTML.matchAll(/url\\(#([^)]+)\\)/g)].map(([, id]) => id);
      return { wrong, narrowest: Math.min(...spans), drawings: cats.length, ids: ids.length, unique: new Set(ids).size, links: links.length, lost: links.filter(id => !page.has(id)) };
    """)
    assert out["wrong"] == []
    assert out["narrowest"] > 10
    assert out["drawings"] == 30
    assert out["ids"] == out["unique"] > 30
    assert out["links"] > 30 and out["lost"] == []


def test_the_chosen_bot_stands_out_by_size_and_the_others_look_at_it(page: str, tmp_path: Path) -> None:
    """A click on the bar opens that bot. It is simply bigger: no light, no shadow,
    no frame. Everybody else is equally small and turns to look at it, and the page
    puts on its colour, spreading from where it sits."""
    out = _play(page, tmp_path, """
      const seen = {}, colors = {}, spreads = {};
      const sky = () => getComputedStyle(document.documentElement).getPropertyValue('--sky').trim();
      for (const id of [...order()].reverse()) {
        onBar(id).click();
        await until(() => onBar(id).getAttribute('aria-current') === 'true', id + ' is chosen');
        const spread = one('#dawn').getAnimations(), from = spread.map(({ effect }) => parseFloat(effect.getKeyframes()[0].clipPath.split(' at ')[1]));
        spread.forEach(animation => animation.finish());
        settle();
        seen[id] = heads();
        spreads[id] = from.map(x => Math.abs(x - seen[id][id].x));
        colors[id] = sky();
        await until(() => !one('#dawn').style.cssText && !one('#app').style.background, 'the old colour is gone');
      }
      const names = all('#dock .pick b').map(el => el.textContent);
      const marked = all('#dock [aria-current]').map(el => el.dataset.botId);
      return { seen, colors, spreads, names, marked, title: one('#chat-title').textContent, floors: all('[data-part^=floor], .podium, .halo').length, drawn: all('#dock svg.planet25d').length };
    """)
    seen = out["seen"]
    assert out["drawn"] == len(TEAM) and out["floors"] == 0
    assert out["marked"] == ["thyca"] and out["names"] == ["thyca"]
    assert len(set(out["colors"].values())) == len(TEAM)
    for chosen, heads in seen.items():
        others = {bot_id: head for bot_id, head in heads.items() if bot_id != chosen}
        sizes = [head["size"] for head in others.values()]
        assert heads[chosen]["size"] > 1.3 * max(sizes), chosen
        for bot_id, head in others.items():
            toward = 1 if heads[chosen]["x"] > head["x"] else -1
            turned = (head["facing"] - seen[bot_id][bot_id]["facing"]) * toward
            assert turned > 0.015, f"{bot_id} does not look at {chosen}: {turned:.3f}"
    assert all(len(spread) == 1 and spread[0] < 8 for spread in out["spreads"].values()), out["spreads"]


def test_the_bar_works_with_keyboard_mouse_and_real_work(page: str, tmp_path: Path) -> None:
    """Arrow keys walk along the bar, a second click on the open bot plays its own
    scene, and real work ends the show at once; a busy bot is left alone."""
    out = _play(page, tmp_path, """
      await choose('coder');
      const before = order(), tabs = all('#dock button').filter(button => button.tabIndex === 0).map(button => button.dataset.botId);
      onBar('coder').focus();
      for (const key of ['ArrowRight', 'ArrowRight', 'ArrowLeft']) document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
      const walked = document.activeElement.dataset.botId;
      document.activeElement.blur();
      step(1);

      const label = onBar('coder').getAttribute('aria-label');
      onBar('coder').click();
      const scene = dock.playing, own = scene && SCENES[scene].source;
      step(1.5);
      const acting = leftovers();
      ThycaShell.setState('coder', 'thinking', 'Đang nghĩ');
      const atOnce = dock.playing;
      step(2);
      const after = leftovers();
      onBar('coder').click();
      step(0.5);
      const busy = { playing: dock.playing, mark: onBar('coder').hasAttribute('data-busy') };
      ThycaShell.setState('coder', 'idle');
      step(1);
      return { before, tabs, walked, label, scene, own, acting, atOnce, after, busy, chosen: all('#dock [aria-current]').map(el => el.dataset.botId) };
    """)
    order = out["before"]
    assert out["tabs"] == ["coder"]
    assert out["walked"] == order[order.index("coder") + 1]
    assert "bấm để xem hiệu ứng riêng" in out["label"]
    assert out["own"] == "earth"
    assert out["acting"]["playing"] == out["scene"] and out["acting"] != CLEAN
    assert out["atOnce"] is None and out["after"] == CLEAN
    assert out["busy"] == {"playing": None, "mark": True}
    assert out["chosen"] == ["coder"]


@pytest.mark.parametrize("part", [0, 1])
def test_every_scene_plays_on_the_bar_and_leaves_nothing(page: str, tmp_path: Path, part: int) -> None:
    """All scenes end by themselves, draw clean numbers, keep their words on the
    screen and hand the bar back as it was."""
    out = _play(page, tmp_path, f"""
      ThycaShell.setIdleOptions({{ autoComic: false }});
      await choose('thyca');
      const wrong = [], played = [], spoke = [], rest = JSON.stringify(leftovers());
      for (const id of Object.keys(SCENES).filter((_, i) => i % 2 === {part})) {{
        ThycaShell.playScene(id);
        let past = 0, words = 0;
        while (dock.playing && past < 14) {{
          step(0.2);
          past += 0.2;
          const said = all('.dock-talk .bubble').map(box);
          words += said.length;
          if (BROKEN.test(one('#dock').innerHTML)) {{ wrong.push(id + ' draws a broken number'); break; }}
          if (said.some(({{ left, right, top }}) => left < 0 || right > innerWidth || top < 0)) wrong.push(id + ' words are cut');
        }}
        if (dock.playing) wrong.push(id + ' never ends');
        if (words) spoke.push(id);
        step(1.5);
        if (JSON.stringify(leftovers()) !== rest) wrong.push(id + ' leaves ' + JSON.stringify(leftovers()));
        played.push(id);
        await breathe();
      }}
      return {{ wrong, played, spoke, rest: leftovers(), scenes: Object.keys(SCENES).length }};
    """)
    assert out["wrong"] == []
    assert out["rest"] == CLEAN
    assert out["scenes"] == 14 and len(out["played"]) == 7
    assert out["spoke"] == out["played"]


def test_small_teams_only_get_scenes_they_can_play(page: str, tmp_path: Path) -> None:
    """With part of the team on the bar, a scene whose planets are missing is not
    offered, and the others play to the end."""
    out = _play(page, tmp_path, """
      ThycaShell.setIdleOptions({ autoComic: false });
      const view = dockView(), results = {};
      for (const names of [['thyca'], ['coder'], ['thyca', 'coder'], ['architect', 'debugger', 'security']]) {
        dock.sync({ ...view, team: view.team.filter(({ id }) => names.includes(id)), chosen: [], speaker: null, pairs: [] });
        step(1);
        const able = Object.keys(SCENES).filter(id => dock.able(id)), stuck = [];
        for (const id of able) {
          dock.play(id);
          for (let past = 0; dock.playing && past < 14; past += 0.5) step(0.5);
          if (dock.playing || BROKEN.test(one('#dock').innerHTML)) stuck.push(id);
          dock.stop();
          step(1.5);
          await breathe();
        }
        results[names.join('+')] = { able, stuck, refused: Object.keys(SCENES).filter(id => !dock.able(id)).map(id => dock.play(id)), left: leftovers() };
      }
      return { results };
    """)
    results = out["results"]
    assert all(result["stuck"] == [] and result["left"] == CLEAN for result in results.values()), results
    assert all(set(result["refused"]) <= {False} for result in results.values())
    assert "eclipse" not in results["thyca"]["able"] and "eclipse" in results["thyca+coder"]["able"]
    assert "yawn" not in results["thyca"]["able"] and "yawn" in results["thyca+coder"]["able"]


def test_bots_that_talk_look_at_each_other_and_then_back(page: str, tmp_path: Path) -> None:
    """One bot talks to all nine others: every one of them turns to it, and all look
    at the chosen bot again when the exchange is over, whether the bots were at
    work or resting when it began."""
    out = _play(page, tmp_path, """
      ThycaShell.setIdleOptions({ autoComic: false });
      await choose('thyca');
      const line = order(), hub = line[5], peers = line.filter(id => id !== hub), talks = [];
      const rested = () => new Promise(done => setTimeout(done, 1500));
      for (const busy of [false, true]) {
        await rested();
        const quiet = heads();
        if (busy) line.forEach(id => ThycaShell.setState(id, 'working'));
        ThycaShell.setPeerExchange({ a: hub, peers });
        settle();
        const talking = heads();
        if (busy) line.forEach(id => ThycaShell.setState(id, 'idle'));
        await rested();
        ThycaShell.setPeerExchange(null);
        settle();
        talks.push({ busy, quiet, talking, after: heads() });
      }
      return { hub, peers, talks };
    """)
    hub, peers = out["hub"], out["peers"]
    assert len(peers) == 9
    for talk in out["talks"]:
        quiet, talking, after = talk["quiet"], talk["talking"], talk["after"]
        for peer in peers:
            side = 1 if talking[hub]["x"] > talking[peer]["x"] else -1
            assert talking[peer]["facing"] * side > 0.015, (talk["busy"], peer, talking[peer])
        for bot_id in quiet:
            assert after[bot_id]["facing"] == pytest.approx(quiet[bot_id]["facing"], abs=0.02), (talk["busy"], bot_id)


def test_the_team_panel_shows_everybody_and_moves_only_the_card_in_use(page: str, tmp_path: Path) -> None:
    """Every bot has a card in its own colour and looks at the chosen one. Cards rest
    until the pointer is on them, and rest again once the panel is closed; telling
    the page the same news again redraws nothing."""
    out = _play(page, tmp_path, """
      await choose('designer');
      const cat = id => one(`#bot-${id} .card-view`), cats = () => all('#team-bot-list .bot-card:not(.group-card) .card-view svg.planet25d');
      const moving = () => { const shot = () => order().map(id => cat(id).innerHTML), before = shot(); step(0.6); const after = shot(); return order().filter((_, i) => before[i] !== after[i]); };
      one('#team-open').click();
      await until(() => cats().length === order().length, 'the cards are drawn');
      await until(() => !moving().length, 'the cards came to rest');
      const tints = new Set(order().map(id => getComputedStyle(one('#bot-' + id)).backgroundColor)).size;
      const looks = Object.fromEntries(order().map(id => [id, { x: middle(ball(cat(id))), facing: facing(cat(id)) }]));

      const same = cats();
      syncTeamCards();
      updateCards();
      const kept = cats().length === same.length && cats().every((svg, i) => svg === same[i]);

      one('#bot-coder').dispatchEvent(new PointerEvent('pointerover', { bubbles: true }));
      const awake = moving();
      one('#team-dialog').close();
      await until(() => !moving().length, 'a closed panel stands still');
      return { cards: same.length, tints, kept, awake, looks, floors: all('[data-part^=floor]').length };
    """)
    assert out["cards"] == out["tints"] == len(TEAM)
    assert out["kept"] is True and out["awake"] == ["coder"]
    assert out["floors"] == 0
    looks, chosen = out["looks"], out["looks"]["designer"]["x"]
    aside = {bot_id: look["facing"] * (1 if chosen > look["x"] else -1) for bot_id, look in looks.items() if abs(chosen - look["x"]) > 40}
    assert len(aside) >= 6 and all(turned > 0.015 for turned in aside.values()), aside


WORK = """
      ThycaShell.setIdleOptions({ autoComic: false });
      await choose('coder');
      await until(() => one('#work-count').textContent, 'the work of coder is here');
      const at = el => { const { left, right, top, bottom } = box(el); return { left, right, top, bottom }; };
"""


def test_two_side_columns_stand_beside_the_chat_sheet_without_a_click(page: str, tmp_path: Path) -> None:
    """At 1280 px both side columns are visible beside `#thyca-page-host`: inside
    the window, overlapping nothing of the sheet, starting at the sheet's top,
    with every group and all four work rows shown without a click and the work
    button hidden."""
    out = _play(page, tmp_path, WORK + """
      await until(() => all('#work-side-body li').length === 4, 'all four rows of work are in the side column');
      const left = at(one('#group-side')), right = at(one('#work-side')), sheet = at(one('#thyca-page-host'));
      return {
        left, right, sheet, openWidth: box(one('#work-open')).width,
        leftShown: left.right > left.left && getComputedStyle(one('#group-side')).display !== 'none',
        rightShown: right.right > right.left && getComputedStyle(one('#work-side')).display !== 'none',
        workRows: all('#work-side-body li b').map(el => el.textContent),
        groupChips: all('#group-side .group-chip').length, groups: groups.length,
        dialogOpen: one('#work-dialog').open, wide: document.documentElement.scrollWidth, innerWidth, innerHeight,
      };
    """, width=1280, height=800)
    assert out["leftShown"] is True and out["rightShown"] is True
    left, right, sheet = out["left"], out["right"], out["sheet"]
    assert left["right"] <= sheet["left"] + 1 and right["left"] >= sheet["right"] - 1
    for side in (left, right):
        assert side["left"] >= -1 and side["right"] <= out["innerWidth"] + 1 and side["top"] >= -1 and side["bottom"] <= out["innerHeight"] + 1
        assert abs(side["top"] - sheet["top"]) < 1
    assert set(out["workRows"]) == {
        "Dọn mã", "Nén mọi ảnh bìa của trang cá nhân xuống dưới 300 KB", "Tải chữ sau khung trang", "Mỗi ngày lúc 9:00",
    } and len(out["workRows"]) == 4
    assert out["groupChips"] == out["groups"] and out["groupChips"] >= 1
    assert out["dialogOpen"] is False and out["openWidth"] == 0 and out["wide"] <= 1280


def test_a_phone_shows_how_much_work_is_open_and_no_columns(page: str, tmp_path: Path) -> None:
    """On a phone there are no side columns; the work button carries the number
    of open tasks, opens the panel and the panel fits the width."""
    out = _play(page, tmp_path, WORK + """
      const button = one('#work-open'), seen = { button: at(button), menu: at(one('#menu-open')), now: at(one('#now')), groupWidth: box(one('#group-side')).width, workSideWidth: box(one('#work-side')).width, count: one('#work-count').textContent, shown: box(one('#work-count')).width, label: button.getAttribute('aria-label'), wide: document.documentElement.scrollWidth };
      button.click();
      const panel = one('#work-dialog');
      return { ...seen, open: panel.open, fits: panel.scrollWidth <= panel.clientWidth, rows: all('#work-body li').length };
    """, width=390, height=800, mobile=True)
    assert out["groupWidth"] == 0 and out["workSideWidth"] == 0
    assert out["count"] == "3" and out["shown"] > 0 and out["label"] == "Việc của coder · 3 việc đang mở"
    assert out["button"]["right"] - out["button"]["left"] >= 44 and out["button"]["bottom"] - out["button"]["top"] >= 44
    assert out["now"]["right"] <= out["button"]["left"] and out["button"]["right"] <= out["menu"]["left"] + 1 and out["wide"] <= 390
    assert out["open"] is True and out["fits"] is True and out["rows"] == 4


def test_calm_motion_setting_keeps_poses_and_stops_the_movement(page: str, tmp_path: Path) -> None:
    """With motion turned off nothing moves by itself, yet the others still face the
    chosen bot and a scene is told with words only."""
    out = _play(page, tmp_path, """
      ThycaShell.setIdleOptions({ autoComic: false });
      setPrefs({ reduceMotion: true });
      await choose('thyca');
      const left = heads();
      await choose('security');
      const right = heads(), drawing = () => one('#dock').innerHTML, still = drawing();
      step(3);
      const quiet = drawing() === still, spread = one('#dawn').getAnimations().length;
      ThycaShell.playScene('gust');
      step(1.5);
      const scene = { parts: all('.dock-fx > *').length, words: all('.dock-talk .bubble').length, aloft: all('#dock .is-aloft').length };
      step(12);
      return { left, right, quiet, spread, scene, after: leftovers() };
    """)
    assert out["quiet"] is True and out["spread"] == 0
    left, right = out["left"], out["right"]
    turned = [bot_id for bot_id in left if bot_id not in {"thyca", "security"} and right[bot_id]["facing"] > left[bot_id]["facing"]]
    assert len(turned) == len(TEAM) - 2, turned
    assert out["scene"]["parts"] == 0 and out["scene"]["aloft"] == 0 and out["scene"]["words"] > 0
    assert out["after"] == CLEAN


def test_phone_bar_and_team_panel_fit_a_narrow_screen(page: str, tmp_path: Path) -> None:
    """At 320 px everybody is on the screen, a finger can slide along the bar and
    opens the bot under it, and the team panel with an open group fits the width."""
    out = _play(page, tmp_path, """
      ThycaShell.setIdleOptions({ autoComic: false });
      await choose('thyca');
      const seen = Object.values(heads()).map(({ x, size }) => [x - size / 2, x + size / 2]);
      const wide = document.documentElement.scrollWidth;

      const nav = one('#dock'), target = onBar('scribe'), y = box(nav).y + box(nav).height / 2;
      nav.setPointerCapture = () => {};
      const finger = (type, x) => target.dispatchEvent(new PointerEvent(type, { pointerType: 'touch', pointerId: 1, isPrimary: true, bubbles: true, cancelable: true, clientX: x, clientY: y }));
      const from = middle(ball(onBar('march'))), to = middle(ball(target)), passed = [];
      finger('pointerdown', from);
      for (let i = 0; i <= 12; i += 1) { finger('pointermove', from + (to - from) * i / 12); step(0.05); passed.push(one('#dock [data-peek] button').dataset.botId); }
      const opened = one('#dock [aria-current]').dataset.botId;
      finger('pointerup', to);
      await until(() => onBar('scribe').getAttribute('aria-current') === 'true', 'the finger opened scribe');

      await loadConversation(groupKey(groups[0].id), 'coder');
      await until(() => all('#dock [aria-current]').length === 4, 'the group is open');
      step(1);
      one('#team-open').click();
      const card = one(`.group-card[data-group]`);
      await until(() => all('.group-slot svg.planet25d', card).length === 4, 'the group card is drawn');
      const panel = one('#team-dialog'), inside = [...all('.bot-card, .group-card, button', panel)].map(box).filter(({ width }) => width);
      return {
        cut: seen.filter(([left, right]) => left < -1 || right > innerWidth + 1), wide, passed: [...new Set(passed)], opened,
        members: all('#dock [aria-current]').map(el => el.dataset.botId).sort(),
        panel: [panel.scrollWidth, panel.clientWidth], out: inside.filter(({ left, right }) => left < -1 || right > innerWidth + 1).length, buttons: inside.length,
      };
    """, width=320, height=640, mobile=True)
    assert out["cut"] == [] and out["wide"] <= 320
    assert out["passed"][0] == "march" and out["passed"][-1] == "scribe" and len(out["passed"]) > 3
    assert out["opened"] == "thyca"
    assert out["members"] == ["coder", "designer", "security", "thyca"]
    assert out["panel"][0] <= out["panel"][1] and out["out"] == 0 and out["buttons"] > 20


def test_phone_group_shows_only_its_members_without_overlap(page: str, tmp_path: Path) -> None:
    """At 390 px an open group leaves only its members on `#dock` (`hidden` on
    the others) with no two characters overlapping; back in a private chat all
    ten are shown again."""
    out = _play(page, tmp_path, WORK + """
      await choose('coder');
      const dmHidden = all('#dock li.star').filter(li => li.hidden).length;
      await loadConversation(groupKey(groups[0].id), 'coder');
      await until(() => all('#dock [aria-current]').length === 4, 'the group is open');
      settle(); step(2); await breathe(); settle();
      const items = all('#dock li.star').map(li => ({ id: li.querySelector('button').dataset.botId, hidden: li.hidden, w: box(li).width }));
      const shown = all('#dock li.star').filter(li => !li.hidden);
      const rects = shown.map(li => { const r = box(ball(li)); return { id: li.querySelector('button').dataset.botId, left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width }; });
      const overlap = [];
      for (let i = 0; i < rects.length; i += 1) for (let j = i + 1; j < rects.length; j += 1) {
        const a = rects[i], b = rects[j];
        if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) overlap.push([a.id, b.id]);
      }
      const members = groups[0].bots.slice().sort();
      await choose('coder');
      await until(() => all('#dock li.star').every(li => !li.hidden), 'everybody is back on the bar');
      settle();
      const back = { hidden: all('#dock li.star').filter(li => li.hidden).length, drawn: all('#dock li.star').filter(li => box(ball(li)).width > 0).length };
      return { dmHidden, members, items, shownIds: shown.map(li => li.querySelector('button').dataset.botId).sort(), rects, overlap, back, wide: document.documentElement.scrollWidth };
    """, width=390, height=800, mobile=True)
    assert out["dmHidden"] == 0 and out["wide"] <= 390
    assert out["shownIds"] == out["members"] and set(out["shownIds"]) == {"thyca", "coder", "designer", "security"}
    assert len(out["items"]) == len(TEAM)
    for item in out["items"]:
        assert item["hidden"] is (item["id"] not in out["members"])
        if item["hidden"]:
            assert item["w"] == 0
    assert len(out["rects"]) == 4 and all(r["width"] > 0 for r in out["rects"])
    assert out["overlap"] == []
    assert out["back"] == {"hidden": 0, "drawn": len(TEAM)}
