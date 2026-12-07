# German Learning Memory — local-first starter

This prototype uses **SQLite on your own computer** (`data/german.sqlite3`) and **Obsidian Markdown** (`vault/`). There is no cloud DB, web server, API key, or network sync. Compatible with Windows, Linux/WSL and macOS with Python 3.10+.

## Setup

```bash
cd german-memory
python -m venv .venv
# Linux / WSL / macOS:
source .venv/bin/activate
# Windows PowerShell alternative: .venv\Scripts\Activate.ps1
python -m pip install -e .
german-memory init
german-memory status
german-memory export-context
```

Open the `vault/` folder as a vault in Obsidian. SQLite is **not** accessed by Obsidian Graph View; the markdown `[[links]]` form the graph. The Python program works whether or not Obsidian is open. Do not copy the DB into a synced cloud directory unless that is an intentional choice; avoid opening it for simultaneous writes from multiple applications.

## Commands

```bash
# Day 1 import (safe to repeat; existing session prevents duplicate seed):
german-memory init
# Show exact progress:
german-memory status --json
# Record a five-item reading test for the *second* A1 checkpoint:
german-memory record-test --skill reading --checkpoint 2 --correct 4 --total 5 --note "reading text about work"
# Record a textbook exercise; this does NOT award checkpoint points:
german-memory record-exercise --day 1 --source "Grammatik aktiv p.13" --topic "Präsens" --correct 9 --total 10
# Generate context to paste into ChatGPT/Codex:
german-memory export-context > current-context.md
```

**Important:** The `record-test` example adds real data. Only run it once you have actually taken the described test. The stored initial 14/15 textbook result is pre-seeded, so do not re-enter it.

`--db /some/local/path.sqlite3` can override the default database location. `init` creates the directory if needed. No web service is listening on your computer.

## Rules and trust model

- 10 checkpoints per skill per level (A1 and A2); each unique passed checkpoint adds 10%.
- At least 80% and >=5 scored items required for passing. Repeated attempts for the same checkpoint never award duplicate credit.
- Pronunciation checkpoints 1–6 may test written sound recognition; 7–10 require audio evidence. A text-only pronunciation score is capped at 60%.
- Exercises and self-confidence ratings never award skill checkpoint points by themselves.
- `export-context` reads SQLite. The user must paste/share the output into ChatGPT; Codex needs explicit local directory permission, and ChatGPT cannot automatically read your local DB.
- **Prototype limitation:** `--audio` flags evidence supplied by you; the CLI does not authenticate or evaluate recordings. Only use it after a qualified audio assessment. A later iteration should store evidence identifiers and enforce prerequisites.
- The 4/5 writing judgment is the previously awarded foundational checkpoint for basic *sein* sentence construction; capitalization remains a weakness.
- Dates in the verified starting state follow the recorded earlier lessons, not today's computer clock.

## Daily workflow

1. Start a lesson with `german-memory export-context`, share output with your tutor.
2. Follow: 5-min warm-up, 10-min grammar, 12-min reading, 10-min writing, 10-min textbook, 5-min Anki, 5-min pronunciation, 3-min review.
3. When you get an assessed result, use `record-test` only for a real named checkpoint, or `record-exercise` for practice.
4. Add a Markdown session note with links to grammar, mistakes, and vocabulary. Copy SAVE BLOCK from `export-context`.
5. Weekly: 15-question review and revisit weak areas. Track pronunciation separately from audio-verified speaking.

## Using Codex Chat locally

Open this project directory in your editor, then provide Codex the `AGENTS.md` instructions. Codex can inspect and modify local files only if your installation grants it filesystem access. Ask it to run `python -m unittest discover -s tests -v` before modifying the database logic. Never paste passwords or tokens into vault notes.
