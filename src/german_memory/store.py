"""SQLite source of truth. No network services, tokens, or external dependencies."""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

SKILLS = ("reading", "comprehension", "pronunciation", "writing")

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sessions (
  day INTEGER PRIMARY KEY CHECK(day > 0),
  session_date TEXT NOT NULL,
  topic TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('in_progress','completed')),
  notes TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS checkpoint_tests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  skill TEXT NOT NULL CHECK(skill IN ('reading','comprehension','pronunciation','writing')),
  level TEXT NOT NULL CHECK(level IN ('A1','A2')),
  checkpoint INTEGER NOT NULL CHECK(checkpoint BETWEEN 1 AND 10),
  correct INTEGER NOT NULL CHECK(correct >= 0),
  total INTEGER NOT NULL CHECK(total > 0),
  has_audio INTEGER NOT NULL DEFAULT 0 CHECK(has_audio IN (0,1)),
  tested_on TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  CHECK(correct <= total)
);
CREATE TABLE IF NOT EXISTS exercises (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_day INTEGER REFERENCES sessions(day),
  source TEXT NOT NULL,
  topic TEXT NOT NULL,
  correct INTEGER NOT NULL CHECK(correct >= 0),
  total INTEGER NOT NULL CHECK(total > 0),
  attempted_on TEXT NOT NULL,
  CHECK(correct <= total)
);
CREATE TABLE IF NOT EXISTS mistakes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_day INTEGER REFERENCES sessions(day),
  original TEXT NOT NULL,
  correction TEXT NOT NULL,
  rule TEXT NOT NULL,
  topic TEXT NOT NULL,
  resolved INTEGER NOT NULL DEFAULT 0 CHECK(resolved IN (0,1))
);
CREATE INDEX IF NOT EXISTS idx_test_skill ON checkpoint_tests(level,skill,checkpoint);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    db_path = Path(path).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def passes(skill: str, checkpoint: int, correct: int, total: int, has_audio: bool) -> bool:
    if skill not in SKILLS or not 1 <= checkpoint <= 10 or total < 5 or not 0 <= correct <= total:
        return False
    if correct / total < 0.8:
        return False
    # Pronunciation checkpoints 7-10 assess spoken production, not merely written recognition.
    if skill == "pronunciation" and checkpoint >= 7 and not has_audio:
        return False
    return True


def progress(conn: sqlite3.Connection, level: str = "A1") -> dict[str, int | float]:
    rows = conn.execute("SELECT * FROM checkpoint_tests WHERE level=? ORDER BY id", (level,)).fetchall()
    passed = {skill: set() for skill in SKILLS}
    for r in rows:
        if passes(r["skill"], r["checkpoint"], r["correct"], r["total"], bool(r["has_audio"])):
            passed[r["skill"]].add(r["checkpoint"])
    scores = {skill: len(passed[skill]) * 10 for skill in SKILLS}
    # Text-only results cannot establish spoken checkpoints, hence <=60 by design.
    scores["pronunciation"] = min(60, scores["pronunciation"])
    scores["overall"] = sum(scores.values()) / 4
    return scores


def seed_day_one(conn: sqlite3.Connection) -> None:
    """Idempotent import of only the assessments verified in this conversation."""
    with conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT 1 FROM sessions WHERE day=1").fetchone():
            return
        conn.execute("INSERT INTO sessions(day,session_date,topic,status,notes) VALUES(1,?,?,?,?)",
                     ("2026-12-06", "sein (Präsens)", "completed", "Warm-up 4/5; sein practice 5/5"))
        tests = [("reading", 1, 5, 5), ("comprehension", 1, 5, 5), ("writing", 1, 4, 5)]
        conn.executemany("""INSERT INTO checkpoint_tests
          (skill,level,checkpoint,correct,total,has_audio,tested_on,note)
          VALUES (?,'A1',?,?,?,0,'2026-12-06','Day 1 assessed')""", tests)
        conn.execute("""INSERT INTO exercises(session_day,source,topic,correct,total,attempted_on)
                        VALUES(1,?,?,?,?,?)""",
                     ("Grammatik aktiv p.13", "regular Präsens endings", 14, 15, "2026-12-06"))
        mistakes = [
          (1, "ich bin ismail", "Ich bin Ismail.", "Capitalize sentence beginnings and names.", "Capitalization"),
          (1, "du bist mein freund", "Du bist mein Freund.", "Capitalize German nouns.", "Capitalization"),
          (1, "ihr seid marokkrans", "Ihr seid Marokkaner.", "Use the correct nationality noun.", "Vocabulary"),
        ]
        conn.executemany("""INSERT INTO mistakes(session_day,original,correction,rule,topic)
                            VALUES (?,?,?,?,?)""", mistakes)


def record_test(conn: sqlite3.Connection, skill: str, level: str, checkpoint: int,
                correct: int, total: int, has_audio: bool, note: str, tested_on: str | None = None) -> bool:
    if skill not in SKILLS or level not in ("A1", "A2") or not 1 <= checkpoint <= 10:
        raise ValueError("Invalid skill, level or checkpoint")
    if total < 5 or not 0 <= correct <= total:
        raise ValueError("A checkpoint test needs at least 5 scored items and valid counts")
    passed = passes(skill, checkpoint, correct, total, has_audio)
    with conn:
        conn.execute("""INSERT INTO checkpoint_tests(skill,level,checkpoint,correct,total,has_audio,tested_on,note)
                        VALUES (?,?,?,?,?,?,?,?)""",
                     (skill, level, checkpoint, correct, total, int(has_audio), tested_on or date.today().isoformat(), note))
    return passed


def record_exercise(conn: sqlite3.Connection, session_day: int | None, source: str,
                    topic: str, correct: int, total: int) -> None:
    if not source.strip() or not topic.strip() or total < 1 or not 0 <= correct <= total:
        raise ValueError("Exercise source/topic/counts are invalid")
    with conn:
        conn.execute("""INSERT INTO exercises(session_day,source,topic,correct,total,attempted_on)
                        VALUES (?,?,?,?,?,?)""",
                     (session_day, source, topic, correct, total, date.today().isoformat()))
