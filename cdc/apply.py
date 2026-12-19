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
