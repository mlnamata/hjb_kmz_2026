"""SQLite úložiště revizí lékaře + append-only audit log (human-in-the-loop, důvěryhodnost).

Každá akce (potvrzení / oprava / nejasné) se ukládá s důvodem, autorem, časem, verzí modelu.
Opravy jsou zároveň trénovací zpětná vazba (export: GET /feedback.csv).
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.getenv("KMZ_DB", Path(__file__).resolve().parents[2] / "data" / "kmz.sqlite"))
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, case_id TEXT NOT NULL, action TEXT NOT NULL,
        grade TEXT, model_grade TEXT, model_version TEXT, reason TEXT, reviewer TEXT, payload TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS audit_case ON audit(case_id)")
    return c


def add(case_id: str, action: str, grade: str | None, model_grade: str, model_version: str,
        reason: str = "", reviewer: str = "lekar", payload: dict | None = None) -> dict:
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _lock, _conn() as c:
        c.execute("INSERT INTO audit (ts, case_id, action, grade, model_grade, model_version, reason, reviewer, payload) "
                  "VALUES (?,?,?,?,?,?,?,?,?)",
                  (ts, case_id, action, grade, model_grade, model_version, reason, reviewer, json.dumps(payload or {}, ensure_ascii=False)))
    return {"ts": ts, "case_id": case_id, "action": action, "grade": grade, "model_grade": model_grade,
            "model_version": model_version, "reason": reason, "reviewer": reviewer}


def history(case_id: str) -> list[dict]:
    with _lock, _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM audit WHERE case_id=? ORDER BY id", (case_id,))]


def latest_reviews() -> dict[str, dict]:
    """Poslední revizní akce pro každý případ."""
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM audit WHERE id IN (SELECT MAX(id) FROM audit WHERE action IN "
                         "('confirm','correct','unclear') GROUP BY case_id)")
        return {r["case_id"]: dict(r) for r in rows}


def all_rows() -> list[dict]:
    with _lock, _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM audit ORDER BY id")]
