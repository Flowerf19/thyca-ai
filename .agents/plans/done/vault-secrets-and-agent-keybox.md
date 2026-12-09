---
status: done
branch: security
created: 2026-12-02
last_updated: 2026-12-03
---

# Implementation Plan — Unified Encrypted Vault (`secrets.db`), Agent Key Box & Per-Bot MCP

## 1. Goal, Scope, Non-Goals & Decisions

### Goal
Replace fragmented secret storage (`~/.thyca/auth.json`, plaintext `config.json -> mcpServers.*.env`, external MCP `.env` files) with a unified, passphrase-locked encrypted SQLite vault (`<root>/secrets.db`) and capability-based per-agent key ownership:

1. **System-wide Encrypted Vault (`<root>/secrets.db`, SQLite WAL, `0600`):**
   - Holds both global LLM Provider keys (`scope="provider"`, `owner="system"`) and per-bot tool/MCP keys (`scope="bot"`, `owner="<bot_id>"`).
   - Protected by **2-layer Envelope Encryption**: random 32-byte `DEK` encrypts every secret row via **AES-256-GCM** (with AAD binding `(v1, scope, owner_bot_id, key_id)`), and `DEK` is wrapped by `KEK = scrypt(passphrase, salt)`.
   - Master passphrase is **never persisted**; only the unwrapped `DEK` lives in RAM while unlocked, wiped on `lock()`, auto-lock timeout, or process restart.
   - Bootstrap default passphrase on fresh vault creation is `"thyca"` (flagged `is_default_passphrase = 1` until changed).
2. **Agent Key Box & Owner/Share Model (`request_key` + `list_keys` + `share_key`):**
   - Any agent needing a credential invokes `request_key(...)`, rendering a masked WebUI **Key Box card** in that bot's private DM (even when called from a group room).
   - Submitted secrets bypass `conversations.db`, `timeline.jsonl`, and `/api/traces`, going directly to `POST /api/bots/<bot_id>/keys/fulfill` -> Vault (encrypted persistent, optional TTL) or RAM-only ephemeral cache (TTL).
   - Agents receive only an **opaque handle** (`{{key:<key_id>}}` for keys they own; `{{key:<owner_bot_id>/<key_id>}}` for keys shared with them) and metadata — never raw secret bytes.
   - **Owner vs. Share separation (`secret_grants`):** Every bot key has one immutable `owner_bot_id`. Sharing grants a specific `grantee_bot_id` use-only access (narrowable `allowed_targets`, optional independent TTL, no edit/rotate/delete/re-share). Sharing happens via direct User controls on WebUI OR an owner bot's `share_key(...)` tool which pops a **Key Share Approval Card** (`type: "key_share_approval"`) requiring explicit user approval.
3. **Gateway Handle Injection & Output Scrubbing (`ToolGateway`):**
   - Agent passes `{{key:<key_id>}}` (owned) or `{{key:<owner>/<key_id>}}` (shared) into tool arguments.
   - `ToolGateway` checks Vault lock state, ownership or active `secret_grants` membership, effective `allowed_targets` intersection (never `bash` unless explicitly whitelisted), and effective TTL; resolves into a fresh in-memory copy of arguments right before tool execution; and scrubs resolved secret strings from `ToolResult` outputs.
4. **Per-Bot MCP Servers (`bots/<bot_id>/mcp.json`):**
   - Allows stateful 24/7 MCP servers (such as `thyca-discord-mcp` for `march7th`) to be owned by a specific bot and reference `{{key:<key_id>}}` in `env`.
   - Tools from a bot's MCP server are visible and callable **only by that owning bot**.
   - Lifecycle is tied to the Vault: per-bot MCPs using secrets wait while locked, start automatically on unlock / Key Box fulfillment, and stop/kill immediately on Vault lock, key revocation, TTL expiry, or bot deletion.
5. **Pre-Existing Secret Hygiene Fixes:**
   - Redact/reject secrets in `config.json -> mcpServers.*.env` (`GET /api/config` currently leaves `mcpServers.*.env` unredacted).
   - Block `secrets.db*`, `config_revision.key`, `auth.json`, and `bots/*/mcp.json` in `PathGuard` and `BotPolicy` (and block direct file reads/writes of `secrets.db*` for all bots including `thyca`).

### Accepted Decisions (Locked by User)
1. **Vault model (Cách 2):** Encrypted SQLite `<root>/secrets.db` unlocked by a user **Master Passphrase** whose derived `DEK` lives **RAM-only** (never persisted to disk); restart / lock requires entering the Master Passphrase again.
2. **Default passphrase & startup lock (Q1 = A):** Fresh vault initializes with default passphrase `"thyca"` (`is_default_passphrase = 1`). `thyca --serve` **always starts Locked** on boot and shows the Unlock prompt (with a hint *"Mật khẩu mặc định là `thyca` — nên đổi mật khẩu riêng"* while `is_default_passphrase == 1`; hint disappears once rotated via atomic DEK re-wrap).
3. **Auto-lock default (Q2 = Off):** Auto-lock timer is **disabled by default** (locks only on process stop/restart or manual "Khóa két" button); users may optionally configure `1h / 8h / 24h` auto-lock in Vault settings.
4. **Provider keys & Provider UI safety (P1 + Q3 = A):**
   - Unify LLM Provider keys (`scope="provider"`, `owner="system"`) into `secrets.db` and **hard-cut `auth.json`** (delete `thyca/configs/auth.py`; emit a non-secret warning if a legacy `auth.json` exists on disk without reading or deleting it).
   - **Preserve 100% of Provider UI wire contract** (`/api/config`, `/api/onboarding/verify`, `/api/providers/test` keep identical JSON shapes; `provider.js` editing/model flows remain intact).
   - **Guard Provider against locked-vault misrouting:** `router.js` checks **`vault.locked` BEFORE `setup.ready`** (locked vault shows only the Vault Unlock gate, never pushes user to Provider setup), and `POST /api/config` returns **`423 Locked`** while locked (fail-closed, preventing config/key overwrite).
5. **Owner vs. Share model (S2a):**
   - Every bot key has one `owner_bot_id` (`march7th`, `thyca`, etc.). By default, keys are private to their owner (not even `thyca` can access `march7th`'s keys without an explicit grant).
   - **Share (`secret_grants`):** Grants a `grantee_bot_id` **use-only** access via handle `{{key:<owner_bot_id>/<key_id>}}` with narrowable `allowed_targets` (effective = `secret.allowed_targets ∩ grant.allowed_targets`) and optional grant TTL. Grantees can never edit, rotate, delete, or re-share the key.
   - **Grant/Revoke authority (S2a):** Users can Share/Revoke directly in WebUI (Bot Profile Keyring), AND an **owner bot** can call `share_key(...)` to emit a **Key Share Approval Card** requiring explicit user approval before any grant is created (bots can never self-approve shares).
   - Deleting the owner bot or revoking a key/grant cascades immediately to invalidate grants and terminate dependent Per-Bot MCP processes.
6. **CLI unlock & Key Box behavior (Q5 = TTY `getpass` + WebUI fallback):** CLI unlocks via hidden terminal prompt (`getpass`) or `THYCA_VAULT_PASSPHRASE` env var for automated runs. When an agent calls `request_key` during CLI mode, prompt securely via `getpass` when attached to a TTY; if non-interactive / no TTY, park as `waiting` for fulfillment in the bot's DM Key Box on WebUI.
7. **Repo scope (Q6 = `thyca-ai` only for this plan):** Deliver the complete Vault + Key Box + Owner/Share + Per-Bot MCP implementation inside `thyca-ai` first; `thyca-discord-mcp` `.env` cleanup is deferred to a separate follow-up after `thyca-ai` passes full Tier 1 + Tier 2 + independent review.
8. **Package & branch:** Dedicated package `thyca/vault/` (cleanly separated from `thyca/configs/`); all work lives on git branch `security` (branched from `main` at `ae7505a`).

### Open Blocking Questions
- None (all 8 design decisions locked; awaiting explicit execution approval to begin Step 1).

### Non-Goals
- No OS Keyring (`libsecret` / Keychain) integration in v1 (deferred; Vault interface leaves clean KEK provider seam if ever wanted later).
- No multi-user authentication / network exposure — `thyca --serve` remains strictly loopback-only (`127.0.0.1` / `::1` / `localhost`).
- No secret scanning/blocking on arbitrary user-typed chat prose (focus is structural prevention via Key Box + handle injection + output scrubbing).
- No edits to `~/.thyca` during development or automated tests.

---

## 2. Architecture & Flow Diagrams

### 2.1 Vault Lifecycle — Boot, Unlock, Passphrase Rotation & Lock

```mermaid
flowchart TD
    Boot["thyca --serve starts"] --> Locked["LOCKED: No DEK in RAM, LLM and secret MCPs paused"]
    Locked -->|"WebUI checks vault.locked BEFORE setup.ready"| UnlockGate["Show Vault Unlock screen (blocks Provider and Chat)"]
    Locked -->|"POST /api/config while locked"| HTTP423["HTTP 423 Locked - fail closed, protects Provider config"]
    UnlockGate -->|"User enters passphrase (default: thyca)"| KDF["scrypt(passphrase, salt) derives KEK"]
    KDF --> Unwrap{"AES-256-GCM unwrap(wrapped_dek, KEK)"}
    Unwrap -->|"Invalid passphrase"| Reject["HTTP 401 - remain LOCKED"]
    Reject --> UnlockGate
    Unwrap -->|"Valid passphrase"| Unlocked["UNLOCKED: DEK held in RAM only"]
    Unlocked --> SetupCheck["Run normal setup.ready check (Provider UI unchanged)"]
    SetupCheck --> Ready["WebUI open + Per-Bot MCPs start with resolved keys"]
    Ready -->|"Change passphrase"| Rewrap["Derive new KEK, re-wrap same DEK in 1 SQLite row"]
    Rewrap --> Ready
    Ready -->|"Manual lock / Auto-lock timer / Stop or restart"| Wipe["Zero DEK and clear RAM ephemeral keys"]
    Wipe --> KillMCP["MCPManager kills all secret-bearing Per-Bot MCPs"]
    KillMCP --> Locked
```

### 2.2 Agent Key Box Flow — Requesting & Receiving a Key

```mermaid
sequenceDiagram
    participant Bot as Agent (march7th)
    participant App as Thyca Backend
    participant UI as WebUI (DM Key Box)
    participant Vault as VaultService (secrets.db + RAM)

    Bot->>App: request_key(key_id="discord_token", targets=["mcp:discord"], reason)
    App->>Vault: Insert key_requests row (status=waiting, no secret)
    Note over App: If called in a group room, post generic status only
    App-->>UI: Render key_box card in march7th DM
    App-->>Bot: Return waiting_for_user=true (end turn)

    UI->>App: POST /api/bots/march7th/keys/fulfill (secret, targets, storage, ttl)
    Note over UI,App: Bypasses conversations.db, timeline.jsonl, and /api/traces
    alt Storage = Encrypted Vault
        App->>Vault: AES-256-GCM encrypt(DEK, secret, AAD=v1|bot|march7th|discord_token)
        Vault->>Vault: Commit to secrets.db (0600) + write secret_audit
    else Storage = RAM Ephemeral
        App->>Vault: Store in RAM cache (march7th, discord_token, expires_at)
    end
    App-->>UI: 200 OK (UI clears input, marks card granted)
    App->>Bot: Notify ready with handle only - {{key:discord_token}}
```

### 2.3 Runtime Key Delivery — Stateless Tool Call vs. 24/7 Per-Bot MCP

```mermaid
flowchart TD
    subgraph Stateless["Branch A: Stateless Tool Call (Owner or Shared Grantee)"]
        LLM["Agent LLM calls tool with handle key:discord_token or key:march7th/discord_token"]
        Observe["Observe writes handle only to timeline.jsonl and /api/traces"]
        GW["ToolGateway.submit()"]
        Check1{"Vault unlocked, caller is Owner or valid secret_grants Grantee, target in effective allowed_targets, TTL valid?"}
        Deny["Return error: vault_locked / key_expired / key_denied / target_denied"]
        Copy["Decrypt using Owner AAD into fresh args copy in RAM"]
        RunTool["Execute Tool or MCP handler"]
        Scrub["Scrub raw secret from ToolResult to REDACTED"]
        Back["Return clean ToolResult to LLM"]

        LLM --> Observe
        LLM --> GW
        GW --> Check1
        Check1 -->|"No (unshared bot or bash)"| Deny
        Check1 -->|"Yes"| Copy
        Copy --> RunTool
        RunTool --> Scrub
        Scrub --> Back
    end

    subgraph Stateful["Branch B: 24/7 Per-Bot MCP (bots/march7th/mcp.json)"]
        Cfg["bots/march7th/mcp.json env uses key:discord_token and key:nace_decision_key"]
        Mgr["MCPManager scoped to owner=march7th"]
        ResolveEnv["Resolve handles from march7th Vault (target=mcp:discord)"]
        Spawn["Spawn thyca-discord-mcp process exclusively for march7th"]
        Policy["BotPolicy blocks other bots from seeing or calling discord__*"]
        Teardown["Vault lock / key expired / key revoked / bot deleted -> Kill process"]

        Cfg --> Mgr
        Mgr --> ResolveEnv
        ResolveEnv --> Spawn
        Spawn --> Policy
        Spawn -.-> Teardown
    end
```

### 2.4 Owner vs. Share Flow (`share_key` Approval & Direct WebUI Grant)

```mermaid
sequenceDiagram
    participant Owner as Owner Bot (march7th)
    participant App as Thyca Backend
    participant UI as User (WebUI)
    participant Vault as VaultService (secrets.db)
    participant Grantee as Grantee Bot (thyca)

    alt Bot-initiated share proposal
        Owner->>App: share_key(key_id="discord_token", grantee="thyca", targets=["tool:discord__guild_info"], reason)
        App->>Vault: Insert key_share_requests (status=waiting)
        App-->>UI: Render key_share_approval card in march7th DM
        UI->>App: POST /api/bots/march7th/keys/share/approve (request_id, targets, ttl)
    else Direct User share on WebUI
        UI->>App: POST /api/bots/march7th/keys/discord_token/grants (grantee="thyca", targets, ttl)
    end
    App->>Vault: Insert secret_grants (owner=march7th, key_id=discord_token, grantee=thyca)
    App-->>Owner: Grant active (owner retains sole edit/revoke authority)
    Grantee->>App: Tool call using {{key:march7th/discord_token}}
    App->>Vault: Verify secret_grants + intersection(secret.targets, grant.targets) + TTL
    Vault-->>App: Decrypted in RAM for single call + audit(actor=thyca, owner=march7th)
```

### 2.5 Unified `secrets.db` Schema

```mermaid
erDiagram
    VAULT_META {
        int id PK
        int schema_version
        text kdf
        text kdf_params
        blob salt
        blob dek_nonce
        blob wrapped_dek
        int is_default_passphrase
        int auto_lock_s
        int revision
    }
    SECRETS {
        text scope PK
        text owner_bot_id PK
        text key_id PK
        text label
        text allowed_targets
        blob nonce
        blob ciphertext
        text ttl_mode
        int ttl_seconds
        text expires_at
    }
    SECRET_GRANTS {
        text owner_bot_id PK
        text key_id PK
        text grantee_bot_id PK
        text allowed_targets
        text expires_at
        text granted_by
        text created_at
    }
    KEY_REQUESTS {
        text request_id PK
        text bot_id
        text key_id
        text suggested_targets
        text origin_window
        text dm_window
        text status
    }
    KEY_SHARE_REQUESTS {
        text request_id PK
        text owner_bot_id
        text key_id
        text grantee_bot_id
        text proposed_targets
        int proposed_ttl_s
        text reason
        text dm_window
        text status
    }
    SECRET_AUDIT {
        int id PK
        text ts
        text actor_bot_id
        text scope
        text owner_bot_id
        text key_id
        text action
        text target
        int ok
    }
    SECRETS ||--o{ SECRET_GRANTS : "shared_via"
    SECRETS ||--o{ SECRET_AUDIT : "logged_by"
    KEY_REQUESTS }o--o| SECRETS : "fulfills"
    KEY_SHARE_REQUESTS }o--o| SECRET_GRANTS : "approves"
```

---

## 3. Clean Cutover Inventory

| Action | Target | Reason |
|---|---|---|
| **Delete** | `thyca/configs/auth.py` | Superseded by `thyca/vault/` (`secrets.db`); no `auth.json` shim. |
| **Migrate** | `thyca/configs/store.py`, `thyca/configs/__init__.py`, `thyca/configs/secrets.py` | Remove `load_auth_keys` / `merge_auth_keys` / `auth_path_for`; resolve provider keys via `VaultService` (+ optional `apiKeyEnv` fallback). |
| **Migrate** | `thyca/serve/config_api.py` | Replace `auth.json` revision hashing & key merging with Vault revision & provider secret writes; return `423 Locked` on `POST /api/config` while vault locked; keep Provider JSON contract 100% intact; never expose `mcpServers.*.env` secrets; extend `/api/config/status` with `vault` state. |
| **Migrate** | `thyca/app/onboarding.py`, `thyca/app/turn_options.py`, `thyca/llms/*.py` | Resolve provider API keys through Vault-backed `ProviderCfg` / resolver instead of plaintext `auth.json`. |
| **Migrate** | `thyca/tools/gateway/gateway.py`, `thyca/tools/gateway/policy.py`, `thyca/bots/policy.py`, `thyca/tools/path_guard.py` | Add `{{key:<key_id>}}` & `{{key:<owner>/<key_id>}}` handle resolution, Owner/Grant target & TTL enforcement, output scrubbing, and protect `secrets.db*`, `config_revision.key`, `auth.json`, `bots/*/mcp.json`. |
| **Migrate** | `thyca/tools/mcp/manager.py`, `thyca/tools/mcp/process.py`, `thyca/app/chat_app.py`, `thyca/app/workspace_turns.py` | Support `(owner_bot_id, server_name)` scoped MCP processes, vault-backed `env` resolution (owned or granted keys), and lock/revoke/expiry/delete teardown. |
| **Migrate** | `thyca/bots/card.py`, `thyca/bots/runtime.py`, `thyca/bots/registry.py`, `thyca/bots/admin_tools/lifecycle.py` | Add `request_key`, `list_keys`, and `share_key` to `BASELINE_BOT_TOOLS`; filter per-bot MCP tool schemas strictly to owner; purge bot keys + cascade-revoke grants + stop dependent MCPs on `delete()`. |
| **Migrate** | `thyca/serve/routes.py`, `thyca/webui/ui/share/router.js`, `thyca/webui/ui/chat/*`, `thyca/webui/ui/profile/*` | Add Vault unlock gate **before** setup check in `router.js` (keeping `thyca/webui/ui/provider/*` wire contract untouched!), Vault lock/passphrase controls, `key_box` + `key_share_approval` DM cards, and per-bot Keyring (Owner + Share Grants) + MCP panel in Profile. |
| **Migrate** | `thyca/seeds/guides/read_before_config.md`, `thyca/seeds/prompts/rules.md`, `thyca/seeds/skills/create-mcp-tool/SKILL.md`, `thyca/seeds/skills-team/create-mcp-tool/SKILL.md` | Remove instructions to put secrets in `auth.json` or `config.json`; document Key Box + `{{key:...}}` + per-bot MCP flow. |
| **Migrate tests** | `tests/test_config.py`, `tests/test_serve_config.py`, `tests/test_mcp.py`, `tests/test_chat_app.py`, `tests/test_cli.py`, `tests/test_phasec_unification.py` | Update callers off deleted `thyca.configs.auth`; add full unit/integration/CDP coverage for Vault, Key Box, handle injection, scrubbing, and per-bot MCP. |

---

## 4. Contracts & Storage Design

### 4.1 Package Layout & Dependencies
- **New dependency** in `pyproject.toml` (+ `uv.lock`): `cryptography>=44,<47` (for `AESGCM`; KDF uses Python stdlib `hashlib.scrypt`).
- **New package:** `thyca/vault/` (avoids shadowing Python stdlib `secrets`):
  - `thyca/vault/__init__.py` — public exports.
  - `thyca/vault/errors.py` — `VaultError`, `VaultLockedError`, `VaultAuthError`, `KeyNotFoundError`, `KeyExpiredError`, `KeyAccessDeniedError`.
  - `thyca/vault/crypto.py` — `scrypt` KDF (`n=32768, r=8, p=1, dklen=32`), AES-256-GCM wrap/unwrap & row encrypt/decrypt with AAD `v1|<scope>|<owner_bot_id>|<key_id>`, constant-time checks, `DEFAULT_PASSPHRASE = "thyca"`.
  - `thyca/vault/store.py` — SQLite WAL (`<root>/secrets.db`, `0600`, `SCHEMA_VERSION = 1`), symlink/traversal checks on open, short transactions only (KDF runs outside SQLite transactions).
  - `thyca/vault/service.py` — `VaultService`: in-memory `DEK` holder, RAM-only ephemeral key cache (fixed/sliding TTL), `unlock`/`lock`/`change_passphrase`/`reset`, `put_secret`/`get_secret`/`delete_secret`/`list_metadata`/`purge_bot`, `grant_share`/`revoke_share`/`list_grants`, `KeyRequest` & `KeyShareRequest` lifecycles, audit writes, lock/revoke listener callbacks.
  - `thyca/vault/handles.py` — handle parser supporting owned `{{key:<key_id>}}` and shared `{{key:<owner_bot_id>/<key_id>}}` (`KEY_HANDLE_RE = re.compile(r"\{\{key:(?:([a-z0-9]+(?:-[a-z0-9]+)*)/)?([a-z0-9][a-z0-9_.-]{0,63})\}\}")`), deep recursive argument resolver (returns fresh copy, never mutates original), target intersection matcher (`mcp:<server>`, `tool:<name>`), output scrubber.

### 4.2 SQLite Schema (`<root>/secrets.db`, v1)
- `vault_meta`: single-row (`id = 1 CHECK (id = 1)`):
  - `schema_version INTEGER NOT NULL`
  - `kdf TEXT NOT NULL` (`'scrypt'`)
  - `kdf_params TEXT NOT NULL` (JSON: `{"n": 32768, "r": 8, "p": 1, "dklen": 32}`)
  - `salt BLOB NOT NULL` (16 bytes)
  - `dek_nonce BLOB NOT NULL` (12 bytes)
  - `wrapped_dek BLOB NOT NULL`
  - `is_default_passphrase INTEGER NOT NULL` (`0` or `1`)
  - `auto_lock_s INTEGER` (nullable; `NULL` = disabled)
  - `revision INTEGER NOT NULL` (incremented on every mutation for optimistic concurrency)
  - `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`
- `secrets`:
  - `scope TEXT NOT NULL CHECK (scope IN ('provider', 'bot'))`
  - `owner_bot_id TEXT NOT NULL` (`'system'` when `scope='provider'`, valid bot_id when `scope='bot'`)
  - `key_id TEXT NOT NULL`
  - `label TEXT NOT NULL`
  - `allowed_targets TEXT NOT NULL` (JSON list, e.g. `["mcp:discord"]`; empty list = unusable until scoped)
  - `nonce BLOB NOT NULL` (12 bytes)
  - `ciphertext BLOB NOT NULL` (AES-256-GCM ciphertext + tag; AAD = `f"v1|{scope}|{owner_bot_id}|{key_id}"`)
  - `ttl_mode TEXT NOT NULL CHECK (ttl_mode IN ('persistent', 'fixed', 'sliding'))`
  - `ttl_seconds INTEGER`
  - `expires_at TEXT` (ISO-8601 UTC or `NULL`)
  - `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`, `last_used_at TEXT`
  - `PRIMARY KEY (scope, owner_bot_id, key_id)`
- `secret_grants` (Share table — use-only grants; never transfers ownership or re-share rights):
  - `owner_bot_id TEXT NOT NULL`
  - `key_id TEXT NOT NULL`
  - `grantee_bot_id TEXT NOT NULL CHECK (grantee_bot_id != owner_bot_id)`
  - `allowed_targets TEXT NOT NULL` (JSON list; effective targets = `secret.allowed_targets ∩ grant.allowed_targets`)
  - `expires_at TEXT` (ISO-8601 UTC or `NULL`; effective expiry = earliest of secret & grant)
  - `granted_by TEXT NOT NULL` (`'user'`)
  - `created_at TEXT NOT NULL`
  - `PRIMARY KEY (owner_bot_id, key_id, grantee_bot_id)`
- `key_requests`:
  - `request_id TEXT PRIMARY KEY` (`req-<hex12>`)
  - `bot_id TEXT NOT NULL`, `key_id TEXT NOT NULL`, `label TEXT NOT NULL`, `reason TEXT NOT NULL`
  - `suggested_targets TEXT NOT NULL` (JSON list)
  - `origin_window TEXT NOT NULL`, `dm_window TEXT NOT NULL`
  - `status TEXT NOT NULL CHECK (status IN ('waiting', 'fulfilled', 'denied', 'cancelled', 'expired'))`
  - `created_at TEXT NOT NULL`, `resolved_at TEXT`
- `key_share_requests`:
  - `request_id TEXT PRIMARY KEY` (`shr-<hex12>`)
  - `owner_bot_id TEXT NOT NULL`, `key_id TEXT NOT NULL`, `grantee_bot_id TEXT NOT NULL`
  - `proposed_targets TEXT NOT NULL` (JSON list)
  - `proposed_ttl_s INTEGER`
  - `reason TEXT NOT NULL`, `origin_window TEXT NOT NULL`, `dm_window TEXT NOT NULL`
  - `status TEXT NOT NULL CHECK (status IN ('waiting', 'approved', 'denied', 'cancelled', 'expired'))`
  - `created_at TEXT NOT NULL`, `resolved_at TEXT`
- `secret_audit`:
  - `id INTEGER PRIMARY KEY AUTOINCREMENT`
  - `ts TEXT NOT NULL`, `actor_bot_id TEXT NOT NULL`, `scope TEXT NOT NULL`, `owner_bot_id TEXT NOT NULL`, `key_id TEXT NOT NULL`, `action TEXT NOT NULL`, `target TEXT`, `ok INTEGER NOT NULL`, `reason TEXT`

### 4.3 HTTP API Surface (Loopback-Only, Zero Secret Leakage)
- `GET /api/vault/status` -> `{"initialized": bool, "locked": bool, "isDefaultPassphrase": bool, "autoLockS": int|null, "lockedReason": str|null, "legacyAuthWarning": bool}`
- `POST /api/vault/unlock` -> `{"passphrase": "..."}` -> `200` (unlocks RAM DEK, triggers per-bot MCP re-sync) / `401` (wrong passphrase, bounded retry backoff)
- `POST /api/vault/lock` -> `200` (wipes RAM DEK + ephemeral keys, stops secret-bearing MCPs)
- `POST /api/vault/passphrase` -> `{"currentPassphrase": "...", "newPassphrase": "..."}` -> `200` (atomic DEK re-wrap)
- `POST /api/vault/settings` -> `{"autoLockS": int|null}` -> `200`
- `POST /api/vault/reset` -> `{"confirm": "RESET_VAULT"}` -> `200` (wipes `secrets.db`, stops secret MCPs, re-initializes with default `"thyca"`)
- `GET /api/bots/<bot_id>/keys` -> metadata split into `owned` (keys owned by `<bot_id>`, including active `grants` list) + `shared` (keys granted to `<bot_id>` by other owners, with `handle: "{{key:<owner>/<key_id>}}"`) + pending `key_requests` & `key_share_requests` (never raw values)
- `POST /api/bots/<bot_id>/keys` -> manual add/update owned key (`keyId`, `label`, `value`, `targets`, `storage`: `"vault"|"ram"`, `ttlMode`, `ttlSeconds`)
- `DELETE /api/bots/<bot_id>/keys/<key_id>` -> revoke owned key + cascade-delete its `secret_grants` + stop dependent MCPs
- `POST /api/bots/<bot_id>/keys/<key_id>/grants` -> direct User share (`granteeBotId`, `targets`, `ttlSeconds`)
- `DELETE /api/bots/<bot_id>/keys/<key_id>/grants/<grantee_bot_id>` -> revoke share grant + stop dependent grantee MCPs
- `POST /api/bots/<bot_id>/keys/fulfill` -> fulfill `requestId` from Key Box card (`requestId`, `value`, `targets`, `storage`, `ttlMode`, `ttlSeconds`); never writes secret to conversation history
- `POST /api/bots/<bot_id>/keys/deny` -> deny `requestId` from Key Box card
- `POST /api/bots/<bot_id>/keys/share/approve` -> approve `requestId` from Key Share Approval card (user can narrow `targets` / set `ttlSeconds` before approving)
- `POST /api/bots/<bot_id>/keys/share/deny` -> deny `requestId` from Key Share Approval card
- `GET /api/bots/<bot_id>/mcp` and `POST /api/bots/<bot_id>/mcp` -> manage `bots/<bot_id>/mcp.json` (non-secret command/args + env with `{{key:...}}` handles)
- **Existing Provider endpoints preserved 100% (`GET/POST /api/config`, `/api/config/status`, `/api/onboarding/verify`, `/api/providers/test`):** `POST /api/config` returns `423 Locked` while Vault is locked; when unlocked, reads/writes provider keys transparently via `secrets.db` (`scope="provider"`, `owner="system"`).

### 4.4 Security Invariants
- **No secret in LLM context, transcripts, traces, or HTTP responses:** `Observe.observe()` persists only `{{key:...}}` handles; `ToolGateway` resolves into an isolated copy and scrubs outputs.
- **No `os.environ` secret pollution:** Vault never writes keys to `os.environ` (protecting `bash` tool).
- **Target binding (anti-exfiltration):** Keys default to explicit `allowed_targets` (e.g. `mcp:discord`); `ToolGateway` refuses passing a key into `bash` or any unlisted tool/server. For shared keys, effective targets are strictly `secret.allowed_targets ∩ grant.allowed_targets`.
- **Owner vs. Share separation:** Only `owner_bot_id` can edit/rotate/delete a key or propose sharing it via `share_key`; `grantee_bot_id` gets use-only resolution via `{{key:<owner>/<key_id>}}`, cannot re-share, and loses access immediately on revoke/owner-delete/expiry. No bot (including `thyca`) can self-approve sharing consent.
- **Provider UI safety:** `router.js` evaluates `vault.locked` strictly before `setup.ready`, and `POST /api/config` fails closed with `423 Locked` when locked, preventing locked-vault config overwrites.
- **Filesystem guards:** `PathGuard` and `BotPolicy` deny `secrets.db*`, `config_revision.key`, `auth.json`, and `bots/*/mcp.json` (and deny `secrets.db*` raw file access even for `thyca`).
- **Concurrency & crash safety:** Lock order: `coordination` -> `config` -> `vault` -> `per-bot`. SQLite WAL + `0600` + atomic writes; no LLM calls or KDF inside SQLite write transactions.

---

## 5. Dependency-Ordered Implementation Tasks

### Step 1 — Core Vault Engine (`thyca/vault/`) & Dependency
- **Modules:** `pyproject.toml`, `uv.lock`, `thyca/vault/{__init__,errors,crypto,store,service,handles}.py`
- **Deliverables:**
  - Add `cryptography` dependency and update `uv.lock`.
  - Implement Envelope Encryption (`scrypt` + `AES-256-GCM` with AAD), SQLite WAL `secrets.db` (`0600`, symlink-safe open, tables `vault_meta`, `secrets`, `secret_grants`, `key_requests`, `key_share_requests`, `secret_audit`), `VaultService` (RAM DEK, RAM ephemeral TTL cache, fixed/sliding TTL expiry, Owner vs. Share grants & cascade revoke/purge, audit log, lock/revoke callbacks), and `handles.py` (`{{key:<key_id>}}` + `{{key:<owner>/<key_id>}}` resolver + target intersection check + output scrubber).
  - Unit tests in `tests/test_vault_crypto.py`, `tests/test_vault_store.py`, `tests/test_vault_service.py`, `tests/test_vault_handles.py` (including AAD cross-bot tamper test, wrong passphrase, lock zeroing, Owner vs. Share target narrowing, re-share denial, cascade revoke, TTL expiry, output scrubbing).
- **Prerequisites:** Explicit user execution approval (all design questions locked).

### Step 2 — Clean Cutover of Provider Auth (`auth.json` -> `secrets.db`) & Config/Provider Safety
- **Modules:** `thyca/configs/{store,secrets,parsing,providers,root,__init__}.py`, delete `thyca/configs/auth.py`, `thyca/serve/config_api.py`, `thyca/app/{onboarding,turn_options,chat_app}.py`, `thyca/tools/path_guard.py`, `thyca/bots/policy.py`
- **Deliverables:**
  - Delete `thyca/configs/auth.py` and migrate all `load_auth_keys`/`merge_auth_keys`/`auth_path_for` callers (emit non-secret warning if legacy `auth.json` exists on disk, never reading/deleting it).
  - Wire `VaultService` into `ChatApp`, `config_api`, `onboarding`, and `resolve_bot_provider` so LLM provider keys read/write via `scope="provider", owner="system"`, while keeping Provider HTTP wire contracts (`GET/POST /api/config`, `/api/onboarding/verify`, `/api/providers/test`) 100% compatible with `provider.js`.
  - Enforce `423 Locked` on `POST /api/config` while Vault is locked so locked state can never clobber provider keys; include `vault` status in `/api/config/status`.
  - Fix `_config_values` in `config_api.py` so `mcpServers.*.env` never leaks secrets (and enforce no inline secret keys in `config.json`).
  - Tighten `PathGuard` and `BotPolicy` to block `secrets.db*`, `config_revision.key`, `auth.json`, and `bots/*/mcp.json`.
  - Update config revision hashing in `config_api.py` to incorporate Vault `revision` instead of `auth.json` bytes.
  - Migrate `tests/test_config.py`, `tests/test_serve_config.py`, `tests/test_phasec_unification.py`; verify `tests/test_provider_frontend.py` passes with zero regressions; add regression tests proving `423 Locked`, legacy `auth.json` warning, and `PathGuard`/`BotPolicy` denial of `secrets.db*` and `config_revision.key`.
- **Prerequisites:** Step 1.

### Step 3 — `ToolGateway` Handle Injection, Output Scrubbing & Agent Key Box / Share Tools
- **Modules:** `thyca/tools/gateway/gateway.py`, `thyca/bots/card.py`, `thyca/bots/key_tools.py` (new), `thyca/bots/channels.py`, `thyca/app/webui_channel.py`, `thyca/app/bot_posting/service.py`, `thyca/app/chat_app.py`, `thyca/bots/runtime.py`
- **Deliverables:**
  - Inject `VaultService` into `ToolGateway`: resolve `{{key:<key_id>}}` (owned) and `{{key:<owner>/<key_id>}}` (granted via `secret_grants`) against `current_bot_id()` + effective target intersection + effective TTL into a fresh `resolved_args` copy (never mutating `ToolCall.arguments` persisted by `Observe`), scrub resolved secrets from `ToolResult.content` (both inline and `tool_read` paths), return clear structured errors (`vault_locked`, `key_missing`, `key_expired`, `key_denied`, `key_target_denied`).
  - Add `request_key`, `list_keys`, and `share_key` to `BASELINE_BOT_TOOLS` (`thyca/bots/key_tools.py`):
    - `request_key`: creates a `key_requests` entry and posts a `key_box` card to the requesting bot's DM (generic waiting status to origin group if called from a group).
    - `list_keys`: returns metadata grouped into `owned` (with share list) and `shared` (with `{{key:<owner>/<key_id>}}` handles and effective targets) — never raw values.
    - `share_key`: verifies caller is `owner_bot_id` (refuses non-owners / grantees trying to re-share!), creates a `key_share_requests` entry, and posts a `key_share_approval` card in the owner's DM for explicit user approval.
  - Add integration tests (`tests/test_tool_gateway_keys.py`, `tests/test_key_box_tools.py`) covering Owner vs. Grantee permissions, target narrowing (`secret.targets ∩ grant.targets`), re-share denial, unshared bot denial (including `thyca`), `bash` denial, output scrubbing, and timeline/trace redaction proof.
- **Prerequisites:** Step 1, Step 2.

### Step 4 — Per-Bot MCP Servers & Vault Lifecycle Integration
- **Modules:** `thyca/bots/mcp_config.py` (new, `bots/<bot_id>/mcp.json` validator/store), `thyca/tools/mcp/{manager,process,catalog}.py`, `thyca/app/{chat_app,workspace_turns,toolchain}.py`, `thyca/bots/{runtime,policy,registry}.py`, `thyca/bots/admin_tools/lifecycle.py`, `thyca/serve/server.py`
- **Deliverables:**
  - Support per-bot MCP config at `bots/<bot_id>/mcp.json` (`0600`, symlink-safe) whose `env` may contain `{{key:<key_id>}}` (owned) or `{{key:<owner>/<key_id>}}` (granted) handles.
  - Extend `MCPManager` to manage both global servers (`owner=None`) and per-bot servers (`owner=bot_id`):
    - Per-bot tool specs are scoped so `filtered_tool_schemas` and `BotPolicy` strictly expose/allow them ONLY for `owner`.
    - Before spawning a per-bot MCP, resolve handles through `VaultService` with target `mcp:<server>`; if vault locked / key missing / grant missing / expired, mark server `waiting_key` or `waiting_vault` cleanly without crashing other bots.
    - Subscribe `MCPManager` to `VaultService` lock/revoke/grant-revoke/expiry events (and periodic scheduler tick in `server.py`) so locking the vault, revoking a key/grant, or expiring a key immediately kills affected secret-bearing MCP processes.
    - On `BotRegistry.delete(bot_id)` / lifecycle delete: purge all keys owned by `bot_id` in Vault + RAM cache, cascade-revoke all `secret_grants` owned by or granted to `bot_id`, and shut down affected MCP processes.
  - Add integration tests (`tests/test_per_bot_mcp.py`) proving two bots with separate keys cannot access each other's MCP tools, revoking a share grant kills the grantee's dependent MCP, vault lock kills running secret MCPs, and unlock/fulfill respawns them.
- **Prerequisites:** Step 2, Step 3.

### Step 5 — HTTP Vault/Key Endpoints, CLI Support & WebUI (Vault Gate, Key Box & Share Approval Cards, Bot Keyring/MCP UI)
- **Modules:** `thyca/serve/vault_api.py` (new), `thyca/serve/routes.py`, `thyca/app/cli.py`, `thyca/webui/ui/share/{router.js,router.css,shell-app.js,shell.js,base.css}`, `thyca/webui/ui/chat/{index.html,js/chat.js,js/app.js,chatcss/chat.css}`, `thyca/webui/ui/profile/*`
- **Deliverables:**
  - Implement all `/api/vault/*`, `/api/bots/<id>/keys*` (including `/grants`, `/share/approve`, `/share/deny`), and `/api/bots/<id>/mcp` routes in `thyca/serve/vault_api.py` (following `serve/` lazy-import boundary and zero-secret error hygiene).
  - Add CLI unlock handling (`getpass` + `THYCA_VAULT_PASSPHRASE`) and CLI `request_key` TTY `getpass` fallback (parking as `waiting` when non-interactive).
  - WebUI **Vault Unlock Gate** in `router.js` (`setupState = 'vault_locked'` checked **strictly before** `setup.ready`, leaving `provider.js` untouched!) + 1-click **Khóa két** button & **Đổi mật khẩu / Auto-lock** modal (using existing notebook paper tokens, no hardcoded hex outside `base.css`).
  - WebUI **Key Box Card** (`type: "key_box"`) and **Key Share Approval Card** (`type: "key_share_approval"`) in `chat.js`/`app.js`: password field with reveal toggle, target scope display, storage (`Két mã hóa` vs `RAM tạm thời`), TTL picker, `Cấp chìa khóa` / `Từ chối` and `Cho phép chia sẻ` / `Từ chối` buttons — clears DOM value immediately on submit.
  - WebUI **Bot Profile** (`?bot=<id>`): collapsible `Chìa khóa` (separated cleanly into **Sở hữu (Owner)** with Share/Revoke controls + **Được chia sẻ (Shared)** read-only badges) and `MCP riêng` sections using the existing `<details class="profile-section-card">` pattern.
  - Frontend + CDP E2E tests (`tests/test_vault_api.py`, `tests/test_webui_vault_and_keybox.py`, plus full `tests/test_provider_frontend.py` and `tests/test_webui_setup_gate_source_e2e.py` regression pass).
- **Prerequisites:** Step 3, Step 4.

### Step 6 — Tier 1 Boundary Guard, Seeds/Docs Sync & Full Verification Artifacts
- **Modules:** `scripts/checks/check-tier1.sh`, `thyca/seeds/guides/read_before_config.md`, `thyca/seeds/prompts/rules.md`, `thyca/seeds/skills/create-mcp-tool/SKILL.md`, `thyca/seeds/skills-team/create-mcp-tool/SKILL.md`, `.agents/{FEATURE_MAP,PROJECT_CONTEXT,AGENT_RULES}.md`
- **Deliverables:**
  - Add Tier 1 static guardrail in `scripts/checks/check-tier1.sh` checking: (a) zero remaining `thyca.configs.auth` / `auth.json` runtime references, (b) `thyca/vault/` does not import `thyca.app` or `thyca.serve` and never mutates `os.environ`.
  - Update seed prompts/skills/guides and `.agents/` architecture docs to match live verified code.
  - Run full Tier 1 + Tier 2 + live runtime proof and export `.agents/artifacts/manifest.md`.
- **Prerequisites:** Steps 1–5.

---

## 6. Tier 1 Guardrails (0 Errors Required)

Every step and final sign-off must exit `0` on:
```bash
bash scripts/checks/check-tier1.sh
```
Covers:
1. `ruff check .` (0 errors)
2. `node --check` on all `.js`/`.mjs` files under `thyca/webui` and `tests`
3. Architectural boundary + version sync + new secret-boundary check (`thyca/vault/` isolation, no `auth.json` runtime refs, no `os.environ` secret mutation)
4. `scripts/checks/check-no-weakened-tests.sh`
5. `scripts/checks/check-comment-ban.sh`
6. `git diff --check`

---

## 7. Verification Artifacts (Tier 2 Definition of Done)

Export real runtime evidence to `.agents/artifacts/manifest.md` and validate with `bash scripts/checks/check-artifacts.sh .agents/artifacts`:

1. **Automated Suite:**
   - Focused new suites: `uv run pytest -q tests/test_vault_*.py tests/test_tool_gateway_keys.py tests/test_key_box_tools.py tests/test_per_bot_mcp.py tests/test_vault_api.py tests/test_webui_vault_and_keybox.py`
   - Full regression suite: `uv run pytest -q` (using isolated temp roots, never touching `~/.thyca`)
2. **Live Loopback Server + Real Crypto / Subprocess Proof (isolated temp root):**
   - Start real `thyca --serve` on isolated temp root + verify:
     - Boot locked -> verify `POST /api/config` returns `423 Locked` (Provider config untouched) -> `POST /api/vault/unlock` with `"thyca"` -> verify Provider screen saves/loads/tests keys cleanly via `secrets.db` -> `POST /api/vault/passphrase` rotate to custom passphrase -> `POST /api/vault/lock` -> reject `"thyca"` (`401`) -> unlock with custom passphrase (`200`).
     - Inspect raw `<temp_root>/secrets.db` bytes to prove **zero plaintext secret strings** appear on disk; verify file permissions are `0600`.
     - Bot `march7th` calls `request_key` -> WebUI/HTTP fulfills via `/api/bots/march7th/keys/fulfill` -> verify `conversations.db`, `timeline.jsonl`, and `GET /api/traces/...` contain **only `{{key:...}}`** and zero raw secret bytes.
     - `march7th` invokes a real local stdio MCP echo server passing `{{key:...}}` -> server receives resolved secret -> server echoes secret back -> `ToolGateway` scrubs secret to `[REDACTED:key:...]` before returning to LLM.
     - **Owner vs. Share proof:** Unshared bot (`other-bot` and `thyca`) attempting to resolve `{{key:march7th/discord_token}}` is **denied** -> `march7th` calls `share_key` -> User approves grant with narrowed target -> `thyca` resolves `{{key:march7th/discord_token}}` ONLY for the approved target, is **denied** for out-of-scope targets and **denied** re-sharing/deleting -> revoking grant immediately blocks `thyca`.
     - Passing any key handle to `bash` is **denied** by target binding.
     - Per-bot MCP server started with `env: {"BOT_TOKEN": "{{key:...}}"}` is **terminated automatically** on `POST /api/vault/lock`, key/grant revocation, and key TTL expiry.
3. **Real Headless Browser (CDP / `chromium_binary()`) Proof:**
   - Capture screenshots/DOM checks of:
     - Vault Unlock screen on locked loopback server (Light + Dark mode), confirming locked state does NOT push user into Provider setup.
     - Unlock -> Provider page saves/loads/verifies connection identically to baseline (`test_provider_frontend.py` + live CDP check).
     - Key Box card & Key Share Approval card rendered in bot DM -> submit/approve -> input cleared & card transitions to granted state -> verify DevTools/network/DOM contain no leaked secret after submit.
     - Bot Profile Keyring (`Sở hữu` with Share/Revoke + `Được chia sẻ`) + Per-Bot MCP panel & manual Vault Lock button.
4. **Independent Review Gate:**
   - Because this change owns cryptography, secret storage, access isolation, and cross-cutting runtime boundaries, an **independent code review** (`code-reviewer` skill) is mandatory before merge to `main`.
