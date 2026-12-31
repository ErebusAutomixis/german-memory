"""Explicit, backed-up, idempotent import of chat-verified Day 6 learning.
Run import_history.py --apply and import_recent_progress.py --apply first.
This does not automatically sync GitHub with the user's local database.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from server import ROOT, connect, progress

DATE = "2026-12-31"
CHECKPOINTS = [
    ("reading", "A1", 6, 5, 5, 0, DATE,
     "Day 6 R6 five multiple-choice text questions, 5/5; English responses"),
    ("writing", "A1", 6, 4, 5, 0, DATE,
     "Day 6 W6 4/5 final after targeted repair; original 3/5, fourth translation unresolved"),
]
TASKS = [
    (6, "Warm-up: der/die/das 3/5 (practice)", "grammar", "completed"),
    (6, "Grammar G6: ein/eine 5/5 (practice)", "grammar", "completed"),
    (6, "Reading checkpoint R6 5/5", "reading", "completed"),
    (6, "Writing checkpoint W6 4/5 after repair", "writing", "completed"),
    (6, "Guided listening with subtitles and translation (not a checkpoint)", "listening", "completed"),
    (6, "Anki due review (learner self-report)", "anki", "completed"),
    (6, "Pronunciation repetitions (self-report; easy; no audio assessment)", "pronunciation", "completed"),
]
MATERIALS = [
    (6, "grammar", "Indefinite articles (nominative)",
     "ein: masculine/neuter; eine: feminine. G6 practice 5/5; warm-up on definite articles 3/5.",
     "Chat Day 6"),
    (6, "assessment", "R6 and W6 final results",
     "R6 5/5 pass; W6 4/5 pass after repair (original 3/5). Corrected: Das ist ein Arzt. "
     "Sentence 4 remains incorrect: Das buch ist interessant does not translate 'This is an interesting book'.",
     "Chat Day 6"),
    (6, "listening", "Guided A1 dialogue",
     "Learner completed exercise and replayed with German subtitles and selected English translations; "
     "reported increased supported comprehension. No independent listening checkpoint.",
     "Learner self-report Day 6"),
    (6, "anki", "Anki review",
     "Due reviews self-reported completed; no review logs independently examined. "
     "Suggested vocabulary not presumed added to deck.",
     "Learner self-report Day 6"),
    (6, "pronunciation", "Spoken repetitions",
     "Three sentences repeated three times each, self-reported difficulty easy. "
     "No audio production evaluated; no checkpoint awarded.",
     "Learner self-report Day 6"),
]
def run(db: Path, apply: bool = False):
    db = db.expanduser().resolve()
    if not db.is_file():
        raise FileNotFoundError(f"Local database does not exist: {db}")
    with connect(db) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"sessions", "checkpoint_tests", "lesson_tasks", "lesson_materials"}
        if not required.issubset(tables):
            raise RuntimeError("Run historical and recent-progress importers first.")
        if not conn.execute("SELECT 1 FROM sessions WHERE day=5").fetchone():
            raise RuntimeError("Day 5 missing; run import_recent_progress.py --apply first.")
        if not apply:
            return {"mode": "DRY RUN", "db": str(db),
                    "checkpoints": len(CHECKPOINTS), "tasks": len(TASKS),
                    "materials": len(MATERIALS)}
    backup = db.with_name(
        db.stem + ".pre-day6-" +
        datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".sqlite3"
    )
    with sqlite3.connect(db) as source, sqlite3.connect(backup) as dest:
        source.backup(dest)
    with connect(db) as conn:
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO sessions(day,session_date,topic,status,notes) "
                "VALUES(6,?,'ein / eine','completed',?)",
                (DATE, "G6 5/5; R6 5/5; W6 4/5 after repair; "
                 "guided listening, Anki and pronunciation self-reported completed")
            )
            conn.execute(
                "UPDATE sessions SET status='completed' "
                "WHERE day=6 AND status='in_progress'"
            )
            for record in CHECKPOINTS:
                skill, level, number, correct, total, audio, tested, note = record
                already = conn.execute(
                    "SELECT 1 FROM checkpoint_tests WHERE skill=? AND level=? "
                    "AND checkpoint=? AND total>=5 AND correct*5>=total*4 LIMIT 1",
                    (skill, level, number)
                ).fetchone()
                if not already:
                    conn.execute(
                        "INSERT INTO checkpoint_tests"
                        "(skill,level,checkpoint,correct,total,has_audio,tested_on,note) "
                        "VALUES(?,?,?,?,?,?,?,?)", record
                    )
            conn.executemany(
                "INSERT OR IGNORE INTO lesson_tasks(day,title,category,status) "
                "VALUES(?,?,?,?)", TASKS
            )
            conn.executemany(
                "INSERT OR IGNORE INTO lesson_materials"
                "(day,category,title,content,source) VALUES(?,?,?,?,?)", MATERIALS
            )
        return {"mode":"APPLIED","backup":str(backup),
                "a1":progress(conn, "A1"),
                "day6_status":conn.execute(
                    "SELECT status FROM sessions WHERE day=6").fetchone()[0]}
def main():
    parser=argparse.ArgumentParser(description="Import verified Day 6 results")
    parser.add_argument("--db", type=Path,
                        default=ROOT / "data" / "german.sqlite3")
    parser.add_argument("--apply", action="store_true")
    args=parser.parse_args()
    print(json.dumps(run(args.db,args.apply),indent=2))
if __name__=="__main__":
    main()
