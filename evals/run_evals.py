from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)
CASES_PATH = Path("evals/cases.json")
REPORT_PATH = Path("EVALS.md")


def run_case(case: dict[str, Any]) -> tuple[bool, str]:
    ctype = case.get("type", "channel_turn")

    if ctype == "health":
        resp = client.get("/health")
        ok = resp.status_code == case["expect_status"] and resp.json() == case["expect_json"]
        return ok, f"status={resp.status_code} body={resp.json()}"

    if ctype == "chat_raw":
        resp = client.post("/chat", json=case["payload"])
        expected = case["expect_status"]
        ok = resp.status_code in expected if isinstance(expected, list) else resp.status_code == expected
        return ok, f"status={resp.status_code}"

    if ctype == "approve_raw":
        resp = client.post("/approve", json=case["payload"])
        ok = resp.status_code == case["expect_status"]
        return ok, f"status={resp.status_code}"

    if ctype == "channel_raw":
        resp = client.post("/channels/message", json=case["payload"])
        ok = resp.status_code == case["expect_status"]
        return ok, f"status={resp.status_code}"

    if ctype == "telegram_raw":
        resp = client.post("/webhooks/telegram", json=case["payload"])
        ok = resp.status_code == case["expect_status"]
        if case.get("expect_ignored"):
            ok = ok and resp.json().get("ignored") is True
        return ok, f"status={resp.status_code} keys={list(resp.json().keys())}"

    if ctype == "whatsapp_raw":
        resp = client.post("/webhooks/whatsapp", data=case["data"])
        ok = resp.status_code == case["expect_status"]
        if case.get("expect_xml"):
            ok = ok and "<Response>" in resp.text
        return ok, f"status={resp.status_code} xml={'<Response>' in resp.text}"

    # Default: multi-turn channel conversation
    last_resp = None
    for msg in case["messages"]:
        last_resp = client.post(
            "/channels/message",
            json={
                "channel": case["channel"],
                "sender_id": case["sender_id"],
                "text": msg,
            },
        )
        if last_resp.status_code != case.get("expect_status", 200):
            return False, f"status={last_resp.status_code}"

    data = last_resp.json() if last_resp is not None else {}

    if "expect_thread_prefix" in case:
        if not str(data.get("thread_id", "")).startswith(case["expect_thread_prefix"]):
            return False, f"unexpected thread_id={data.get('thread_id')}"

    if case.get("reject_after"):
        rej = client.post("/approve", json={"thread_id": data["thread_id"], "approve": False})
        ok = rej.status_code == 200 and rej.json().get("status") == "rejected"
        return ok, f"reject_status={rej.status_code} state={rej.json().get('status')}"

    if case.get("expect_approve_flow"):
        apr = client.post("/approve", json={"thread_id": data["thread_id"], "approve": True})
        ok = apr.status_code == 200 and apr.json().get("status") == "approved"
        return ok, f"approve_status={apr.status_code} state={apr.json().get('status')}"

    return True, f"status=200 thread_id={data.get('thread_id')}"


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    results = []
    passed = 0

    for c in cases:
        ok, detail = run_case(c)
        if ok:
            passed += 1
        results.append((c["id"], c["category"], "PASS" if ok else "FAIL", detail))

    total = len(results)
    rate = (passed / total * 100) if total else 0.0

    lines = [
        "# EVALS.md — School Bus Tracking & Alert Agent",
        "",
        f"**Date:** 2026-12-27  ",
        f"**Total Cases:** {total}  ",
        f"**Passed:** {passed}  ",
        f"**Failed:** {total - passed}  ",
        f"**Pass Rate:** {rate:.1f}%",
        "",
        "## Results Summary",
        "",
        "| ID | Category | Result | Details |",
        "| --- | --- | --- | --- |",
    ]
    for cid, cat, res, detail in results:
        lines.append(f"| {cid} | {cat} | {res} | {detail} |")

    lines.extend([
        "",
        "## How to Re-run",
        "",
        "```bash",
        "python evals/run_evals.py",
        "```",
        "",
    ])

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Evals complete: {passed}/{total} passed ({rate:.1f}%) -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
