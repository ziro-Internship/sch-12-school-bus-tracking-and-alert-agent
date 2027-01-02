from __future__ import annotations

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from app.api import app
from app.graph import build_graph

client = TestClient(app)


def test_health_contract() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


def test_chat_rejects_empty_payload() -> None:
    resp = client.post("/chat", json={"thread_id": "", "message": "   "})
    assert resp.status_code in (400, 422)


def test_approve_unknown_thread_returns_404() -> None:
    resp = client.post("/approve", json={"thread_id": "missing-thread-xyz", "approve": True})
    assert resp.status_code == 404


def test_channel_rejects_unsupported_channel() -> None:
    resp = client.post(
        "/channels/message",
        json={"channel": "sms", "sender_id": "user-1", "text": "check bus 101"},
    )
    assert resp.status_code == 422


def test_telegram_webhook_ignores_non_message_payload() -> None:
    resp = client.post("/webhooks/telegram", json={"update_id": 999})
    assert resp.status_code == 200
    assert resp.json().get("ignored") is True


def test_whatsapp_webhook_handles_empty_body() -> None:
    resp = client.post("/webhooks/whatsapp", data={"From": "whatsapp:+910000000000", "Body": ""})
    assert resp.status_code == 200
    assert "<Response>" in resp.text


def test_thread_isolation_across_channels() -> None:
    r_web = client.post(
        "/channels/message",
        json={"channel": "web", "sender_id": "parent-1", "text": "check bus 101"},
    )
    r_tg = client.post(
        "/channels/message",
        json={"channel": "telegram", "sender_id": "parent-1", "text": "check bus 202"},
    )
    assert r_web.status_code == 200
    assert r_tg.status_code == 200
    assert r_web.json()["thread_id"] == "web:parent-1"
    assert r_tg.json()["thread_id"] == "telegram:parent-1"


def test_graph_retry_safe_invoke_with_thread_id() -> None:
    graph = build_graph()
    config = {"configurable": {"thread_id": "edge-retry-1"}}
    state = graph.invoke({"messages": [HumanMessage(content="check bus 101")]}, config=config)
    assert state is not None
