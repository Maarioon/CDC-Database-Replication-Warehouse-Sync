# CDC (Change Data Capture) Database Replication & Warehouse Sync

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

Turn raw Debezium-style change logs into current-state tables and SCD Type 2 history, with schema evolution and out-of-order protection.

![Architecture](docs/architecture.svg)

## Problem

Analytical teams need a continuously synced copy of transactional data without running heavy joins on production. Raw change logs (op = c/u/d, before/after images, LSNs) must become correct current-state and history tables.

## Architecture

- PostgreSQL with logical replication feeds Debezium (on ECS Fargate or DMS) into MSK/Kinesis, then S3 staging and a Glue/Iceberg merge job into Redshift/Athena.
- `apply_changes` is the merge logic: it orders by LSN, ignores replays, and deletes on `d`.
- `scd2` builds history rows with `valid_from`, `valid_to`, `is_current`.
- `evolve` detects added columns and rejects unsafe type changes.

| Component | Role |
|---|---|
| `cdc/apply.py` | Current-state upsert/delete by primary key with LSN ordering |
| `cdc/scd2.py` | Slowly Changing Dimension Type 2 builder |
| `cdc/evolve.py` | Schema evolution rules |
| `sql/merge.sql` | Equivalent Iceberg/Redshift MERGE |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Replays and reordering | Changes with an LSN not greater than the stored LSN are ignored |
| History | Every update closes the current row and opens a new one |
| Schema changes | Added nullable columns allowed; type narrowing rejected |

## Getting started

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/CDC-Database-Replication-Warehouse-Sync.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers insert/update/delete, replayed and out-of-order events, SCD2 history and schema evolution.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `cdc/apply.py` | Apply Debezium-style change events to a current-state table keyed by primary key. |
| `cdc/evolve.py` | Schema evolution rules for the target table. |
| `cdc/scd2.py` | SCD Type 2 history from ordered change events. |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `requirements-dev.txt` | Python dependencies |
| `sql/merge.sql` | SQL script |
| `tests/test_core.py` | Unit tests (4 test functions) |

## License

MIT
