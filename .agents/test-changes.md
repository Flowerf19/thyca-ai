# Changed test expectations

One line per test file: every value an existing test no longer expects, and the decision behind it. Checked by `check-changed-expectations.sh`.

- `tests/test_memory_lifecycle.py`: `"2026-08-15T12:00:00Z"` -> `"2026-08-31T12:00:00Z"`, `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"`, `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1, lifetimes 3, 7, 30, 90, 180 days)
- `tests/test_memory_stats.py`: `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
- `tests/test_memory_wave3_tasks.py`: `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
- `tests/test_bots_context.py`: `"thyca"` -> no chat turn, `"habit"` -> the question to the model, `"tra loi ngan gon thang vao van de"` -> the same words in the question, `1` -> `0` -- decision: user 2026-12-25 "gom các cái cần sửa. rồi sửa luôn ở nhánh này" (B3, the profile merge no longer runs as a turn in the user's chat with Thyca)
