"""Optional EverOS bridge for CAO memory.

Off unless ``CAO_EVEROS_URL`` is set (e.g. ``http://localhost:18791``). When on,
CAO memory stores are mirrored to EverOS and EverOS recall is appended to the
terminal memory context. EverOS failures never break CAO memory: every call
swallows errors and logs a warning.
"""

from __future__ import annotations

import logging
import os
import re
import time
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)

_TIMEOUT = 5.0
_ID_RE = re.compile(r"[^A-Za-z0-9_.-]+")


def everos_url() -> Optional[str]:
    value = os.environ.get("CAO_EVEROS_URL", "").strip()
    return value.rstrip("/") if value else None


def _safe_id(value: str, fallback: str) -> str:
    return _ID_RE.sub("_", value or "").strip("_")[:64] or fallback


def _user_id() -> str:
    return _safe_id(os.environ.get("CAO_EVEROS_USER_ID", ""), "default")


def store(content: str, *, session_id: str, agent_id: str = "cao") -> bool:
    """Mirror one memory into EverOS. Returns True on success."""
    base = everos_url()
    if not base or not content.strip():
        return False
    user, agent = _user_id(), _safe_id(agent_id, "cao")
    now = int(time.time() * 1000)
    sid = _safe_id(session_id, "cao")[:128]
    body = {
        "session_id": sid,
        "messages": [
            {"sender_id": user, "role": "user", "timestamp": now, "content": content.strip()},
            {
                "sender_id": agent,
                "role": "assistant",
                "timestamp": now + 1,
                "content": f"Recorded by {agent} via CAO memory.",
            },
        ],
        "defer_extraction": False,
    }
    try:
        requests.post(
            f"{base}/api/v2/memory/add", json=body, timeout=30
        ).raise_for_status()
        requests.post(
            f"{base}/api/v2/memory/flush", json={"session_id": sid}, timeout=60
        ).raise_for_status()
        return True
    except requests.RequestException as exc:
        logger.warning("EverOS store failed: %s", exc)
        return False


def recall(query: str, *, top_k: int = 5) -> list[str]:
    """Return EverOS episode texts relevant to ``query`` (empty on any failure)."""
    base = everos_url()
    query = (query or "").strip()
    if not base or not query:
        return []
    body: dict[str, Any] = {
        "query": query,
        "top_k": max(1, min(top_k, 20)),
        "user_id": _user_id(),
        "include_profile": False,
    }
    try:
        resp = requests.post(f"{base}/api/v2/memory/search", json=body, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = (resp.json() or {}).get("data") or {}
    except (requests.RequestException, ValueError) as exc:
        logger.warning("EverOS recall failed: %s", exc)
        return []
    texts = []
    for ep in data.get("episodes") or []:
        if not isinstance(ep, dict):
            continue
        subject = (ep.get("subject") or "").strip()
        text = (ep.get("episode") or ep.get("summary") or "").strip()
        if subject and text:
            text = f"{subject}: {text}"
        if text or subject:
            texts.append(text or subject)
    return texts
