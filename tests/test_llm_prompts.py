from pathlib import Path

from app.llm import OfflineLLM, invoke_with_structured_output
from app.schemas import AgentReply
from app.tools import TOOLS


def test_system_prompt_exists_and_has_rules():
    prompt_path = Path(__file__).resolve().parents[1] / "app" / "prompts" / "system.md"
    content = prompt_path.read_text(encoding="utf-8")
    assert "BusTrack Assistant" in content
    assert "approval" in content.lower()


def test_offline_llm_binds_and_calls_bus_tool():
    llm = OfflineLLM().bind_tools(TOOLS)
    msg = llm.invoke([{"role": "user", "content": "check bus 101"}]) if False else llm.invoke(
        [__import__("langchain_core.messages", fromlist=["HumanMessage"]).HumanMessage(content="check bus 101")]
    )
    assert msg.tool_calls
    assert msg.tool_calls[0]["name"] == "get_bus_status"
    assert msg.tool_calls[0]["args"]["bus_id"] == 101


def test_structured_output_agent_reply():
    reply = invoke_with_structured_output(
        "Bus 101 has a delay alert pending approval",
        schema=AgentReply,
        llm=OfflineLLM(),
    )
    assert isinstance(reply, AgentReply)
    assert reply.requires_approval is True