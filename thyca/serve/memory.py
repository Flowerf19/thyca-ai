"""Memory POST endpoints for the webui server (split from serve.py)."""
from __future__ import annotations

from thyca.memories.archived import ArchiveError
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import TASK_STATUSES


def memory_endpoint(facade: MemoryFacade, kind: str, payload: dict) -> tuple[int, dict]:
    """One ``POST /api/memory/*`` action → ``(status, body)``.

    Shared body-parse/memory-id handling lives in the handler; this carries
    only the per-kind facade call and its error mapping.
    """
    if kind == "canonical":
        name = payload.get("name")
        content = payload.get("content")
        if not isinstance(name, str) or not isinstance(content, str):
            return 400, {"error": "invalid body"}
        try:
            facade.write_canonical(name, content)
        except ArchiveError as exc:
            return 400, {"error": str(exc)}
        except Exception:
            return 503, {"error": "write failed"}
        return 200, {"ok": True}

    sid = payload.get("memory_id")
    if not isinstance(sid, str) or not sid.strip():
        return 400, {"error": "invalid memory_id"}
    sid = sid.strip()
    try:
        if kind == "forget":
            result = facade.forget(sid)
            body = {"ok": True}
            if result.profile_lines:
                body["profile_lines"] = result.profile_lines
            return 200, body
        if kind == "reinforce":
            importance = payload.get("importance")
            try:
                importance_value = int(importance) if importance is not None else None
            except (TypeError, ValueError):
                return 400, {"error": "invalid importance"}
            expires = facade.reinforce(sid, importance_value)
            return 200, {"ok": True, "expires_at": expires}
        topic = payload.get("topic")
        summary = payload.get("summary")
        content = payload.get("content")
        status = payload.get("status")
        if topic is None and summary is None and status is None:
            return 400, {"error": "nothing to update"}
        if status is not None:
            if status not in TASK_STATUSES:
                return 400, {"error": "invalid status"}
            meta = facade.entry_meta(sid)
            if meta is None:
                return 404, {"error": "memory not found"}
            if meta.task is None:
                return 400, {"error": "not a task"}
        facade.update(sid, topic=topic, summary=summary, content=content, status=status)
        return 200, {"ok": True}
    except ValueError as exc:
        return 400, {"error": str(exc)}
    except ArchiveError:
        return 404, {"error": "memory not found"}
    except Exception:
        return 503, {"error": f"{kind} failed"}
