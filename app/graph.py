from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.llm import get_llm
from app.state import AgentState
from app.tools import TOOLS

_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "system.md"
_MAX_TOOL_TURNS = 6
_RISKY_TOOLS = {"send_message", "send_parent_alert", "record_bus_fee_payment"}


def load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8").strip()
    return (
        "You are BusTrack Assistant. Use tools to check bus status, "
        "respect privacy, and keep risky actions behind human approval."
    )


def _make_assistant_node(llm=None):
    def assistant_node(state: AgentState) -> AgentState:
        model = (llm or get_llm()).bind_tools(TOOLS)
        messages = list(state.get("messages", []))
        system_prompt = load_system_prompt()

        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=system_prompt), *messages]

        response = model.invoke(messages)
        bus_id = state.get("bus_id")
        for call in getattr(response, "tool_calls", None) or []:
            args = call.get("args") or {}
            if "bus_id" in args and args["bus_id"] is not None:
                try:
                    bus_id = int(args["bus_id"])
                except (TypeError, ValueError):
                    pass

        return {
            "messages": [response],
            "bus_id": bus_id,
            "turn_count": int(state.get("turn_count", 0)) + 1,
        }

    return assistant_node


def tools_node(state: AgentState) -> AgentState:
    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    if not tool_calls:
        return {"messages": []}

    runner = ToolNode(TOOLS)
    return runner.invoke(state)


def route_after_assistant(state: AgentState) -> Literal["tools", "approval", "__end__"]:
    if int(state.get("turn_count", 0)) >= _MAX_TOOL_TURNS:
        return END

    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    if not tool_calls:
        return END

    if any(call.get("name") in _RISKY_TOOLS for call in tool_calls):
        return "approval"
    return "tools"


def approval_node(state: AgentState) -> AgentState:
    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    risky = next((c for c in tool_calls if c.get("name") in _RISKY_TOOLS), None)
    return {
        "pending_action": risky,
        "pending_approval": risky,
        "approval_status": "pending",
    }


def build_graph(llm: Any = None):
    builder = StateGraph(AgentState)
    builder.add_node("assistant", _make_assistant_node(llm))
    builder.add_node("tools", tools_node)
    builder.add_node("approval", approval_node)

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges(
        "assistant",
        route_after_assistant,
        {
            "tools": "tools",
            "approval": "approval",
            END: END,
        },
    )
    builder.add_edge("tools", "assistant")
    builder.add_edge("approval", END)
    return builder.compile()


graph = build_graph()