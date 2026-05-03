# Task Planner

Python CLI for viewing and managing Todoist inbox tasks.

## Setup

```bash
uv venv && uv pip install -r requirements.txt
uv pip install -e .        # installs the `tasks` script
cp .env.example .env       # add TODOIST_API_KEY
```

## CLI commands

### `tasks show`
Streams inbox tasks to stdout in markdown format as pages arrive. Top-level tasks at root indent, subtasks indented two spaces per level. Each task prefixed with a priority emoji.

```
- 🔴 Urgent thing
- ⚪ Parent task
  - 🟡 Child task
```

Priority emoji: `🔴` P1 · `🟡` P2 · `🔵` P3 · `⚪` P4

### `tasks complete <query>`
Case-insensitive substring match against inbox task titles. Shell quoting is optional — bare words are joined automatically.

- **Unique match** — closes the task, prints confirmation, exits 0.
- **No match** — exits non-zero with an error message.
- **Ambiguous match** — exits non-zero and prints all matching tasks to stderr at their natural indentation depth.

```bash
tasks complete buy milk
tasks complete "Buy Milk"     # identical — shell strips quotes
tasks complete BUY            # case-insensitive
```

## Running tests

```bash
.venv/bin/pytest -m integration -v          # all integration tests
.venv/bin/pytest -m "not integration" -v    # unit tests only (future)
```

Integration tests require `TODOIST_API_KEY` in `.env`. Missing key skips rather than fails.

## API

Base URL: `https://api.todoist.com/api/v1` — Todoist migrated from `/rest/v2` (returns 410).  
Auth: `Authorization: Bearer <token>` header.  
Responses are paginated: `{"results": [...], "next_cursor": "..."}`.  
Todoist priority is inverted: `priority=4` = P1 (urgent), `priority=1` = P4 (no priority).
