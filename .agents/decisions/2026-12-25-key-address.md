---
status: accepted
created: 2026-12-25
last_updated: 2026-12-25
---

# Decision — a secret belongs to the place it was saved for

## Decision

A stored key is worth as much as the address it is sent to. The first repair compared a new address with the one in `config.json`; a review showed four ways around it. The user approved on 2026-12-25 ("chốt") that the vault keeps the key together with its addresses, that the one place that hands out a key checks them, and that the same holds for the secrets of MCP servers. There is no list of trusted addresses and no reset at a restart.

`tests/test_key_address.py`, `tests/test_mcp_secret.py` and `tests/test_retry_question.py` check each rule over real sockets. Whoever changes a rule changes this table first, with the user's word.

| Rule | Promise |
|---|---|
| K1 | A stored provider key goes to an address other than its own only after the right vault password came in the same request. Without it nothing is sent and nothing is saved. |
| K2 | K1 holds whoever changed the address and however: the page, the API, a bot or a hand in `config.json`, a model with its own address, a redirect, an edited `secrets.db`. |
| K3 | A key typed with an address belongs to that address and needs no password. The saved address keeps working without a question. |
| K4 | A stored plain secret of an MCP server goes to a changed command, changed arguments or beside a new or changed variable only after the vault password, or when every stored secret is typed again. A variable such as `PYTHONPATH` decides which program runs as much as the command does. |
| K5 | A turn that is refused because of K1 says why. "Thử lại" then answers the question that failed, not an older one. |

## How

The addresses of a key stand in the column `allowed_targets` of `secrets.db` and are part of its encryption, so a changed row does not open. A key from before this decision is tied once, at the first start with an open vault, to the addresses in the config.

## Known limits

- Keys from environment variables have no saved address. Whoever can write `config.json` can name another variable and another address.
- `{{key:...}}` handles of MCP servers follow the grants of the key box, not K4: a key granted to `mcp:<name>` serves whatever runs under that name.
- An older version of Thyca cannot open keys that this version has saved or loaded once: their encryption names the addresses.
- The secrets of MCP servers stand as plain text in `config.json` and `mcp.json`. K4 guards the page and the API, not these files.
- A `secrets.db` copied before this decision still holds keys without an address. Put back, such a key is tied to whatever the config names at that start.
- Whoever knows the vault password can do everything. The default password is public; the app and the README say so.
