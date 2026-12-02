from unittest.mock import MagicMock, patch

import requests

from cli_agent_orchestrator.services import everos_memory as em


def test_disabled_without_env(monkeypatch):
    monkeypatch.delenv("CAO_EVEROS_URL", raising=False)
    assert em.store("x", session_id="s") is False
    assert em.recall("q") == []


def test_store_posts_add_and_flush(monkeypatch):
    monkeypatch.setenv("CAO_EVEROS_URL", "http://e:1/")
    with patch.object(em.requests, "post") as post:
        assert em.store("fact", session_id="cao:global:k") is True
    urls = [c.args[0] for c in post.call_args_list]
    assert urls == ["http://e:1/api/v2/memory/add", "http://e:1/api/v2/memory/flush"]


def test_recall_parses_episodes(monkeypatch):
    monkeypatch.setenv("CAO_EVEROS_URL", "http://e:1")
    resp = MagicMock()
    resp.json.return_value = {"data": {"episodes": [{"subject": "S", "episode": "body"}]}}
    with patch.object(em.requests, "post", return_value=resp):
        assert em.recall("q") == ["S: body"]


def test_failures_swallowed(monkeypatch):
    monkeypatch.setenv("CAO_EVEROS_URL", "http://e:1")
    with patch.object(em.requests, "post", side_effect=requests.ConnectionError("down")):
        assert em.store("x", session_id="s") is False
        assert em.recall("q") == []
