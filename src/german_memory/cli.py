"""CLI: python -m german_memory.cli --help"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from .store import connect, seed_day_one, progress, record_test, record_exercise

DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "german.sqlite3"


def context(conn) -> str:
    p = progress(conn)
    sessions = conn.execute("SELECT * FROM sessions ORDER BY day DESC LIMIT 1").fetchall()
    exams = conn.execute("SELECT * FROM exercises ORDER BY id DESC LIMIT 3").fetchall()
    errors = conn.execute("SELECT topic,original,correction FROM mistakes WHERE resolved=0 ORDER BY id DESC LIMIT 5").fetchall()
    tests = conn.execute("SELECT skill,checkpoint,correct,total FROM checkpoint_tests WHERE level='A1' ORDER BY id").fetchall()
    parts = ["# German Learning — verified context", "Targets: A1 February 28 2027; A2 May 23 2027.",
             "Daily 60 minutes: warm-up, one grammar topic, reading/comprehension, writing, textbook exercises, Anki, pronunciation, dashboard.",
             "Scores are checkpoint percentages, not estimated proficiency.",
             f"A1 checkpoints: reading {p['reading']}%, comprehension {p['comprehension']}%, pronunciation {p['pronunciation']}%, writing {p['writing']}%; overall {p['overall']:g}%."]
    if sessions:
        s = sessions[0]
        parts.append(f"Last session: Day {s['day']} ({s['session_date']}), {s['topic']}, {s['status']}.")
    parts.append("Recorded tests: " + ("; ".join(f"{t['skill']} #{t['checkpoint']} {t['correct']}/{t['total']}" for t in tests) or "none"))
    parts.append("Latest exercises: " + ("; ".join(f"{e['source']} {e['topic']} {e['correct']}/{e['total']}" for e in exams) or "none"))
    parts.append("Open mistakes: " + ("; ".join(f"{e['original']} -> {e['correction']} ({e['topic']})" for e in errors) or "none"))
    parts.append("Pronunciation production cannot pass without audio; P1 remains open until tested.")
    parts.append("When assessing new work, do not invent scores or mark pending homework as complete.")
    return "\n".join(parts) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local-first German learning memory")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="Local SQLite file path")
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("init", help="Create local DB and seed verified Day 1")
    status = subs.add_parser("status", help="Show checkpoint scores")
    status.add_argument("--json", action="store_true")
    subs.add_parser("export-context", help="Print concise context for Codex or ChatGPT")
    rt = subs.add_parser("record-test", help="Add a checkpoint assessment")
    rt.add_argument("--skill", required=True, choices=["reading", "comprehension", "pronunciation", "writing"])
    rt.add_argument("--level", choices=["A1", "A2"], default="A1")
    rt.add_argument("--checkpoint", type=int, required=True)
    rt.add_argument("--correct", type=int, required=True)
    rt.add_argument("--total", type=int, required=True)
    rt.add_argument("--audio", action="store_true", help="Audio evidence available for production tests")
    rt.add_argument("--note", default="")
    ex = subs.add_parser("record-exercise", help="Log a textbook exercise without awarding skill credit")
    ex.add_argument("--day", type=int)
    ex.add_argument("--source", required=True)
    ex.add_argument("--topic", required=True)
    ex.add_argument("--correct", type=int, required=True)
    ex.add_argument("--total", type=int, required=True)
    args = parser.parse_args(argv)
    with connect(args.db) as conn:
        if args.command == "init":
            seed_day_one(conn)
            print("Local database initialized:", Path(args.db).expanduser().resolve())
        elif args.command == "status":
            data = progress(conn)
            print(json.dumps(data, indent=2) if args.json else " | ".join(f"{k}: {v:g}%" for k,v in data.items()))
        elif args.command == "export-context":
            print(context(conn), end="")
        elif args.command == "record-test":
            passed = record_test(conn, args.skill, args.level, args.checkpoint,
                                 args.correct, args.total, args.audio, args.note)
            print("PASS" if passed else "OPEN — checkpoint not passed")
        elif args.command == "record-exercise":
            record_exercise(conn, args.day, args.source, args.topic, args.correct, args.total)
            print("Exercise recorded; checkpoint scores unchanged")

if __name__ == "__main__":
    main()
