---
status: accepted
created: 2026-12-25
last_updated: 2026-12-25
---

# Decision — what a bot sends to the model

## Decision

A provider charges less for the start of a request that it has seen before, so what was sent once stays as it was. The user approved the first three rows on 2026-12-25 ("123 cho sonnet làm"), the last two in answer to the direct questions whether old tool results stay ("ok chốt") and whether the memory line is sent only from 80 % on ("ok").

| Rule | Promise |
|---|---|
| C1 | The state of the context (`<context_budget>`) never stands in the system prompt. |
| C2 | Large tool results are shortened, also those of the last steps, before a turn gives up. |
| C3 | A result that was cut can be read on. After a restart its id is unknown; it never names another result. |
| C4 | Old tool results stay in the log until the context is 80 % full. |
| C5 | Below 80 % no state of the context is sent at all. The hint that a bot may record its progress and shorten the talk is fixed text in the rules. |

`tests/test_context_sent.py` checks C1, C2, C3 and C5.
