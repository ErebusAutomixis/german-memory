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
