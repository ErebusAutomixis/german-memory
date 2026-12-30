"""Local-only dated study planner. Planned tasks are not assessment evidence."""
from __future__ import annotations

import re
from datetime import date

CALENDAR_SCHEMA = """
CREATE TABLE IF NOT EXISTS calendar_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    planned_date TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'other',
    minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 480),
    status TEXT NOT NULL DEFAULT 'planned'
        CHECK(status IN ('planned','completed','skipped')),
    CHECK(length(title) BETWEEN 1 AND 160)
);
CREATE INDEX IF NOT EXISTS idx_calendar_tasks_date ON calendar_tasks(planned_date);
"""
CATEGORIES = {"grammar", "reading", "writing", "listening", "speaking",
              "anki", "textbook", "pronunciation", "other"}
STATUSES = {"planned", "completed", "skipped"}


def validate_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Date must use YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Invalid calendar date") from exc
    return value


def calendar_tasks(conn):
    return [dict(row) for row in conn.execute(
        "SELECT id,planned_date,title,category,minutes,status "
        "FROM calendar_tasks ORDER BY planned_date,id")]


def apply_calendar_action(conn, payload):
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    action = payload.get("action")
    if action == "create":
        planned_date = validate_day(payload.get("date"))
        title = payload.get("title")
        if not isinstance(title, str) or not (1 <= len(title.strip()) <= 160):
            raise ValueError("Title must contain 1-160 characters")
        category = payload.get("category", "other")
        if category not in CATEGORIES:
            raise ValueError("Invalid category")
        minutes = payload.get("minutes")
        if type(minutes) is not int or not (1 <= minutes <= 480):
            raise ValueError("Duration must be between 1 and 480 minutes")
        cur = conn.execute(
            "INSERT INTO calendar_tasks(planned_date,title,category,minutes) "
            "VALUES(?,?,?,?)", (planned_date, title.strip(), category, minutes))
        return {"ok": True, "id": cur.lastrowid}
    if action in ("status", "delete"):
        rid = payload.get("id")
        if type(rid) is not int or rid <= 0:
            raise ValueError("Invalid calendar task ID")
        if action == "status":
            status = payload.get("status")
            if status not in STATUSES:
                raise ValueError("Invalid calendar status")
            result = conn.execute("UPDATE calendar_tasks SET status=? WHERE id=?",
                                  (status, rid))
        else:
            result = conn.execute("DELETE FROM calendar_tasks WHERE id=?", (rid,))
        if result.rowcount != 1:
            raise LookupError("Calendar task not found")
        return {"ok": True}
    raise ValueError("Unknown calendar action")
