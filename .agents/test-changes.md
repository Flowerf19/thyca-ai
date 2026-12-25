# Changed test expectations

One line per test file: every value an existing test no longer expects, and the decision behind it. Checked by `check-changed-expectations.sh`.

- `tests/test_memory_lifecycle.py`: `"2026-08-15T12:00:00Z"` -> `"2026-08-31T12:00:00Z"`, `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"`, `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1, lifetimes 3, 7, 30, 90, 180 days)
- `tests/test_memory_stats.py`: `"2026-08-20T12:00:00Z"` -> `"2026-09-05T12:00:00Z"` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
- `tests/test_memory_wave3_tasks.py`: `14` -> `30` -- decision: .agents/plans/done/l2-memory-retrieval.md (B1)
