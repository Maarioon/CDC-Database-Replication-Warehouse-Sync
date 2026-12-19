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
