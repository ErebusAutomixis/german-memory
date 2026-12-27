"""Explicit, repeatable import of conversation-verified Day 1-4 records.

Run with --apply. Default is dry-run. Local SQLite remains authoritative.
Anki suggestions and textbook mentions are not claims of review/completion.
"""
from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from server import ROOT, SCHEMA, connect, progress, seed_day_one

SESSIONS = [
    (1, "2026-12-06", "sein (Präsens)", "completed", "Warm-up 4/5; sein practice 5/5"),
    (2, "2026-12-07", "Regular Präsens", "completed",
     "Reading R2 4/5; P1 written recognition 5/5; W2 later passed after retests."),
    (3, "2026-12-13", "sein / haben", "completed",
     "haben grammar 5/5; R3 4/5; W3 4/5; Anki review self-reported completed."),
    (4, "2026-12-20", "möchten", "in_progress",
     "C2 5/5 and W4 4/5 passed; speaking practiced Dec 26; Anki/listening pending."),
]
# Only final independently passed checkpoint attempts. Repeated attempts never award another checkpoint.
TESTS = [
    ("reading", "A1", 1, 5, 5, 0, "2026-12-06", "Day 1 R1, personal introduction"),
    ("comprehension", "A1", 1, 5, 5, 0, "2026-12-06", "Day 1 C1"),
    ("writing", "A1", 1, 4, 5, 0, "2026-12-06", "Day 1 W1, sein"),
    ("reading", "A1", 2, 4, 5, 0, "2026-12-07", "Day 2 R2, Mein Arbeitstag"),
    ("pronunciation", "A1", 1, 5, 5, 0, "2026-12-07", "Day 2 P1 written sound recognition; NOT audio"),
    ("writing", "A1", 2, 4, 5, 0, "2026-12-07", "Day 2 W2, later passed after corrections"),
    ("reading", "A1", 3, 4, 5, 0, "2026-12-13", "Day 3 R3, Mein Alltag"),
    ("writing", "A1", 3, 4, 5, 0, "2026-12-13", "Day 3 W3, sein and haben"),
    ("comprehension", "A1", 2, 5, 5, 0, "2026-12-20", "Day 4 C2, text Ein Wochenende in Berlin"),
    ("writing", "A1", 4, 4, 5, 0, "2026-12-20", "Day 4 W4 möchten retest"),
]
# Only exercises with an unambiguous score in the conversation.
EXERCISES = [
    (1, "Grammatik aktiv p.13", "regular Präsens endings", 14, 15, "2026-12-06"),
    (3, "Grammatik aktiv Unit 3 exercise 1", "sein", 4, 5, "2026-12-24"),
    (3, "Grammatik aktiv Unit 3 exercise 3", "haben", 8, 8, "2026-12-24"),
    (3, "Grammatik aktiv Unit 3 exercise 4", "sein oder haben", 13, 13, "2026-12-24"),
]
TASKS = [
    (1, "Warm-up and sein grammar", "grammar", "completed"),
    (1, "Reading checkpoint R1", "reading", "completed"),
    (1, "Comprehension checkpoint C1", "comprehension", "completed"),
    (1, "Writing checkpoint W1", "writing", "completed"),
    (1, "Textbook regular Präsens endings 14/15", "textbook", "completed"),
    (1, "Anki review (completion not documented)", "anki", "pending"),
    (2, "Regular Präsens grammar practice 4/5", "grammar", "completed"),
    (2, "Reading checkpoint R2", "reading", "completed"),
    (2, "Writing checkpoint W2 (later passed)", "writing", "completed"),
    (2, "Pronunciation P1 written recognition", "pronunciation", "completed"),
    (2, "Anki review (later self-reported completed)", "anki", "completed"),
    (3, "haben grammar practice 5/5", "grammar", "completed"),
    (3, "Reading checkpoint R3", "reading", "completed"),
    (3, "Writing checkpoint W3", "writing", "completed"),
    (3, "Grammatik aktiv sein/haben exercises 1,3,4,5", "textbook", "completed"),
    (3, "Anki review (self-reported)", "anki", "completed"),
    (4, "möchten grammar practice and W4", "grammar", "completed"),
    (4, "Comprehension checkpoint C2", "comprehension", "completed"),
    (4, "Writing checkpoint W4", "writing", "completed"),
    (4, "Textbook: Unit 3 (grading pending; tun deferred)", "textbook", "pending"),
    (4, "Listening video V2: assessment", "listening", "pending"),
    (4, "Speaking: weekend plans", "speaking", "completed"),
    (4, "Reading checkpoint R4", "reading", "pending"),
    (4, "Anki: add five suggested nouns", "anki", "pending"),
    (4, "Anki: review due cards", "anki", "pending"),
    (4, "tun textbook exercise (deferred)", "textbook", "deferred"),
]
# These are words shown in lessons/textbook notes, not proof of actual Anki addition.
# The week-one pool is assigned to Day 1 in UI for discoverability, not asserted learned on Day 1.
VOCAB = [
    (1, "Beruf", "der", "Berufe", "profession, job", "noun"),
    (1, "Freund", "der", "Freunde", "male friend", "noun"),
    (1, "Lehrer", "der", "Lehrer", "teacher", "noun"),
    (1, "Marokkaner", "der", "Marokkaner", "Moroccan man", "noun"),
    (1, "Studentin", "die", "Studentinnen", "female student", "noun"),
    (1, "Schule", "die", "Schulen", "school", "noun"),
    (2, "arbeiten", "", "", "to work", "verb"),
    (2, "lernen", "", "", "to learn", "verb"),
    (2, "schreiben", "", "", "to write", "verb"),
    (2, "trinken", "", "", "to drink", "verb"),
    (3, "Katze", "die", "Katzen", "cat", "noun"),
    (3, "Hund", "der", "Hunde", "dog", "noun"),
    (3, "Zeit", "die", "Zeiten", "time", "noun"),
    (3, "haben", "", "", "to have", "verb"),
    (4, "Wunsch", "der", "Wünsche", "wish", "noun"),
    (4, "Buch", "das", "Bücher", "book", "noun"),
    (4, "Freundin", "die", "Freundinnen", "female friend", "noun"),
    (4, "Kaffee", "der", "Kaffees", "coffee (usually uncountable)", "noun"),
    (4, "Stadt", "die", "Städte", "city, town", "noun"),
    (4, "möchten", "", "", "would like", "verb"),
    (4, "mögen", "", "", "to like", "verb"),
    (4, "wissen", "", "", "to know (a fact)", "verb"),
]
# Material is a lesson record, not a quotation of the copyrighted textbook.
MATERIALS = [
    (1, "grammar", "sein — present tense",
     "ich bin · du bist · er/sie/es ist · wir sind · ihr seid · sie/Sie sind", "Day 1 assessment"),
    (1, "assessment", "Day 1 outcomes",
     "Warm-up 4/5; grammar 5/5; R1 5/5; C1 5/5; W1 4/5; textbook endings 14/15.", "vault/Sessions/Day-001.md"),
    (1, "revision", "Common writing correction",
     "Capitalize sentence beginnings and German nouns: Ich bin … / mein Freund.", "vault/Mistakes/Capitalization.md"),
    (1, "vocabulary", "Week 01 noun pool",
     "Six nouns linked from Week-01; their Anki completion dates are not documented.", "vault/Vocabulary/Week-01.md"),
    (2, "grammar", "Regular Präsens endings",
     "ich -e · du -st · er/sie/es -t · wir -en · ihr -t · sie/Sie -en; example: ich arbeite, du lernst.", "Day 2 assessed practice"),
    (2, "assessment", "Day 2 outcomes",
     "Grammar 4/5; reading R2 4/5; P1 written recognition 5/5; W2 passed only after later retests. No C2.", "vault/Sessions/Day-002.md + later follow-up"),
    (2, "revision", "Writing mistakes to revisit",
     "Ich lerne Deutsch. · Du arbeitest täglich. · Er schreibt E-Mails. · Wir trinken Kaffee. · Ihr hört Musik.", "vault/Sessions/Day-002.md"),
    (2, "listening", "Easy German Video V1 practice",
     "Five introductory question meanings identified correctly (5/5). Separate video-supported practice, not an audio or checkpoint result.", "vault/Sessions/Video-V1-Easy-German-A1.md"),
    (3, "grammar", "haben — present tense",
     "ich habe · du hast · er/sie/es hat · wir haben · ihr habt · sie/Sie haben", "Day 3 exercise"),
    (3, "assessment", "Day 3 outcomes",
     "haben practice 5/5; sein/haben reinforcement 5/5; R3 reading 4/5; W3 writing 4/5; pronunciation practice only.", "vault/Sessions/Day-003.md"),
    (3, "textbook", "Unit 3 sein/haben exercises",
     "Exercise 1: 4/5; exercise 3: 8/8; exercise 4: 13/13. Exercise 5 had initial errors; do not treat as fully correct. Exercise 2 sentences submitted later.", "vault/Sessions/Day-003.md + workbook photos"),
    (3, "revision", "sein vs haben",
     "Die Kinder sind glücklich. · Meine Katze hat graue Haare. · Wie ist Ihr Name?", "Day 3 textbook reinforcement"),
    (4, "grammar", "möchten — present tense",
     "ich möchte · du möchtest · er/sie/es möchte · wir möchten · ihr möchtet · sie/Sie möchten", "Day 4 grammar"),
    (4, "grammar", "Two-verb sentence structure",
     "Ich möchte Deutsch lernen. The second verb is an infinitive at the end. Ich möchte ins Fitnessstudio gehen.", "Day 4 writing and speaking"),
    (4, "assessment", "Day 4 outcomes",
     "Warm-up 5/5 (practice); C2 written comprehension 5/5; W4 retest 4/5 passed. R4 not administered.", "vault/Sessions/Day-004.md"),
    (4, "textbook", "Unit 3 remaining special verbs",
     "mögen and wissen attempted; wissen exercise 8 graded provisionally 5/6 because one answer unclear. tun intentionally deferred.", "vault/Sessions/Day-004.md"),
    (4, "revision", "Key corrections",
     "They would like: Sie möchten (not Ihr möchtet). · Sie möchten E-Mails schreiben. · mit meinen Freunden · ins Restaurant gehen.", "Day 4 assessment and voice chat"),
    (4, "speaking", "Weekend-plans dialogue",
     "Spoken conversation about gym, restaurant and sushi completed Dec 26; provisional fluency 4/10. Learner requests no interruption until explicitly authorized.", "vault/Sessions/Day-004.md"),
    (4, "listening", "Video V2 — assessment pending",
     "https://www.youtube.com/watch?v=LReQ8cWfo7U&t=225s · Video supplied, but no independently assessed listening score.", "vault/Sessions/Day-004.md"),
    (4, "anki", "Suggested new cards",
     "Wunsch, Buch, Freundin, Kaffee, Stadt: suggested for Anki; user has not confirmed they were added or reviewed.", "Day 4 vocabulary suggestion"),
]
def _prepare(conn):
    seed_day_one(conn)
    conn.executescript(SCHEMA)
    conn.execute("""CREATE TABLE IF NOT EXISTS lesson_materials(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      day INTEGER NOT NULL,
      category TEXT NOT NULL,
      title TEXT NOT NULL,
      content TEXT NOT NULL,
      source TEXT NOT NULL DEFAULT '',
      UNIQUE(day, category, title))""")
def _apply(conn):
    # Do not overwrite any user-entered session, task, vocabulary or exercise row.
    for row in SESSIONS:
        conn.execute("INSERT OR IGNORE INTO sessions(day,session_date,topic,status,notes) VALUES(?,?,?,?,?)",row)
    for row in TESTS:
        skill,level,checkpoint,correct,total,audio,tested,note=row
        # A previously recorded qualifying attempt is authoritative. Never insert duplicate passed scores.
        exists=conn.execute("""SELECT 1 FROM checkpoint_tests
          WHERE skill=? AND level=? AND checkpoint=? AND total>=5
          AND correct*5>=total*4 AND (skill!='pronunciation' OR checkpoint<=6 OR has_audio=1)
          LIMIT 1""",(skill,level,checkpoint)).fetchone()
        if not exists:
            conn.execute("""INSERT INTO checkpoint_tests
              (skill,level,checkpoint,correct,total,has_audio,tested_on,note)
              VALUES(?,?,?,?,?,?,?,?)""",row)
    for day,source,topic,correct,total,when in EXERCISES:
        if not conn.execute("""SELECT 1 FROM exercises
          WHERE session_day=? AND source=? AND topic=? AND correct=? AND total=?
          LIMIT 1""",(day,source,topic,correct,total)).fetchone():
            conn.execute("""INSERT INTO exercises(session_day,source,topic,correct,total,attempted_on)
              VALUES(?,?,?,?,?,?)""",(day,source,topic,correct,total,when))
    conn.executemany("INSERT OR IGNORE INTO lesson_tasks(day,title,category,status) VALUES(?,?,?,?)",TASKS)
    conn.executemany("""INSERT OR IGNORE INTO vocabulary_cards
      (lesson_day,word,article,plural,meaning,kind) VALUES(?,?,?,?,?,?)""",VOCAB)
    conn.executemany("""INSERT OR IGNORE INTO lesson_materials
      (day,category,title,content,source) VALUES(?,?,?,?,?)""",MATERIALS)
def import_history(db_path: Path, apply: bool = False):
    db_path=db_path.expanduser().resolve()
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}. Initialize with python web/server.py first.")
    if not apply:
        return {"mode":"DRY RUN", "db":str(db_path),
                "sessions":len(SESSIONS),"tests":len(TESTS),
                "tasks":len(TASKS),"vocabulary":len(VOCAB),"materials":len(MATERIALS),
                "message":"No changes made. Add --apply to import, after reviewing the source records."}
    backup=db_path.with_name(db_path.stem+".pre-history-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".sqlite3")
    with sqlite3.connect(str(db_path)) as src, sqlite3.connect(str(backup)) as dst:src.backup(dst)
    with connect(db_path) as conn:
        _prepare(conn)
        with conn:
            _apply(conn)
        result={"mode":"APPLIED","backup":str(backup),"a1":progress(conn,"A1"),
                "sessions":conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
                "materials":conn.execute("SELECT COUNT(*) FROM lesson_materials").fetchone()[0]}
    return result
def main(argv=None):
    p=argparse.ArgumentParser(description="Review/import verified Days 1-4 into local SQLite.")
    p.add_argument("--db",type=Path,default=ROOT/"data"/"german.sqlite3")
    p.add_argument("--apply",action="store_true",help="Backup and import verified historical records")
    a=p.parse_args(argv)
    import json
    print(json.dumps(import_history(a.db,a.apply),indent=2,ensure_ascii=False))
if __name__=="__main__":main()
