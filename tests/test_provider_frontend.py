"""Provider single-editor flow, config-safety, and isolated browser checks."""

from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import chromium_binary, chromium_skip_reason
from test_team_frontend import _run
from test_webui_spa_frontend import WEBUI, _cdp_browser_result

from thyca.serve.static import content_type, safe_file

ROOT = Path(__file__).resolve().parents[1]
PROVIDER_CSS = ROOT / "thyca/webui/ui/provider/providercss/provider.css"


def _config(models: dict | None = None) -> dict:
    return {
        "values": {
            "providers": {
                "alpha": {
                    "baseUrl": "https://alpha.invalid/v1",
                    "api": "openai_chat",
                    "apiKey": "",
                    "reasoningEffort": "high",
                },
                "beta": {
                    "baseUrl": "https://beta.invalid/v1",
                    "api": "openai_responses",
                    "apiKey": "",
                    "reasoningEffort": "low",
                },
            },
            "models": models
            or {
                "owned-alpha": {"provider": "alpha", "input": 0.1, "cache": 0.01, "output": 0.2},
                "owned-beta": {"provider": "beta", "input": 0.2, "cache": 0.02, "output": 0.4},
            },
            "defaultProvider": "alpha",
            "defaultModel": "global-only",
            "limits": {"loopMax": 80, "hotTailKB": 4, "contextTokens": 128000},
            "timeline": {"retentionDays": 30},
            "mcpServers": {"keep": {"url": "http://mock.invalid"}},
            "pricing": {"unowned/model": {"input": 3, "cache": 2, "output": 4}},
        },
        "meta": {"providers": {"alpha": True, "beta": True}},
        "schema": {
            "sections": [
                {
                    "key": "provider",
                    "fields": [
                        {
                            "key": "provider.reasoningEffort",
                            "choices": ["low", "high", "max"],
                            "default": "high",
                        }
                    ],
                },
                {
                    "key": "limits",
                    "fields": [
                        {"key": "limits.loopMax", "min": 1, "max": 200},
                        {"key": "limits.hotTailKB", "min": 1, "max": 64},
                        {"key": "limits.contextTokens", "min": 1000, "max": 2000000},
                    ],
                },
            ]
        },
    }


def _mock_fetch(
    config: dict,
    *,
    models: list[str] | None = None,
    fail_config_post: bool = False,
    fail_initial_config_get: bool = False,
    fail_fresh_config_get: bool = False,
    fail_config_refresh: bool = False,
    fail_verify: bool = False,
    empty_models: bool = False,
    post_ready: bool = True,
) -> str:
    return f"""
        let serverConfig = {json.dumps(config)};
        const calls = [], configPosts = [], verifyPosts = [], testPosts = [], configSavedEvents = [];
        let configGets = 0, serverRev = 1;
        window.addEventListener('thyca:config-saved', event => configSavedEvents.push({{type: event.type, detail: event.detail ?? null}}));
        installFetch((url, opts) => {{
            const body = opts.body ? JSON.parse(opts.body) : null;
            calls.push({{url, method: opts.method || 'GET', body}});
            if (url === '/api/config' && opts.method === 'POST') {{
                configPosts.push(body);
                if ({str(fail_config_post).lower()}) return new Error('HTTP 500');
                if (body && body.baseRevision && body.baseRevision !== 'rev-' + serverRev) {{
                    const conflict = new Error('cấu hình đã thay đổi ở nơi khác; tải lại rồi thử lại');
                    conflict.status = 409;
                    return conflict;
                }}
                const fetched = JSON.parse(JSON.stringify(body));
                delete fetched.baseRevision; delete fetched.passphrase;
                const providers = Object.create(null);
                for (const id of Object.keys(fetched.providers || {{}})) {{
                    providers[id] = !!fetched.providers[id].apiKey || !!serverConfig.meta?.providers?.[id];
                    fetched.providers[id].apiKey = '';
                }}
                serverRev++;
                serverConfig = {{...serverConfig, revision: 'rev-' + serverRev, values: fetched, meta: {{...serverConfig.meta, providers}}}};
                return {{ready: {str(post_ready).lower()}}};
            }}
            if (url === '/api/config') {{
                configGets++;
                if ({str(fail_initial_config_get).lower()} && configGets === 1) return new Error('initial config unavailable');
                if ({str(fail_fresh_config_get).lower()} && configGets === 2) return new Error('fresh config unavailable');
                if ({str(fail_config_refresh).lower()} && configPosts.length && configGets > 2) return new Error('post-save refresh unavailable');
                return {{...serverConfig, revision: 'rev-' + serverRev}};
            }}
            if (url === '/api/onboarding/verify') {{ verifyPosts.push(body); return {"new Error('listing unavailable')" if fail_verify else "{models: []}" if empty_models else "{models: " + json.dumps(models or ["vendor/model-a", "vendor/model-b"]) + "}"}; }}
            if (url === '/api/providers/test') {{ testPosts.push(body); return new Error('HTTP 402'); }}
            if (url === '/api/bots') return {{bots: []}};
            if (url === '/api/conversations') return {{conversations: []}};
            if (url === '/api/config/status') return {{ready: true}};
            return {{}};
        }});
    """


def _empty_config() -> dict:
    config = _config({})
    config["values"]["providers"] = {}
    config["values"]["models"] = {}
    config["values"]["defaultProvider"] = ""
    config["values"]["defaultModel"] = ""
    config["values"]["pricing"] = {}
    config["meta"] = {"providers": {}, "hasApiKey": False}
    return config


def test_first_saved_model_becomes_the_default(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_empty_config(), models=["first/model", "later/model"])}
        await __controller.ready; await tick(10);
        const tabsBefore = [...document.querySelectorAll('#connection-tabs .conn-tab')].map(btn => btn.dataset.provider);
        const newSelectedBefore = $('#new-connection').getAttribute('aria-selected');
        openNewConnection();
        $('#pv-id').value='first'; $('#pv-base-url').value='https://first.invalid/v1'; $('#pv-key').value='mock-first';
        await verifyQuick(); chooseModel('first/model');
        const checks = [...document.querySelectorAll('#m-efforts input')].map(input => [input.value, input.checked]);
        const saved = await submitEditor(null);
        const afterSave = {{posts: configPosts.length, posted: configPosts[0],
                            tabs: [...document.querySelectorAll('#connection-tabs .conn-tab')].map(btn => [btn.dataset.provider, btn.getAttribute('aria-selected')]),
                            defaultLine: $('#current-default').textContent, editing: state.editingProvider,
                            rows: document.querySelector('#saved-model-rows').textContent}};
        const setDefault = await setDefaultModel('first/model');
        openNewConnection();
        $('#pv-id').value='later'; $('#pv-base-url').value='https://later.invalid/v1'; $('#pv-key').value='mock-later';
        await verifyQuick(); chooseModel('later/model');
        const savedLater = await submitEditor(null);
        return {{tabsBefore, newSelectedBefore, saved, afterSave, setDefault, savedLater, posts: configPosts.length,
                second: configPosts[1], events: configSavedEvents, checks,
                defaultLine: $('#current-default').textContent, keyAfter: $('#pv-key').value,
                status: $('#save-status').textContent}};
    """,
        via="provider",
    )
    assert out["tabsBefore"] == [] and out["newSelectedBefore"] == "true"
    assert out["saved"] and out["afterSave"]["posts"] == 1
    assert out["afterSave"]["tabs"] == [["first", "true"]]
    assert out["afterSave"]["posted"]["providers"]["first"]["baseUrl"] == "https://first.invalid/v1"
    assert out["afterSave"]["posted"]["providers"]["first"]["apiKey"] == "mock-first"
    assert out["afterSave"]["posted"]["defaultProvider"] == "first"
    assert out["afterSave"]["posted"]["defaultModel"] == "first/model"
    assert out["afterSave"]["posted"]["models"]["first/model"] == {
        "provider": "first",
        "contextTokens": 272000,
        "reasoningEfforts": ["low", "high", "max"],
    }
    assert out["afterSave"]["posted"]["providers"]["first"]["reasoningEffort"] == "high"
    assert out["afterSave"]["defaultLine"] == "Hiện tại: first/model · first"
    assert "first/model" in out["afterSave"]["rows"] and "Đặt mặc định" not in out["afterSave"]["rows"]
    assert out["setDefault"] and out["posts"] == 2
    assert out["savedLater"]
    assert "later/model" in out["second"]["models"]
    assert out["second"]["defaultProvider"] == "first"
    assert out["second"]["defaultModel"] == "first/model"
    assert (
        out["second"]["models"]["first/model"]
        == out["afterSave"]["posted"]["models"]["first/model"]
    )
    assert out["checks"] == [["low", True], ["high", True], ["max", True]]
    assert out["events"] == [
        {"type": "thyca:config-saved", "detail": None},
        {"type": "thyca:config-saved", "detail": None},
    ]
    assert out["afterSave"]["editing"] == "first" and out["keyAfter"] == ""
    assert out["defaultLine"] == "Hiện tại: first/model · first"
    assert out["status"] == "Đã lưu"


def test_model_max_tokens_save_prefill_and_clear(node: str) -> None:
    filled = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["max/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='capped'; $('#pv-base-url').value='https://capped.invalid/v1'; $('#pv-key').value='mock-capped';
        await verifyQuick(); chooseModel('max/model');
        const emptyShows = $('#m-max').value;
        const markup = ctx.root.innerHTML;
        const steps = markup.includes('id="m-context" type="number" min="32000" max="1000000" step="16000"') &&
                        markup.includes('id="m-max" type="number" min="1" max="2000000" step="16000"');
        $('#m-max').value='8000';
        const saved = await submitEditor(null);
        return {{emptyShows, steps, saved, posted: configPosts[0]?.models['max/model']}};
    """,
        via="provider",
    )
    assert filled["emptyShows"] == ""
    assert filled["steps"] is True
    assert filled["saved"]
    assert filled["posted"] == {
        "provider": "capped",
        "contextTokens": 272000,
        "maxTokens": 8000,
        "reasoningEfforts": ["low", "high", "max"],
    }
    cleared = _run(
        node,
        f"""
        {
            _mock_fetch(
                _config(
                    {
                        "max/model": {
                            "provider": "alpha",
                            "input": 0.1,
                            "cache": 0.01,
                            "output": 0.2,
                            "maxTokens": 8000,
                        }
                    }
                )
            )
        }
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('max/model');
        const prefilled = $('#m-max').value;
        $('#m-max').value='0';
        const bad = await submitEditor(null);
        const badStatus = $('#editor-status').textContent;
        $('#m-max').value='';
        const saved = await submitEditor(null);
        return {{prefilled, bad, badStatus, saved, posted: configPosts[0]?.models['max/model']}};
    """,
        via="provider",
    )
    assert cleared["prefilled"] == "8000"
    assert cleared["bad"] is False
    assert "Output tối đa" in cleared["badStatus"]
    assert cleared["saved"]
    assert "maxTokens" not in cleared["posted"]
    assert cleared["posted"]["contextTokens"] == 272000


def test_provider_page_has_one_editor_and_no_persist_before_explicit_save(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["new/model"])}
        await __controller.ready; await tick(10);
        const markup = ctx.root.innerHTML;
        const copy = {{titleMarkup: markup.includes('id="provider-title">Kết nối AI</h1>'), noEyebrow: !markup.includes('class="eyebrow"'), noSubtitle: !markup.includes('class="page-sub"'),
          namePlaceholder: markup.includes('placeholder="Không dấu, không khoảng trắng"'), noVisibleNameHint: !markup.includes('<small>Không dấu, không khoảng trắng.</small>'), nameHintSpacer: !markup.includes('name-hint-space'),
          loadButton: markup.includes(' Tải model</button>'), loadTitle: markup.includes('title="Chỉ tải danh sách, không gọi model hay lưu cấu hình."'),
          loadHintAbsent: !markup.includes('Tải chỉ kiểm tra danh sách'), discoveryHidden: $('#discovery-status').hidden, discoveryText: $('#discovery-status').textContent,
          keyTitle: markup.includes('title="Key được lưu trên máy này và gửi tới URL API khi kết nối."'), storedKeyNote: $('#pv-key-note').textContent, noPriceHint: !markup.includes('Nhập đủ 3 giá hoặc để trống.') && !markup.includes('Để trống để dùng mặc định.'),
          priceTitle: markup.includes('title="Giá chỉ dùng để ước tính chi phí; API không trả giá này.'),
          hasAdvancedToggle: Boolean($('details#model-advanced > summary')) && !$('#model-advanced').open,
          tabsPresent: markup.includes('id="connection-tabs"') && !markup.includes('connection-picker') && !markup.includes('load-row'),
          pvIdHiddenOnExisting: $('#pv-id-field').hidden,
          deleteInFooter: !$('.provider-tabs #delete-provider') && Boolean($('.editor-footer #delete-provider')),
          loadInModelRow: Boolean($('.model-pick-row #m-picker')) && Boolean($('.model-pick-row #v-submit')),
          currentDefault: $('#current-default').textContent,
          apiInConnectionFields: Boolean($('.connection-fields #pv-key')) && Boolean($('.connection-fields #pv-api')),
          noRemovedIds: ['id="reload-config"', 'id="save-catalog"', 'id="test-provider"', 'id="delete-model"', 'id="m-loop"', 'id="m-hot"', 'id="cfg-default-provider"', 'id="m-provider"', 'id="pv-effort"', 'id="m-id"', 'id="connection-extra"', 'class="advanced"'].every(id => !markup.includes(id)),
          cleanSaveDisabled: $('#save-use').disabled,
          cleanCancelHidden: $('#cancel-editor').hidden}};
        openNewConnection();
        copy.pvIdShownOnNew = !$('#pv-id-field').hidden;
        copy.savedHiddenOnNew = $('#saved-models').hidden;
        copy.newKeyNote = $('#pv-key-note').textContent; copy.newDiscoveryHidden = $('#discovery-status').hidden;
        $('#pv-id').value = 'fresh'; $('#pv-base-url').value = 'https://fresh.invalid/v1'; $('#pv-key').value = 'mock-fresh-key';
        await verifyQuick(); const listingStatus = $('#discovery-status').textContent; chooseModel('new/model');
        $('#m-in').value = '0.1'; $('#m-cache').value = '0.01'; $('#m-out').value = '0.2';
        return {{hasSingleForm: markup.includes('id="connection-form"') && !markup.includes('id="provider-form"') && !markup.includes('id="model-form"'),
                oneEditor: (markup.match(/class="paper-card/g) || []).length === 1,
                nativePicker: markup.includes('<select id="m-picker"'), primary: markup.includes('>Lưu</button>'),
                savedList: markup.includes('id="saved-models"') && markup.includes('id="saved-model-rows"') && markup.includes('id="saved-models-note"'),
                beforeSavePosts: configPosts.length, verifyPosts, testPosts, copy, listingStatus,
                model: selectedModelId()}};
    """,
        via="provider",
    )
    assert out["copy"] == {
        "titleMarkup": True,
        "noEyebrow": True,
        "noSubtitle": True,
        "namePlaceholder": True,
        "noVisibleNameHint": True,
        "nameHintSpacer": True,
        "loadButton": True,
        "loadTitle": True,
        "loadHintAbsent": True,
        "discoveryHidden": True,
        "discoveryText": "",
        "keyTitle": True,
        "storedKeyNote": "Đã lưu key",
        "noPriceHint": True,
        "priceTitle": True,
        "hasAdvancedToggle": True,
        "tabsPresent": True,
        "pvIdHiddenOnExisting": True,
        "pvIdShownOnNew": True,
        "deleteInFooter": True,
        "loadInModelRow": True,
        "apiInConnectionFields": True,
        "noRemovedIds": True,
        "cleanSaveDisabled": True,
        "cleanCancelHidden": True,
        "currentDefault": "Hiện tại: global-only · alpha",
        "savedHiddenOnNew": True,
        "newKeyNote": "",
        "newDiscoveryHidden": True,
    }, out["copy"]
    assert out == {
        "hasSingleForm": True,
        "oneEditor": True,
        "nativePicker": True,
        "primary": True,
        "savedList": True,
        "beforeSavePosts": 0,
        "verifyPosts": [
            {"baseUrl": "https://fresh.invalid/v1", "api": "openai_chat", "apiKey": "mock-fresh-key"}
        ],
        "listingStatus": "Đã tải 1 model.",
        "testPosts": [],
        "model": "new/model",
        "copy": {
            "titleMarkup": True,
            "noEyebrow": True,
            "noSubtitle": True,
            "namePlaceholder": True,
            "noVisibleNameHint": True,
            "nameHintSpacer": True,
            "loadButton": True,
            "loadTitle": True,
            "loadHintAbsent": True,
            "discoveryHidden": True,
            "discoveryText": "",
            "keyTitle": True,
            "storedKeyNote": "Đã lưu key",
            "noPriceHint": True,
            "priceTitle": True,
            "hasAdvancedToggle": True,
            "tabsPresent": True,
            "pvIdHiddenOnExisting": True,
            "pvIdShownOnNew": True,
            "deleteInFooter": True,
            "loadInModelRow": True,
            "apiInConnectionFields": True,
            "noRemovedIds": True,
            "cleanSaveDisabled": True,
            "cleanCancelHidden": True,
            "currentDefault": "Hiện tại: global-only · alpha",
            "savedHiddenOnNew": True,
            "newKeyNote": "",
            "newDiscoveryHidden": True,
        },
    }


def test_invalid_provider_name_stays_inline_and_does_not_start_network_work(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10); openNewConnection();
        $('#pv-id').value = 'bad name'; $('#pv-id').fire('input');
        const callsBefore = calls.length;
        const saved = await submitEditor(null);
        return {{saved, value: $('#pv-id').value, invalid: $('#pv-id').getAttribute('aria-invalid'),
                status: $('#editor-status').textContent, networkCalls: calls.length - callsBefore,
                configPosts: configPosts.length, verifyPosts: verifyPosts.length, testPosts: testPosts.length}};
    """,
        via="provider",
    )
    assert out == {
        "saved": False,
        "value": "bad name",
        "invalid": "true",
        "status": "Tên kết nối chỉ gồm chữ, số, _ và -.",
        "networkCalls": 0,
        "configPosts": 0,
        "verifyPosts": 0,
        "testPosts": 0,
    }


def test_new_connection_one_atomic_save_loads_fresh_config_and_keeps_default_provider(
    node: str,
) -> None:
    config = _config()
    config["values"]["limits"]["loopMax"] = 81
    out = _run(
        node,
        f"""
        {_mock_fetch(config, models=["fresh/model"])}
        await __controller.ready; await tick(10);
        serverConfig.values.limits.loopMax = 91; serverConfig.values.timeline.retentionDays = 21;
        const before = JSON.stringify(state.values);
        openNewConnection(); $('#pv-id').value = 'fresh'; $('#pv-base-url').value = 'https://fresh.invalid/v1'; $('#pv-key').value = 'mock-fresh-key';
        await verifyQuick(); chooseModel('fresh/model');
        $('#m-in').value = '0.5'; $('#m-cache').value = '0.05'; $('#m-out').value = '1.25';
        const notYetSaved = configPosts.length === 0 && JSON.stringify(state.values) === before;
        const saved = await submitEditor(null);
        return {{saved, notYetSaved, posts: configPosts, events: configSavedEvents, gets: configGets,
                after: state.values, meta: state.meta, keyInput: $('#pv-key').value,
                defaultLine: $('#current-default').textContent, calls: calls.map(call => call.url), testPosts,
                canonicalEditor: {{selected: selectedModelId(), picker: $('#m-picker').value,
                                  dirty: editorIsDirty(), saveStatus: $('#save-status').textContent}}}};
    """,
        via="provider",
    )
    assert out["saved"] and out["notYetSaved"] and len(out["posts"]) == 1
    posted = out["posts"][0]
    assert posted["providers"]["fresh"]["baseUrl"] == "https://fresh.invalid/v1"
    assert posted["providers"]["fresh"]["apiKey"] == "mock-fresh-key"
    assert posted["models"]["fresh/model"] == {
        "provider": "fresh",
        "input": 0.5,
        "cache": 0.05,
        "output": 1.25,
        "contextTokens": 272000,
        "reasoningEfforts": ["low", "high", "max"],
    }
    assert posted["defaultProvider"] == "alpha" and posted["defaultModel"] == "global-only"
    assert posted["models"]["owned-beta"] == {
        "provider": "beta",
        "input": 0.2,
        "cache": 0.02,
        "output": 0.4,
    }
    assert posted["limits"]["loopMax"] == 91 and posted["timeline"]["retentionDays"] == 21
    assert posted["mcpServers"] == config["values"]["mcpServers"]
    assert posted["pricing"]["unowned/model"] == {"input": 3, "cache": 2, "output": 4}
    assert out["events"] == [{"type": "thyca:config-saved", "detail": None}]
    assert out["gets"] == 3 and out["keyInput"] == ""
    assert out["meta"]["providers"]["fresh"] is True and "mock-fresh-key" not in json.dumps(
        out["after"]
    )
    assert out["defaultLine"] == "Hiện tại: global-only · alpha"
    assert out["calls"].count("/api/providers/test") == 0 and out["testPosts"] == []
    assert out["canonicalEditor"] == {
        "selected": "fresh/model",
        "picker": "model:fresh/model",
        "dirty": False,
        "saveStatus": "Đã lưu",
    }


def test_failed_discovery_model_save_keeps_picker_text_and_price_draft(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), fail_config_post=True)}
        await __controller.ready; await tick(10); openNewConnection();
        $('#pv-id').value = 'manual-provider'; $('#pv-id').fire('input');
        $('#pv-base-url').value = 'https://manual.invalid/v1'; $('#pv-base-url').fire('input');
        $('#pv-key').value = 'mock-key';
        await verifyQuick(); chooseModel('vendor/model-a');
        $('#m-in').value = '0.4'; $('#m-cache').value = '0.04'; $('#m-out').value = '0.8';
        const saved = await submitEditor(null);
        return {{saved, picker: $('#m-picker').value, selected: selectedModelId(),
                prices: [$('#m-in').value, $('#m-cache').value, $('#m-out').value], posts: configPosts.length}};
    """,
        via="provider",
    )
    assert out == {
        "saved": False,
        "picker": "model:vendor/model-a",
        "selected": "vendor/model-a",
        "prices": ["0.4", "0.04", "0.8"],
        "posts": 1,
    }


def test_new_blank_key_does_not_borrow_default_key_for_listing(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["manual/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = 'new-id'; $('#pv-base-url').value = 'https://random.invalid/v1';
        const noRequest = await verifyQuick();
        const countAfterBlank = verifyPosts.length;
        $('#pv-key').value = 'mock-key'; await verifyQuick(); chooseModel('manual/model');
        const saved = await submitEditor(null);
        return {{noRequest, countAfterBlank, status: $('#discovery-status').textContent, verifyPosts,
                saved, posts: configPosts, defaultModel: state.values.defaultModel, defaultProvider: state.values.defaultProvider}};
    """,
        via="provider",
    )
    assert out["noRequest"] is False and out["countAfterBlank"] == 0
    assert out["status"] == "Đã tải 1 model." and out["verifyPosts"] == [
        {"baseUrl": "https://random.invalid/v1", "api": "openai_chat", "apiKey": "mock-key"}
    ]
    assert out["saved"] and len(out["posts"]) == 1
    assert out["posts"][0]["models"]["manual/model"]["provider"] == "new-id"
    assert out["posts"][0]["defaultModel"] == "global-only" and out["defaultProvider"] == "alpha"
    assert out["posts"][0]["models"]["manual/model"]["provider"] == "new-id"
    assert out["posts"][0]["defaultModel"] == "global-only" and out["defaultProvider"] == "alpha"


def test_existing_keyless_draft_uses_own_provider_and_typed_key_takes_precedence(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); $('#pv-base-url').value = 'https://alpha.invalid/v1';
        await verifyQuick();
        $('#pv-key').value = 'mock-typed-key'; await verifyQuick();
        return {{verifyPosts}};
    """,
        via="provider",
    )
    assert out["verifyPosts"] == [
        {"baseUrl": "https://alpha.invalid/v1", "api": "openai_chat", "providerId": "alpha"},
        {"baseUrl": "https://alpha.invalid/v1", "api": "openai_chat", "apiKey": "mock-typed-key"},
    ]


def test_listing_failure_and_empty_response_keep_saved_models_available(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), fail_verify=True)}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        const listing = await verifyQuick();
        chooseModel('owned-alpha');
        const saved = await submitEditor(null);
        return {{listing, status: $('#discovery-status').textContent, saved, posts: configPosts.length,
                id: configPosts[0]?.defaultModel, tests: testPosts.length}};
    """,
        via="provider",
    )
    assert out["listing"] is False and out["status"] == "Không tải được model: listing unavailable"
    assert out["saved"] and out["posts"] == 1 and out["id"] == "global-only" and out["tests"] == 0
    empty = _run(
        node,
        f"""
        {_mock_fetch(_config(), empty_models=True)}
        await __controller.ready; await tick(10); openExistingConnection('alpha');
        const listed = await verifyQuick();
        return {{listed, status: $('#discovery-status').textContent,
                savedOptions: [...$('#m-picker').options].map(option => option.value),
                noManualOption: ![...$('#m-picker').options].some(option => option.dataset.manual)}};
    """,
        via="provider",
    )
    assert empty["listed"] is True and empty["status"] == "Không có model nào trên kết nối này."
    assert "model:owned-alpha" in empty["savedOptions"] and empty["noManualOption"] is True


def test_late_listing_is_ignored_after_url_key_or_identity_changes(node: str) -> None:
    out = _run(
        node,
        f"""
        let release;
        {_mock_fetch(_config())}
        const originalFetch = globalThis.fetch;
        installFetch((url, opts) => url === '/api/onboarding/verify' ? new Promise(resolve => {{ release = () => resolve({{models:['stale/model']}}); }}) : originalFetch(url, opts));
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = 'draft'; $('#pv-base-url').value = 'https://one.invalid/v1'; $('#pv-key').value = 'mock-one';
        const pending = verifyQuick(); await tick(); const loadingStatus = $('#discovery-status').textContent;
        $('#pv-base-url').value = 'https://two.invalid/v1'; $('#pv-base-url').fire('input');
        release(); const result = await pending;
        return {{result, discovery: state.discovery, verifying: state.verifying, loadingStatus, status: $('#discovery-status').textContent,
                inputKey: $('#pv-key').value}};
    """,
        via="provider",
    )
    assert out["result"] is False and out["discovery"] is None and out["verifying"] is False
    assert (
        out["loadingStatus"] == "Đang tải model…"
        and out["status"] == "URL/key đã đổi. Tải lại model."
        and out["inputKey"] == "mock-one"
    )


def test_name_changes_do_not_invalidate_an_inflight_model_listing(node: str) -> None:
    out = _run(
        node,
        f"""
        let release, requestPayload;
        {_mock_fetch(_config())}
        const originalFetch = globalThis.fetch;
        installFetch((url, opts) => url === '/api/onboarding/verify' ? new Promise(resolve => {{ requestPayload = JSON.parse(opts.body); release = () => resolve({{models:['late/model']}}); }}) : originalFetch(url, opts));
        await __controller.ready; await tick(10); openNewConnection();
        $('#pv-base-url').value = 'https://provider.invalid/v1'; $('#pv-key').value = 'mock-only';
        const pending = verifyQuick(); await tick();
        $('#pv-id').value = 'named-after-discovery'; $('#pv-id').fire('input');
        release(); const result = await pending;
        return {{result, discovery: state.discovery, posts: requestPayload, name: $('#pv-id').value}};
    """,
        via="provider",
    )
    assert out["result"] is True and out["discovery"]["models"] == ["late/model"]
    assert out["name"] == "named-after-discovery" and out["posts"] == {
        "baseUrl": "https://provider.invalid/v1",
        "api": "openai_chat",
        "apiKey": "mock-only",
    }


def test_connection_effort_kept_when_editing_without_ui(node: str) -> None:
    config = _config()
    config["values"]["providers"]["alpha"]["reasoningEffort"] = "max"
    out = _run(
        node,
        f"""
        {_mock_fetch(config)}
        await __controller.ready; await tick(10); openExistingConnection('alpha');
        chooseModel('owned-alpha');
        const saved = await submitEditor(null);
        return {{saved, posted: configPosts[0]?.providers.alpha.reasoningEffort}};
    """,
        via="provider",
    )
    assert out == {"saved": True, "posted": "max"}


def test_saved_custom_effort_level_surfaces_as_extra_tick(node: str) -> None:
    config = _config(
        {
            "custom/model": {
                "provider": "alpha",
                "input": 0.2,
                "cache": 0.02,
                "output": 0.4,
                "reasoningEfforts": ["low"],
                "reasoningEffort": "custom-model-effort",
            }
        }
    )
    config["values"]["providers"]["alpha"]["reasoningEffort"] = "custom-provider-effort"
    out = _run(
        node,
        f"""
        {_mock_fetch(config)}
        await __controller.ready; await tick(10); openExistingConnection('alpha'); chooseModel('custom/model');
        const before = {{checks: [...document.querySelectorAll('#m-efforts input')].map(input => [input.value, input.checked])}};
        const saved = await submitEditor(null);
        return {{before, saved, postedProviderEffort: configPosts[0]?.providers.alpha.reasoningEffort,
                posted: configPosts[0]?.models['custom/model']}};
    """,
        via="provider",
    )
    assert out["before"]["checks"] == [
        ["low", True],
        ["high", False],
        ["max", False],
        ["custom-model-effort", False],
    ]
    assert out["saved"] and out["postedProviderEffort"] == "custom-provider-effort"
    assert out["posted"] == {
        "provider": "alpha",
        "input": 0.2,
        "cache": 0.02,
        "output": 0.4,
        "reasoningEfforts": ["low"],
        "contextTokens": 272000,
    }
    ticked = _run(
        node,
        f"""
        {_mock_fetch(config)}
        await __controller.ready; await tick(10); openExistingConnection('alpha'); chooseModel('custom/model');
        const customBox = [...document.querySelectorAll('#m-efforts input')].find(input => input.value === 'custom-model-effort');
        customBox.checked = true; $('#m-efforts').fire('change');
        const saved = await submitEditor(null);
        return {{saved, postedEfforts: configPosts[0]?.models['custom/model'].reasoningEfforts,
                hasPostedEffort: 'reasoningEffort' in (configPosts[0]?.models['custom/model'] || {{}})}};
    """,
        via="provider",
    )
    assert ticked["saved"]
    assert ticked["postedEfforts"] == ["low", "custom-model-effort"]
    assert ticked["hasPostedEffort"] is False


def test_model_effort_multi_select_and_untick_all(node: str) -> None:
    cfg5 = _config()
    cfg5["schema"]["sections"][0]["fields"][0]["choices"] = [
        "low",
        "medium",
        "high",
        "xhigh",
        "max",
    ]
    out = _run(
        node,
        f"""
        {_mock_fetch(cfg5, models=["eff/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='eff'; $('#pv-base-url').value='https://eff.invalid/v1'; $('#pv-key').value='mock-key';
        await verifyQuick(); chooseModel('eff/model');
        const cleanAfterChoose = modelIsDirty();
        const checks = [...document.querySelectorAll('#m-efforts input')].map(input => [input.value, input.checked]);
        const chipMarks = [...document.querySelectorAll('#m-efforts .effort-chip')].map(chip => [chip.dataset.level, chip.dataset.active]);
        const cleanAfterLoad = editorIsDirty();
        const maxBox = [...document.querySelectorAll('#m-efforts input')].find(input => input.value === 'max');
        maxBox.checked = false; $('#m-efforts').fire('change');
        const chipAfter = [...document.querySelectorAll('#m-efforts .effort-chip')].find(chip => chip.dataset.level === 'max');
        const dirtyAfterUntick = modelIsDirty();
        const saved = await submitEditor(null);
        return {{checks, chipMarks, cleanAfterChoose,
                chipAfter: [chipAfter.dataset.level, chipAfter.dataset.active],
                dirtyAfterUntick, saved,
                posted: configPosts[0]?.models['eff/model'], defaultModel: configPosts[0]?.defaultModel}};
    """,
        via="provider",
    )
    assert out["checks"] == [
        ["low", True],
        ["medium", True],
        ["high", True],
        ["xhigh", True],
        ["max", True],
    ]
    assert out["chipMarks"] == [
        ["low", "true"],
        ["medium", "true"],
        ["high", "true"],
        ["xhigh", "true"],
        ["max", "true"],
    ]
    assert out["cleanAfterChoose"] is False
    assert out["chipAfter"] == ["max", "false"]
    assert out["dirtyAfterUntick"] is True and out["saved"]
    assert out["posted"] == {
        "provider": "eff",
        "reasoningEfforts": ["low", "medium", "high", "xhigh"],
        "contextTokens": 272000,
    }
    assert "reasoningEffort" not in out["posted"]
    assert out["defaultModel"] == "global-only"
    unticked = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["eff/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='eff'; $('#pv-base-url').value='https://eff.invalid/v1'; $('#pv-key').value='mock-key';
        await verifyQuick(); chooseModel('eff/model');
        for (const box of document.querySelectorAll('#m-efforts input')) {{ box.checked = false; }}
        $('#m-efforts').fire('change');
        const chipsOff = [...document.querySelectorAll('#m-efforts .effort-chip')].every(chip => chip.dataset.active === 'false');
        const saved = await submitEditor(null);
        return {{chipsOff, saved, posted: configPosts[0]?.models['eff/model']}};
    """,
        via="provider",
    )
    assert unticked["chipsOff"] is True and unticked["saved"]
    assert (
        "reasoningEfforts" not in unticked["posted"] and "reasoningEffort" not in unticked["posted"]
    )
    saved_set = _run(
        node,
        f"""
        {
            _mock_fetch(
                _config(
                    {
                        "eff2/model": {
                            "provider": "alpha",
                            "input": 0.1,
                            "cache": 0.01,
                            "output": 0.2,
                            "reasoningEfforts": ["low", "minimal"],
                        }
                    }
                )
            )
        }
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('eff2/model');
        const before = [...document.querySelectorAll('#m-efforts input')].map(input => [input.value, input.checked]);
        const maxBox = [...document.querySelectorAll('#m-efforts input')].find(input => input.value === 'max');
        maxBox.checked = true; $('#m-efforts').fire('change');
        const saved = await submitEditor(null);
        return {{before, saved, posted: configPosts[0]?.models['eff2/model']}};
    """,
        via="provider",
    )
    assert saved_set["before"] == [
        ["low", True],
        ["high", False],
        ["max", False],
        ["minimal", True],
    ]
    assert saved_set["saved"]
    assert saved_set["posted"] == {
        "provider": "alpha",
        "input": 0.1,
        "cache": 0.01,
        "output": 0.2,
        "reasoningEfforts": ["low", "max", "minimal"],
        "contextTokens": 272000,
    }
    assert "reasoningEffort" not in saved_set["posted"]


def test_dirty_status_tracks_editor_and_confirmed_reload_resets_its_baseline(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10); const initial = $('#save-status').textContent;
        openNewConnection(); $('#pv-base-url').value = 'https://draft.invalid/v1'; $('#pv-base-url').fire('input');
        const dirty = $('#save-status').textContent;
        globalThis.confirm = () => false; const canceled = await reloadConfig(); const retained = $('#pv-base-url').value;
        globalThis.confirm = () => true; const reloaded = await reloadConfig();
        return {{initial, dirty, canceled, retained, reloaded, clean: editorIsDirty(), after: $('#save-status').textContent}};
    """,
        via="provider",
    )
    assert out == {
        "initial": "",
        "dirty": "Chưa lưu thay đổi",
        "canceled": False,
        "retained": "https://draft.invalid/v1",
        "reloaded": True,
        "clean": False,
        "after": "",
    }


def test_switching_existing_connections_clears_raw_key_and_preserves_canceled_draft(
    node: str,
) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        $('#pv-key').value = 'mock-alpha';
        globalThis.confirm = () => false;
        const canceled = openExistingConnection('beta');
        const retained = $('#pv-key').value;
        globalThis.confirm = () => true;
        const switched = openExistingConnection('beta');
        return {{canceled, retained, switched, key: $('#pv-key').value, keyNote: $('#pv-key-note').textContent,
                keyPlaceholder: $('#pv-key').placeholder, id: $('#pv-id').value,
                url: $('#pv-base-url').value, connection: state.editingProvider}};
    """,
        via="provider",
    )
    assert out == {
        "canceled": False,
        "retained": "mock-alpha",
        "switched": True,
        "key": "",
        "keyNote": "Đã lưu key",
        "keyPlaceholder": "Để trống để giữ key",
        "id": "beta",
        "url": "https://beta.invalid/v1",
        "connection": "beta",
    }


def test_model_selection_is_idempotent_and_prompts_once_for_changed_model(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["new/model", "vendor/model-b"])}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); await verifyQuick();
        chooseModel('new/model'); $('#m-in').value = '7'; $('#m-cache').value = '0.7'; $('#m-out').value = '9';
        let same = 0; globalThis.confirm = () => {{ same++; return true; }};
        chooseModel('new/model'); const sameDraft = [$('#m-in').value, $('#m-cache').value, $('#m-out').value];
        let changed = 0; globalThis.confirm = () => {{ changed++; return true; }};
        chooseModel('vendor/model-b');
        return {{same, sameDraft, changed, model: selectedModelId(), prices: [$('#m-in').value, $('#m-cache').value, $('#m-out').value]}};
    """,
        via="provider",
    )
    assert out == {
        "same": 0,
        "sameDraft": ["7", "0.7", "9"],
        "changed": 1,
        "model": "vendor/model-b",
        "prices": ["", "", ""],
    }


def test_model_collision_requires_owner_connection_and_preserves_metadata(node: str) -> None:
    existing = {
        "shared/model": {
            "provider": "beta",
            "baseUrl": "https://legacy.invalid/v1",
            "input": 0.2,
            "cache": 0.02,
            "output": 0.8,
            "reasoningEfforts": ["low", "high"],
            "contextTokens": 32000,
        }
    }
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(existing), models=["shared/model"])}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); await verifyQuick();
        const collision = chooseModel('shared/model');
        const disabledOwner = modelProviderId(state.values, 'shared/model');
        openExistingConnection('beta'); await verifyQuick(); chooseModel('shared/model');
        const before = {{prices: [$('#m-in').value, $('#m-cache').value, $('#m-out').value], warning: $('#legacy-url-warning').textContent}};
        return {{collision, disabledOwner, before, selected: selectedModelId(), context: $('#m-context').value}};
    """,
        via="provider",
    )
    assert out["collision"] is False and out["disabledOwner"] == "beta"
    assert out["before"] == {
        "prices": ["0.2", "0.02", "0.8"],
        "warning": "Model này đang giữ URL riêng https://legacy.invalid/v1; khi lưu sẽ không bị thay đổi.",
    }
    assert out["selected"] == "shared/model" and out["context"] == "32000"


def test_primary_save_requires_a_model_choice(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        const result = await submitEditor(null);
        return {{result, posts: configPosts.length, status: $('#editor-status').textContent}};
    """,
        via="provider",
    )
    assert out["result"] is False and out["posts"] == 0
    assert "Chọn model" in out["status"]


def test_cross_connection_save_is_blocked_not_transferred(node: str) -> None:
    existing = {
        "owned-beta": {
            "provider": "beta",
            "baseUrl": "https://legacy.invalid/v1",
            "input": 0.2,
            "cache": 0.02,
            "output": 0.4,
            "reasoningEfforts": ["low", "high"],
            "contextTokens": 64000,
            "loopMax": 50,
            "hotTailKB": 8,
        }
    }
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(existing))}
        await __controller.ready; await tick(10);
        openExistingConnection('beta'); chooseModel('owned-beta');
        const saved = await submitEditor(null);
        const raced = (() => {{
            serverConfig.values.models['owned-beta'].provider = 'alpha';
            return submitEditor(null);
        }})();
        const racedResult = await raced;
        return {{saved, posted: configPosts[0]?.models['owned-beta'], defaultModel: configPosts[0]?.defaultModel,
                defaultProvider: configPosts[0]?.defaultProvider, posts: configPosts.length,
                racedResult, status: $('#editor-status').textContent}};
    """,
        via="provider",
    )
    assert out["saved"]
    assert out["posted"] == {
        "provider": "beta",
        "baseUrl": "https://legacy.invalid/v1",
        "input": 0.2,
        "cache": 0.02,
        "output": 0.4,
        "reasoningEfforts": ["low", "high"],
        "contextTokens": 64000,
        "loopMax": 50,
        "hotTailKB": 8,
    }
    assert out["defaultModel"] == "global-only" and out["defaultProvider"] == "alpha"
    assert out["racedResult"] is False and out["posts"] == 1
    assert "đã thuộc kết nối" in out["status"] and "alpha" in out["status"]


def test_duplicate_provider_from_fresh_snapshot_and_prepost_read_failure_do_not_post(
    node: str,
) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["manual/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = 'raced'; $('#pv-base-url').value = 'https://raced.invalid/v1'; $('#pv-key').value = 'mock-raced'; await verifyQuick(); chooseModel('manual/model');
        serverConfig.values.providers.raced = {{baseUrl:'https://external.invalid/v1',apiKey:'',reasoningEffort:'high'}};
        const duplicate = await submitEditor(null);
        const duplicatePosts = configPosts.length;
        const duplicateStatus = $('#editor-status').textContent;
        delete serverConfig.values.providers.raced;
        const oldFetch = globalThis.fetch;
        let failedFresh = false;
        installFetch((url, opts) => {{ if (url === '/api/config' && opts.method !== 'POST' && !failedFresh) {{ failedFresh=true; return new Error('fresh read unavailable'); }} return oldFetch(url,opts); }});
        const readFailure = await submitEditor(null);
        return {{duplicate, duplicatePosts, duplicateStatus,
                readFailure, totalPosts: configPosts.length, key: $('#pv-key').value}};
    """,
        via="provider",
    )
    assert out["duplicate"] is False and out["duplicatePosts"] == 0
    assert "đã có" in out["duplicateStatus"]
    assert out["readFailure"] is False and out["totalPosts"] == 0 and out["key"] == "mock-raced"


def test_a_saved_key_goes_to_a_new_address_only_with_the_vault_password(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["owned-alpha"])}
        await __controller.ready; await tick(10);
        const field = () => !$('#pv-pass-field').hidden;
        const type = (id, value) => {{ $(id).value = value; $(id).dispatchEvent(new Event('input')); }};
        fillConnection('alpha'); renderAll(); chooseModel('owned-alpha');
        const seen = [field()];
        type('#pv-base-url', 'https://ALPHA.invalid/v1/'); seen.push(field());
        type('#pv-base-url', 'https://other.invalid/v1'); seen.push(field());
        type('#pv-key', 'mock-new'); seen.push(field());
        type('#pv-key', ''); seen.push(field());
        const noPassword = [await verifyQuick(), await submitEditor(null), verifyPosts.length, configPosts.length, $('#editor-status').textContent];
        type('#pv-pass', 'mock-pass');
        const asked = await verifyQuick(); chooseModel('owned-alpha'); const saved = await submitEditor(null);
        const after = [field(), $('#pv-pass').value, JSON.stringify(state).includes('mock-pass')];
        type('#pv-base-url', 'https://third.invalid/v1'); type('#pv-pass', 'mock-pass'); type('#pv-key', 'mock-new'); await verifyQuick();
        return {{seen, noPassword, asked, saved, after, verify: verifyPosts, posts: configPosts.map(post => [post.passphrase ?? null, post.providers.alpha.baseUrl])}};
    """,
        via="provider",
    )
    assert out["seen"] == [False, False, True, False, True]
    assert out["noPassword"][:4] == [False, False, 0, 0] and "mật khẩu két" in out["noPassword"][4]
    assert out["asked"] is True and out["saved"] is True
    assert out["verify"][0]["passphrase"] == "mock-pass" and out["posts"] == [["mock-pass", "https://other.invalid/v1"]]
    assert out["after"] == [False, "", False]
    assert "passphrase" not in out["verify"][1] and out["verify"][1]["apiKey"] == "mock-new"


def test_an_address_changed_outside_the_page_asks_for_the_vault_password(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config() | {"movedAddresses": ["alpha"]}, models=["owned-alpha"])}
        await __controller.ready; await tick(10);
        const type = (id, value) => {{ $(id).value = value; $(id).dispatchEvent(new Event('input')); }};
        fillConnection('beta'); renderAll();
        const elsewhere = [!$('#pv-pass-field').hidden, askPassphrase().fieldId, askPassphrase().message];
        fillConnection('alpha'); renderAll();
        const shown = [!$('#pv-pass-field').hidden, $('#editor-status').textContent, $('#save-use').disabled];
        type('#pv-pass', 'mock-pass');
        syncDirtyStatus(); const ready = $('#save-use').disabled;
        serverConfig = {{...serverConfig, movedAddresses: []}};
        const saved = await submitEditor(null);
        return {{elsewhere, shown, ready, saved, posts: configPosts.map(post => post.passphrase ?? null),
                 after: [!$('#pv-pass-field').hidden, $('#pv-pass').value, $('#save-use').disabled]}};
    """,
        via="provider",
    )
    assert out["elsewhere"][:2] == [False, "#connection-tabs"] and "alpha" in out["elsewhere"][2]
    assert out["shown"][0] is True and "alpha" in out["shown"][1] and out["shown"][2] is True
    assert out["ready"] is False and out["saved"] is True and out["posts"] == ["mock-pass"]
    assert out["after"] == [False, "", True]


def test_a_refusal_of_the_server_opens_the_password_field(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["owned-alpha"])}
        await __controller.ready; await tick(10);
        const open = window.fetch;
        window.fetch = globalThis.fetch = async (url, opts = {{}}) => {{
            if (opts.method !== 'POST') return open(url, opts);
            const data = {{code: 'address_needs_passphrase', error: 'x'}};
            return {{ok: false, status: 422, json: async () => data, text: async () => JSON.stringify(data)}};
        }};
        fillConnection('alpha'); renderAll(); chooseModel('owned-alpha');
        state.movedAddresses = ['alpha'];
        $('#m-context').value = '64000'; syncDirtyStatus();
        const saved = await submitEditor(null);
        return {{saved, field: !$('#pv-pass-field').hidden, text: $('#editor-status').textContent, invalid: $('#pv-pass').getAttribute('aria-invalid')}};
    """,
        via="provider",
    )
    assert out["saved"] is False and out["field"] is True and out["invalid"] == "true"
    assert "alpha" in out["text"] and "mật khẩu két" in out["text"]


def test_post_failure_preserves_draft_and_post_success_refresh_failure_is_committed(
    node: str,
) -> None:
    failure = _run(
        node,
        f"""
        {_mock_fetch(_config(), fail_config_post=True, models=["model/fail"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = 'fail'; $('#pv-base-url').value = 'https://fail.invalid/v1'; $('#pv-key').value = 'mock-fail'; await verifyQuick(); chooseModel('model/fail');
        const before = JSON.stringify(state.values); const result = await submitEditor(null);
        return {{result, key: $('#pv-key').value, same: JSON.stringify(state.values) === before,
                posts: configPosts.length, events: configSavedEvents.length, message: $('#editor-status').textContent}};
    """,
        via="provider",
    )
    assert failure["result"] is False and failure["key"] == "mock-fail" and failure["same"]
    assert failure["posts"] == 1 and failure["events"] == 0 and "HTTP 500" in failure["message"]
    committed = _run(
        node,
        f"""
        {_mock_fetch(_config(), fail_config_refresh=True, post_ready=False, models=["model/saved"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = 'saved'; $('#pv-base-url').value = 'https://saved.invalid/v1'; $('#pv-key').value = 'mock-secret'; await verifyQuick(); chooseModel('model/saved');
        const result = await submitEditor(null);
        return {{result, posts: configPosts.length, events: configSavedEvents, input: $('#pv-key').value,
                canonical: JSON.stringify(state.values), status: $('#editor-status').textContent, save: $('#save-status').textContent}};
    """,
        via="provider",
    )
    assert committed["result"] and committed["posts"] == 1 and committed["input"] == ""
    assert committed["events"] == [{"type": "thyca:config-saved", "detail": None}]
    assert (
        "mock-secret" not in committed["canonical"] and "Đã lưu thành công" in committed["status"]
    )
    assert "Cấu hình chưa sẵn sàng" in committed["status"] and committed["save"] == "Đã lưu"


def test_proto_names_are_safe_and_save_leaves_default_untouched(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["__proto__", "constructor"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value = '__proto__'; $('#pv-base-url').value = 'https://proto.invalid/v1'; $('#pv-key').value = 'mock-proto';
        await verifyQuick(); chooseModel('__proto__');
        const saved = await submitEditor(null);
        openNewConnection(); $('#pv-id').value = 'constructor'; $('#pv-base-url').value = 'https://constructor.invalid/v1'; $('#pv-key').value = 'mock-constructor';
        await verifyQuick(); chooseModel('constructor');
        const constructorSaved = await submitEditor(null);
        return {{saved, constructorSaved, hasProvider: Object.hasOwn(configPosts[0].providers, '__proto__'),
                hasModel: Object.hasOwn(configPosts[0].models, '__proto__'), defaultModel: configPosts[0].defaultModel,
                defaultProvider: configPosts[0].defaultProvider, ownMeta: Object.hasOwn(state.meta.providers,'__proto__'),
                stored: state.meta.providers['__proto__'], constructorProvider: Object.hasOwn(configPosts[1].providers,'constructor'),
                constructorModel: Object.hasOwn(configPosts[1].models,'constructor'), events: configSavedEvents.length}};
    """,
        via="provider",
    )
    assert out == {
        "saved": True,
        "constructorSaved": True,
        "hasProvider": True,
        "hasModel": True,
        "defaultModel": "global-only",
        "defaultProvider": "alpha",
        "ownMeta": True,
        "stored": True,
        "constructorProvider": True,
        "constructorModel": True,
        "events": 2,
    }


def test_model_prices_validate_all_or_none_and_unknown_config_survives_save(node: str) -> None:
    config = _config(
        {
            "existing/model": {
                "provider": "alpha",
                "baseUrl": "https://legacy.invalid/v1",
                "input": 0.2,
                "cache": 0.02,
                "output": 0.4,
                "reasoningEfforts": ["low", "high"],
            }
        }
    )
    out = _run(
        node,
        f"""
        {_mock_fetch(config)}
        await __controller.ready; await tick(10);
        chooseModel('existing/model'); $('#m-in').value='0.3'; $('#m-cache').value='0.03'; $('#m-out').value='0.6';
        const before = JSON.stringify(state.values);
        const result = await submitEditor(null);
        return {{result, posted: configPosts[0], before, warning: $('#legacy-url-warning').textContent}};
    """,
        via="provider",
    )
    assert out["result"]
    posted = out["posted"]
    assert posted["models"]["existing/model"]["provider"] == "alpha"
    assert posted["models"]["existing/model"]["baseUrl"] == "https://legacy.invalid/v1"
    assert posted["models"]["existing/model"]["reasoningEfforts"] == ["low", "high"]
    assert (
        posted["models"]["existing/model"]["input"] == 0.3
        and posted["pricing"]["unowned/model"] == config["values"]["pricing"]["unowned/model"]
    )
    assert "URL riêng" in out["warning"]
    invalid = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["partial/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='partial'; $('#pv-base-url').value='https://p.invalid/v1'; $('#pv-key').value='mock-partial';
        await verifyQuick(); chooseModel('partial/model');
        $('#m-in').value='1'; const result=await submitEditor(null);
        return {{result, posts:configPosts.length, invalid:$('#m-cache').getAttribute('aria-invalid'), status:$('#editor-status').textContent}};
    """,
        via="provider",
    )
    assert invalid["result"] is False and invalid["posts"] == 0 and invalid["invalid"] == "true"
    assert "Điền đủ cả ba" in invalid["status"]


def test_async_config_commits_and_provider_delete_guard(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        await commitValues(fresh=>{{const values=JSON.parse(JSON.stringify(fresh.values)); values.defaultModel='owned-beta'; return values;}},{{note:'saved'}});
        const guarded=await deleteProvider();
        return {{guarded, providers:Object.keys(state.values.providers)}};
    """,
        via="provider",
    )
    assert out == {"guarded": False, "providers": ["alpha", "beta"]}


def test_cancel_reload_and_busy_save_preserve_single_editor_draft(node: str) -> None:
    out = _run(
        node,
        f"""
        let release;
        {_mock_fetch(_config(), models=["draft/model"])}
        const originalFetch=globalThis.fetch;
        installFetch((url,opts)=>url==='/api/config'&&opts.method==='POST'?new Promise(resolve=>{{configPosts.push(JSON.parse(opts.body)); release=()=>{{serverConfig.values=JSON.parse(opts.body); resolve({{ready:true}});}};}}):originalFetch(url,opts));
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='draft'; $('#pv-base-url').value='https://draft.invalid/v1'; $('#pv-key').value='mock-draft';
        globalThis.confirm=()=>false; const reload=await reloadConfig(); const retained=$('#pv-key').value;
        await verifyQuick(); chooseModel('draft/model');
        const first=submitEditor(null); await tick(); const duplicate=await submitEditor(null);
        const busyReload=await reloadConfig(); release(); await first;
        return {{reload,retained,duplicate,busyReload,posts:configPosts.length,keyAfter:$('#pv-key').value,saving:state.saving}};
    """,
        via="provider",
    )
    assert out == {
        "reload": False,
        "retained": "mock-draft",
        "duplicate": False,
        "busyReload": False,
        "posts": 1,
        "keyAfter": "",
        "saving": False,
    }


def test_typed_key_never_enters_location_history_or_storage(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["new/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='secret'; $('#pv-base-url').value='https://secret.invalid/v1'; $('#pv-key').value='mock-never-log';
        const promise=verifyQuick(); await promise;
        return {{verifyPosts, href:location.href, history:history.state, localStorage:JSON.stringify(localStorage.entries()), eventPayloads:configSavedEvents,
                markup:ctx.root.innerHTML.includes('mock-never-log')}};
    """,
        via="provider",
    )
    assert out["verifyPosts"][0]["apiKey"] == "mock-never-log"
    assert "mock-never-log" not in out["href"] and "mock-never-log" not in json.dumps(
        out["history"]
    )
    assert "mock-never-log" not in out["localStorage"] and out["eventPayloads"] == []
    assert out["markup"] is False


def test_provider_styles_are_scoped_to_provider_shell() -> None:
    css = re.sub(r"/\*.*?\*/", "", PROVIDER_CSS.read_text(encoding="utf-8"), flags=re.DOTALL)
    selectors = [
        part.strip()
        for part in re.findall(r"([^{}]+)\{", css)
        if not part.strip().startswith(("@media", "@container"))
    ]
    assert selectors and all(
        all(selector.strip().startswith(".provider-shell") for selector in group.split(","))
        for group in selectors
    )


def test_saved_model_list_filtered_by_connection_with_default_badge(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        const alphaRows = [...document.querySelectorAll('#saved-model-rows .saved-model-name')].map(row => row.textContent);
        const alphaNote = document.querySelector('#saved-models-note').textContent;
        const alphaButtons = [...document.querySelectorAll('#saved-model-rows button')].map(button => [button.textContent, button.dataset.action, button.dataset.model, button.disabled]);
        openExistingConnection('beta');
        const betaRows = [...document.querySelectorAll('#saved-model-rows .saved-model-name')].map(row => row.textContent);
        return {{alphaRows, alphaNote, alphaButtons, betaRows}};
    """,
        via="provider",
    )
    assert out["alphaRows"] == ["owned-alpha"]
    assert "alpha" in out["alphaNote"]
    assert out["alphaButtons"] == [
        ["Đặt mặc định", "default", "owned-alpha", False],
        ["Sửa", "edit", "owned-alpha", False],
        ["Xóa", "delete", "owned-alpha", False],
    ]
    assert out["betaRows"] == ["owned-beta"]


def test_saved_model_edit_loads_draft(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        const edit = [...document.querySelectorAll('#saved-model-rows button')].find(button => button.dataset.action === 'edit');
        edit.click();
        return {{selected: selectedModelId(), picker: $('#m-picker').value, context: $('#m-context').value}};
    """,
        via="provider",
    )
    assert out == {"selected": "owned-alpha", "picker": "model:owned-alpha", "context": "272000"}


def test_set_default_posts_only_the_default_change(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('owned-alpha');
        const cleanAfterInspect = !editorIsDirty();
        $('#m-in').value = '9'; $('#m-in').fire('input');
        const dirtyBlocked = await setDefaultModel('owned-alpha');
        const dirtyStatus = $('#editor-status').textContent;
        cancelEditor();
        const setDefault = await setDefaultModel('owned-alpha');
        chooseModel('owned-alpha');
        $('#m-in').value = '0.15'; $('#m-in').fire('input');
        await submitEditor(null);
        const defaultSaveNote = $('#editor-status').textContent;
        return {{cleanAfterInspect, dirtyBlocked, dirtyStatus, setDefault, posts: configPosts.length,
                posted: configPosts[0], events: configSavedEvents,
                defaultLine: $('#current-default').textContent, defaultSaveNote}};
    """,
        via="provider",
    )
    assert out["cleanAfterInspect"] is True
    assert out["dirtyBlocked"] is False
    assert "Lưu hoặc hủy" in out["dirtyStatus"]
    assert out["setDefault"] and out["posts"] == 2
    assert out["posted"]["defaultModel"] == "owned-alpha"
    assert out["posted"]["defaultProvider"] == "alpha"
    assert out["posted"]["models"]["owned-alpha"] == {
        "provider": "alpha",
        "input": 0.1,
        "cache": 0.01,
        "output": 0.2,
    }
    assert out["posted"]["models"]["owned-beta"]["provider"] == "beta"
    assert out["events"] == [
        {"type": "thyca:config-saved", "detail": None},
        {"type": "thyca:config-saved", "detail": None},
    ]
    assert out["defaultLine"] == "Hiện tại: owned-alpha · alpha"
    assert out["defaultSaveNote"] == "Đã lưu owned-alpha."


def test_set_default_rechecks_fresh_state_and_skips_gone_models(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('owned-alpha'); cancelEditor();
        // The mock shares object identity with client state: break the
        // alias first so only the fresh server snapshot loses the model.
        state.values = JSON.parse(JSON.stringify(state.values));
        delete serverConfig.values.models['owned-alpha'];
        const setDefault = await setDefaultModel('owned-alpha');
        return {{setDefault, posts: configPosts.length,
                status: $('#editor-status').textContent, invalid: $('#m-picker').getAttribute('aria-invalid')}};
    """,
        via="provider",
    )
    assert out["setDefault"] is False and out["posts"] == 0
    assert "không còn được lưu" in out["status"]
    assert out["invalid"] == "true"


def test_delete_saved_model_blocked_for_default_and_reports_referenced_bots(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('beta');
        await setDefaultModel('owned-beta');
        openExistingConnection('beta');
        const defRow = [...document.querySelectorAll('#saved-model-rows .saved-model-row')].find(row => row.textContent.includes('owned-beta'));
        const badge = defRow.textContent.includes('Mặc định');
        const deleteDisabled = [...defRow.querySelectorAll('button')].find(button => button.dataset.action === 'delete').disabled;
        const blocked = await deleteSavedModel('owned-beta');
        const blockedStatus = $('#editor-status').textContent;
        openExistingConnection('alpha');
        const oldFetch = globalThis.fetch;
        installFetch((url, opts) => {{
            if (url === '/api/config' && opts.method === 'POST') {{
                const conflict = new Error('không thể xóa model đang được bot sử dụng: owned-alpha (bot: coder, designer)');
                conflict.status = 409;
                conflict.data = {{ code: 'model_in_use', referencedBy: {{ 'owned-alpha': ['coder', 'designer'] }} }};
                return conflict;
            }}
            return oldFetch(url, opts);
        }});
        const conflicted = await deleteSavedModel('owned-alpha');
        return {{badge, deleteDisabled, blocked, blockedStatus, conflicted,
                status: $('#editor-status').textContent, kept: Object.keys(state.values.models),
                posts: configPosts.length, gets: configGets}};
    """,
        via="provider",
    )
    assert out["badge"] is True and out["deleteDisabled"] is True
    assert out["blocked"] is False
    assert "model mặc định" in out["blockedStatus"]
    assert out["conflicted"] is False
    assert "coder" in out["status"] and "designer" in out["status"]
    assert "owned-alpha" in out["kept"] and out["posts"] == 1
    assert out["gets"] == 4


def test_stale_snapshot_save_conflicts_without_dropping_draft(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["fresh/model"])}
        await __controller.ready; await tick(10);
        openNewConnection(); $('#pv-id').value='fresh'; $('#pv-base-url').value='https://fresh.invalid/v1'; $('#pv-key').value='mock-fresh-key';
        await verifyQuick(); chooseModel('fresh/model');
        $('#m-in').value = '0.5'; $('#m-cache').value = '0.05'; $('#m-out').value = '1.25';
        const oldFetch = globalThis.fetch;
        installFetch((url, opts) => {{
            if (url === '/api/config' && opts.method === 'POST') {{
                const conflict = new Error('cấu hình đã thay đổi ở nơi khác; tải lại rồi thử lại');
                conflict.status = 409;
                conflict.data = {{ code: 'config_changed' }};
                return conflict;
            }}
            return oldFetch(url, opts);
        }});
        const saved = await submitEditor(null);
        return {{saved, posts: configPosts.length, status: $('#editor-status').textContent,
                saveStatus: $('#save-status').textContent, key: $('#pv-key').value,
                prices: [$('#m-in').value, $('#m-cache').value, $('#m-out').value],
                model: selectedModelId(), events: configSavedEvents.length, gets: configGets}};
    """,
        via="provider",
    )
    assert out["saved"] is False and out["posts"] == 0
    assert "thay đổi ở nơi khác" in out["status"]
    assert out["saveStatus"] == "Chưa lưu thay đổi"
    assert out["key"] == "mock-fresh-key" and out["prices"] == ["0.5", "0.05", "1.25"]
    assert out["model"] == "fresh/model" and out["events"] == 0
    assert out["gets"] == 3


def test_delete_saved_model_blocked_while_editor_dirty(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('owned-alpha');
        $('#m-in').value = '9'; $('#m-in').fire('input');
        const blocked = await deleteSavedModel('owned-beta');
        const edited = await deleteSavedModel('owned-alpha');
        return {{blocked, edited, posts: configPosts.length,
                status: $('#editor-status').textContent, draft: $('#m-in').value}};
    """,
        via="provider",
    )
    assert out["blocked"] is False and out["edited"] is False
    assert out["posts"] == 0
    assert "Lưu hoặc hủy" in out["status"]
    assert out["draft"] == "9"


def test_connection_tabs_switch_and_highlight_active_and_new(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        const initialIdHidden = $('#pv-id-field').hidden;
        const initialTabs = [...document.querySelectorAll('#connection-tabs .conn-tab')].map(btn => [btn.dataset.provider, btn.dataset.active, btn.querySelectorAll('.conn-tab-dot').length > 0]);
        const betaTab = [...document.querySelectorAll('#connection-tabs .conn-tab')].find(btn => btn.dataset.provider === 'beta');
        betaTab.click();
        const afterBeta = {{editing: state.editingProvider, url: $('#pv-base-url').value, idHidden: $('#pv-id-field').hidden,
                          tabs: [...document.querySelectorAll('#connection-tabs .conn-tab')].map(btn => [btn.dataset.provider, btn.getAttribute('aria-selected')]),
                          newSel: $('#new-connection').getAttribute('aria-selected')}};
        $('#new-connection').click();
        const afterNew = {{editing: state.editingProvider, url: $('#pv-base-url').value, idHidden: $('#pv-id-field').hidden,
                         newActive: $('#new-connection').dataset.active,
                         tabs: [...document.querySelectorAll('#connection-tabs .conn-tab')].map(btn => [btn.dataset.provider, btn.dataset.active])}};
        return {{initialIdHidden, initialTabs, afterBeta, afterNew}};
    """,
        via="provider",
    )
    assert out["initialIdHidden"] is True
    assert out["initialTabs"] == [["alpha", "true", True], ["beta", "false", False]]
    assert out["afterBeta"] == {
        "editing": "beta",
        "url": "https://beta.invalid/v1",
        "idHidden": True,
        "tabs": [["alpha", "false"], ["beta", "true"]],
        "newSel": "false",
    }
    assert out["afterNew"] == {
        "editing": "",
        "url": "",
        "idHidden": False,
        "newActive": "true",
        "tabs": [["alpha", "false"], ["beta", "false"]],
    }


def test_existing_connection_edits_save_without_requiring_model_choice(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        $('#pv-base-url').value = 'https://alpha-v2.invalid/v1';
        $('#pv-key').value = 'new-alpha-key';
        $('#pv-api').value = 'openai_responses';
        $('#pv-api').fire('change');
        const saved = await submitEditor(null);
        return {{saved, posts: configPosts.length, posted: configPosts[0], status: $('#editor-status').textContent, selected: selectedModelId()}};
    """,
        via="provider",
    )
    assert out["saved"] is True and out["posts"] == 1
    assert out["posted"]["providers"]["alpha"]["baseUrl"] == "https://alpha-v2.invalid/v1"
    assert out["posted"]["providers"]["alpha"]["api"] == "openai_responses"
    assert out["posted"]["providers"]["alpha"]["apiKey"] == "new-alpha-key"
    assert out["posted"]["models"] == _config()["values"]["models"]
    assert "alpha" in out["status"] and out["selected"] == ""


def test_official_vendor_presets_and_custom_api_options(node: str) -> None:
    cfg = _config()
    cfg["values"]["providers"]["openai-official"] = {
        "baseUrl": "https://api.openai.com/v1",
        "api": "openai_responses",
        "apiKey": "",
        "reasoningEffort": "high",
    }
    cfg["values"]["providers"]["google-official"] = {
        "baseUrl": "https://generativelanguage.googleapis.com/v1beta",
        "api": "google_gemini",
        "apiKey": "",
        "reasoningEffort": "high",
    }
    cfg["values"]["providers"]["anthropic-official"] = {
        "baseUrl": "https://api.anthropic.com/v1",
        "api": "anthropic_messages",
        "apiKey": "",
        "reasoningEffort": "high",
    }
    cfg["meta"]["providers"].update(
        {"openai-official": True, "google-official": True, "anthropic-official": True}
    )
    out = _run(
        node,
        f"""
        {_mock_fetch(cfg, models=["gemini-2.5-flash"])}
        await __controller.ready; await tick(10);
        const markup = ctx.root.innerHTML;
        openExistingConnection('openai-official');
        const selOpenAI = $('#pv-api').value;
        openExistingConnection('google-official');
        const selGoogle = $('#pv-api').value;
        openExistingConnection('anthropic-official');
        const selAnthropic = $('#pv-api').value;
        openExistingConnection('beta');
        const selCustomResp = $('#pv-api').value;
        openNewConnection();
        $('#pv-id').value = 'my-google';
        $('#pv-api').value = 'google_gemini';
        $('#pv-api').fire('change');
        const googleUrl = $('#pv-base-url').value;
        $('#pv-api').value = 'anthropic_messages';
        $('#pv-api').fire('change');
        const anthropicUrl = $('#pv-base-url').value;
        $('#pv-api').value = 'openai';
        $('#pv-api').fire('change');
        const openaiUrl = $('#pv-base-url').value;
        $('#pv-api').value = 'openai_chat';
        $('#pv-api').fire('change');
        const clearedCustomUrl = $('#pv-base-url').value;
        $('#pv-api').value = 'google_gemini';
        $('#pv-api').fire('change');
        $('#pv-key').value = 'mock-google-key';
        await verifyQuick();
        chooseModel('gemini-2.5-flash');
        const saved = await submitEditor(null);
        return {{
            hasGroups: markup.includes('label="Chính hãng"') && markup.includes('label="Custom API"'),
            selOpenAI, selGoogle, selAnthropic, selCustomResp,
            googleUrl, anthropicUrl, openaiUrl, clearedCustomUrl,
            verifyPosts, saved,
            postedProvider: configPosts[0]?.providers?.['my-google'],
        }};
    """,
        via="provider",
    )
    assert out["hasGroups"] is True
    assert out["selOpenAI"] == "openai"
    assert out["selGoogle"] == "google_gemini"
    assert out["selAnthropic"] == "anthropic_messages"
    assert out["selCustomResp"] == "openai_responses"
    assert out["googleUrl"] == "https://generativelanguage.googleapis.com/v1beta"
    assert out["anthropicUrl"] == "https://api.anthropic.com/v1"
    assert out["openaiUrl"] == "https://api.openai.com/v1"
    assert out["clearedCustomUrl"] == ""
    assert out["verifyPosts"] == [
        {
            "baseUrl": "https://generativelanguage.googleapis.com/v1beta",
            "api": "google_gemini",
            "apiKey": "mock-google-key",
        }
    ]
    assert out["saved"] is True
    assert out["postedProvider"]["api"] == "google_gemini"
    assert out["postedProvider"]["baseUrl"] == "https://generativelanguage.googleapis.com/v1beta"


def test_advanced_panel_defaults_collapsed_and_auto_opens_on_validation_error(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config())}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        const editBtn = [...document.querySelectorAll('#saved-model-rows button')].find(btn => btn.dataset.action === 'edit');
        editBtn.click();
        const editingRow = document.querySelector('#saved-model-rows .saved-model-row').dataset.editing;
        const editingBadge = document.querySelector('#saved-model-rows .saved-model-row[data-editing="true"] .tag')?.textContent || '';
        const modeTag = [$('#model-editor-mode').hidden, $('#model-editor-mode').textContent];
        const noSummaryMarkup = !ctx.root.innerHTML.includes('model-advanced-summary');
        const closedBefore = $('#model-advanced').open;
        $('#m-in').value = '1.5';
        $('#m-cache').value = '';
        $('#connection-form').fire('input');
        const saved = await submitEditor(null);
        const openedAfterError = $('#model-advanced').open;
        const invalidCache = $('#m-cache').getAttribute('aria-invalid');
        globalThis.matchMedia = (q) => ({{ matches: q.includes('851px'), media: q, addEventListener() {{}}, removeEventListener() {{}}, addListener() {{}}, removeListener() {{}} }});
        initAdvancedState();
        const openDesktop = $('#model-advanced').open;
        globalThis.matchMedia = () => ({{ matches: false, media: '', addEventListener() {{}}, removeEventListener() {{}}, addListener() {{}}, removeListener() {{}} }});
        initAdvancedState();
        const openMobile = $('#model-advanced').open;
        cancelEditor();
        await verifyQuick();
        const pickerGroups = [...$('#m-picker').children].filter(el => el.tagName === 'OPTGROUP').map(el => el.label);
        chooseModel('vendor/model-a');
        const newModeTag = [$('#model-editor-mode').hidden, $('#model-editor-mode').textContent];
        const newSaveEnabled = !$('#save-use').disabled;
        return {{editingRow, editingBadge, modeTag, noSummaryMarkup, closedBefore, saved, openedAfterError, invalidCache, openDesktop, openMobile, pickerGroups, newModeTag, newSaveEnabled}};
    """,
        via="provider",
    )
    assert out["editingRow"] == "true"
    assert out["editingBadge"] == "Đang sửa"
    assert out["modeTag"] == [True, ""]
    assert out["noSummaryMarkup"] is True
    assert out["closedBefore"] is False
    assert (
        out["saved"] is False and out["openedAfterError"] is True and out["invalidCache"] == "true"
    )
    assert out["openDesktop"] is False and out["openMobile"] is False
    assert out["pickerGroups"] == ["Đã lưu", "Từ API"]
    assert out["newModeTag"] == [False, "Model mới"]
    assert out["newSaveEnabled"] is True


def test_saved_model_click_blocked_while_busy_and_provider_revert_clears_dirty(node: str) -> None:
    cfg = _config(
        {
            "owned-alpha-1": {"provider": "alpha", "input": 0.1, "cache": 0.01, "output": 0.2},
            "owned-alpha-2": {"provider": "alpha", "input": 0.2, "cache": 0.02, "output": 0.4},
        }
    )
    out = _run(
        node,
        f"""
        {_mock_fetch(cfg)}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        chooseModel('owned-alpha-1');
        $('#pv-base-url').value = 'https://changed.invalid/v1';
        $('#pv-base-url').fire('input');
        const dirtyAfterUrlEdit = editorIsDirty();
        chooseModel('owned-alpha-2');
        const stillDirtyWhileUrlEdited = editorIsDirty();
        $('#pv-base-url').value = 'https://alpha.invalid/v1';
        $('#pv-base-url').fire('input');
        const cleanAfterUrlRevert = !editorIsDirty() && $('#save-use').disabled && $('#cancel-editor').hidden;
        const firstInfo = document.querySelector('#saved-model-rows .saved-model-row[data-editing="false"] .saved-model-info');
        state.saving = true;
        firstInfo.click();
        const selectedWhileSaving = selectedModelId();
        const directBlocked = chooseModel('owned-alpha-1');
        state.saving = false;
        return {{
            dirtyAfterUrlEdit, stillDirtyWhileUrlEdited, cleanAfterUrlRevert,
            selectedWhileSaving, directBlocked,
        }};
    """,
        via="provider",
    )
    assert out == {
        "dirtyAfterUrlEdit": True,
        "stillDirtyWhileUrlEdited": True,
        "cleanAfterUrlRevert": True,
        "selectedWhileSaving": "owned-alpha-2",
        "directBlocked": False,
    }


@pytest.mark.skipif(
    not chromium_binary(),
    reason=chromium_skip_reason("Chromium/Chrome is required for the isolated Provider browser check"),
)
def test_provider_single_editor_journey_and_layout_at_desktop_and_mobile(tmp_path: Path) -> None:
    initial_script = r"""
(async()=>{const wait=async p=>{const end=Date.now()+15000;while(Date.now()<end){if(p())return;await new Promise(r=>setTimeout(r,25));}throw Error('timeout initial editor')};
const finish=v=>document.body.dataset.spaTestResult=JSON.stringify(v);try{
await wait(()=>window.ThycaRouter&&document.readyState==='complete'&&ThycaRouter.setupState()==='ready');await ThycaRouter.navigate('provider');await wait(()=>document.querySelector('#connection-form'));
await fetch('/api/test/reset');document.querySelector('#new-connection').click();
for(const [id,value] of [['#pv-id','browser-preview'],['#pv-base-url','http://127.0.0.1:1/v1'],['#pv-key','mock-browser-key']]){const el=document.querySelector(id);el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));}
const s=await fetch('/api/test/state').then(r=>r.json());finish({stage:'typed-before-load',form:!!document.querySelector('#connection-form'),name:document.querySelector('#pv-id').value,url:document.querySelector('#pv-base-url').value,posts:s.configPosts,tests:s.testPosts,verify:s.verifyPosts,oneCard:document.querySelectorAll('.connection-editor').length===1});
}catch(e){finish({error:String(e),stack:e.stack})}})();
"""
    selected_script = r"""
(async()=>{const wait=async p=>{const end=Date.now()+15000;while(Date.now()<end){if(p())return;await new Promise(r=>setTimeout(r,25));}throw Error('timeout model selection')};const finish=v=>document.body.dataset.spaTestResult=JSON.stringify(v);try{
await wait(()=>window.ThycaRouter&&document.readyState==='complete'&&ThycaRouter.setupState()==='ready');await ThycaRouter.navigate('provider');await wait(()=>document.querySelector('#connection-form'));await fetch('/api/test/reset');
document.querySelector('#new-connection').click();for(const [id,value] of [['#pv-id','browser-preview'],['#pv-base-url','http://127.0.0.1:1/v1'],['#pv-key','mock-browser-key']]){const el=document.querySelector(id);el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));}
document.querySelector('#v-submit').click();await wait(()=>document.querySelector('#m-picker option[data-model]'));
const picker=document.querySelector('#m-picker');const option=[...picker.options].find(item=>item.dataset.model===__MODEL_ID__);if(!option)throw Error('native option not found');picker.value=option.value;picker.dispatchEvent(new Event('change',{bubbles:true}));
for(const [id,value] of [['#m-in','0.5'],['#m-cache','0.05'],['#m-out','1.25']])document.querySelector(id).value=value;
const s=await fetch('/api/test/state').then(r=>r.json());const page=document.querySelector('.provider-shell'),scroll=page.querySelector('.page-scroll'),head=page.querySelector('.page-head'),editor=page.querySelector('.connection-editor');finish({stage:'loaded-selected-before-save',route:ThycaRouter.currentRoute(),root:location.pathname,selection:picker.value,model:document.querySelector('#m-picker').selectedOptions[0]?.dataset.model,prices:['#m-in','#m-cache','#m-out'].map(id=>document.querySelector(id).value),configPosts:s.configPosts,testPosts:s.testPosts,verifyPosts:s.verifyPosts,cardCount:page.querySelectorAll('.paper-card').length,overflow:[document.documentElement,document.body,page,scroll,page.querySelector('.page-inner')].some(el=>el.scrollWidth>el.clientWidth+1),headerGap:head.getBoundingClientRect().bottom<=editor.getBoundingClientRect().top+1,footerSave:!!document.querySelector('.editor-footer #save-use'),primaryVisible:(()=>{const el=document.querySelector('#save-use');el.scrollIntoView({block:'nearest'});const r=el.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()});
}catch(e){finish({error:String(e),stack:e.stack})}})();
"""
    save_script = r"""
(async()=>{const wait=async p=>{const end=Date.now()+15000;while(Date.now()<end){if(p())return;await new Promise(r=>setTimeout(r,25));}throw Error('timeout save')};const finish=v=>document.body.dataset.spaTestResult=JSON.stringify(v);try{
await wait(()=>window.ThycaRouter&&document.readyState==='complete'&&ThycaRouter.setupState()==='ready');await ThycaRouter.navigate('provider');await wait(()=>document.querySelector('#connection-form'));await fetch('/api/test/reset');
document.querySelector('#new-connection').click();for(const [id,value] of [['#pv-id','browser-preview'],['#pv-base-url','http://127.0.0.1:1/v1'],['#pv-key','mock-browser-key']]){const el=document.querySelector(id);el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));}
document.querySelector('#v-submit').click();await wait(()=>[...document.querySelector('#m-picker').options].some(item=>item.dataset.model===__MODEL_ID__));const picker=document.querySelector('#m-picker');const option=[...picker.options].find(item=>item.dataset.model===__MODEL_ID__);picker.value=option.value;picker.dispatchEvent(new Event('change',{bubbles:true}));
for(const [id,value] of [['#m-in','0.5'],['#m-cache','0.05'],['#m-out','1.25']])document.querySelector(id).value=value;
const before=await fetch('/api/test/state').then(r=>r.json());document.querySelector('#save-use').click();
const until=Date.now()+15000;let after;while(Date.now()<until){after=await fetch('/api/test/state').then(r=>r.json());if(after.configPosts.length)break;await new Promise(r=>setTimeout(r,25));}
if(!after?.configPosts.length)throw Error('no explicit save observed '+JSON.stringify({status:document.querySelector('#editor-status').textContent,picker:picker.value,selected:document.querySelector('#m-picker').selectedOptions[0]?.dataset.model,disabled:document.querySelector('#save-use').disabled,form:document.querySelector('#connection-form').checkValidity()}));
const savePost=after.configPosts[0];if(savePost.defaultModel==__MODEL_ID__)throw Error('save must not select the default');
const useBtn=document.querySelector('#saved-model-rows button[data-action="default"]');if(!useBtn)throw Error('no set-default action, rows='+document.querySelector('#saved-model-rows').textContent);useBtn.click();
const until2=Date.now()+15000;while(Date.now()<until2){after=await fetch('/api/test/state').then(r=>r.json());if(after.configPosts.length>=2)break;await new Promise(r=>setTimeout(r,25));}
if(after.configPosts.length<2)throw Error('no explicit set-default observed '+JSON.stringify({status:document.querySelector('#editor-status').textContent}));await wait(()=>document.querySelector('#current-default').textContent.includes(__MODEL_ID__));await wait(()=>document.querySelector('#pv-key-note').textContent.includes('Đã lưu key'));finish({route:ThycaRouter.currentRoute(),before,after,savePost,posted:after.configPosts[1],defaultLine:document.querySelector('#current-default').textContent,key:document.querySelector('#pv-key').value,saveStatus:document.querySelector('#save-status').textContent,tests:after.testPosts,noteShown:(note=>note.checkVisibility()&&note.textContent)(document.querySelector('#pv-key-note')),footerSave:!!document.querySelector('.editor-footer #save-use'),primaryVisible:(()=>{const el=document.querySelector('#save-use');el.scrollIntoView({block:'nearest'});const r=el.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()});
}catch(e){finish({error:String(e),stack:e.stack})}})();
"""
    long_model = "vendor/" + "long-model-name-" * 5 + "x"
    selected_script = selected_script.replace("__MODEL_ID__", json.dumps(long_model))
    save_script = save_script.replace("__MODEL_ID__", json.dumps(long_model))
    state = {
        "config": _config(),
        "api_requests": [],
        "verify_posts": [],
        "config_posts": [],
        "test_posts": [],
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:
            pass

        def json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            if path == "/api/test/reset":
                for key in ("api_requests", "verify_posts", "config_posts", "test_posts"):
                    state[key].clear()
                state["config"] = _config()
                self.json({"ok": True})
                return
            if path == "/api/test/state":
                self.json(
                    {
                        "verifyPosts": state["verify_posts"],
                        "configPosts": state["config_posts"],
                        "testPosts": state["test_posts"],
                    }
                )
                return
            if path.startswith("/api/"):
                state["api_requests"].append(("GET", path))
                if path == "/api/config":
                    payload = state["config"]
                elif path == "/api/config/status":
                    payload = {"ready": True}
                elif path == "/api/bots":
                    payload = {"bots": []}
                elif path == "/api/conversations":
                    payload = {"conversations": []}
                else:
                    payload = {}
                self.json(payload)
                return
            target = safe_file(WEBUI, path)
            if target is None:
                self.send_error(404)
                return
            body = target.read_bytes()
            if path == "/":
                scenario = urlsplit(self.path).query
                selected = (
                    selected_script
                    if "stage=selected" in scenario
                    else (save_script if "stage=save" in scenario else initial_script)
                )
                body = body.replace(
                    b"</head>",
                    b"<script>window.__providerErrors=[];window.addEventListener('error',e=>window.__providerErrors.push(String(e.message)));window.addEventListener('unhandledrejection',e=>window.__providerErrors.push(String(e.reason)))</script></head>",
                )
                body = body.replace(
                    b"</body>", b"<script>" + selected.encode() + b"</script></body>"
                )
            self.send_response(200)
            self.send_header("Content-Type", content_type(target))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            path = urlsplit(self.path).path
            body = json.loads(
                self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"
            )
            state["api_requests"].append(("POST", path))
            if path == "/api/onboarding/verify":
                state["verify_posts"].append(body)
                self.json({"models": [long_model, "vendor/model-b"]})
            elif path == "/api/config":
                state["config_posts"].append(body)
                clean = json.loads(json.dumps(body))
                providers = {}
                for pid, entry in clean.get("providers", {}).items():
                    providers[pid] = bool(entry.get("apiKey")) or state["config"].get(
                        "meta", {}
                    ).get("providers", {}).get(pid, False)
                    entry["apiKey"] = ""
                state["config"] = {
                    **state["config"],
                    "values": clean,
                    "meta": {"providers": providers},
                }
                self.json({"ready": True})
            elif path == "/api/providers/test":
                state["test_posts"].append(body)
                self.json({"error": "HTTP 402"}, 402)
            else:
                self.json({})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    browser = chromium_binary()
    assert browser is not None
    base = f"http://127.0.0.1:{server.server_port}/"
    results = {}
    try:
        initial = _cdp_browser_result(
            browser,
            base + "?stage=initial",
            1280,
            Path("/tmp/thyca-provider-single-editor-initial.png"),
            tmp_path / "provider-initial",
        )
        assert "error" not in initial, initial
        assert (
            initial["stage"] == "typed-before-load"
            and initial["oneCard"]
            and initial["posts"] == []
            and initial["tests"] == []
            and initial["verify"] == []
        )
        results["initial"] = initial
        selected = _cdp_browser_result(
            browser,
            base + "?stage=selected",
            1280,
            Path("/tmp/thyca-provider-single-editor-selected.png"),
            tmp_path / "provider-selected",
        )
        assert "error" not in selected, selected
        assert (
            selected["stage"] == "loaded-selected-before-save" and selected["model"] == long_model
        )
        assert selected["prices"] == ["0.5", "0.05", "1.25"]
        assert selected["cardCount"] == 1 and selected["configPosts"] == selected["testPosts"] == []
        assert selected["verifyPosts"] == [
            {"baseUrl": "http://127.0.0.1:1/v1", "api": "openai_chat", "apiKey": "mock-browser-key"}
        ]
        assert (
            not selected["overflow"]
            and selected["headerGap"]
            and selected["primaryVisible"]
            and selected["footerSave"]
        )
        results["selected"] = selected
        for width, name, mobile in (
            (1280, "desktop", False),
            (320, "320", True),
            (375, "375", True),
        ):
            saved = _cdp_browser_result(
                browser,
                base + "?stage=save",
                width,
                Path(f"/tmp/thyca-provider-single-editor-{name}.png"),
                tmp_path / f"provider-save-{name}",
                mobile=mobile,
            )
            assert "error" not in saved, saved
            assert saved["after"]["verifyPosts"] == [
                {"baseUrl": "http://127.0.0.1:1/v1", "api": "openai_chat", "apiKey": "mock-browser-key"}
            ]
            assert len(saved["after"]["configPosts"]) == 2 and saved["after"]["testPosts"] == []
            assert saved["savePost"]["defaultModel"] == "global-only"
            posted = saved["posted"]
            assert saved["savePost"]["providers"]["browser-preview"]["apiKey"] == "mock-browser-key"
            assert posted["providers"]["browser-preview"]["apiKey"] == ""
            assert posted["models"][long_model] == {
                "provider": "browser-preview",
                "input": 0.5,
                "cache": 0.05,
                "output": 1.25,
                "contextTokens": 272000,
                "reasoningEfforts": ["low", "high", "max"],
            }
            assert posted["defaultModel"] == long_model and posted["defaultProvider"] == "alpha"
            assert (
                saved["key"] == ""
                and long_model in saved["defaultLine"]
                and saved["primaryVisible"]
                and saved["footerSave"]
            )
            assert saved["noteShown"] == "Đã lưu key", saved
            results[name] = saved
        artifacts = [
            Path(f"/tmp/thyca-provider-single-editor-{name}.png")
            for name in ("initial", "selected", "desktop", "320", "375")
        ]
        for image in artifacts:
            for suffix in (".json", ".html"):
                artifact = image.with_suffix(suffix)
                if artifact.exists():
                    artifact.write_text(
                        artifact.read_text(encoding="utf-8").replace(
                            "mock-browser-key", "[redacted]"
                        ),
                        encoding="utf-8",
                    )
        evidence = json.dumps(results, ensure_ascii=False, indent=2).replace(
            "mock-browser-key", "[redacted]"
        )
        Path("/tmp/thyca-provider-single-editor-browser.json").write_text(
            evidence + "\n", encoding="utf-8"
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
