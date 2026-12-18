"""Real-DOM regression tests for 1-bot-1-place group presence, selection,
mention scoping, responder adoption, A2A participant cleanup, and DM mentions."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _run_dom(script: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    harness = r"""
import { installDom, loadScripts, CHAT_CHAIN, sleep } from './tests/webui_dom.mjs';

const doc = installDom('thyca/webui/ui/chat/index.html');
const origCreate = doc.createElement.bind(doc);
function attachEvents(node) {
  if (!node || node._evPatched) return;
  node._evPatched = true;
  node._listeners = new Map();
  node.addEventListener = (type, fn) => {
    if (!node._listeners.has(type)) node._listeners.set(type, []);
    node._listeners.get(type).push(fn);
  };
  node.removeEventListener = (type, fn) => {
    const arr = node._listeners.get(type);
    if (!arr) return;
    const i = arr.indexOf(fn);
    if (i >= 0) arr.splice(i, 1);
  };
  node.dispatchEvent = (ev) => {
    ev.target = ev.target || node;
    ev.preventDefault = ev.preventDefault || (() => { ev.defaultPrevented = true; });
    let cur = node;
    while (cur) {
      ev.currentTarget = cur;
      for (const fn of [...(cur._listeners?.get(ev.type) || [])]) fn(ev);
      if (typeof cur['on' + ev.type] === 'function') cur['on' + ev.type](ev);
      cur = cur.parentNode;
    }
    return !ev.defaultPrevented;
  };
  for (const c of node.children || []) attachEvents(c);
}
attachEvents(doc);
const ElProto = Object.getPrototypeOf(doc.body);
const origInnerSet = Object.getOwnPropertyDescriptor(ElProto, 'innerHTML').set;
Object.defineProperty(ElProto, 'innerHTML', {
  get: Object.getOwnPropertyDescriptor(ElProto, 'innerHTML').get,
  set(v) {
    origInnerSet.call(this, v);
    for (const c of this.children || []) attachEvents(c);
  },
});
doc.createElement = (tag) => {
  const el = origCreate(tag);
  attachEvents(el);
  return el;
};

globalThis.ThycaRouter = {
  register() {},
  currentPage: () => 'chat',
  updateCurrent() {},
  highlightedBot: () => (typeof globalThis.__conv === 'function' && globalThis.__conv().startsWith('group:') ? '' : globalThis.__sel?.() || ''),
  sidebarLabel: (_id, name, st) => `Trò chuyện với ${name} · ${st}`,
  dispatch(action, ...args) {
    if (action === 'selectBot') return ui.selectBot(...args);
    if (action === 'loadConversation') return ui.loadConversation(...args);
  },
};

function streamOf(events) {
  const chunks = events.map(ev => new TextEncoder().encode(JSON.stringify(ev) + '\n'));
  let i = 0;
  return {
    getReader: () => ({
      async read() {
        if (i >= chunks.length) return { done: true, value: undefined };
        return { done: false, value: chunks[i++] };
      },
    }),
  };
}

const ui = loadScripts([...CHAT_CHAIN, 'thyca/webui/ui/chat/js/app.js'], `
  globalThis.__conv = () => currentConversation;
  globalThis.__sel = () => selectedBot;
  return {
    bots, groups, runs, getBot, normalizeBot, renderTeam, updateCard,
    syncGroupAvatars, setGroupActivity, awayGroupFor, groupPresentIds,
    groupStatusLabel, idleEligible, loadConversation, selectBot, sendTurn,
    handleStreamEvent, updateComposer, answerCardLabel, groupKey, dmKey,
    syncSolarMotionPause, isSidebarHidden, isSolarMotionPaused, triggerSolarComic, openInfo,
    setPeerExchange, wakeEyeLoop, syncPeerGaze,
    getMotionCtrl: () => solarMotionCtrl,
    get currentConversation() { return currentConversation; },
    set currentConversation(v) { currentConversation = v; },
    get selectedBot() { return selectedBot; },
    set selectedBot(v) { selectedBot = v; },
    get activeGroup() { return activeGroup; },
  };
`);

function seedRoster(cards) {
  ui.bots.length = 0;
  cards.forEach((c, i) => ui.bots.push(ui.normalizeBot({ role: 'bot', agent_status: { state: 'idle' }, ...c }, i)));
}

const out = await (async () => {
""" + script + "\n})();\nconsole.log(JSON.stringify(out));\n"
    proc = subprocess.run(
        [node, "--input-type=module", "-e", harness],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"node failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_real_dom_group_single_presence_and_dm_isolation() -> None:
    """Closed idle groups render dashed empty seats without cloning; opening a
    group moves eligible members onto the group stage; active running groups
    outrank opened idle groups; DM-busy bots stay live on their personal card
    without leaking into idle groups; leaving restores personal cards."""
    out = _run_dom(r"""
        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
            { id: 'daily-bot', name: 'Daily Bot' },
        ]);
        const G1 = 'group-11111111111111111111111111111111';
        const G2 = 'group-22222222222222222222222222222222';
        ui.groups.push(
            { id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn' },
            { id: G2, title: 'Nghiên cứu', bots: ['march7th', 'daily-bot'], subtitle: '2 người bạn' },
        );
        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';
        ui.renderTeam();

        const idleClosed = {
            m7PersonalAway: doc.querySelector('#bot-march7th').dataset.away,
            m7PersonalLive: !doc.querySelector('#bot-march7th .card-stage').innerHTML.includes('away-orbit-svg'),
            g1HasEmptySeats: doc.querySelector(`[data-group="${G1}"] .card-stage`).innerHTML.includes('group-slot-empty'),
            g1LiveFaces: doc.querySelectorAll(`[data-group="${G1}"] .card-stage svg.solar-avatar`).length,
        };

        globalThis.fetch = async (url) => {
            if (url === '/api/groups/' + G1) return { ok: true, json: async () => ({ kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], messages: [] }) };
            if (url === '/api/groups/' + G2) return { ok: true, json: async () => ({ kind: 'group', group_id: G2, title: 'Nghiên cứu', bots: ['march7th', 'daily-bot'], messages: [] }) };
            if (url === '/api/bots/thyca/dm') return { ok: true, json: async () => ({ kind: 'dm', bot_id: 'thyca', messages: [] }) };
            return { ok: true, json: async () => ({ exchanges: [] }) };
        };

        await ui.loadConversation(ui.groupKey(G1), 'march7th');
        const openedIdle = {
            m7PersonalAway: doc.querySelector('#bot-march7th').dataset.away,
            m7Footer: doc.querySelector('#bot-march7th .info-label').textContent,
            m7HasPill: Boolean(doc.querySelector('#bot-march7th .away-pill')),
            m7Sil: doc.querySelector('#bot-march7th .card-stage').innerHTML.includes('away-orbit-svg'),
            g1LiveFaces: doc.querySelectorAll(`[data-group="${G1}"] .card-stage svg.solar-avatar`).length,
            g2LiveFaces: doc.querySelectorAll(`[data-group="${G2}"] .card-stage svg.solar-avatar`).length,
            idleEligibleAway: ui.idleEligible(ui.getBot('march7th')),
        };

        ui.setGroupActivity(G1, 'march7th');
        ui.runs.set(ui.groupKey(G1), { botId: 'march7th', conversationId: ui.groupKey(G1), node: doc.createElement('article'), timers: [], tools: [] });
        await ui.loadConversation(ui.groupKey(G2), 'daily-bot');
        const priorityCheck = {
            m7AwayGroup: ui.awayGroupFor(ui.getBot('march7th'))?.id,
            dailyAwayGroup: ui.awayGroupFor(ui.getBot('daily-bot'))?.id,
            g1Present: ui.groupPresentIds(ui.groups[0]),
            g2Present: ui.groupPresentIds(ui.groups[1]),
        };
        ui.runs.delete(ui.groupKey(G1));
        ui.setGroupActivity(null);

        ui.getBot('march7th').state = 'working';
        ui.getBot('march7th').roomId = 'march7th';
        ui.runs.set('dm:march7th', { botId: 'march7th', conversationId: 'dm:march7th', node: doc.createElement('article'), timers: [], tools: [] });
        await ui.loadConversation(ui.groupKey(G1), 'searcher');
        const dmBusyIsolated = {
            g1Status: ui.groupStatusLabel(ui.groups[0]),
            m7AwayWhileDmBusy: ui.awayGroupFor(ui.getBot('march7th')),
            g1PresentWhileDmBusy: ui.groupPresentIds(ui.groups[0]),
        };

        ui.runs.delete('dm:march7th');
        ui.getBot('march7th').state = 'done';
        ui.getBot('march7th').roomId = G2;
        ui.updateCard(ui.getBot('march7th'));
        const doneLatchCanEnterG1 = ui.awayGroupFor(ui.getBot('march7th'))?.id;

        ui.getBot('march7th').state = 'idle';
        ui.getBot('march7th').roomId = null;
        await ui.selectBot('thyca');
        const returnedToDm = {
            m7AwayAfterReturn: doc.querySelector('#bot-march7th').dataset.away,
            m7LiveAfterReturn: !doc.querySelector('#bot-march7th .card-stage').innerHTML.includes('away-orbit-svg'),
            g1LiveAfterReturn: doc.querySelectorAll(`[data-group="${G1}"] .card-stage svg.solar-avatar`).length,
            sReturnedAnim: doc.querySelector('#bot-searcher .solar-host').classList.contains('just-returned'),
        };

        return { idleClosed, openedIdle, priorityCheck, dmBusyIsolated, doneLatchCanEnterG1, returnedToDm };
    """)
    assert out["idleClosed"] == {
        "m7PersonalAway": "false",
        "m7PersonalLive": True,
        "g1HasEmptySeats": True,
        "g1LiveFaces": 0,
    }
    assert out["openedIdle"] == {
        "m7PersonalAway": "group",
        "m7Footer": "Đang ở nhóm",
        "m7HasPill": True,
        "m7Sil": True,
        "g1LiveFaces": 2,
        "g2LiveFaces": 0,
        "idleEligibleAway": False,
    }
    assert out["priorityCheck"] == {
        "m7AwayGroup": "group-11111111111111111111111111111111",
        "dailyAwayGroup": "group-22222222222222222222222222222222",
        "g1Present": ["march7th", "searcher"],
        "g2Present": ["daily-bot"],
    }
    assert out["dmBusyIsolated"] == {
        "g1Status": "Sẵn sàng",
        "m7AwayWhileDmBusy": None,
        "g1PresentWhileDmBusy": ["searcher"],
    }
    assert out["doneLatchCanEnterG1"] == "group-11111111111111111111111111111111"
    assert out["returnedToDm"] == {
        "m7AwayAfterReturn": "false",
        "m7LiveAfterReturn": True,
        "g1LiveAfterReturn": 0,
        "sReturnedAnim": True,
    }


def test_real_dom_away_survives_render_team_without_preview_poison() -> None:
    """Re-rendering the sidebar while away never adds expression-preview, so
    returning restores the live avatar cleanly."""
    out = _run_dom(r"""
        seedRoster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]);
        const G1 = 'group-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
        ui.groups.push({ id: G1, title: 'Nhóm A', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';
        ui.setGroupActivity(G1, 'coder');
        ui.renderTeam();
        const avDuring = doc.querySelector('#bot-coder .card-stage .solar-host');
        const during = {
            hasPreview: avDuring.classList.contains('expression-preview'),
            away: avDuring.dataset.away,
            sil: avDuring.innerHTML.includes('away-orbit-svg'),
        };
        ui.setGroupActivity(null);
        const avAfter = doc.querySelector('#bot-coder .card-stage .solar-host');
        const after = {
            hasPreview: avAfter.classList.contains('expression-preview'),
            away: avAfter.dataset.away,
            sil: avAfter.innerHTML.includes('away-orbit-svg'),
            returned: avAfter.classList.contains('just-returned'),
        };
        return { during, after };
    """)
    assert out["during"] == {"hasPreview": False, "away": "group", "sil": True}
    assert out["after"] == {"hasPreview": False, "away": "false", "sil": False, "returned": True}


def test_real_dom_group_selection_rail_composer_divider_and_footer_clicks() -> None:
    """Opening a group highlights only the group card and rail button, sets
    group composer/day-divider identity, clears selection on DM switch, and
    supports clicking card footers."""
    out = _run_dom(r"""
        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
        ]);
        const G1 = 'group-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
        ui.groups.push({ id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn · 1 lượt' });
        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';
        ui.renderTeam();
        globalThis.fetch = async (url) => {
            if (url === '/api/groups/' + G1) return { ok: true, json: async () => ({ kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], messages: [] }) };
            if (url === '/api/bots/thyca/dm') return { ok: true, json: async () => ({ kind: 'dm', bot_id: 'thyca', messages: [] }) };
            return { ok: true, json: async () => ({ exchanges: [] }) };
        };

        await ui.loadConversation(ui.groupKey(G1), 'march7th');
        const inGroup = {
            groupSelected: doc.querySelector(`[data-group="${G1}"]`).dataset.selected,
            m7Selected: doc.querySelector('#bot-march7th').dataset.selected,
            railGroupSelected: doc.querySelector(`#rail-avatar-list [data-group-id="${G1}"]`).dataset.selected,
            railM7Selected: doc.querySelector('#rail-avatar-list [data-bot-id="march7th"]').dataset.selected,
            railM7Away: doc.querySelector('#rail-avatar-list [data-bot-id="march7th"]').dataset.away,
            composerLabel: doc.querySelector('#composer-label-text').textContent,
            composerPlaceholder: doc.querySelector('#message').placeholder,
            divider: doc.querySelector('.day-divider').textContent,
        };

        await ui.selectBot('thyca');
        const backInDm = {
            groupSelected: doc.querySelector(`[data-group="${G1}"]`).dataset.selected,
            thycaSelected: doc.querySelector('#bot-thyca').dataset.selected,
            railGroupSelected: doc.querySelector(`#rail-avatar-list [data-group-id="${G1}"]`).dataset.selected,
            railThycaSelected: doc.querySelector('#rail-avatar-list [data-bot-id="thyca"]').dataset.selected,
            composerLabel: doc.querySelector('#composer-label-text').textContent,
        };

        doc.querySelector(`[data-group="${G1}"] .group-card-footer`).dispatchEvent({ type: 'click' });
        await sleep(30);
        const afterGroupFooterClick = ui.currentConversation;

        doc.querySelector('#bot-thyca .paper-footer.card-status').dispatchEvent({ type: 'click' });
        await sleep(30);
        const afterBotFooterClick = ui.currentConversation;

        return { inGroup, backInDm, afterGroupFooterClick, afterBotFooterClick };
    """)
    assert out["inGroup"] == {
        "groupSelected": "true",
        "m7Selected": "false",
        "railGroupSelected": "true",
        "railM7Selected": "false",
        "railM7Away": "group",
        "composerLabel": "Gửi nhóm Discord News,",
        "composerPlaceholder": "Viết vài dòng cho nhóm Discord News…",
        "divider": "Discord News · March 7th, Searcher",
    }
    assert out["backInDm"] == {
        "groupSelected": "false",
        "thycaSelected": "true",
        "railGroupSelected": "false",
        "railThycaSelected": "true",
        "composerLabel": "Gửi Thyca,",
    }
    assert out["afterGroupFooterClick"] == "group:group-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    assert out["afterBotFooterClick"] == "dm:thyca"


def test_real_dom_group_mentions_a2a_cleanup_paused_first_and_dm_mentions() -> None:
    """In groups: mention popup scopes to members without mutating selectedBot,
    paused first member never blocks sendTurn, first turn.accepted adopts the
    actual responder while A2A child turns clean up cleanly on turn.completed,
    question cards prepend @<botId>, and DM @mentions never hijack streaming."""
    out = _run_dom(r"""
        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
            { id: 'daily-bot', name: 'Daily Bot' },
        ]);
        const G1 = 'group-cccccccccccccccccccccccccccccccc';
        ui.groups.push({ id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn · 1 lượt' });
        ui.currentConversation = ui.groupKey(G1);
        ui.selectedBot = 'march7th';
        ui.renderTeam();
        ui.updateComposer();

        const input = doc.querySelector('#message');
        const popup = doc.querySelector('#mention-popup');
        input.value = '@';
        input.dispatchEvent({ type: 'input' });
        const mentionIds = [...popup.querySelectorAll('[data-mention]')].map(n => n.dataset.mention);
        popup.querySelector('[data-mention="searcher"]').dispatchEvent({ type: 'click' });
        const afterPick = {
            value: input.value,
            sel: ui.selectedBot,
            label: doc.querySelector('#composer-label-text').textContent,
        };

        ui.getBot('march7th').state = 'offline';
        const postedPayloads = [];
        globalThis.fetch = async (url, opts = {}) => {
            if (url === `/api/groups/${G1}/turn/stream` && opts.method === 'POST') {
                postedPayloads.push(JSON.parse(opts.body));
                return {
                    ok: true, status: 200,
                    body: streamOf([
                        { type: 'turn.accepted', bot_id: 'searcher' },
                        { type: 'llm.started', bot_id: 'searcher' },
                        { type: 'tool.started', bot_id: 'searcher', name: 'bot_send', call_id: 'c1' },
                        { type: 'turn.accepted', bot_id: 'daily-bot' },
                        { type: 'tool.started', bot_id: 'daily-bot', name: 'web', call_id: 'c2' },
                        { type: 'llm.content', bot_id: 'daily-bot', delta: 'child' },
                        { type: 'tool.finished', bot_id: 'searcher', name: 'bot_send', call_id: 'c1' },
                        { type: 'llm.content', bot_id: 'searcher', delta: 'Kết quả chuẩn' },
                        { type: 'turn.completed', detail: { kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], messages: [{ role: 'assistant', content: 'Kết quả chuẩn', meta: { bot_id: 'searcher' } }] } },
                    ]),
                };
            }
            if (url === '/api/bots/thyca/dm/turn/stream' && opts.method === 'POST') {
                return {
                    ok: true, status: 200,
                    body: streamOf([
                        { type: 'turn.accepted', bot_id: 'thyca' },
                        { type: 'llm.started', bot_id: 'thyca' },
                        { type: 'llm.content', bot_id: 'thyca', delta: 'Mình là thyca' },
                        { type: 'turn.completed', detail: { kind: 'dm', bot_id: 'thyca', messages: [{ role: 'assistant', content: 'Mình là thyca', meta: { bot_id: 'thyca' } }] } },
                    ]),
                };
            }
            if (url === '/api/conversations') {
                return { ok: true, json: async () => ({ conversations: [{ kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], turns: 2 }] }) };
            }
            return { ok: true, json: async () => ({ exchanges: [] }) };
        };

        const okPausedFirst = await ui.sendTurn('xin chào nhóm', 'march7th');
        await sleep(50);
        const afterA2a = {
            okPausedFirst,
            m7State: ui.getBot('march7th').state,
            searcherState: ui.getBot('searcher').state,
            dailyState: ui.getBot('daily-bot').state,
            dailyCalls: ui.getBot('daily-bot').liveCalls.length,
            groupSubtitleDom: doc.querySelector(`[data-group="${G1}"] .bot-role`).textContent,
            assistantDataBot: doc.querySelector('.message-assistant')?.dataset?.bot,
        };

        const cardBtn = doc.createElement('button');
        cardBtn.dataset.cardBot = 'searcher';
        ui.answerCardLabel('Công nghệ', cardBtn);
        await sleep(50);
        const cardTextSent = postedPayloads.at(-1)?.text;

        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';
        ui.getBot('searcher').state = 'idle';
        ui.getBot('thyca').state = 'idle';
        input.value = 'nhờ @searcher hỏi giúp';
        doc.querySelector('#composer').dispatchEvent({ type: 'submit' });
        await sleep(50);
        const afterDmMention = {
            thycaState: ui.getBot('thyca').state,
            searcherState: ui.getBot('searcher').state,
            peer: window.ThycaPeerExchange || null,
            transcriptHasThyca: doc.querySelector('#message-list').innerHTML.includes('Mình là thyca'),
        };

        return { mentionIds, afterPick, afterA2a, cardTextSent, afterDmMention };
    """)
    assert out["mentionIds"] == ["march7th", "searcher"]
    assert out["afterPick"] == {
        "value": "@searcher ",
        "sel": "march7th",
        "label": "Gửi nhóm Discord News,",
    }
    assert out["afterA2a"] == {
        "okPausedFirst": True,
        "m7State": "offline",
        "searcherState": "done",
        "dailyState": "idle",
        "dailyCalls": 0,
        "groupSubtitleDom": "2 người bạn · 2 lượt",
        "assistantDataBot": "searcher",
    }
    assert out["cardTextSent"] == "@searcher Công nghệ"
    assert out["afterDmMention"] == {
        "thycaState": "done",
        "searcherState": "idle",
        "peer": None,
        "transcriptHasThyca": True,
    }


def test_real_dom_ecliptic_group_cap_and_two_wing_overflow() -> None:
    """Ecliptic straight group rows order astronomically from Sun with no orbit
    lines, cap at 5 priority members + +N badge for 6-10 member groups, and
    progressive wings hide the right column until left capacity overflows >=1280px."""
    out = _run_dom(r"""
        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
            { id: 'debugger', name: 'Debugger' },
            { id: 'architect', name: 'Architect' },
            { id: 'ops', name: 'Ops' },
            { id: 'scribe', name: 'Scribe' },
            { id: 'writer', name: 'Writer' },
        ]);
        const G7 = 'group-dddddddddddddddddddddddddddddddd';
        ui.groups.push({
            id: G7,
            title: 'Đội Hệ Mặt Trời',
            bots: ['scribe', 'ops', 'researcher', 'debugger', 'coder', 'writer', 'thyca'],
            subtitle: '7 người bạn',
        });
        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';

        globalThis.innerWidth = 1440;
        globalThis.innerHeight = 760;
        ui.renderTeam();
        const wideOverflow = {
            rightWingAttr: doc.querySelector('.notebook-shell').dataset.rightWing,
            leftCount: doc.querySelector('#team-bot-list').children.length,
            rightCount: doc.querySelector('#team-bot-list-right').children.length,
            totalCards: doc.querySelector('#team-bot-list').children.length + doc.querySelector('#team-bot-list-right').children.length,
        };

        ui.setGroupActivity(G7, 'scribe');
        const groupStage = doc.querySelector(`[data-group="${G7}"] .card-stage`);
        const slots = [...groupStage.querySelectorAll('.group-slot')];
        const planets = slots.map(s => s.dataset.planet);
        const speakerSlot = groupStage.querySelector('.group-slot.is-speaker');
        const moreBadge = groupStage.querySelector('.group-slot-more')?.textContent || '';
        const hasOrbitLine = groupStage.innerHTML.includes('away-orbit');

        globalThis.innerWidth = 1024;
        ui.renderTeam();
        const narrowCollapsed = {
            rightWingAttr: doc.querySelector('.notebook-shell').dataset.rightWing,
            leftCount: doc.querySelector('#team-bot-list').children.length,
            rightCount: doc.querySelector('#team-bot-list-right').children.length,
        };

        ui.bots.length = 2;
        ui.groups.length = 0;
        globalThis.innerWidth = 1440;
        ui.renderTeam();
        const fewBotsOneWing = {
            rightWingAttr: doc.querySelector('.notebook-shell').dataset.rightWing,
            leftCount: doc.querySelector('#team-bot-list').children.length,
            rightCount: doc.querySelector('#team-bot-list-right').children.length,
        };

        return {
            wideOverflow,
            slotCount: slots.length,
            planets,
            speakerId: speakerSlot?.dataset?.memberId || '',
            moreBadge,
            hasOrbitLine,
            narrowCollapsed,
            fewBotsOneWing,
        };
    """)
    assert out["wideOverflow"]["rightWingAttr"] == "true"
    assert out["wideOverflow"]["leftCount"] >= 3
    assert out["wideOverflow"]["rightCount"] >= 1
    assert out["wideOverflow"]["totalCards"] == 9
    assert out["slotCount"] == 5
    assert out["planets"][0] == "sun"
    assert out["speakerId"] == "scribe"
    assert out["moreBadge"] == "+2"
    assert out["hasOrbitLine"] is False
    assert out["narrowCollapsed"] == {"rightWingAttr": "false", "leftCount": 9, "rightCount": 0}
    assert out["fewBotsOneWing"] == {"rightWingAttr": "false", "leftCount": 2, "rightCount": 0}


def test_collapsed_sidebar_pauses_motion_and_preserves_rail_group_cluster() -> None:
    """Collapsing the bot sidebar pauses avatar motion/comics immediately, and
    away updates never overwrite mini planets inside the header group cluster."""
    out = _run_dom(r"""
        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
        ]);
        const G1 = 'group-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee';
        ui.groups.push({ id: G1, title: 'Nhóm Solar', bots: ['thyca', 'coder', 'researcher'], subtitle: '3 người bạn' });
        ui.currentConversation = 'dm:thyca';
        ui.selectedBot = 'thyca';
        ui.renderTeam();
        ui.setGroupActivity(G1, 'coder');

        const groupClusterAwayCount = [...doc.querySelectorAll('#rail-avatar-list .rail-group .group-mini-member .solar-host')]
            .filter(el => el.dataset.away === 'group' || el.innerHTML.includes('away-orbit-svg')).length;
        const groupClusterSolarCount = doc.querySelectorAll('#rail-avatar-list .rail-group .group-mini-member svg.solar-avatar').length;

        const shell = doc.querySelector('.notebook-shell');
        shell.dataset.sidebarCollapsed = 'true';
        ui.syncSolarMotionPause();
        const hiddenState = {
            sidebarHidden: ui.isSidebarHidden(),
            motionPaused: ui.isSolarMotionPaused(),
            comicBlocked: ui.triggerSolarComic() === null,
        };
        shell.dataset.sidebarCollapsed = 'false';
        ui.syncSolarMotionPause();
        const openState = {
            sidebarHidden: ui.isSidebarHidden(),
            motionPaused: ui.isSolarMotionPaused(),
        };
        return { groupClusterAwayCount, groupClusterSolarCount, hiddenState, openState };
    """)
    assert out["groupClusterAwayCount"] == 0
    assert out["groupClusterSolarCount"] == 3
    assert out["hiddenState"] == {"sidebarHidden": True, "motionPaused": True, "comicBlocked": True}
    assert out["openState"] == {"sidebarHidden": False, "motionPaused": False}


def test_solar_moon_flex_uses_planet_callout_and_drawer_links_profile() -> None:
    """moons/flex-off uses each planet's own moon count (never Jupiter's 95 for
    Uranus), respects data-moons=off, mars/phobos-ring never gives ring-brag
    to ringless planets, and the bot info drawer links straight to Profile."""
    out = _run_dom(r"""
        const inter = globalThis.SolarInteractions;
        const ringApi = globalThis.SolarRingSystem;
        const makeRig = (planet, { moonsOff = false, ringed = false } = {}) => {
            const mount = doc.createElement('div');
            mount.getBoundingClientRect = () => ({ left: 10, top: 20, width: 80, height: 80 });
            const svg = doc.createElement('svg');
            if (moonsOff) svg.setAttribute('data-moons', 'off');
            if (ringed) {
                const rg = doc.createElement('g');
                rg.className = 'planet-ring-group';
                rg.setAttribute('data-ring-enabled', '1');
                svg.appendChild(rg);
            }
            mount.appendChild(svg);
            doc.body.appendChild(mount);
            return {
                getMount: () => mount,
                getSvg: () => svg,
                getExpression: () => 'idle',
                setExpression: () => {},
                restoreExpression: () => {},
            };
        };

        const d1 = inter.createDirector({ manualTimers: true, ringApi, captionsEnabled: true });
        d1.registerAvatar('sun', makeRig('sun'));
        d1.registerAvatar('uranus', makeRig('uranus', { ringed: true }));
        const uranusSummary = d1.trigger('moons/flex-off');
        const uranusCallouts = [...doc.querySelectorAll('.solar-comic-callout')].map(n => n.textContent);
        d1.destroy();

        const d2 = inter.createDirector({ manualTimers: true, ringApi, captionsEnabled: true });
        d2.registerAvatar('sun', makeRig('sun'));
        d2.registerAvatar('uranus', makeRig('uranus', { moonsOff: true, ringed: true }));
        const moonsOffSummary = d2.trigger('moons/flex-off');
        d2.destroy();

        const d3 = inter.createDirector({ manualTimers: true, ringApi, captionsEnabled: true });
        d3.registerAvatar('mars', makeRig('mars'));
        d3.registerAvatar('earth', makeRig('earth'));
        const phobosSummary = d3.trigger('mars/phobos-ring');
        const phobosCallouts = [...doc.querySelectorAll('.solar-comic-callout')].map(n => n.textContent);
        d3.destroy();

        seedRoster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'web-researcher', name: 'web-researcher', role: 'Research' },
        ]);
        const navCalls = [];
        globalThis.ThycaRouter = {
            currentPage: () => 'chat',
            highlightedBot: () => 'thyca',
            sidebarLabel: (_id, name) => name,
            navigate: (page, parts) => navCalls.push([page, parts]),
            dispatch: () => {},
        };
        ui.openInfo('web-researcher');
        const profBtn = doc.querySelector('#bot-drawer-body [data-open-profile="web-researcher"]');
        const hasProfBtn = Boolean(profBtn);
        if (profBtn) profBtn.dispatchEvent({ type: 'click', bubbles: true });
        const drawerClosed = doc.querySelector('#bot-drawer').open === false;

        return {
            uranusLead: uranusSummary?.source || '',
            uranusCallouts,
            moonsOffSummary,
            phobosCallouts,
            phobosText: phobosSummary?.text || '',
            hasProfBtn,
            drawerClosed,
            navCalls,
        };
    """)
    assert out["uranusLead"] == "uranus"
    assert "28 MẶT TRĂNG NÈ! ❄️" in out["uranusCallouts"]
    assert all("95 MẶT TRĂNG" not in c for c in out["uranusCallouts"])
    assert out["moonsOffSummary"] is None
    assert all("NHẪN XỊN KHÔNG" not in c for c in out["phobosCallouts"])
    assert "earth" not in out["phobosText"]
    assert out["hasProfBtn"] is True
    assert out["drawerClosed"] is True
    assert out["navCalls"] == [["profile", {"search": "?bot=web-researcher", "hash": ""}]]


def test_real_dom_scrum_10bot_peer_gaze_no_a2a_waves_and_earth_ping_kept() -> None:
    """When a hub bot communicates with 9 other bots (10 total) in parallel:
    - No A2A signal projectiles or PING/PONG callouts spawn.
    - Each peer looks toward the hub bot's screen position.
    - The hub bot defaults to looking at 1 locked peer instead of thrashing.
    - Interleaved llm.thinking/llm.content deltas do not re-render cards redundantly.
    - Earth's special idle interaction (earth/satellite-ping) still fires PING/PONG waves."""
    out = _run_dom(r"""
        const team = [
            { id: 'scrum', name: 'Scrum', planet: 'sun' },
            { id: 'bot1', name: 'Bot 1', planet: 'mercury' },
            { id: 'bot2', name: 'Bot 2', planet: 'venus' },
            { id: 'bot3', name: 'Bot 3', planet: 'earth' },
            { id: 'bot4', name: 'Bot 4', planet: 'mars' },
            { id: 'bot5', name: 'Bot 5', planet: 'jupiter' },
            { id: 'bot6', name: 'Bot 6', planet: 'saturn' },
            { id: 'bot7', name: 'Bot 7', planet: 'uranus' },
            { id: 'bot8', name: 'Bot 8', planet: 'neptune' },
            { id: 'bot9', name: 'Bot 9', planet: 'pluto' },
        ];
        seedRoster(team);
        globalThis.innerWidth = 1440;
        globalThis.innerHeight = 900;
        ui.currentConversation = 'dm:scrum';
        ui.selectedBot = 'scrum';
        ui.renderTeam();

        const positions = {
            scrum: { left: 80, top: 80, width: 100, height: 100 },
            bot1: { left: 80, top: 260, width: 100, height: 100 },
            bot2: { left: 80, top: 440, width: 100, height: 100 },
            bot3: { left: 80, top: 620, width: 100, height: 100 },
            bot4: { left: 80, top: 800, width: 100, height: 100 },
            bot5: { left: 1260, top: 80, width: 100, height: 100 },
            bot6: { left: 1260, top: 260, width: 100, height: 100 },
            bot7: { left: 1260, top: 440, width: 100, height: 100 },
            bot8: { left: 1260, top: 620, width: 100, height: 100 },
            bot9: { left: 1260, top: 800, width: 100, height: 100 },
        };
        for (const [id, rect] of Object.entries(positions)) {
            const cardEl = doc.querySelector(`#bot-${id}`);
            const stageEl = cardEl?.querySelector('.card-stage');
            const svgEl = cardEl?.querySelector('.card-stage svg.solar-avatar');
            if (cardEl) cardEl.getBoundingClientRect = () => rect;
            if (stageEl) stageEl.getBoundingClientRect = () => rect;
            if (svgEl) svgEl.getBoundingClientRect = () => rect;
        }

        const token = {
            botId: 'scrum',
            conversationId: 'dm:scrum',
            start: Date.now(),
            node: doc.createElement('article'),
            text: 'tổng kết',
            phase: 'working',
            timers: [],
            tools: [],
            participants: new Set(['scrum']),
            rootAdopted: true,
        };
        const bylineTime = doc.createElement('time');
        const byline = doc.createElement('div');
        byline.className = 'message-byline';
        byline.appendChild(bylineTime);
        const liveCopy = doc.createElement('div');
        liveCopy.className = 'live-copy';
        token.node.appendChild(byline);
        token.node.appendChild(liveCopy);

        ui.handleStreamEvent(token, { type: 'turn.accepted', bot_id: 'scrum' });
        ui.handleStreamEvent(token, { type: 'llm.started', bot_id: 'scrum' });
        for (let i = 1; i <= 9; i++) {
            ui.handleStreamEvent(token, { type: 'tool.started', bot_id: 'scrum', name: 'bot_send', call_id: 'c' + i });
        }
        for (let i = 1; i <= 9; i++) {
            const bid = 'bot' + i;
            ui.handleStreamEvent(token, { type: 'turn.accepted', bot_id: bid });
            ui.handleStreamEvent(token, { type: 'llm.started', bot_id: bid });
        }
        for (let chunk = 0; chunk < 12; chunk++) {
            for (let i = 1; i <= 9; i++) {
                const bid = 'bot' + i;
                ui.handleStreamEvent(token, { type: 'llm.thinking', bot_id: bid, delta: 't' });
            }
        }
        const revBeforeContentSpam = Object.fromEntries(team.map(t => [t.id, ui.getBot(t.id).revision || 0]));
        for (let chunk = 0; chunk < 20; chunk++) {
            for (let i = 1; i <= 9; i++) {
                const bid = 'bot' + i;
                ui.handleStreamEvent(token, { type: 'llm.content', bot_id: bid, delta: 'w' });
            }
        }
        const revDeltaContentSpam = Object.fromEntries(
            team.map(t => [t.id, (ui.getBot(t.id).revision || 0) - revBeforeContentSpam[t.id]])
        );

        const fxDuringA2A = doc.querySelectorAll('.solar-fx-node').length;
        const calloutsDuringA2A = doc.querySelectorAll('.solar-comic-callout').length;
        const activeExchange = window.ThycaPeerExchange ? { ...window.ThycaPeerExchange } : null;
        const scrumMentioned = Boolean(ui.getBot('scrum').mentioned);

        const ctrl = ui.getMotionCtrl();
        for (let stepIdx = 0; stepIdx < 24; stepIdx++) {
            ctrl.step(1000 + stepIdx * 40);
        }
        const gazeState = {};
        for (const t of team) {
            const svg = doc.querySelector(`#bot-${t.id} .card-stage svg.solar-avatar`);
            const st = ctrl.getInstanceState(svg);
            gazeState[t.id] = { gx: Number(st.gx.toFixed(2)), gy: Number(st.gy.toFixed(2)), hasGazeTarget: st.hasGazeTarget };
        }

        ui.setPeerExchange(null);
        const afterClearTargets = team.map(t => {
            const svg = doc.querySelector(`#bot-${t.id} .card-stage svg.solar-avatar`);
            return ctrl.getInstanceState(svg).hasGazeTarget;
        });

        const inter = globalThis.SolarInteractions;
        const makeRig = (planet, rect) => {
            const mount = doc.createElement('div');
            mount.getBoundingClientRect = () => rect;
            const svg = doc.createElement('svg');
            mount.appendChild(svg);
            doc.body.appendChild(mount);
            return {
                getMount: () => mount,
                getSvg: () => svg,
                getExpression: () => 'idle',
                setExpression: () => {},
                restoreExpression: () => {},
            };
        };
        const dir = inter.createDirector({ manualTimers: true, captionsEnabled: true });
        dir.registerAvatar('earth', makeRig('earth', { left: 80, top: 200, width: 80, height: 80 }));
        dir.registerAvatar('mars', makeRig('mars', { left: 320, top: 200, width: 80, height: 80 }));
        const earthSummary = dir.trigger('earth/satellite-ping', { targetPlanet: 'mars', force: true });
        dir.advance(260);
        const earthOutFx = doc.querySelectorAll('.solar-fx-node').length;
        dir.advance(600);
        const earthCallouts = [...doc.querySelectorAll('.solar-comic-callout')].map(n => n.textContent);
        const earthReturnFx = doc.querySelectorAll('.solar-fx-node').length;
        dir.destroy();

        return {
            fxDuringA2A,
            calloutsDuringA2A,
            activeExchange,
            scrumMentioned,
            revDeltaContentSpam,
            gazeState,
            afterClearTargets,
            hasDirectorTriggerA2A: typeof dir.triggerA2APingPong === 'function',
            earthSummaryId: earthSummary?.id || '',
            earthOutFx,
            earthCallouts,
            earthReturnFx,
        };
    """)
    assert out["fxDuringA2A"] == 0
    assert out["calloutsDuringA2A"] == 0
    assert out["hasDirectorTriggerA2A"] is False
    assert out["scrumMentioned"] is False
    assert out["activeExchange"] == {
        "a": "scrum",
        "b": "bot1",
        "peers": ["bot1", "bot2", "bot3", "bot4", "bot5", "bot6", "bot7", "bot8", "bot9"],
        "sender": "bot1",
    }
    assert out["revDeltaContentSpam"]["scrum"] == 0
    for i in range(1, 10):
        assert out["revDeltaContentSpam"][f"bot{i}"] == 1
    assert out["gazeState"]["scrum"]["hasGazeTarget"] is True
    assert out["gazeState"]["scrum"]["gy"] > 1.5
    assert abs(out["gazeState"]["scrum"]["gx"]) < 0.2
    for bid in ("bot1", "bot2", "bot3", "bot4"):
        assert out["gazeState"][bid]["hasGazeTarget"] is True
        assert out["gazeState"][bid]["gy"] < -1.5
    for bid in ("bot5", "bot6", "bot8", "bot9"):
        assert out["gazeState"][bid]["hasGazeTarget"] is True
        assert out["gazeState"][bid]["gx"] < -1.5
    assert out["gazeState"]["bot7"]["hasGazeTarget"] is True
    assert not any(out["afterClearTargets"])
    assert out["earthSummaryId"] == "earth/satellite-ping"
    assert out["earthOutFx"] >= 1
    assert "PING!" in out["earthCallouts"] and "PONG!" in out["earthCallouts"]
    assert out["earthReturnFx"] >= 1
