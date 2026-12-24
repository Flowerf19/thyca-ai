"""Group presence on the real page markup: a bot is in one place at a time, an
open group is chosen as a whole, mentions stay inside the group, the bot that
really answers is adopted, sub-turns clean up after themselves, and DM mentions
never take over the stream."""
from __future__ import annotations

import shutil

import pytest
from test_team_frontend import _run

_KIT = r"""
Object.assign(globalThis, {
  G1: 'group-11111111111111111111111111111111',
  G2: 'group-22222222222222222222222222222222',
  seed(cards, rooms = []) {
    bots.length = 0;
    bots.push(...roster(cards.map(card => ({ role: 'bot', agent_status: { state: 'idle' }, ...card }))));
    groups.push(...rooms.map(room => ({ subtitle: `${room.bots.length} người bạn`, ...room })));
    openWindow('dm:thyca', 'thyca');
    renderTeam();
  },
  openWindow(conversation, bot) { currentConversation = conversation; selectedBot = bot; },
  groupCard: id => $(`.group-card[data-group="${id}"]`),
  seats: id => $$('.group-slot[data-seat-empty="true"]', groupCard(id)).length,
  faces: id => $$('.group-slot planet-cat[data-away="false"]', groupCard(id)).length,
  own(id) {
    const card = $('#bot-' + id);
    return { away: card.dataset.away, cat: $('.card-view planet-cat', card).dataset.away, role: $('.bot-role', card).textContent, pill: $('.pill-slot', card).textContent };
  },
  rooms: () => Object.fromEntries(groups.map(({ id, title, bots: members }) => ['/api/groups/' + id, { kind: 'group', group_id: id, title, bots: members, messages: [] }])),
  serve(answers = {}) {
    installFetch((url, options) => {
      if (options.method === 'POST') return answers[url](JSON.parse(options.body));
      const dm = url.match(/^\/api\/bots\/([^/]+)\/dm$/);
      return answers[url] ?? rooms()[url] ?? (dm ? { kind: 'dm', bot_id: dm[1], messages: [] } : { exchanges: [] });
    });
  },
});
/* The open page is the chat page, so what the team asks for is really done. */
ThycaRouter.dispatch = (action, ...args) => ({ selectBot, loadConversation })[action](...args);
"""


def _run_app(body: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return _run(node, body, via="app", setup=_KIT)


def test_group_single_presence_and_dm_isolation() -> None:
    """Closed idle groups show empty seats without cloning anybody; opening a
    group moves its free members there; a running group outranks an opened idle
    one; DM-busy bots stay on their own card without leaking into idle groups;
    leaving brings everyone home. The bar keeps every cat, so a member of an idle
    group is still free for a show there."""
    out = _run_app(r"""
        seed([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
            { id: 'daily-bot', name: 'Daily Bot' },
        ], [
            { id: G1, title: 'Discord News', bots: ['march7th', 'searcher'] },
            { id: G2, title: 'Nghiên cứu', bots: ['march7th', 'daily-bot'] },
        ]);
        serve();
        const turn = (id, conversationId) => ({ botId: id, conversationId, node: document.createElement('article'), timers: [], tools: [] });
        const closed = { march: own('march7th'), seats: seats(G1), faces: faces(G1) };

        await loadConversation(groupKey(G1), 'march7th');
        const opened = { march: own('march7th'), faces: [faces(G1), faces(G2)], seats: [seats(G1), seats(G2)], free: idleEligible(getBot('march7th')) };

        setGroupActivity(G1, 'march7th');
        runs.set(groupKey(G1), turn('march7th', groupKey(G1)));
        await loadConversation(groupKey(G2), 'daily-bot');
        const running = {
            march: awayGroupFor(getBot('march7th')).id, daily: awayGroupFor(getBot('daily-bot')).id,
            present: [groupPresentIds(groups[0]), groupPresentIds(groups[1])],
        };
        runs.delete(groupKey(G1));
        setGroupActivity(null);

        const march = getBot('march7th');
        Object.assign(march, { state: 'working', roomId: 'march7th' });
        runs.set('dm:march7th', turn('march7th', 'dm:march7th'));
        await loadConversation(groupKey(G1), 'searcher');
        const busyInDm = { status: groupStatusLabel(groups[0]), march: awayGroupFor(march), present: groupPresentIds(groups[0]) };

        runs.delete('dm:march7th');
        Object.assign(march, { state: 'done', roomId: G2 });
        updateCard(march);
        const doneMayEnter = awayGroupFor(march)?.id;

        Object.assign(march, { state: 'idle', roomId: null });
        await selectBot('thyca');
        const home = { march: own('march7th'), faces: faces(G1), landing: $('#bot-searcher .card-view').classList.contains('just-returned') };
        return { ids: [G1, G2], closed, opened, running, busyInDm, doneMayEnter, home };
    """)
    first, second = out["ids"]
    at_home = {"away": "false", "cat": "false", "role": "bot", "pill": ""}
    assert out["closed"] == {"march": at_home, "seats": 2, "faces": 0}
    assert out["opened"] == {
        "march": {"away": "true", "cat": "true", "role": "Đang ở nhóm · Discord News", "pill": "Discord News ↗"},
        "faces": [2, 0], "seats": [0, 2], "free": True,
    }
    assert out["running"] == {"march": first, "daily": second, "present": [["march7th", "searcher"], ["daily-bot"]]}
    assert out["busyInDm"] == {"status": "Sẵn sàng", "march": None, "present": ["searcher"]}
    assert out["doneMayEnter"] == first
    assert out["home"] == {"march": at_home, "faces": 0, "landing": True}


def test_away_survives_a_full_redraw_of_the_panel() -> None:
    """Drawing the whole panel again while a bot is away keeps its seat empty and
    never turns its cat into a preview, so it lands again when the group is left."""
    out = _run_app(r"""
        seed([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }], [{ id: G1, title: 'Nhóm A', bots: ['thyca', 'coder'] }]);
        const read = () => ({ preview: $('#bot-coder .card-view planet-cat').classList.contains('expression-preview'), away: own('coder').away, cat: own('coder').cat, landing: $('#bot-coder .card-view').classList.contains('just-returned') });
        setGroupActivity(G1, 'coder');
        renderTeam();
        const during = read();
        setGroupActivity(null);
        markReturningBots(['coder']);
        return { during, after: read() };
    """)
    assert out["during"] == {"preview": False, "away": "true", "cat": "true", "landing": False}
    assert out["after"] == {"preview": False, "away": "false", "cat": "false", "landing": True}


def test_group_card_follows_the_talk_without_drawing_anybody_again() -> None:
    """While a group talks its card shows who speaks and how everyone feels on the
    same cats; only a change of seats draws the line-up again."""
    out = _run_app(r"""
        seed([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }, { id: 'ops', name: 'Ops' }], [{ id: G1, title: 'Nhóm A', bots: ['thyca', 'coder', 'ops'] }]);
        serve();
        await loadConversation(groupKey(G1), 'thyca');
        const cats = () => $$('.group-slot planet-cat', groupCard(G1)), first = cats();
        const read = () => ({
            same: cats().length === first.length && cats().every((cat, i) => cat === first[i]),
            moods: Object.fromEntries($$('.group-slot', groupCard(G1)).map(slot => [slot.dataset.memberId, $('planet-cat', slot)?.dataset.expression ?? 'empty seat'])),
            speaker: $('.group-slot.is-speaker', groupCard(G1))?.dataset.memberId ?? null,
        });
        const quiet = read();
        setGroupActivity(G1, 'coder');
        const talking = read();
        setGroupActivity(G1, 'ops');
        const next = read();
        setGroupActivity(null);
        Object.assign(getBot('ops'), { state: 'done' });
        updateCard(getBot('ops'));
        const done = read();
        Object.assign(getBot('coder'), { state: 'offline' });
        updateCard(getBot('coder'));
        return { quiet, talking, next, done, gone: read() };
    """)
    assert out["quiet"] == {"same": True, "moods": {"thyca": "idle", "coder": "idle", "ops": "idle"}, "speaker": None}
    assert out["talking"] == {"same": True, "moods": {"thyca": "idle", "coder": "group", "ops": "idle"}, "speaker": "coder"}
    assert out["next"] == {"same": True, "moods": {"thyca": "idle", "coder": "idle", "ops": "group"}, "speaker": "ops"}
    assert out["done"] == {"same": True, "moods": {"thyca": "idle", "coder": "idle", "ops": "done"}, "speaker": None}
    assert out["gone"] == {"same": False, "moods": {"thyca": "idle", "coder": "empty seat", "ops": "done"}, "speaker": None}


def test_group_selection_composer_divider_and_card_clicks() -> None:
    """An open group is chosen on its card, its chip and the dock, none of its
    members is; the composer and the day line speak to the group; going back to
    a DM clears all of it; a click anywhere on a card opens it."""
    out = _run_app(r"""
        seed([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
        ], [{ id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn · 1 lượt' }]);
        serve();
        const read = () => ({
            cards: [groupCard(G1).dataset.selected, $('#bot-march7th').dataset.selected, $('#bot-thyca').dataset.selected],
            chip: $(`.group-chip[data-group-id="${G1}"]`).getAttribute('aria-current'),
            dock: __dock.last.chosen,
            label: $('#composer-label-text').textContent, placeholder: $('#message').placeholder, divider: $('.day-divider').textContent,
        });
        await loadConversation(groupKey(G1), 'march7th');
        const inGroup = read();
        await selectBot('thyca');
        const inDm = read();
        $('.group-meta', groupCard(G1)).click();
        await tick(30);
        const fromGroupCard = currentConversation;
        $('#bot-thyca .info-label').click();
        await tick(30);
        return { group: groupKey(G1), inGroup, inDm, fromGroupCard, fromBotCard: currentConversation };
    """)
    assert out["inGroup"] == {
        "cards": ["true", "false", "false"], "chip": "true", "dock": ["march7th", "searcher"],
        "label": "Gửi nhóm Discord News,", "placeholder": "Viết vài dòng cho nhóm Discord News…",
        "divider": "Discord News · March 7th, Searcher",
    }
    assert out["inDm"]["cards"] == ["false", "false", "true"]
    assert out["inDm"]["chip"] is None and out["inDm"]["dock"] == ["thyca"]
    assert out["inDm"]["label"] == "Gửi Thyca,"
    assert out["fromGroupCard"] == out["group"]
    assert out["fromBotCard"] == "dm:thyca"


def test_group_mentions_a2a_cleanup_paused_first_and_dm_mentions() -> None:
    """In groups: the mention popup lists members only and does not change the
    chosen bot, a paused first member never blocks sendTurn, the first
    turn.accepted adopts the bot that really answers while sub-turns clean up on
    turn.completed, question cards prepend @<botId>, and DM @mentions never
    hijack streaming."""
    out = _run_app(r"""
        seed([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
            { id: 'daily-bot', name: 'Daily Bot' },
        ], [{ id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn · 1 lượt' }]);
        openWindow(groupKey(G1), 'march7th');
        updateCards();
        updateComposer();

        const input = $('#message'), popup = $('#mention-popup');
        input.value = '@';
        input.fire('input');
        const offered = $$('[data-mention]', popup).map(el => el.dataset.mention);
        $('[data-mention="searcher"]', popup).click();
        const picked = { value: input.value, bot: selectedBot, label: $('#composer-label-text').textContent };

        getBot('march7th').state = 'offline';
        const sent = [];
        const reply = (bot, text) => [{ role: 'assistant', content: text, meta: { bot_id: bot } }];
        serve({
            [`/api/groups/${G1}/turn/stream`](body) {
                sent.push(body);
                return { body: streamOf([
                    { type: 'turn.accepted', bot_id: 'searcher' },
                    { type: 'llm.started', bot_id: 'searcher' },
                    { type: 'tool.started', bot_id: 'searcher', name: 'bot_send', call_id: 'c1' },
                    { type: 'turn.accepted', bot_id: 'daily-bot' },
                    { type: 'tool.started', bot_id: 'daily-bot', name: 'web', call_id: 'c2' },
                    { type: 'llm.content', bot_id: 'daily-bot', delta: 'child' },
                    { type: 'tool.finished', bot_id: 'searcher', name: 'bot_send', call_id: 'c1' },
                    { type: 'llm.content', bot_id: 'searcher', delta: 'Kết quả chuẩn' },
                    { type: 'turn.completed', detail: { kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], messages: reply('searcher', 'Kết quả chuẩn') } },
                ]) };
            },
            '/api/bots/thyca/dm/turn/stream': () => ({ body: streamOf([
                { type: 'turn.accepted', bot_id: 'thyca' },
                { type: 'llm.started', bot_id: 'thyca' },
                { type: 'llm.content', bot_id: 'thyca', delta: 'Mình là thyca' },
                { type: 'turn.completed', detail: { kind: 'dm', bot_id: 'thyca', messages: reply('thyca', 'Mình là thyca') } },
            ]) }),
            '/api/conversations': { conversations: [{ kind: 'group', group_id: G1, title: 'Discord News', bots: ['march7th', 'searcher'], turns: 2 }] },
        });

        const sentWhilePaused = await sendTurn('xin chào nhóm', 'march7th');
        await tick(50);
        const answered = {
            sent: sentWhilePaused,
            states: ['march7th', 'searcher', 'daily-bot'].map(id => getBot(id).state),
            childCalls: getBot('daily-bot').liveCalls.length,
            subtitle: $('.bot-role', groupCard(G1)).textContent,
            author: $('.message-assistant').dataset.bot,
        };

        const choice = document.createElement('button');
        choice.dataset.cardBot = 'searcher';
        answerCardLabel('Công nghệ', choice);
        await tick(50);

        openWindow('dm:thyca', 'thyca');
        getBot('searcher').state = getBot('thyca').state = 'idle';
        input.value = 'nhờ @searcher hỏi giúp';
        $('#composer').requestSubmit();
        await tick(50);
        const dmMention = {
            states: ['thyca', 'searcher'].map(id => getBot(id).state),
            peer: ThycaPeerExchange ?? null,
            transcript: $('#message-list').textContent.includes('Mình là thyca'),
        };
        return { offered, picked, answered, cardText: sent.at(-1).text, dmMention };
    """)
    assert out["offered"] == ["march7th", "searcher"]
    assert out["picked"] == {"value": "@searcher ", "bot": "march7th", "label": "Gửi nhóm Discord News,"}
    assert out["answered"] == {
        "sent": True, "states": ["offline", "done", "idle"], "childCalls": 0,
        "subtitle": "2 người bạn · 2 lượt", "author": "searcher",
    }
    assert out["cardText"] == "@searcher Công nghệ"
    assert out["dmMention"] == {"states": ["done", "idle"], "peer": None, "transcript": True}


def test_group_lineup_from_the_sun_with_a_cap_of_five() -> None:
    """The lineup of a big group stands in order from the Sun without orbit
    lines, shows five members with the speaker among them and counts the rest;
    the panel holds one card for every bot and group."""
    out = _run_app(r"""
        seed([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
            { id: 'debugger', name: 'Debugger' },
            { id: 'architect', name: 'Architect' },
            { id: 'ops', name: 'Ops' },
            { id: 'scribe', name: 'Scribe' },
            { id: 'writer', name: 'Writer' },
        ], [{ id: G1, title: 'Đội Hệ Mặt Trời', bots: ['scribe', 'ops', 'researcher', 'debugger', 'coder', 'writer', 'thyca'] }]);
        setGroupActivity(G1, 'scribe');
        const lineup = $('.group-lineup', groupCard(G1)), slots = $$('.group-slot', lineup), far = SOLAR_PLANETS.map(planet => planet.id);
        const places = slots.map(slot => far.indexOf(slot.dataset.planet));
        return {
            places, sorted: [...places].sort((a, b) => a - b),
            speaker: slots.filter(slot => slot.classList.contains('is-speaker')).map(slot => slot.dataset.memberId),
            more: $('.group-slot-more', lineup).textContent,
            lines: $$('svg path, svg ellipse, svg circle', lineup).length,
            cards: $$('#team-bot-list .bot-card').map(card => card.dataset.botId ?? card.dataset.group).sort(),
        };
    """)
    assert len(out["places"]) == 5 and out["places"] == out["sorted"] and out["places"][0] == 0
    assert out["speaker"] == ["scribe"]
    assert out["more"] == "+2"
    assert out["lines"] == 0
    assert out["cards"] == ["architect", "coder", "debugger", "group-11111111111111111111111111111111", "ops", "researcher", "scribe", "thyca", "writer"]


def test_group_chips_keep_every_face_while_members_are_away() -> None:
    """The small faces on a group chip stay the resting members of the group,
    also while those members have left their own cards for it."""
    out = _run_app(r"""
        seed([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
        ], [{ id: G1, title: 'Nhóm Solar', bots: ['thyca', 'coder', 'researcher'] }]);
        const read = () => $$('.group-chip planet-cat').map(cat => [cat.dataset.botAvatar, cat.dataset.expression, cat.dataset.away ?? 'false']);
        const before = read();
        setGroupActivity(G1, 'coder');
        return { before, during: read(), cards: ['thyca', 'coder', 'researcher'].map(id => own(id).away) };
    """)
    assert sorted(out["before"]) == sorted(out["during"]) == [["coder", "idle", "false"], ["researcher", "idle", "false"], ["thyca", "idle", "false"]]
    assert out["during"][0][0] == "coder", "the speaker leads the faces"
    assert out["cards"] == ["true", "true", "true"]


def test_scenes_only_show_what_the_planets_wear() -> None:
    """Nobody shows off moons that are switched off, and Mars only envies a
    planet that wears a ring: the real director runs both scenes on stand-in cats."""
    out = _run_app(r"""
        const create = document.createElement.bind(document);
        document.createElement = name => Object.assign(create(name), { box: { x: 0, y: 0, width: 90, height: 24 } });
        const planet = (id, gear = {}) => ({
            id, label: id, ring: false, moons: true, rest: () => 'idle', spot: () => ({ x: 160 + SOLAR_PLANETS.findIndex(at => at.id === id) * 160, y: 100, scale: 1 }), move() {},
            avatar: Object.assign(Planet25D.mount(null, { planet: id }), { lift: 0, chest: [0, 0] }), ...gear,
        });
        const make = (cast, talk) => Director.create({
            element: $('#dock'), back: document.createElementNS('', 'svg'), front: document.createElementNS('', 'svg'), talk,
            cast, headroom: () => 0, pause: [1, 1], onScene() {}, onPaint() {},
        });
        const linesOf = async cast => {
            const talk = Object.defineProperty(document.createElement('div'), 'clientWidth', { value: 1800 }), director = make(cast, talk), said = new Set();
            director.play('moons');
            for (let i = 0; i < 28; i++) { await tick(50); $$('.bubble', talk).forEach(bubble => said.add(bubble.textContent)); }
            director.destroy();
            return [...said];
        };
        const able = (scene, ...cast) => make(cast, document.createElement('div')).able(scene);
        const [proud, shy] = await Promise.all([
            linesOf([planet('jupiter'), planet('saturn'), planet('earth')]),
            linesOf([planet('jupiter'), planet('saturn', { moons: false }), planet('earth')]),
        ]);
        return {
            proud, shy,
            jupiterWithoutMoons: able('moons', planet('jupiter', { moons: false }), planet('earth')),
            onlyEarthWearsARing: able('ring', planet('mars'), planet('saturn'), planet('earth', { ring: true })),
            uranusWearsARing: able('ring', planet('mars'), planet('uranus', { ring: true })),
        };
    """)
    assert out["proud"] == ["Hơn 100 trăng nè!", "Ta hơn 280!", "Một mà chất!"]
    assert out["shy"] == ["Hơn 100 trăng nè!", "Một mà chất!"]
    assert out["jupiterWithoutMoons"] is False
    assert out["onlyEarthWearsARing"] is False and out["uranusWearsARing"] is True


def test_a_busy_hub_with_nine_peers_keeps_the_page_still() -> None:
    """When one bot asks nine others at once, every peer is paired with the hub
    and the hub keeps to one of them; nobody is marked as mentioned, no scene is
    started, and the stream of words redraws no card."""
    out = _run_app(r"""
        const peers = Array.from({ length: 9 }, (_, i) => `bot${i + 1}`);
        seed([{ id: 'scrum', name: 'Scrum' }, ...peers.map(id => ({ id, name: id }))]);
        openWindow('dm:scrum', 'scrum');
        renderTeam();
        const live = document.createElement('article');
        live.innerHTML = '<header class="message-byline"><time></time></header><div class="live-copy"></div>';
        const token = { botId: 'scrum', conversationId: 'dm:scrum', start: Date.now(), node: live, text: 'tổng kết', phase: 'working', timers: [], tools: [], participants: new Set(['scrum']), rootAdopted: true };
        const all = event => peers.forEach(id => handleStreamEvent(token, { bot_id: id, ...event }));

        handleStreamEvent(token, { type: 'turn.accepted', bot_id: 'scrum' });
        handleStreamEvent(token, { type: 'llm.started', bot_id: 'scrum' });
        peers.forEach((_, i) => handleStreamEvent(token, { type: 'tool.started', bot_id: 'scrum', name: 'bot_send', call_id: 'c' + i }));
        all({ type: 'turn.accepted' });
        all({ type: 'llm.started' });
        for (let chunk = 0; chunk < 12; chunk++) all({ type: 'llm.thinking', delta: 't' });
        all({ type: 'llm.content', delta: 'w' });
        const drawn = __dock.views.length;
        for (let chunk = 0; chunk < 19; chunk++) all({ type: 'llm.content', delta: 'w' });
        const during = { redrawn: __dock.views.length - drawn, exchange: { ...ThycaPeerExchange }, pairs: __dock.last.pairs, moods: __dock.last.team.map(bot => bot.mood), mentioned: bots.some(bot => bot.mentioned), scenes: __dock.calls('play').length + __dock.calls('perform').length };
        setPeerExchange(null);
        return { peers, during, after: __dock.last.pairs };
    """)
    peers = out["peers"]
    assert out["during"] == {
        "redrawn": 0,
        "exchange": {"a": "scrum", "b": "bot1", "peers": peers, "sender": "bot1"},
        "pairs": [*([bot, "scrum"] for bot in peers), ["scrum", "bot1"]],
        "moods": ["working", *(["writing"] * 9)], "mentioned": False, "scenes": 0,
    }
    assert out["after"] == []
