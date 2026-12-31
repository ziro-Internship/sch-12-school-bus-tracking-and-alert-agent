"""Picks the language model and supports tool calling + structured outputs (Day 8)."""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any, TypeVar

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from pydantic import BaseModel

from app.schemas import AgentReply

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class OfflineLLM:
    """Rule-based stand-in for an LLM so tests and offline runs work without an API key."""

    def __init__(self) -> None:
        self._bound_tools: list[Any] = []

    def bind_tools(self, tools: list[Any]) -> "OfflineLLM":
        self._bound_tools = list(tools)
        return self

    def with_structured_output(self, schema: type[SchemaT]):
        return _OfflineStructuredRunner(schema)

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]
        if isinstance(last, ToolMessage):
            return AIMessage(content=f"Here is what I found: {last.content}")

        text = last.content if isinstance(last, HumanMessage) else ""
        text = text if isinstance(text, str) else str(text)

        bus_match = re.search(r"\bbus\s*#?(\d+)\b", text, re.I)
        if bus_match and self._has_tool("get_bus_status"):
            return _call("get_bus_status", {"bus_id": int(bus_match.group(1))})

        found = re.search(r"(?:find|look ?up|search)\s+(.+)", text, re.I)
        if found:
            query = found.group(1).strip(" .?!")
            tool_name = "search_transport" if self._has_tool("search_transport") else "lookup_record"
            return _call(tool_name, {"query": query})

        sent = re.search(r"(?:send|message)\s+(\w+)\s*[:,-]\s*(.+)", text, re.I)
        if sent:
            return _call("send_message", {"to": sent.group(1), "text": sent.group(2).strip()})

        return AIMessage(
            content="I can look up bus status ('bus 101'), search records ('find North'), or queue alerts ('send Ravi: delay')."
        )

    def _has_tool(self, name: str) -> bool:
        return any(getattr(t, "name", None) == name for t in self._bound_tools)


class _OfflineStructuredRunner:
    def __init__(self, schema: type[SchemaT]) -> None:
        self._schema = schema

    def invoke(self, messages: list[BaseMessage]) -> SchemaT:
        last_text = ""
        for msg in reversed(messages):
            if isinstance(msg, (HumanMessage, ToolMessage, AIMessage)) and msg.content:
                last_text = str(msg.content)
                break
        if self._schema is AgentReply:
            needs_approval = bool(re.search(r"\b(alert|delay|incident|payment|approve)\b", last_text, re.I))
            return self._schema(  # type: ignore[return-value]
                summary=last_text[:240] or "No details available.",
                intent="alert" if needs_approval else "general",
                requires_approval=needs_approval,
                cited_ids=re.findall(r"\b(?:BUS|STU|R)-?\d+\b", last_text, re.I),
            )
        raise ValueError(f"Unsupported offline structured schema: {self._schema.__name__}")


def _call(name: str, args: dict[str, Any]) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": f"call_{uuid.uuid4().hex[:8]}"}],
    )


def get_llm():
    model = os.getenv("LLM_MODEL", "").strip()
    if not model:
        return OfflineLLM()
    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0)


def invoke_with_structured_output(
    prompt: str,
    schema: type[SchemaT] = AgentReply,
    llm=None,
) -> SchemaT:
    """Return a validated Pydantic object using live structured output or offline fallback."""
    model = llm or get_llm()
    if hasattr(model, "with_structured_output"):
        structured = model.with_structured_output(schema)
        return structured.invoke([HumanMessage(content=prompt)])
    raw = model.invoke([HumanMessage(content=prompt)]).content
    data = json.loads(str(raw))
    return schema.model_validate(data)