from langchain_core.messages import HumanMessage

from app.graph import build_graph


def test_graph_runs_end_to_end_lookup():
    app = build_graph()
    result = app.invoke({"messages": [HumanMessage(content="check bus 101")]})
    assert "messages" in result
    assert len(result["messages"]) >= 2
    assert result.get("bus_id") == 101
    assert result["messages"][-1].content