from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "bus_tracking.db"


def _connect(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def ensure_bus_db(db_path: Path = DEFAULT_DB) -> Path:
    """Create the DATA_SCHEMA.md SQLite tables and seed synthetic rows if empty."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS routes (
                route_id INTEGER PRIMARY KEY,
                route_name TEXT UNIQUE NOT NULL,
                start_location TEXT NOT NULL,
                end_location TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS buses (
                bus_id INTEGER PRIMARY KEY,
                registration_number TEXT UNIQUE NOT NULL,
                route_id INTEGER NOT NULL REFERENCES routes(route_id),
                driver_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
            );
            CREATE TABLE IF NOT EXISTS stops (
                stop_id INTEGER PRIMARY KEY,
                route_id INTEGER NOT NULL REFERENCES routes(route_id),
                stop_name TEXT NOT NULL,
                stop_order INTEGER NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                scheduled_time TEXT NOT NULL,
                UNIQUE(route_id, stop_order)
            );
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY,
                student_code TEXT UNIQUE NOT NULL,
                student_display_name TEXT NOT NULL,
                pickup_stop_id INTEGER NOT NULL REFERENCES stops(stop_id),
                dropoff_stop_id INTEGER NOT NULL REFERENCES stops(stop_id),
                parent_contact_id TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS gps_locations (
                location_id INTEGER PRIMARY KEY,
                bus_id INTEGER NOT NULL REFERENCES buses(bus_id),
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                speed_kmh REAL NOT NULL,
                recorded_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'simulated'
            );
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM buses").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO routes VALUES (?, ?, ?, ?, ?)",
                [
                    (1, "North Route", "School Campus A", "North Test Stop", 1),
                    (2, "East Route", "School Campus A", "East Test Stop", 1),
                ],
            )
            conn.executemany(
                "INSERT INTO buses VALUES (?, ?, ?, ?, ?)",
                [
                    (101, "TEST-BUS-101", 1, "Driver Demo A", "active"),
                    (102, "TEST-BUS-102", 2, "Driver Demo B", "active"),
                ],
            )
            conn.executemany(
                "INSERT INTO stops VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (11, 1, "North Test Stop 1", 1, 17.4500, 78.3800, "08:00"),
                    (12, 1, "North Test Stop 2", 2, 17.4550, 78.3850, "08:10"),
                    (21, 2, "East Test Stop 1", 1, 17.4600, 78.3900, "08:05"),
                ],
            )
            conn.executemany(
                "INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (501, "DEMO-STU-501", "Student Demo A", 11, 12, "PARENT-DEMO-01", 1),
                    (502, "DEMO-STU-502", "Student Demo B", 21, 21, "PARENT-DEMO-02", 1),
                ],
            )
            conn.executemany(
                "INSERT INTO gps_locations VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (9001, 101, 17.4510, 78.3810, 24.5, "2026-12-16T07:52:00+05:30", "simulated"),
                    (9002, 101, 17.4530, 78.3830, 21.0, "2026-12-16T07:56:00+05:30", "simulated"),
                    (9003, 102, 17.4610, 78.3910, 18.0, "2026-12-16T07:54:00+05:30", "simulated"),
                ],
            )
    return db_path


def db_lookup_bus(bus_id: int, db_path: Path = DEFAULT_DB) -> dict[str, Any] | None:
    ensure_bus_db(db_path)
    with _connect(db_path) as conn:
        bus = conn.execute(
            """
            SELECT b.bus_id, b.registration_number, b.driver_name, b.status,
                   r.route_id, r.route_name
            FROM buses b
            JOIN routes r ON r.route_id = b.route_id
            WHERE b.bus_id = ?
            """,
            (bus_id,),
        ).fetchone()
        if not bus:
            return None
        gps = conn.execute(
            """
            SELECT latitude, longitude, speed_kmh, recorded_at, source
            FROM gps_locations
            WHERE bus_id = ?
            ORDER BY recorded_at DESC, location_id DESC
            LIMIT 1
            """,
            (bus_id,),
        ).fetchone()
        stops = conn.execute(
            """
            SELECT stop_id, stop_name, stop_order, scheduled_time
            FROM stops
            WHERE route_id = ?
            ORDER BY stop_order ASC
            """,
            (bus["route_id"],),
        ).fetchall()
        return {
            "bus": dict(bus),
            "latest_gps": dict(gps) if gps else None,
            "stops": [dict(s) for s in stops],
        }


def search_transport_records(
    query: str,
    limit: int = 5,
    db_path: Path = DEFAULT_DB,
) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()
    if not q or limit <= 0:
        return []
    ensure_bus_db(db_path)
    pattern = f"%{q}%"
    results: list[dict[str, Any]] = []
    with _connect(db_path) as conn:
        for row in conn.execute(
            """
            SELECT 'route' AS entity, route_id AS id, route_name AS label, start_location AS detail
            FROM routes
            WHERE LOWER(route_name) LIKE ? OR LOWER(start_location) LIKE ? OR LOWER(end_location) LIKE ?
            """,
            (pattern, pattern, pattern),
        ):
            results.append(dict(row))
        for row in conn.execute(
            """
            SELECT 'stop' AS entity, stop_id AS id, stop_name AS label, scheduled_time AS detail
            FROM stops
            WHERE LOWER(stop_name) LIKE ?
            """,
            (pattern,),
        ):
            results.append(dict(row))
        for row in conn.execute(
            """
            SELECT 'bus' AS entity, bus_id AS id, registration_number AS label, driver_name AS detail
            FROM buses
            WHERE LOWER(registration_number) LIKE ? OR LOWER(driver_name) LIKE ?
            """,
            (pattern, pattern),
        ):
            results.append(dict(row))
        for row in conn.execute(
            """
            SELECT 'student' AS entity, student_id AS id, student_display_name AS label, student_code AS detail
            FROM students
            WHERE LOWER(student_display_name) LIKE ? OR LOWER(student_code) LIKE ?
            """,
            (pattern, pattern),
        ):
            results.append(dict(row))
    return results[:limit]


@tool
def get_bus_status(bus_id: int) -> str:
    """Look up a bus, its route, stops, and latest GPS telemetry from SQLite as JSON."""
    payload = db_lookup_bus(bus_id)
    if payload is None:
        return json.dumps({"error": f"bus_id {bus_id} not found"})
    return json.dumps(payload, ensure_ascii=False)


@tool
def search_transport(query: str, limit: int = 5) -> str:
    """Search routes, stops, buses, and students by keyword. Returns up to limit matches as JSON."""
    return json.dumps(search_transport_records(query, limit=limit), ensure_ascii=False)