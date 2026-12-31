# DeutschTrack — local SQLite dashboard

The first feature is deliberately local-only. It uses the existing Python SQLite source of truth, **not Turso** and **not Vercel**. No Node/npm installation is required.

From the repository root, run:

```bash
python web/server.py --port 8765
```

Open http://127.0.0.1:8765.

Use an existing SQLite file with:
```bash
python web/server.py --db /absolute/path/to/data/german.sqlite3
```

**Home:** current day and remaining tasks. **Courses:** lesson sessions, Anki vocabulary, saved statuses. **Progress:** A1/A2 checkpoint scores computed from real SQLite records using the existing Python progress function. Task and vocabulary status updates persist to SQLite; actual checkpoint scores are recorded using the original CLI.

On first use, the program idempotently creates the additional task/vocabulary tables and seeds verified Day 1 only if there are no Day 1 records. Suggested vocabulary is *not* labeled learned. Day 3/4 chat outcomes stored only in Obsidian notes are not silently imported into SQLite. The dashboard can therefore initially show 7.5% instead of the conversation-derived 25%. Import/reconcile the chat evidence explicitly later.

Security: binds only to 127.0.0.1. Do not expose this unauthenticated server publicly or deploy it directly to Vercel. Turso migration and auth are separate later phases.


## Recover verified Day 1-4 lesson history

The existing local SQLite database might contain only Day 1 because earlier lesson records were stored as Markdown in `vault/`. The initial dashboard cannot infer those rows automatically. The backed-up, explicit import restores the historical course content, vocabulary suggestions, tasks, passed checkpoints and scored exercises **without overwriting existing rows**.

1. Stop the local server.
2. Review the import before writing: `python web/import_history.py` (dry run; no changes).
3. Run `python web/import_history.py --apply` to create a timestamped backup and import the checked learning records.
4. Restart with `python web/server.py` and refresh Courses and Progress.
5. Check `python -m german_memory.cli status --json` for the real SQLite progress. Expect 25% only if your existing records have no incompatible or additional results.

The imported `lesson_materials` table stores grammar/lesson recaps with source labels; `lesson_tasks` stores completion status; `vocabulary_cards` holds words in `suggested` status unless you separately mark them added or reviewed. A Day 4 textbook answer whose grade remains provisional is not imported as a passing assessment. The import is idempotent and can be repeated after an additional backup. SQLite is the only database in this version. No Turso, no Vercel.


## Weekly study calendar

Open the **Calendar** tab to navigate weeks (Monday through Sunday), add dated tasks with a category and expected duration, and mark them planned/completed/skipped or delete them. The weekly view shows per-day scheduled minutes against the 60-minute study target and weekly totals. Calendar entries persist in a separate `calendar_tasks` SQLite table and are not invented for historical lessons. Checkpoint scores and lesson evidence are unaffected by calendar statuses. Dates follow the machine's local calendar; the app remains local-only.

To update: `git pull origin dev`, restart `python web/server.py` (the additive table is created automatically). Test with `python -m unittest discover -s web -p "test_*.py" -v`.


### Drag-and-drop task board

The Calendar tab now includes a left **Task inbox**. Add unscheduled tasks there and drag them onto any day. Drag a scheduled card onto another day to reschedule it; drag it back into **Unscheduled** to return it to the inbox. The sidebar also shows pending lesson tasks as draggable suggestions: dropping one creates a dated planning copy, **not** a completed lesson activity or scored checkpoint. Tasks and planned minutes persist locally in a separate `study_backlog` table and the existing `calendar_tasks` table. No historical lessons or weekly assignments are silently synthesized.

Mouse/trackpad drag-and-drop is supported. Touch accessibility and keyboard-based date assignment require further work. Existing direct scheduling and task status controls remain available.


## Import verified Day 6 results

After `python web/import_history.py --apply` and `python web/import_recent_progress.py --apply`, preview `python web/import_day6.py` and then execute `python web/import_day6.py --apply`. The importer backs up local SQLite and records Day 6 G6 5/5 practice, R6 5/5 pass, W6 4/5 after repair pass, and learner-reported listening/Anki/pronunciation completion. It never treats listening with subtitles or spoken repetitions without recorded audio as an independent scored checkpoint. It does not mark suggested vocabulary as learned. The local app advances to Day 7 only after importing Day 6. The GitHub push alone does not update your local database.
