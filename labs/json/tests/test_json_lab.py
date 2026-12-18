# Run from repo root:  pytest labs/json -q
import json
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "src"))

from bulk import batches, gzip_body, read_ndjson  # noqa: E402
from canonical import canonical_dumps, idempotency_key, sign, verify  # noqa: E402
from contracts import breaking_changes, load_schema, validate  # noqa: E402
from patching import PatchError, json_patch, make_merge_patch, merge_patch  # noqa: E402
from pitfalls import (JSONContractError, as_js_would_see, from_minor_units, guarded_loads,  # noqa: E402
                      safe_dumps, strict_loads, to_minor_units, to_utc_rfc3339, unsafe_integers)
from transform import PURCHASE_MAPPING, apply_mapping, explode, flatten, get, load_order  # noqa: E402

V1 = load_schema("purchase-event.v1.schema.json")


def sample(name):
    return json.loads((LAB / "samples" / name).read_text())


# ---------------------------------------------------------------- N1 contracts
def test_valid_sample_passes_contract():
    assert validate(sample("purchase_valid.json"), V1) == []


def test_invalid_sample_reports_every_problem():
    errs = "\n".join(validate(sample("purchase_invalid.json"), V1))
    for expected in ("schema_version", "coupon_cde", "currency", "event_time", "$.order_id", "$.value", "$.items"):
        assert expected in errs


def test_naive_timestamp_rejected():
    bad = {**sample("purchase_valid.json"), "event_time": "2026-11-28T09:14:03"}
    assert any("date-time" in e for e in validate(bad, V1))


def test_additive_change_is_compatible_and_rename_is_breaking():
    assert breaking_changes(V1, load_schema("purchase-event.v1_1.schema.json")) == []
    issues = "\n".join(breaking_changes(V1, load_schema("purchase-event.v2-breaking.schema.json")))
    assert "$.value: removed" in issues and "newly required" in issues and "type changed" in issues


# ---------------------------------------------------------------- N2 pitfalls
def test_strict_loads_uses_decimal_and_rejects_nan_and_duplicates():
    assert strict_loads('{"v": 0.1}')["v"] + Decimal("0.2") == Decimal("0.3")
    for bad in ('{"v": NaN}', '{"a": 1, "a": 2}', '{"v": Infinity}'):
        with pytest.raises(JSONContractError):
            strict_loads(bad)


def test_big_ids_flagged_because_javascript_rounds_them():
    order = load_order()
    assert as_js_would_see(order["id"]) != order["id"]
    paths = unsafe_integers(order)
    assert "$.id" in paths and "$.customer.id" in paths and "$.line_items[0].id" in paths


def test_minor_units_respect_currency_exponent():
    assert to_minor_units("217.99", "GBP") == 21799
    assert to_minor_units("1500", "JPY") == 1500
    assert to_minor_units("1.2345", "KWD") == 1235
    assert from_minor_units(21799, "GBP") == "217.99"


def test_timestamps_normalised_to_utc_and_naive_refused():
    assert to_utc_rfc3339("2026-06-01T10:00:00+01:00") == "2026-06-01T09:00:00Z"
    with pytest.raises(JSONContractError):
        to_utc_rfc3339("2026-06-01T10:00:00")


def test_guarded_loads_caps_size_and_depth():
    with pytest.raises(JSONContractError):
        guarded_loads("[" * 50 + "]" * 50, max_depth=32)
    with pytest.raises(JSONContractError):
        guarded_loads('{"a":"' + "x" * 100 + '"}', max_bytes=50)
    assert guarded_loads('{"s": "[[[[ not nesting inside a string"}', max_depth=2)


def test_safe_dumps_never_emits_floats_for_money():
    assert safe_dumps({"value": Decimal("217.99")}) == '{"value":"217.99"}'


# ---------------------------------------------------------------- N3 transform
def test_mapped_order_meets_contract():
    event = json.loads(safe_dumps(apply_mapping(load_order(), PURCHASE_MAPPING)))
    assert validate(event, V1) == []
    assert event["order_id"] == "820982911946154508"
    assert event["user"]["email_sha256"] == "86e0b9e56c17cc4d12387e1949b85053fbe73bc3ce5a1188713a9d300cc6133d"


def test_path_get_flatten_and_explode():
    order = load_order()
    assert get(order, "line_items[1].sku") == "SKU-2" and get(order, "nope.x", "d") == "d"
    row = flatten(order)
    assert row["customer.default_address.city"] == "Milton Keynes" and "line_items" not in row
    lines = explode(order, "line_items", ["admin_graphql_api_id"])
    assert len(lines) == 2 and all(r["admin_graphql_api_id"].endswith("154508") for r in lines)


# ---------------------------------------------------------------- N4 patching
def test_merge_patch_null_deletes_and_arrays_replace():
    p = sample("profile.json")
    out = merge_patch(p, {"phone_sha256": None, "preferences": {"channels": ["push"]}})
    assert "phone_sha256" not in out and out["preferences"] == {"channels": ["push"], "store": "MK"}
    assert merge_patch(p, make_merge_patch(p, out)) == out


def test_json_patch_test_op_blocks_stale_writes_atomically():
    p = sample("profile.json")
    out = json_patch(p, [{"op": "test", "path": "/loyalty/points", "value": 1200},
                         {"op": "replace", "path": "/loyalty/points", "value": 1450},
                         {"op": "add", "path": "/preferences/channels/-", "value": "push"}])
    assert out["loyalty"]["points"] == 1450 and out["preferences"]["channels"][-1] == "push"
    with pytest.raises(PatchError):
        json_patch(p, [{"op": "replace", "path": "/first_name", "value": "J"},
                       {"op": "test", "path": "/loyalty/points", "value": 1}])
    assert p["first_name"] == "Jane"


def test_json_pointer_escaping():
    doc = {"a/b": {"m~n": 1}}
    assert json_patch(doc, [{"op": "replace", "path": "/a~1b/m~0n", "value": 2}]) == {"a/b": {"m~n": 2}}


# ---------------------------------------------------------------- N5 bulk
def test_ndjson_quarantines_bad_lines_with_line_numbers():
    good, bad = read_ndjson((LAB / "samples" / "events.ndjson").read_text().splitlines())
    assert len(good) == 25 and [n for n, _ in bad] == [7, 15]


def test_batches_respect_count_and_byte_limits():
    recs = [{"event_id": f"e{i}", "pad": "x" * 50} for i in range(100)]
    out = list(batches(recs, max_items=30, max_bytes=1500))
    assert sum(map(len, out)) == 100
    assert all(len(b) <= 30 and len(safe_dumps({"data": b}).encode()) <= 1500 for b in out)
    assert len(gzip_body({"data": recs})) < len(safe_dumps({"data": recs}))


# ---------------------------------------------------------------- N6 canonical / signatures
def test_canonical_form_and_idempotency_key_ignore_key_order():
    a, b = {"b": 1, "a": "£"}, {"a": "£", "b": 1}
    assert canonical_dumps(a) == canonical_dumps(b) == '{"a":"£","b":1}'.encode()
    assert idempotency_key(a) == idempotency_key(b)


def test_signature_verifies_raw_bytes_only():
    raw = b'{"id":820982911946154508,"total_price":"217.99"}'
    h = sign(raw, "s", timestamp=1_000)
    assert verify(raw, h, "s", now=1_010)
    assert not verify(json.dumps(json.loads(raw)).encode(), h, "s", now=1_010)
    assert not verify(raw, h, "s", now=1_000 + 301)


# ---------------------------------------------------------------- N7 jq, N8 SQL
@pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")
@pytest.mark.parametrize("ex", json.loads((LAB / "jq" / "exercises.json").read_text()), ids=lambda e: f"jq{e['id']:02d}")
def test_jq_exercises(ex):
    r = subprocess.run(["jq", "-c", *ex["flags"], ex["solution"], str(LAB / ex["input"])],
                       capture_output=True, text=True, check=True)
    assert r.stdout.strip().splitlines() == ex["expected_output"]


def test_duckdb_json_queries():
    duckdb = pytest.importorskip("duckdb")
    sql = (LAB / "sql" / "json_queries.duckdb.sql").read_text()
    con = duckdb.connect()
    con.execute(f"SET file_search_path = '{LAB}'")
    results = [con.sql(s).fetchall() for s in sql.split(";") if "SELECT" in s]
    assert results[0][0][0] == "820982911946154508" and results[0][0][1] == Decimal("217.99")
    assert [r[1] for r in results[1]] == ["SKU-1", "SKU-2"]
    assert results[2][0] == ("#1042", "fb.1.1764316443000.1098115397", 2)
    # DuckDB's lenient reader accepts the trailing-comma line Python rejects: 11 purchases, not 10
    assert dict((r[0], r[1]) for r in results[3])["purchase"] == 11
