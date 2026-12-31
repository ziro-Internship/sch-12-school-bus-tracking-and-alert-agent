"""Your agent's tools (Days 6-7). Add each new tool to TOOLS."""
from app.tools.bus_tools import get_bus_status, search_transport
from app.tools.example_tool import lookup_record, send_message
from app.tools.ops_tools import (
    generate_transport_document,
    record_bus_fee_payment,
    schedule_transport_event,
    send_parent_alert,
)

TOOLS = [
    get_bus_status,
    search_transport,
    send_parent_alert,
    record_bus_fee_payment,
    schedule_transport_event,
    generate_transport_document,
    lookup_record,
    send_message,
]

# Tools that change something in the real world need a human "yes" first (Day 11).
NEEDS_APPROVAL = {"send_message", "send_parent_alert", "record_bus_fee_payment"}