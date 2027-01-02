from __future__ import annotations

from typing import Annotated, Any, Optional
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    pending_action: Optional[dict[str, Any]]
    pending_approval: Optional[dict[str, Any]]
    approved: Optional[bool]
    approval_status: Optional[str]
    bus_id: Optional[int]
    intent: Optional[str]
    turn_count: int
