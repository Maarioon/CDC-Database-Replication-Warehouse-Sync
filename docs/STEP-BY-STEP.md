# CDC (Change Data Capture) Database Replication & Warehouse Sync: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Verify it works](#verify-it-works)
8. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
9. [Make it your own](#make-it-your-own)
10. [Troubleshooting](#troubleshooting)
11. [Clean up](#clean-up)
12. [Further reading](#further-reading)

## What you are building

Turn raw Debezium-style change logs into current-state tables and SCD Type 2 history, with schema evolution and out-of-order protection.

**The problem it solves.** Analytical teams need a continuously synced copy of transactional data without running heavy joins on production. Raw change logs (op = c/u/d, before/after images, LSNs) must become correct current-state and history tables.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Beginner-friendly |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+ |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The unit tests pass (4 tests on the last run). Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/CDC-Database-Replication-Warehouse-Sync.git
cd CDC-Database-Replication-Warehouse-Sync
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `cdc/__init__.py` | Package marker |
| `cdc/apply.py` | Apply Debezium-style change events to a current-state table keyed by primary key. |
| `cdc/evolve.py` | Schema evolution rules for the target table. |
| `cdc/scd2.py` | SCD Type 2 history from ordered change events. |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `requirements-dev.txt` | Python dependencies |
| `sql/merge.sql` | SQL script |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (4 test functions) |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
4 passed, 1 warning in 0.05s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. PostgreSQL with logical replication feeds Debezium (on ECS Fargate or DMS) into...

**What and why.** PostgreSQL with logical replication feeds Debezium (on ECS Fargate or DMS) into MSK/Kinesis, then S3 staging and a Glue/Iceberg merge job into Redshift/Athena.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 2. apply_changes is the merge logic: it orders by LSN, ignores replays, and deletes on d.

**What and why.** `apply_changes` is the merge logic: it orders by LSN, ignores replays, and deletes on `d`.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 3. scd2 builds history rows with valid_from, valid_to, is_current.

**What and why.** `scd2` builds history rows with `valid_from`, `valid_to`, `is_current`.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 4. evolve detects added columns and rejects unsafe type changes.

**What and why.** `evolve` detects added columns and rejects unsafe type changes.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 5. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `cdc/apply.py`, `cdc/evolve.py`, `cdc/scd2.py`, `sql/merge.sql`

`cdc/apply.py` explained: Apply Debezium-style change events to a current-state table keyed by primary key.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `apply_changes` | def | `(state: dict, events: list[dict], pk: str='id') -> dict` | event: {"op": "c"|"u"|"d"|"r", "lsn": int, "before": {...}|None, "after": {...}|None} |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `apply_changes` (line 5): event: {"op": "c"|"u"|"d"|"r", "lsn": int, "before": {...}|None, "after": {...}|None}
  - **Takes** `state` (`dict`), `events` (`list[dict]`), `pk` (`str`)
  - **Decides on** `e['lsn'] <= lsns.get(key, -1)`; `e['op'] == 'd'`
  - **Calls** `pop`
  - **Returns** `state`

<details>
<summary><code>cdc/apply.py</code> (18 lines) &mdash; click to read the full file</summary>

```python
"""Apply Debezium-style change events to a current-state table keyed by primary key."""
from __future__ import annotations


def apply_changes(state: dict, events: list[dict], pk: str = "id") -> dict:
    """event: {"op": "c"|"u"|"d"|"r", "lsn": int, "before": {...}|None, "after": {...}|None}"""
    lsns: dict = state.setdefault("_lsn", {})
    rows: dict = state.setdefault("rows", {})
    for e in sorted(events, key=lambda e: e["lsn"]):
        key = (e["after"] or e["before"])[pk]
        if e["lsn"] <= lsns.get(key, -1):
            continue                                     # replay or stale event
        lsns[key] = e["lsn"]
        if e["op"] == "d":
            rows.pop(key, None)
        else:
            rows[key] = dict(e["after"])
    return state
```

</details>

`cdc/evolve.py` explained: Schema evolution rules for the target table.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `evolve` | def | `(current: dict[str, str], incoming: dict[str, str]) -> dict` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `evolve` (line 7)
  - **Takes** `current` (`dict[str, str]`), `incoming` (`dict[str, str]`)
  - **Decides on** `col not in current`; `current[col] != typ and (current[col], typ) not in WIDENING`
  - **Returns** `{'add_columns': add, 'errors': errors}`

<details>
<summary><code>cdc/evolve.py</code> (14 lines) &mdash; click to read the full file</summary>

```python
"""Schema evolution rules for the target table."""
from __future__ import annotations

WIDENING = {("int", "bigint"), ("float", "double"), ("int", "double")}


def evolve(current: dict[str, str], incoming: dict[str, str]) -> dict:
    add, errors = {}, []
    for col, typ in incoming.items():
        if col not in current:
            add[col] = typ
        elif current[col] != typ and (current[col], typ) not in WIDENING:
            errors.append(f"unsafe type change on {col}: {current[col]} -> {typ}")
    return {"add_columns": add, "errors": errors}
```

</details>

`cdc/scd2.py` explained: SCD Type 2 history from ordered change events.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `build` | def | `(events: list[dict], pk: str='id') -> list[dict]` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `build` (line 5)
  - **Takes** `events` (`list[dict]`), `pk` (`str`)
  - **Decides on** `cur is not None`; `e['op'] != 'd'`
  - **Calls** `pop`
  - **Returns** `hist`

<details>
<summary><code>cdc/scd2.py</code> (17 lines) &mdash; click to read the full file</summary>

```python
"""SCD Type 2 history from ordered change events."""
from __future__ import annotations


def build(events: list[dict], pk: str = "id") -> list[dict]:
    hist: list[dict] = []
    open_rows: dict = {}
    for e in sorted(events, key=lambda e: e["lsn"]):
        key = (e["after"] or e["before"])[pk]
        cur = open_rows.pop(key, None)
        if cur is not None:
            cur["valid_to"], cur["is_current"] = e["ts"], False
        if e["op"] != "d":
            row = {**e["after"], "valid_from": e["ts"], "valid_to": None, "is_current": True}
            hist.append(row)
            open_rows[key] = row
    return hist
```

</details>

<details>
<summary><code>sql/merge.sql</code> (11 lines) &mdash; click to read the full file</summary>

```sql
-- Iceberg / Redshift style merge of a staged change batch (latest change per key by lsn)
MERGE INTO dw.customers t
USING (
  SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY lsn DESC) rn FROM staging.customers_changes
  ) WHERE rn = 1
) s
ON t.id = s.id
WHEN MATCHED AND s.op = 'd' THEN DELETE
WHEN MATCHED AND s.lsn > t.lsn THEN UPDATE SET name = s.name, lsn = s.lsn
WHEN NOT MATCHED AND s.op <> 'd' THEN INSERT (id, name, lsn) VALUES (s.id, s.name, s.lsn);
```

</details>

**Checkpoint 5.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

### SQL

`sql/merge.sql` (SQL script). Run it against your database with `psql -f sql/merge.sql` (PostgreSQL) or paste it into your SQL client.

## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_insert_update_delete` | Insert update delete. |
| `tests/test_core.py` | `test_replay_and_out_of_order_ignored` | Replay and out of order ignored. |
| `tests/test_core.py` | `test_scd2_history` | Scd2 history. |
| `tests/test_core.py` | `test_schema_evolution` | Schema evolution. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` covers insert/update/delete, replayed and out-of-order events, SCD2 history and schema evolution.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (18 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| Replays and reordering | Changes with an LSN not greater than the stored LSN are ignored |
| History | Every update closes the current row and opens a new one |
| Schema changes | Added nullable columns allowed; type narrowing rejected |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |

## Clean up

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [Apache Iceberg documentation](https://iceberg.apache.org/docs/latest/)
- [Debezium documentation](https://debezium.io/documentation/)
- [pytest documentation](https://docs.pytest.org/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

