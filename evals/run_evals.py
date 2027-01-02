from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)
CONV_PATH = Path("evals/conversations.yaml")
REPORT_PATH = Path("EVALS.md")


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- id:"):
            if current:
                cases.append(current)
            current = {"id": line.split(":", 1)[1].strip()}
        elif current is not None and ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val.startswith("[") and val.endswith("]"):
                current[key] = json.loads(val)
            elif val.lower() == "true":
                current[key] = True
            elif val.lower() == "false":
                current[key] = False
            else:
                current[key] = val.strip('"').strip("'")
    if current:
        cases.append(current)
    return cases



def run_case(c: dict[str, Any]) -> tuple[bool, str]:
    ctype = c.get("type", "channel")
    if ctype == "health":
        r = client.get("/health")
        return r.status_code == 200 and r.json() == {"ok": True}, f"health={r.status_code}"
    if ctype == "chat_empty":
        r = client.post("/chat", json={"thread_id": "", "message": "   "})
        return r.status_code in (400, 422), f"status={r.status_code}"
    if ctype == "chat_blank_msg":
        r = client.post("/chat", json={"thread_id": "valid-1", "message": ""})
        return r.status_code in (400, 422), f"status={r.status_code}"
    if ctype == "approve_missing":
        r = client.post("/approve", json={"thread_id": "missing-999", "approve": True})
        return r.status_code == 404, f"status={r.status_code}"
    if ctype == "bad_channel":
        r = client.post("/channels/message", json={"channel": "sms", "sender_id": "u1", "text": "hi"})
        return r.status_code == 422, f"status={r.status_code}"
    if ctype == "telegram_ignored":
        r = client.post("/webhooks/telegram", json={"update_id": 12345})
        return r.status_code == 200 and r.json().get("ignored") is True, "ignored"
    if ctype == "telegram_msg":
        r = client.post("/webhooks/telegram", json={"message": {"chat": {"id": 777}, "text": "check bus 101"}})
        return r.status_code == 200, f"status={r.status_code}"
    if ctype == "whatsapp_empty":
        r = client.post("/webhooks/whatsapp", data={"From": "whatsapp:+919999999999", "Body": ""})
        return r.status_code == 200 and "<Response>" in r.text, "twiml_empty"
    if ctype == "whatsapp_msg":
        r = client.post("/webhooks/whatsapp", data={"From": "whatsapp:+919999999999", "Body": "check bus 101"})
        return r.status_code == 200 and "<Response>" in r.text, "twiml_reply"

    last = None
    for msg in c.get("messages", []):
        last = client.post(
            "/channels/message",
            json={"channel": c["channel"], "sender_id": c["sender_id"], "text": msg},
        )
        if last.status_code != 200:
            return False, f"status={last.status_code}"
    data = last.json() if last is not None else {}
    tid = str(data.get("thread_id", ""))
    if "expect_prefix" in c and not tid.startswith(c["expect_prefix"]):
        return False, f"bad_thread={tid}"
    if c.get("reject"):
        r = client.post("/approve", json={"thread_id": tid, "approve": False})
        return r.status_code == 200 and r.json().get("status") == "rejected", "rejected"
    if c.get("approve"):
        r = client.post("/approve", json={"thread_id": tid, "approve": True})
        return r.status_code == 200 and r.json().get("status") == "approved", "approved"
    return True, f"thread={tid}"


def main() -> None:
    cases = load_cases(CONV_PATH)
    passed = 0
    failures: list[str] = []
    for c in cases:
        ok, detail = run_case(c)
        if ok:
            passed += 1
        else:
            failures.append(f"{c['id']}:{detail}")

    total = len(cases)
    rate = f"{(passed / total * 100):.1f}%" if total else "0.0%"
    fail_summary = ", ".join(failures[:3]) if failures else "None"
    fix_summary = "Investigate failing cases" if failures else "All scripted evals green"
    run_row = f"| v1 | {date.today().isoformat()} | {rate} ({passed}/{total}) | {fail_summary} | {fix_summary} |"

    existing = REPORT_PATH.read_text(encoding="utf-8") if REPORT_PATH.exists() else ""
    if "| v1 |" in existing:
        updated = re.sub(r"\| v1 \|[^\n]*", run_row, existing, count=1)
    else:
        updated = (
            "# Evals (Days 14-15)\n\n"
            "Test conversations: `evals/conversations.yaml` (24 cases). Run `python evals/run_evals.py`.\n\n"
            "| Run | Date | Pass rate | Main failures | Fix |\n"
            "|---|---|---|---|---|\n"
            f"{run_row}\n"
            "| v2 (after tracing) | | | | |\n"
        )
    REPORT_PATH.write_text(updated, encoding="utf-8")
    print(f"Evals complete: {passed}/{total} ({rate})")


if __name__ == "__main__":
    main()
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))