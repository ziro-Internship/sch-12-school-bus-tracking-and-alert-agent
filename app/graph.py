from __future__ import annotations

from pathlib import Path
from typing import Literal

from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.llm import get_llm
from app.state import AgentState
from app.tools import TOOLS

_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "system.md"
_MAX_TOOL_TURNS = 6


def load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8").strip()
    return (
        "You are BusTrack Assistant. Use tools to check bus status, "
        "respect privacy, and keep risky actions behind human approval."
    )


def assistant_node(state: AgentState) -> AgentState:
    llm = get_llm().bind_tools(TOOLS)
    messages = list(state.get("messages", []))
    system_prompt = load_system_prompt()

    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=system_prompt), *messages]

    response = llm.invoke(messages)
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


def tools_node(state: AgentState) -> AgentState:
    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    if not tool_calls:
        return {"messages": []}

    runner = ToolNode(TOOLS)
    return runner.invoke(state)


def route_after_assistant(state: AgentState) -> Literal["tools", "__end__"]:
    if int(state.get("turn_count", 0)) >= _MAX_TOOL_TURNS:
        return END

    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    if tool_calls:
        return "tools"
    return END


def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("assistant", assistant_node)
    builder.add_node("tools", tools_node)

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges(
        "assistant",
        route_after_assistant,
        {
            "tools": "tools",
            END: END,
        },
    )
    builder.add_edge("tools", "assistant")
    return builder.compile()


graph = build_graph()