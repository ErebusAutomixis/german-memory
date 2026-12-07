# Codex instructions — German Learning Memory

- This is a local-only Python 3.10+ / SQLite / Obsidian project. Do not add hosted databases, cloud sync, network calls or API keys unless explicitly requested.
- The SQLite database in `data/` is the authoritative source for scores. Markdown notes provide explainable memory and graph links, not authoritative checkpoint totals.
- Preserve the checkpoint invariant: ten per skill per level, >=80% on at least five scored items, count each checkpoint at most once. Pronunciation production checkpoints #7-10 require audio evidence; no-audio cap 60%.
- Do not invent test results, session completion, homework completion or audio assessment.
- Lesson format: 60 minutes; all of warm-up, one grammar topic, reading/comprehension, writing, textbook exercises, Anki, pronunciation and dashboard daily.
- Store nouns with articles and plurals. English for instruction, appropriate A1/A2 German examples.
- Any data migration must be explicit, backed up, and tested. Never silently overwrite existing scores.
- Run `python -m unittest discover -s tests -v` after changing the code.
- When asked to prepare context for ChatGPT, use `german-memory export-context` and include the actual results, not estimates.
