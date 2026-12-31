from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class AgentReply(BaseModel):
    summary: str = Field(description="Short factual answer for the user.")
    intent: Literal["lookup", "search", "alert", "payment", "calendar", "document", "general"] = "general"
    requires_approval: bool = False
    cited_ids: list[str] = Field(default_factory=list, description="Bus, route, stop, or student IDs referenced.")


class AlertDraft(BaseModel):
    bus_id: int
    notification_type: Literal["approaching", "arrived", "delay", "incident"]
    recipient_contact_id: str
    message: str
    needs_approval: bool = True