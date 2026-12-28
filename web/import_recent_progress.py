"""Explicit, non-destructive import of independently verified Day 4/5 progress.

Requires the historical import first: python web/import_history.py --apply.
Day 5 Anki due review confirmed by learner on 2026-12-28; Day 4 textbook and pronunciation remain unconfirmed.
Local SQLite remains authoritative and a timestamped backup is made on --apply.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from server import ROOT, connect, progress

CHECKPOINTS = [
    ("reading", "A1", 4, 4, 5, 0, "2026-12-27", "Day 4 R4 independent reading; mistaken Saturday activity"),
    ("reading", "A1", 5, 4, 5, 0, "2026-12-28", "Day 5 R5 independent reading; two siblings, not three"),
    ("writing", "A1", 5, 4, 5, 0, "2026-12-28", "Day 5 W5 final after vocabulary retry; is vs ist remains wrong"),
]
TASKS = [
    (4, "Reading checkpoint R4", "reading", "completed"),
    (4, "Anki: add five suggested nouns", "anki", "completed"),
    (4, "Anki: review due cards", "anki", "completed"),
    (4, "Listening: guided practice (subtitles used; no checkpoint)", "listening", "completed"),
    (4, "Pronunciation: three repetitions of assigned expressions", "pronunciation", "pending"),
    (5, "Grammar G5 articles practice 5/5", "grammar", "completed"),
    (5, "Grammar G5-B singular/plural practice 5/5", "grammar", "completed"),
    (5, "Reading checkpoint R5 4/5", "reading", "completed"),
    (5, "Writing checkpoint W5 4/5 after revision", "writing", "completed"),
    (5, "Listening: guided workplace dialogue (hard; subtitles after listening)", "listening", "completed"),
    (5, "Anki: due reviews (confirmed by learner)", "anki", "completed"),
]
VOCAB = [
    (5, "Arzt", "der", "Ärzte", "doctor", "noun"),
    (5, "Krankmeldung", "die", "Krankmeldungen", "sick-leave notification", "noun"),
    (5, "Kind", "das", "Kinder", "child", "noun"),
    (5, "interessant", "", "", "interesting", "other"),
    (5, "krank", "", "", "sick", "other"),
    (5, "Gute Besserung!", "", "", "get well soon!", "expression"),
]
MATERIALS = [
    (4, "assessment", "Day 4 R4 follow-up",
     "Reading R4: 4/5 passed. Question on Lisa's Saturday plans answered incorrectly; correct: Lisa möchte ein Buch lesen.",
     "Chat-verified Day 4 follow-up"),
    (4, "anki", "Day 4 Anki completion report",
     "Learner self-reported adding five new nouns and completing due reviews. No independent Anki review history verified.",
     "Learner checklist"),
    (4, "listening", "Day 4 guided listening outcome",
     "Fast A1 material was difficult; subtitles used. Listening practice completed, no listening checkpoint.",
     "Learner listening report"),
    (5, "grammar", "Definite articles, nominative",
     "Singular der (masculine), die (feminine), das (neuter); plural die for all three genders. G5 and G5-B each 5/5 practice.",
     "Chat Day 5"),
    (5, "assessment", "Day 5 reading/writing results",
     "R5 4/5 passed: two siblings, not three. W5 4/5 passed after revision: Das Buch is interessant rejected; Die Kinder lernen Deutsch accepted despite initial lowercase. No credit for grammar practice.",
     "Chat Day 5"),
    (5, "listening", "Day 5 guided listening, not checkpoint",
     "Learner recognized Ich kann heute leider nicht; Ich bin krank; Arzt; Krankmeldung; Gute Besserung. Interpreted workplace sickness notice after subtitles; difficulty hard. No independent audio grading.",
     "Learner Day 5 report"),
    (5, "anki", "Day 5 Anki status",
     "Due-review completion self-reported by learner on 2026-12-28. New vocabulary suggestions are not proof of actual deck additions.",
     "Chat Day 5"),
]

def run(db: Path, apply: bool = False):
    db = db.expanduser().resolve()
    if not db.is_file():
        raise FileNotFoundError(f"Local database does not exist: {db}")
    with connect(db) as conn:
        prior = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"sessions", "checkpoint_tests", "lesson_tasks", "vocabulary_cards", "lesson_materials"}
        if not required.issubset(prior):
            raise RuntimeError("Run 'python web/import_history.py --apply' first.")
        days = {row[0] for row in conn.execute("SELECT day FROM sessions")}
        if not {1, 2, 3, 4}.issubset(days):
            raise RuntimeError("Historical Days 1-4 missing. Run import_history.py --apply first.")
        if not apply:
            return {"mode": "DRY RUN", "db": str(db), "checkpoints": len(CHECKPOINTS),
                    "tasks": len(TASKS), "vocabulary_suggestions": len(VOCAB),
                    "materials": len(MATERIALS), "message": "No changes made; use --apply."}
    backup = db.with_name(db.stem + ".pre-recent-" +
                          datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".sqlite3")
    with sqlite3.connect(str(db)) as source, sqlite3.connect(str(backup)) as target:
        source.backup(target)
    with connect(db) as conn:
        with conn:
            conn.execute("INSERT OR IGNORE INTO sessions(day,session_date,topic,status,notes) "
                         "VALUES(5,'2026-12-28','der/die/das','completed',"
                         "'G5/G5-B 5/5 practice; R5/W5 4/5 passed; guided listening completed; Anki review self-reported completed')")
            conn.execute(
                "UPDATE sessions SET status='completed' WHERE day=5 AND status='in_progress'"
            )
            # Reconcile a prior import that recorded Anki as unconfirmed.
            conn.execute(
                "UPDATE OR IGNORE lesson_tasks SET "
                "title='Anki: due reviews (confirmed by learner)', status='completed' "
                "WHERE day=5 AND title='Anki: due reviews (completion unconfirmed)'"
            )
            conn.execute(
                "UPDATE lesson_materials SET content=? "
                "WHERE day=5 AND category='anki' AND title='Day 5 Anki status' "
                "AND content LIKE '%not been confirmed%'",
                ("Due-review completion self-reported by learner on 2026-12-28. "
                 "New vocabulary suggestions are not proof of actual deck additions.",)
            )
            for entry in CHECKPOINTS:
                skill, level, number, correct, total, audio, tested, note = entry
                existing = conn.execute(
                    "SELECT 1 FROM checkpoint_tests WHERE skill=? AND level=? AND checkpoint=? "
                    "AND total>=5 AND correct*5>=total*4 LIMIT 1",
                    (skill, level, number)).fetchone()
                if not existing:
                    conn.execute(
                        "INSERT INTO checkpoint_tests(skill,level,checkpoint,correct,total,has_audio,tested_on,note) "
                        "VALUES(?,?,?,?,?,?,?,?)", entry)
            for day, title, category, status in TASKS:
                conn.execute("INSERT OR IGNORE INTO lesson_tasks(day,title,category,status) VALUES(?,?,?,?)",
                             (day, title, category, status))
            conn.execute(
                "UPDATE lesson_tasks SET status='completed' "
                "WHERE day=5 AND title='Anki: due reviews (confirmed by learner)' "
                "AND status='pending'"
            )
            # Update ONLY verified formerly pending Day 4 task statuses.
            for title in ("Reading checkpoint R4", "Anki: add five suggested nouns",
                          "Anki: review due cards"):
                conn.execute("UPDATE lesson_tasks SET status='completed' "
                             "WHERE day=4 AND title=? AND status='pending'", (title,))
            conn.executemany("INSERT OR IGNORE INTO vocabulary_cards "
                             "(lesson_day,word,article,plural,meaning,kind) VALUES(?,?,?,?,?,?)", VOCAB)
            conn.executemany("INSERT OR IGNORE INTO lesson_materials "
                             "(day,category,title,content,source) VALUES(?,?,?,?,?)", MATERIALS)
        return {"mode": "APPLIED", "backup": str(backup), "a1": progress(conn, "A1"),
                "day5_status": conn.execute("SELECT status FROM sessions WHERE day=5").fetchone()[0]}

def main(argv=None):
    parser = argparse.ArgumentParser(description="Review/import verified Day 4/5 results.")
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "german.sqlite3")
    parser.add_argument("--apply", action="store_true", help="Back up then import verified results")
    args = parser.parse_args(argv)
    print(json.dumps(run(args.db, args.apply), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
