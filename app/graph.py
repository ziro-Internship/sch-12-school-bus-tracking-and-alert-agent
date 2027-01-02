vfrom __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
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
    messages = list(state.get("messages", []))
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []

    pending = state.get("pending_action")
    if not tool_calls and pending and state.get("approved") is True:
        ai_msg = AIMessage(content="", tool_calls=[pending])
        runner = ToolNode(TOOLS)
        result = runner.invoke({"messages": [*messages, ai_msg]})
        return {
            "messages": [ai_msg, *result.get("messages", [])],
            "pending_action": None,
            "pending_approval": None,
            "approval_status": "approved",
        }

    if not tool_calls:
        return {"messages": []}

    runner = ToolNode(TOOLS)
    result = runner.invoke(state)
    return {
        "messages": result.get("messages", []),
        "pending_action": None,
        "pending_approval": None,
    }


def route_after_assistant(state: AgentState) -> Literal["tools", "approval", "__end__"]:
    if int(state.get("turn_count", 0)) >= _MAX_TOOL_TURNS:
        return END

    messages = state.get("messages", [])
    last = messages[-1] if messages else None
    tool_calls = getattr(last, "tool_calls", None) or []
    if not tool_calls:
        return END

    if any(call.get("name") in _RISKY_TOOLS for call in tool_calls):
        if state.get("approved") is True:
            return "tools"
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
        "approved": None,
        "approval_status": "pending",
    }


def build_graph(llm: Any = None, checkpointer: Any = None):
    builder = StateGraph(AgentState)
    builder.add_node("agent", _make_assistant_node(llm))
    builder.add_node("tools", tools_node)
    builder.add_node("approval", approval_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        route_after_assistant,
        {
            "tools": "tools",
            "approval": "approval",
            END: END,
        },
    )
    builder.add_edge("tools", "agent")
    builder.add_edge("approval", END)

    memory = checkpointer if checkpointer is not None else MemorySaver()
    return builder.compile(checkpointer=memory)


graph = build_graph()