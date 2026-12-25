from __future__ import annotations

from test_provider_frontend import _config, _empty_config, _mock_fetch
from test_team_frontend import _run


def test_first_model_saved_without_default_becomes_default_in_one_post(node: str) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_empty_config(), models=["first/model", "later/model"])}
        await __controller.ready; await tick(10);
        openNewConnection();
        $('#pv-id').value='first'; $('#pv-base-url').value='https://first.invalid/v1'; $('#pv-key').value='mock-first';
        await verifyQuick(); chooseModel('first/model');
        const saved = await submitEditor(null);
        return {{saved, posts: configPosts.length, posted: configPosts[0],
                defaultModel: state.values.defaultModel, defaultProvider: state.values.defaultProvider,
                defaultLine: $('#current-default').textContent, hasDefault: $('#current-default').dataset.hasDefault}};
    """,
        via="provider",
    )
    assert out["saved"] is True
    assert out["posts"] == 1
    posted = out["posted"]
    assert "first" in posted["providers"]
    assert posted["models"]["first/model"]["provider"] == "first"
    assert posted["defaultModel"] == "first/model"
    assert posted["defaultProvider"] == "first"
    assert out["defaultModel"] == "first/model"
    assert out["defaultProvider"] == "first"
    assert out["defaultLine"] == "Hiện tại: first/model · first"
    assert out["hasDefault"] == "true"


def test_saving_another_model_keeps_existing_default_in_same_and_new_connection(
    node: str,
) -> None:
    out = _run(
        node,
        f"""
        {_mock_fetch(_config(), models=["vendor/model-a", "vendor/model-b"])}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha'); chooseModel('owned-alpha');
        const savedSame = await submitEditor(null);
        const lineAfterSame = $('#current-default').textContent;
        openNewConnection();
        $('#pv-id').value='gamma'; $('#pv-base-url').value='https://gamma.invalid/v1'; $('#pv-key').value='mock-gamma';
        await verifyQuick(); chooseModel('vendor/model-b');
        const savedNew = await submitEditor(null);
        return {{savedSame, savedNew, posts: configPosts, lineAfterSame,
                defaultLine: $('#current-default').textContent,
                defaultModel: state.values.defaultModel, defaultProvider: state.values.defaultProvider}};
    """,
        via="provider",
    )
    assert out["savedSame"] is True and out["savedNew"] is True
    assert len(out["posts"]) == 2
    same_post, new_post = out["posts"]
    assert "owned-alpha" in same_post["models"]
    assert new_post["models"]["vendor/model-b"]["provider"] == "gamma"
    assert same_post["defaultModel"] == "global-only" and same_post["defaultProvider"] == "alpha"
    assert new_post["defaultModel"] == "global-only" and new_post["defaultProvider"] == "alpha"
    assert out["lineAfterSame"] == "Hiện tại: global-only · alpha"
    assert out["defaultLine"] == "Hiện tại: global-only · alpha"
    assert out["defaultModel"] == "global-only" and out["defaultProvider"] == "alpha"


def test_saving_only_a_connection_never_sets_default_model(node: str) -> None:
    cfg = _empty_config()
    cfg["values"]["providers"] = {
        "alpha": {
            "baseUrl": "https://alpha.invalid/v1",
            "api": "openai_chat",
            "apiKey": "",
            "reasoningEffort": "high",
        }
    }
    cfg["meta"] = {"providers": {"alpha": True}}
    out = _run(
        node,
        f"""
        {_mock_fetch(cfg, models=["first/model"])}
        await __controller.ready; await tick(10);
        openExistingConnection('alpha');
        $('#pv-base-url').value='https://alpha-updated.invalid/v1'; $('#pv-key').value='mock-alpha-new';
        const savedExisting = await submitEditor(null);
        const afterExisting = {{defaultModel: state.values.defaultModel, models: Object.keys(state.values.models),
                               line: $('#current-default').textContent, hasDefault: $('#current-default').dataset.hasDefault}};
        openNewConnection();
        $('#pv-id').value='solo'; $('#pv-base-url').value='https://solo.invalid/v1'; $('#pv-key').value='mock-solo';
        await verifyQuick();
        const savedNewWithoutModel = await submitEditor(null);
        return {{savedExisting, afterExisting, savedNewWithoutModel, posts: configPosts,
                defaultModel: state.values.defaultModel, models: Object.keys(state.values.models),
                line: $('#current-default').textContent, hasDefault: $('#current-default').dataset.hasDefault}};
    """,
        via="provider",
    )
    assert out["savedExisting"] is True
    assert out["afterExisting"]["defaultModel"] == ""
    assert out["afterExisting"]["models"] == []
    assert out["afterExisting"]["hasDefault"] == "false"
    assert out["defaultModel"] == ""
    assert "first/model" not in out["models"]
    assert out["hasDefault"] == "false"
    for post in out["posts"]:
        assert post["defaultModel"] == ""
        assert "first/model" not in post["models"]


def test_refused_save_changes_no_default_on_the_page(node: str) -> None:
    with_default = _run(
        node,
        f"""
        {_mock_fetch(_config(), fail_config_post=True, models=["refused/model"])}
        await __controller.ready; await tick(10);
        const beforeLine = $('#current-default').textContent;
        openNewConnection();
        $('#pv-id').value='fail'; $('#pv-base-url').value='https://fail.invalid/v1'; $('#pv-key').value='mock-fail';
        await verifyQuick(); chooseModel('refused/model');
        const saved = await submitEditor(null);
        return {{saved, posts: configPosts.length, beforeLine, afterLine: $('#current-default').textContent,
                defaultModel: state.values.defaultModel, defaultProvider: state.values.defaultProvider,
                events: configSavedEvents.length}};
    """,
        via="provider",
    )
    assert with_default == {
        "saved": False,
        "posts": 1,
        "beforeLine": "Hiện tại: global-only · alpha",
        "afterLine": "Hiện tại: global-only · alpha",
        "defaultModel": "global-only",
        "defaultProvider": "alpha",
        "events": 0,
    }

    without_default = _run(
        node,
        f"""
        {_mock_fetch(_empty_config(), fail_config_post=True, models=["first/model"])}
        await __controller.ready; await tick(10);
        const beforeLine = $('#current-default').textContent;
        openNewConnection();
        $('#pv-id').value='fail'; $('#pv-base-url').value='https://fail.invalid/v1'; $('#pv-key').value='mock-fail';
        await verifyQuick(); chooseModel('first/model');
        const saved = await submitEditor(null);
        return {{saved, posts: configPosts.length, beforeLine, afterLine: $('#current-default').textContent,
                defaultModel: state.values.defaultModel, hasDefault: $('#current-default').dataset.hasDefault,
                events: configSavedEvents.length}};
    """,
        via="provider",
    )
    assert without_default["saved"] is False and without_default["posts"] == 1
    assert without_default["beforeLine"] == without_default["afterLine"]
    assert without_default["defaultModel"] == "" and without_default["hasDefault"] == "false"
    assert without_default["events"] == 0
