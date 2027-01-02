from __future__ import annotations

import os
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.graph import build_graph

app = FastAPI(title="BusTrack Assistant API")
graph = build_graph()


class ChatRequest(BaseModel):
    thread_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class ApproveRequest(BaseModel):
    thread_id: str = Field(..., min_length=1)
    approve: bool


class ChannelMessageRequest(BaseModel):
    channel: str = Field(default="web", pattern="^(web|telegram|whatsapp)$")
    sender_id: str = Field(..., min_length=1)
    text: str = Field(..., min_length=1)


def _thread_config(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}


def _extract_pending_action(state_values: dict[str, Any]) -> Optional[dict[str, Any]]:
    return state_values.get("pending_action") or state_values.get("pending_approval")


def _extract_last_ai_text(state_values: dict[str, Any]) -> str:
    messages = state_values.get("messages") or []
    for msg in reversed(messages):
        msg_type = getattr(msg, "type", None)
        content = getattr(msg, "content", "")
        if msg_type == "ai" and isinstance(content, str) and content.strip():
            return content
    if messages:
        last = messages[-1]
        content = getattr(last, "content", "")
        if isinstance(content, str):
            return content
    return ""


def _run_turn(thread_id: str, user_text: str) -> dict[str, Any]:
    config = _thread_config(thread_id)
    state = graph.invoke({"messages": [HumanMessage(content=user_text)]}, config=config)
    snapshot = graph.get_state(config)
    values = snapshot.values if snapshot and snapshot.values else state
    pending = _extract_pending_action(values)
    reply = _extract_last_ai_text(values)
    if not reply and pending:
        reply = f"Approval required before running {pending.get('name', 'action')}."

    return {
        "thread_id": thread_id,
        "reply": reply,
        "pending_action": pending,
        "approval_status": values.get("approval_status"),
        "bus_id": values.get("bus_id"),
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    return _run_turn(req.thread_id, req.message)


@app.post("/approve")
def approve(req: ApproveRequest) -> dict[str, Any]:
    config = _thread_config(req.thread_id)
    snapshot = graph.get_state(config)
    if not snapshot or not snapshot.values:
        raise HTTPException(status_code=404, detail="Thread not found")

    values = snapshot.values
    pending = _extract_pending_action(values)

    if req.approve:
        graph.update_state(
            config,
            {"approved": True, "approval_status": "approved"},
            as_node="agent",
        )
        resumed = graph.invoke(None, config=config)
        final_values = graph.get_state(config).values or resumed
        return {
            "thread_id": req.thread_id,
            "status": "approved",
            "reply": _extract_last_ai_text(final_values),
            "pending_action": _extract_pending_action(final_values),
            "bus_id": final_values.get("bus_id"),
        }

    graph.update_state(
        config,
        {
            "approved": False,
            "approval_status": "rejected",
            "pending_action": None,
            "pending_approval": None,
        },
        as_node="approval",
    )
    final_values = graph.get_state(config).values or values
    return {
        "thread_id": req.thread_id,
        "status": "rejected",
        "reply": "Action rejected by reviewer.",
        "pending_action": None,
        "bus_id": final_values.get("bus_id"),
    }


@app.post("/channels/message")
def channel_message(req: ChannelMessageRequest) -> dict[str, Any]:
    thread_id = f"{req.channel}:{req.sender_id}"
    out = _run_turn(thread_id, req.text)
    return {"channel": req.channel, **out}


@app.post("/webhooks/telegram")
def telegram_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    message = payload.get("message") or payload.get("edited_message") or {}
    text = message.get("text")
    chat_obj = message.get("chat") or {}
    chat_id = chat_obj.get("id")
    if not text or chat_id is None:
        return {"ok": True, "ignored": True}

    thread_id = f"telegram:{chat_id}"
    out = _run_turn(thread_id, str(text))
    return {"ok": True, "chat_id": chat_id, **out}


@app.post("/webhooks/whatsapp")
def whatsapp_webhook(
    From: str = "",
    Body: str = "",
) -> PlainTextResponse:
    sender = From or "anonymous"
    text = Body.strip()
    if not text:
        return PlainTextResponse(
            "<Response><Message>Please send a bus number or request.</Message></Response>",
            media_type="application/xml",
        )
    out = _run_turn(f"whatsapp:{sender}", text)
    safe_reply = (
        out["reply"]
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return PlainTextResponse(
        f"<Response><Message>{safe_reply}</Message></Response>",
        media_type="application/xml",
    )


@app.get("/webchat", response_class=HTMLResponse)
def webchat() -> str:
    return """<!doctype html>
<html>
  <head><meta charset="utf-8"><title>BusTrack Web Chat</title></head>
  <body>
    <h2>BusTrack Assistant</h2>
    <div id="log" style="white-space:pre-wrap;border:1px solid #ccc;padding:12px;height:260px;overflow:auto;"></div>
    <input id="msg" placeholder="Ask about bus 101..." style="width:70%;" />
    <button onclick="sendMsg()">Send</button>
    <script>
      const threadId = "web:demo-user";
      async function sendMsg() {
        const input = document.getElementById("msg");
        const text = input.value.trim();
        if (!text) return;
        input.value = "";
        const log = document.getElementById("log");
        log.textContent += "\\nYou: " + text;
        const res = await fetch("/chat", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({thread_id: threadId, message: text})
        });
        const data = await res.json();
        log.textContent += "\\nBot: " + (data.reply || JSON.stringify(data));
        log.scrollTop = log.scrollHeight;
      }
    </script>
  </body>
</html>"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.api:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=False,
    )
