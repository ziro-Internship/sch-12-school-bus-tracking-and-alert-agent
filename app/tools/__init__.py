"""Your agent's tools (Days 6-7). Add each new tool to TOOLS."""
from app.tools.bus_tools import get_bus_status, search_transport
from app.tools.example_tool import lookup_record, send_message

TOOLS = [get_bus_status, search_transport, lookup_record, send_message]

# Tools that change something in the real world need a human "yes" first (Day 11).
NEEDS_APPROVAL = {"send_message"}