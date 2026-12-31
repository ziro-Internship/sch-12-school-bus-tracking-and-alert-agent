import json

from app.tools import NEEDS_APPROVAL, TOOLS
from app.tools.ops_tools import (
    add_calendar_event,
    create_transport_document,
    create_transport_payment,
    queue_parent_notification,
    schedule_transport_event,
)


def test_queue_parent_notification_creates_pending_approval(tmp_path):
    db_file = tmp_path / "ops_test.db"
    res = queue_parent_notification(
        bus_id=101,
        recipient_contact_id="PARENT-DEMO-01",
        notification_type="delay",
        message="Bus 101 is delayed by 10 minutes.",
        student_id=501,
        db_path=db_file,
    )
    assert res["status"] == "pending_approval"
    assert res["notification_id"] == 1


def test_create_transport_payment_and_validation(tmp_path):
    db_file = tmp_path / "ops_test.db"
    ok = create_transport_payment(student_id=501, amount_inr=1500, month_label="Dec 2026", db_path=db_file)
    assert ok["status"] == "pending_approval"
    assert ok["amount_inr"] == 1500.0

    bad = create_transport_payment(student_id=501, amount_inr=0, month_label="Dec 2026", db_path=db_file)
    assert "error" in bad


def test_add_calendar_event(tmp_path):
    db_file = tmp_path / "ops_test.db"
    res = add_calendar_event(
        title="Bus 101 Brake Inspection",
        event_date="2026-12-22",
        route_id=1,
        notes="Quarterly safety check",
        db_path=db_file,
    )
    assert res["event_id"] == 1
    assert res["route_id"] == 1


def test_create_transport_document(tmp_path):
    db_file = tmp_path / "ops_test.db"
    res = create_transport_document(
        doc_type="incident_report",
        title="Traffic Diversion Notice",
        content="North Route diverted near Junction A.",
        db_path=db_file,
    )
    assert res["doc_id"] == 1
    assert res["doc_type"] == "incident_report"


def test_ops_tools_registered_and_approval_gated():
    names = {t.name for t in TOOLS}
    assert {
        "send_parent_alert",
        "record_bus_fee_payment",
        "schedule_transport_event",
        "generate_transport_document",
    }.issubset(names)
    assert {"send_parent_alert", "record_bus_fee_payment"}.issubset(NEEDS_APPROVAL)

    ev = json.loads(
        schedule_transport_event.invoke({"title": "Demo Event", "event_date": "2026-12-25"})
    )
    assert ev["title"] == "Demo Event"
    