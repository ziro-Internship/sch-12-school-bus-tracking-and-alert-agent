from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from app.tools.bus_tools import DEFAULT_DB, _connect, ensure_bus_db


def ensure_ops_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id INTEGER NOT NULL REFERENCES buses(bus_id),
            student_id INTEGER REFERENCES students(student_id),
            recipient_contact_id TEXT NOT NULL,
            notification_type TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_approval',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS approvals (
            approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
            notification_id INTEGER NOT NULL REFERENCES notifications(notification_id),
            reviewer_id TEXT NOT NULL,
            decision TEXT NOT NULL DEFAULT 'pending',
            review_note TEXT,
            reviewed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS fee_payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            amount_inr REAL NOT NULL,
            month_label TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_approval',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS calendar_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            event_date TEXT NOT NULL,
            route_id INTEGER REFERENCES routes(route_id),
            notes TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transport_documents (
            doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_type TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat()


def queue_parent_notification(
    bus_id: int,
    recipient_contact_id: str,
    notification_type: str,
    message: str,
    student_id: int | None = None,
    reviewer_id: str = "TRANSPORT-ADMIN-DEMO",
    db_path: Path = DEFAULT_DB,
) -> dict[str, Any]:
    ensure_bus_db(db_path)
    with _connect(db_path) as conn:
        ensure_ops_tables(conn)
        cur = conn.execute(
            """
            INSERT INTO notifications (
                bus_id, student_id, recipient_contact_id, notification_type, message, status, created_at
            ) VALUES (?, ?, ?, ?, ?, 'pending_approval', ?)
            """,
            (bus_id, student_id, recipient_contact_id, notification_type, message, _now_iso()),
        )
        notification_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO approvals (notification_id, reviewer_id, decision, review_note, reviewed_at)
            VALUES (?, ?, 'pending', 'Awaiting transport admin review', NULL)
            """,
            (notification_id, reviewer_id),
        )
    return {
        "notification_id": notification_id,
        "status": "pending_approval",
        "recipient_contact_id": recipient_contact_id,
        "notification_type": notification_type,
    }


def create_transport_payment(
    student_id: int,
    amount_inr: float,
    month_label: str,
    db_path: Path = DEFAULT_DB,
) -> dict[str, Any]:
    if amount_inr <= 0:
        return {"error": "amount_inr must be greater than 0"}
    ensure_bus_db(db_path)
    with _connect(db_path) as conn:
        ensure_ops_tables(conn)
        cur = conn.execute(
            """
            INSERT INTO fee_payments (student_id, amount_inr, month_label, status, created_at)
            VALUES (?, ?, ?, 'pending_approval', ?)
            """,
            (student_id, round(float(amount_inr), 2), month_label.strip(), _now_iso()),
        )
        payment_id = cur.lastrowid
    return {
        "payment_id": payment_id,
        "student_id": student_id,
        "amount_inr": round(float(amount_inr), 2),
        "month_label": month_label.strip(),
        "status": "pending_approval",
    }


def add_calendar_event(
    title: str,
    event_date: str,
    route_id: int | None = None,
    notes: str = "",
    db_path: Path = DEFAULT_DB,
) -> dict[str, Any]:
    if not title.strip() or not event_date.strip():
        return {"error": "title and event_date are required"}
    ensure_bus_db(db_path)
    with _connect(db_path) as conn:
        ensure_ops_tables(conn)
        cur = conn.execute(
            """
            INSERT INTO calendar_events (title, event_date, route_id, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title.strip(), event_date.strip(), route_id, notes.strip(), _now_iso()),
        )
        event_id = cur.lastrowid
    return {
        "event_id": event_id,
        "title": title.strip(),
        "event_date": event_date.strip(),
        "route_id": route_id,
    }


def create_transport_document(
    doc_type: str,
    title: str,
    content: str,
    db_path: Path = DEFAULT_DB,
) -> dict[str, Any]:
    if not doc_type.strip() or not title.strip():
        return {"error": "doc_type and title are required"}
    ensure_bus_db(db_path)
    with _connect(db_path) as conn:
        ensure_ops_tables(conn)
        cur = conn.execute(
            """
            INSERT INTO transport_documents (doc_type, title, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (doc_type.strip(), title.strip(), content.strip(), _now_iso()),
        )
        doc_id = cur.lastrowid
    return {
        "doc_id": doc_id,
        "doc_type": doc_type.strip(),
        "title": title.strip(),
    }


@tool
def send_parent_alert(
    bus_id: int,
    recipient_contact_id: str,
    notification_type: str,
    message: str,
    student_id: int | None = None,
) -> str:
    """Queue a parent alert (approaching, arrived, delay, or incident) for human approval. Returns JSON."""
    return json.dumps(
        queue_parent_notification(
            bus_id=bus_id,
            recipient_contact_id=recipient_contact_id,
            notification_type=notification_type,
            message=message,
            student_id=student_id,
        ),
        ensure_ascii=False,
    )


@tool
def record_bus_fee_payment(student_id: int, amount_inr: float, month_label: str) -> str:
    """Create a synthetic transport fee payment request pending approval. Returns JSON."""
    return json.dumps(
        create_transport_payment(student_id=student_id, amount_inr=amount_inr, month_label=month_label),
        ensure_ascii=False,
    )


@tool
def schedule_transport_event(title: str, event_date: str, route_id: int | None = None, notes: str = "") -> str:
    """Schedule a bus maintenance check, route change, or holiday event in the calendar table. Returns JSON."""
    return json.dumps(
        add_calendar_event(title=title, event_date=event_date, route_id=route_id, notes=notes),
        ensure_ascii=False,
    )


@tool
def generate_transport_document(doc_type: str, title: str, content: str) -> str:
    """Save a transport notice, incident report, or route memo as a document record. Returns JSON."""
    return json.dumps(
        create_transport_document(doc_type=doc_type, title=title, content=content),
        ensure_ascii=False,
    )