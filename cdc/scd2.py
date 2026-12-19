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
