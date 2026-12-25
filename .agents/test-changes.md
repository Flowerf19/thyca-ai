# Changed test expectations

One line per test file: every value an existing test no longer expects, and the decision behind it. Checked by `check-changed-expectations.sh`.

- `tests/test_memory_lifecycle.py`: `"2026-08-15T12:00:00Z"` -> `"2026-08-31T12:00:00Z"`, `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"`, `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1, lifetimes 3, 7, 30, 90, 180 days)
- `tests/test_memory_stats.py`: `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
- `tests/test_memory_wave3_tasks.py`: `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
- `tests/test_bots_context.py`: `"thyca"` -> no chat turn, `"habit"` -> the question to the model, `"tra loi ngan gon thang vao van de"` -> the same words in the question, `1` -> `0` -- decision: user 2026-12-25 "gom các cái cần sửa. rồi sửa luôn ở nhánh này" (B3, the profile merge no longer runs as a turn in the user's chat with Thyca)
- `tests/test_serve_config.py`: a saved key goes to an address other than its saved one without a password -> only with the vault password in the request (the test now sends it) -- decision: user 2026-12-25 "khả năng cái gì hỏi mà k biết mật khẩu thì chối thôi"
- `tests/test_serve_chat.py`, `tests/test_serve_memory_stats.py`: the three `POST` requests to read-only paths now say that they are JSON, the expected `405` stays -- decision: user 2026-12-25, the same rule set (a request that is not from the page itself or does not say JSON is refused)

## Since `main`, before this list existed

Compared with `main` on 2026-12-25; the lost values are counted, not listed, because the page itself is new.

- The new planet UI, approved by the user on 2026-12-24 and 2026-12-25 (branch for the new UI, then "ui thì mình thấy ổn rồi"): `test_bot_settings_frontend`, `test_cost_journal`, `test_dashboard_journal`, `test_dropped_markers`, `test_journal_visual`, `test_provider_frontend`, `test_request_chart`, `test_serve_chat`, `test_serve_memory_stats`, `test_team_frontend`, `test_trace_journal`, `test_turn_status`, `test_usage_bot_scope_frontend`, `test_usage_trace_source_e2e`, `test_webui_group_presence`, `test_webui_markdown`, `test_webui_memory_edit`, `test_webui_memory_navigation`, `test_webui_spa_frontend`, `test_webui_theme`, `test_webui_vault_and_keybox`. They name elements, files, colours and shapes of the old page. The checks for hostile text and for keys behind the locked vault are still there in their new form.
- `test_bots_jobs`: the same rules for the memory job, asked of `transcript_parts` in place of `transcript_tail`; nothing new to read is now an empty list, not an empty text (rule M12).
