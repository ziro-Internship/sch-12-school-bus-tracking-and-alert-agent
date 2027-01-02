from langchain_core.messages import HumanMessage

from app.graph import build_graph


def test_graph_runs_end_to_end_lookup():
    app = build_graph()
    config = {"configurable": {"thread_id": "e2e-bus-101"}}
    result = app.invoke(
        {"messages": [HumanMessage(content="check bus 101")]},
        config=config,
    )
    assert "messages" in result
    assert len(result["messages"]) >= 2
    assert result.get("bus_id") == 101
    assert result["messages"][-1].content
