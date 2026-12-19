# CDC (Change Data Capture) Database Replication & Warehouse Sync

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

```bash
pip install -r requirements-dev.txt && python -m pytest
```

## How to prove it works

- `pytest` covers insert/update/delete, replayed and out-of-order events, SCD2 history and schema evolution.

## Layout

```
src dirs   cdc
other       sql
tests/      unit tests
```

## License

MIT
