# Hands-on walkthrough: keep a warehouse in sync with a live database using change events

**Change Data Capture (CDC)** reads a database's transaction log and emits one event per row change (insert, update, delete) instead of copying whole tables on a schedule. That gives you near-real-time data and no heavy queries against the production database. The hard parts are correctness: events are replayed, arrive out of order, deletes must be applied, history must be preserved and schemas change. This project implements those rules as small tested Python functions (`cdc/apply.py`, `scd2.py`, `evolve.py`) and the equivalent warehouse `MERGE` statement.

Time: about 75 minutes. Python 3.11+ only. (The connector side, Debezium reading PostgreSQL, is covered in the PostgreSQL CDC Debezium Kafka Iceberg project of this series.)

---

## The event shape (Debezium style)

```python
{"op": "c" | "u" | "d" | "r",     # create, update, delete, snapshot read
 "lsn": 42,                       # log sequence number: the database's own ordering
 "before": {...} | None,          # row before the change (None for inserts)
 "after":  {...} | None,          # row after the change  (None for deletes)
 "ts": 1700000000}                # when it happened
```

The **LSN** is the key idea: it gives every change a total order, so you can detect replays and out-of-order delivery without trusting wall clocks.

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/CDC-Database-Replication-Warehouse-Sync.git
cd CDC-Database-Replication-Warehouse-Sync
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. Apply changes to a current-state table (`cdc/apply.py`)

`apply_changes(state, events, pk="id")` sorts events by LSN and applies them to `state["rows"]` (the table, keyed by primary key). It also remembers the **last LSN applied per key** (`state["_lsn"]`) and **ignores any event whose LSN is not newer** than that. Deletes remove the row; everything else stores the `after` image. Real run (events deliberately given out of order):

```python
apply_changes({}, [update lsn=2, insert lsn=1, insert id=2 lsn=3, delete id=2 lsn=4])
# {'_lsn': {1: 2, 2: 4}, 'rows': {1: {'id': 1, 'n': 'b'}}}
```

Row 1 was inserted then updated to `b`; row 2 was inserted then deleted, so it is gone. Replay and stale events are harmless:

```python
apply_changes(state, [update lsn=2 "STALE", insert lsn=1 "STALE"])
state["rows"]            # {1: {'id': 1, 'n': 'b'}}      unchanged: both events were not newer
apply_changes(state, [delete id=1 lsn=9])
state["rows"], state["_lsn"]   # {}   {1: 9, 2: 4}
```

Note the second output: after a delete the row is gone but its **LSN stays recorded** (`1: 9`). That tombstone is what stops a late, older "insert" from resurrecting a deleted row. (Production note: the LSN map grows forever; expire tombstones older than your maximum possible delivery delay.)

## Step 3. Keep history with SCD Type 2 (`cdc/scd2.py`)

Current-state tables forget the past. A **Slowly Changing Dimension type 2** keeps every version of a row with a validity window, so you can answer "what was this customer's address on March 3?". `build(events)` creates a list of row versions with `valid_from`, `valid_to` and `is_current`:

```text
insert "a" at ts 100, update to "b" at ts 200, delete at ts 300:
{'id': 1, 'n': 'a', 'valid_from': 100, 'valid_to': 200, 'is_current': False}
{'id': 1, 'n': 'b', 'valid_from': 200, 'valid_to': 300, 'is_current': False}
```

When a new version arrives, the open version is closed at that event's time; a **delete closes the open version and opens nothing**, so there is no current row after the delete (both versions are closed above). Query "as of" a time with `valid_from <= t AND (valid_to IS NULL OR t < valid_to)`.

## Step 4. Survive schema changes (`cdc/evolve.py`)

Source tables change: columns get added, types change. `evolve(current, incoming)` decides what the target may do automatically:

- a **new column** is added (`add_columns`),
- a **widening** type change (`int` to `bigint`, `float` to `double`, `int` to `double`) is allowed,
- anything else is an **error** that stops the pipeline for a human.

Real outputs:

```text
{'id':'int','n':'string'} -> {'id':'bigint','n':'int','extra':'string'}
   -> {'add_columns': {'extra': 'string'}, 'errors': ['unsafe type change on n: string -> int']}
float -> double      -> {'add_columns': {}, 'errors': []}
bigint -> int        -> errors: ['unsafe type change on a: bigint -> int']     (narrowing could overflow)
```

Failing loudly on a risky change is the right default. Silently coercing `string` to `int` would turn bad values into nulls.

## Step 5. Apply a batch in the warehouse (`sql/merge.sql`)

Warehouses apply changes in batches with `MERGE`. The statement in `sql/merge.sql`:

1. picks the **latest change per key** from the staging table with `ROW_NUMBER() OVER (PARTITION BY id ORDER BY lsn DESC)`,
2. on a match with `op = 'd'`, **deletes** the row,
3. on a match where the staged `lsn` is newer than the target's, **updates** it (the LSN comparison is the same stale-event guard as `apply_changes`),
4. when not matched and not a delete, **inserts**.

It is written in Iceberg/Redshift style. Run it against a staging table `staging.customers_changes (id, name, lsn, op)` and a target `dw.customers (id, name, lsn)`: insert a few rows in staging and watch the target converge. Compare the result with `apply_changes` on the same events; they must agree.

## Step 6. Reconcile

Always compare counts and a checksum between source and target on a schedule (`SELECT count(*), sum(hash(id))` on both). CDC pipelines drift quietly when an event is dropped; this catches it.

## Exercises

1. Handle the `"r"` (snapshot read) operation explicitly during an initial load.
2. Make `apply_changes` return counts (`inserted`, `updated`, `deleted`, `skipped`).
3. Add `valid_from` precision handling when two events share the same `ts` (use the LSN).
4. Write the `MERGE` for a table with `email` too and add a column-level change guard.
5. Add a tombstone expiry parameter to `apply_changes`.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Deleted rows come back | A late "insert" overwrote the delete | Keep LSN tombstones (as `apply_changes` does) |
| Target ahead of or behind source by a few rows | Dropped or duplicated events | Run the reconciliation checksum |
| Pipeline halts on schema error | Unsafe type change | Migrate the target column deliberately, then resume |
