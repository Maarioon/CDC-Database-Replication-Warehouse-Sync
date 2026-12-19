from cdc.apply import apply_changes
from cdc.evolve import evolve
from cdc.scd2 import build


def e(op, lsn, before, after, ts=0):
    return {"op": op, "lsn": lsn, "before": before, "after": after, "ts": ts or lsn}


def test_insert_update_delete():
    s = apply_changes({}, [e("c", 1, None, {"id": 1, "n": "a"}), e("u", 2, {"id": 1, "n": "a"}, {"id": 1, "n": "b"}),
                           e("c", 3, None, {"id": 2, "n": "x"}), e("d", 4, {"id": 2, "n": "x"}, None)])
    assert s["rows"] == {1: {"id": 1, "n": "b"}}


def test_replay_and_out_of_order_ignored():
    s = apply_changes({}, [e("c", 5, None, {"id": 1, "n": "new"})])
    apply_changes(s, [e("u", 3, None, {"id": 1, "n": "old"}), e("c", 5, None, {"id": 1, "n": "new"})])
    assert s["rows"][1]["n"] == "new"


def test_scd2_history():
    h = build([e("c", 1, None, {"id": 1, "n": "a"}, ts=100), e("u", 2, None, {"id": 1, "n": "b"}, ts=200),
               e("d", 3, {"id": 1, "n": "b"}, None, ts=300)])
    assert [(r["n"], r["valid_from"], r["valid_to"], r["is_current"]) for r in h] == [("a", 100, 200, False), ("b", 200, 300, False)]


def test_schema_evolution():
    r = evolve({"id": "int", "n": "string"}, {"id": "bigint", "n": "int", "extra": "string"})
    assert r["add_columns"] == {"extra": "string"} and len(r["errors"]) == 1 and "n:" in r["errors"][0]
