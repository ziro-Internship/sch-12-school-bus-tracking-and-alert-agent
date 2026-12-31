import json

from app.tools.bus_tools import (
    db_lookup_bus,
    get_bus_status,
    search_transport,
    search_transport_records,
)


def test_db_lookup_bus_with_tmp_sqlite(tmp_path):
    db_file = tmp_path / "test_bus.db"
    data = db_lookup_bus(101, db_path=db_file)
    assert data is not None
    assert data["bus"]["registration_number"] == "TEST-BUS-101"
    assert data["latest_gps"]["recorded_at"] == "2026-12-16T07:56:00+05:30"
    assert len(data["stops"]) == 2


def test_db_lookup_bus_missing(tmp_path):
    db_file = tmp_path / "test_bus.db"
    assert db_lookup_bus(9999, db_path=db_file) is None


def test_search_transport_records_and_limit(tmp_path):
    db_file = tmp_path / "test_bus.db"
    hits = search_transport_records("North", limit=5, db_path=db_file)
    assert any(h["entity"] == "route" and h["label"] == "North Route" for h in hits)
    assert len(search_transport_records("a", limit=1, db_path=db_file)) == 1


def test_tool_wrappers_return_json():
    status = json.loads(get_bus_status.invoke({"bus_id": 101}))
    assert status["bus"]["bus_id"] == 101

    empty = json.loads(search_transport.invoke({"query": "   "}))
    assert empty == []