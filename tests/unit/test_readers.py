"""Unit tests for format readers."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from datoon.errors import DatoonError
from datoon.readers import (
    ALL_FORMATS,
    BINARY_FORMATS,
    TEXT_FORMATS,
    detect_format,
    read_tabular,
    rows_to_json,
)
from datoon.readers.csv import read_csv
from datoon.readers.jsonl import read_jsonl
from datoon.readers.xml import read_xml

# ---------------------------------------------------------------------------
# detect_format
# ---------------------------------------------------------------------------


def test_detect_format_csv() -> None:
    assert detect_format("data.csv") == "csv"


def test_detect_format_jsonl() -> None:
    assert detect_format("data.jsonl") == "jsonl"
    assert detect_format("data.ndjson") == "jsonl"


def test_detect_format_yaml() -> None:
    assert detect_format("data.yaml") == "yaml"
    assert detect_format("data.yml") == "yaml"


def test_detect_format_xml() -> None:
    assert detect_format("data.xml") == "xml"


def test_detect_format_excel() -> None:
    assert detect_format("data.xlsx") == "excel"
    assert detect_format("data.xls") == "excel"


def test_detect_format_columnar() -> None:
    assert detect_format("data.parquet") == "parquet"
    assert detect_format("data.avro") == "avro"
    assert detect_format("data.orc") == "orc"


def test_detect_format_numbers() -> None:
    assert detect_format("data.numbers") == "numbers"


def test_detect_format_unknown_returns_none() -> None:
    assert detect_format("data.txt") is None
    assert detect_format("data") is None


# ---------------------------------------------------------------------------
# CSV reader
# ---------------------------------------------------------------------------

_CSV_TEXT = "id,name,role\n1,Ada,admin\n2,Lin,analyst\n3,Grace,viewer\n"


def test_read_csv_basic() -> None:
    rows = read_csv(_CSV_TEXT)
    assert len(rows) == 3
    assert rows[0] == {"id": 1, "name": "Ada", "role": "admin"}
    assert rows[1]["name"] == "Lin"


def test_read_csv_type_coercion_int() -> None:
    rows = read_csv("count\n42\n7\n")
    assert rows[0]["count"] == 42
    assert isinstance(rows[0]["count"], int)


def test_read_csv_type_coercion_float() -> None:
    rows = read_csv("ratio\n0.5\n1.25\n")
    assert rows[0]["ratio"] == 0.5
    assert isinstance(rows[0]["ratio"], float)


def test_read_csv_type_coercion_bool() -> None:
    rows = read_csv("active\ntrue\nfalse\n")
    assert rows[0]["active"] is True
    assert rows[1]["active"] is False


def test_read_csv_empty_value_is_none() -> None:
    rows = read_csv("id,note\n1,\n2,ok\n")
    assert rows[0]["note"] is None


def test_read_csv_short_row_gets_none_not_the_string_none() -> None:
    rows = read_csv("a,b,c\n1,2\n")
    assert rows == [{"a": 1, "b": 2, "c": None}]


def test_read_csv_long_row_keeps_extra_cells_under_a_named_key() -> None:
    rows = read_csv("a,b\n1,2,3,x\n")
    assert rows == [{"a": 1, "b": 2, "_extra": [3, "x"]}]
    assert read_csv("a\n1,2\n", coerce_types=False) == [{"a": "1", "_extra": ["2"]}]


def test_read_csv_no_coercion() -> None:
    rows = read_csv(_CSV_TEXT, coerce_types=False)
    assert rows[0]["id"] == "1"


def test_read_csv_preserves_leading_zero_ids() -> None:
    # Zip codes, phone numbers, and IDs must not lose leading zeros.
    rows = read_csv("code\n00123\n0042\n")
    assert rows[0]["code"] == "00123"
    assert rows[1]["code"] == "0042"


def test_read_csv_rejects_non_finite_floats() -> None:
    # float("inf")/float("nan") would serialize to invalid JSON (Infinity/NaN).
    rows = read_csv("v\ninf\nnan\n-inf\nInfinity\n")
    assert rows[0]["v"] == "inf"
    assert rows[1]["v"] == "nan"
    assert rows[2]["v"] == "-inf"
    assert rows[3]["v"] == "Infinity"


def test_read_csv_float_overflow_stays_string() -> None:
    # 1e400 overflows to inf; keep the original string instead.
    rows = read_csv("v\n1e400\n")
    assert rows[0]["v"] == "1e400"


def test_read_csv_underscore_number_stays_string() -> None:
    rows = read_csv("v\n1_000\n")
    assert rows[0]["v"] == "1_000"


# ---------------------------------------------------------------------------
# JSONL reader
# ---------------------------------------------------------------------------

_JSONL_TEXT = (
    '{"id":1,"name":"Ada","role":"admin"}\n'
    '{"id":2,"name":"Lin","role":"analyst"}\n'
    '{"id":3,"name":"Grace","role":"viewer"}\n'
)


def test_read_jsonl_basic() -> None:
    rows = read_jsonl(_JSONL_TEXT)
    assert len(rows) == 3
    assert rows[0] == {"id": 1, "name": "Ada", "role": "admin"}


def test_read_jsonl_skips_blank_lines() -> None:
    rows = read_jsonl('{"a":1}\n\n{"a":2}\n')
    assert len(rows) == 2


def test_read_jsonl_invalid_raises() -> None:
    from datoon.converter import DatoonError

    with pytest.raises(DatoonError, match="line 2"):
        read_jsonl('{"a":1}\nbad json\n')


def test_read_jsonl_non_object_raises() -> None:
    from datoon.converter import DatoonError

    with pytest.raises(DatoonError, match="not a JSON object"):
        read_jsonl("[1,2,3]\n")


# ---------------------------------------------------------------------------
# YAML reader
# ---------------------------------------------------------------------------


def test_read_yaml_list() -> None:
    from datoon.readers.yaml import read_yaml

    rows = read_yaml("- id: 1\n  name: Ada\n- id: 2\n  name: Lin\n")
    assert rows == [{"id": 1, "name": "Ada"}, {"id": 2, "name": "Lin"}]


def test_read_yaml_dict_with_single_list() -> None:
    from datoon.readers.yaml import read_yaml

    rows = read_yaml("users:\n  - id: 1\n  - id: 2\n  - id: 3\n")
    assert rows == [{"id": 1}, {"id": 2}, {"id": 3}]


def test_read_yaml_missing_dep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)  # type: ignore

    from datoon.readers import yaml as yaml_reader

    with pytest.raises(ImportError, match="datoon\\[yaml\\]"):
        yaml_reader.read_yaml("- id: 1")


@pytest.mark.parametrize("text", ["- 1\n- 2\n", "- id: 1\n- oops\n", "42\n"])
def test_read_yaml_rejects_bad_shapes(text: str) -> None:
    from datoon.readers.yaml import read_yaml

    with pytest.raises(DatoonError, match="list of objects"):
        read_yaml(text)


def test_read_yaml_invalid_syntax_is_a_datoon_error() -> None:
    from datoon.readers.yaml import read_yaml

    with pytest.raises(DatoonError, match="Invalid YAML"):
        read_yaml("a: [1, 2")


def test_yaml_dates_serialise_through_rows_to_json() -> None:
    """PyYAML parses a bare date; the rows must still become JSON text."""
    from datoon.readers.yaml import read_yaml

    rows = read_yaml("- day: 2026-11-01\n  n: 1\n")
    assert rows_to_json(rows) == '[{"day":"2026-11-01","n":1}]'


def test_rows_to_json_handles_reader_types() -> None:
    from datetime import datetime, timedelta
    from decimal import Decimal

    rows = [
        {
            "at": datetime(2026, 11, 1, 12, 30),
            "exact": Decimal("12.5"),
            "wide": Decimal("0.1234567890123456789"),
            "took": timedelta(seconds=90),
            "raw": b"\x00\x01",
        }
    ]
    assert rows_to_json(rows) == (
        '[{"at":"2026-11-01T12:30:00","exact":12.5,'
        '"wide":"0.1234567890123456789","took":90.0,"raw":"AAE="}]'
    )


def test_rows_to_json_rejects_unknown_types() -> None:
    with pytest.raises(DatoonError, match="type set"):
        rows_to_json([{"x": {1, 2}}])


# ---------------------------------------------------------------------------
# XML reader
# ---------------------------------------------------------------------------

_XML_TEXT = """<users>
  <user><id>1</id><name>Ada</name><role>admin</role></user>
  <user><id>2</id><name>Lin</name><role>analyst</role></user>
  <user><id>3</id><name>Grace</name><role>viewer</role></user>
</users>"""


def test_read_xml_basic() -> None:
    rows = read_xml(_XML_TEXT)
    assert len(rows) == 3
    assert rows[0] == {"id": 1, "name": "Ada", "role": "admin"}


def test_read_xml_keeps_repeated_children_as_a_list() -> None:
    rows = read_xml("<r><row><id>1</id><t>a</t><t>b</t><t>c</t></row></r>")
    assert rows == [{"id": 1, "t": ["a", "b", "c"]}]


def test_read_xml_type_coercion() -> None:
    rows = read_xml(_XML_TEXT)
    assert isinstance(rows[0]["id"], int)


def test_read_xml_preserves_leading_zero() -> None:
    xml = "<rows><r><code>00755</code></r><r><code>00644</code></r></rows>"
    rows = read_xml(xml)
    assert rows[0]["code"] == "00755"
    assert rows[1]["code"] == "00644"


def test_read_xml_rejects_non_finite() -> None:
    xml = "<rows><r><v>inf</v></r><r><v>nan</v></r></rows>"
    rows = read_xml(xml)
    assert rows[0]["v"] == "inf"
    assert rows[1]["v"] == "nan"


def test_read_xml_rejects_dtd_billion_laughs() -> None:
    # Internal entity expansion (billion laughs) is a DoS vector; DTDs are refused.
    payload = '<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;">]><rows><r>&lol2;</r></rows>'
    with pytest.raises(DatoonError, match="DOCTYPE"):
        read_xml(payload)


def test_read_xml_rejects_external_entity_dtd() -> None:
    payload = '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><rows><r>&xxe;</r></rows>'
    with pytest.raises(DatoonError, match="DOCTYPE"):
        read_xml(payload)


def test_read_xml_invalid_raises() -> None:
    with pytest.raises(DatoonError, match="Invalid XML"):
        read_xml("<not closed>")


def test_read_xml_empty_root_raises() -> None:
    with pytest.raises(DatoonError, match="no children"):
        read_xml("<root/>")


# ---------------------------------------------------------------------------
# read_tabular dispatcher
# ---------------------------------------------------------------------------


def test_read_tabular_csv() -> None:
    rows = read_tabular("csv", text=_CSV_TEXT)
    assert len(rows) == 3


def test_read_tabular_jsonl() -> None:
    rows = read_tabular("jsonl", text=_JSONL_TEXT)
    assert len(rows) == 3


def test_read_tabular_xml() -> None:
    rows = read_tabular("xml", text=_XML_TEXT)
    assert len(rows) == 3


def test_read_tabular_unknown_format_raises() -> None:
    with pytest.raises(ValueError, match="Unknown format"):
        read_tabular("toml", text="x = 1")


def test_read_tabular_binary_without_path_raises() -> None:
    for fmt in BINARY_FORMATS:
        with pytest.raises(ValueError, match="requires a file path"):
            read_tabular(fmt, text="irrelevant")


def test_read_tabular_text_without_text_raises() -> None:
    for fmt in TEXT_FORMATS:
        with pytest.raises(ValueError, match="requires text input"):
            read_tabular(fmt, path=None)


def test_read_tabular_forwards_sheet_to_excel(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, int] = {}

    def fake_read_excel(path: Path, *, sheet: int = 0) -> list[dict[str, int]]:
        captured["sheet"] = sheet
        return [{"a": 1}]

    monkeypatch.setattr("datoon.readers.excel.read_excel", fake_read_excel)
    read_tabular("excel", path=Path("x.xlsx"), sheet=2)
    assert captured["sheet"] == 2


def test_read_tabular_forwards_sheet_and_table_to_numbers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, int] = {}

    def fake_read_numbers(
        path: Path, *, sheet: int = 0, table: int = 0
    ) -> list[dict[str, int]]:
        captured["sheet"] = sheet
        captured["table"] = table
        return [{"a": 1}]

    monkeypatch.setattr("datoon.readers.numbers.read_numbers", fake_read_numbers)
    read_tabular("numbers", path=Path("x.numbers"), sheet=1, table=3)
    assert captured == {"sheet": 1, "table": 3}


# ---------------------------------------------------------------------------
# Format sets sanity
# ---------------------------------------------------------------------------


def test_format_sets_disjoint() -> None:
    assert BINARY_FORMATS.isdisjoint(TEXT_FORMATS)


def test_all_formats_is_union() -> None:
    assert ALL_FORMATS == BINARY_FORMATS | TEXT_FORMATS


# --- YAML aliases -----------------------------------------------------------


def _alias_bomb(levels: int) -> str:
    """YAML whose aliases expand to 10**levels strings: a few hundred bytes."""
    lines = ['- {k0: &a0 ["x","x","x","x","x","x","x","x","x","x"]}']
    for i in range(1, levels):
        aliases = ",".join([f"*a{i - 1}"] * 10)
        lines.append(f"- {{k{i}: &a{i} [{aliases}]}}")
    return "\n".join(lines) + "\n"


def test_read_yaml_refuses_an_alias_bomb() -> None:
    from datoon.readers.yaml import read_yaml

    text = _alias_bomb(9)  # 10**9 values if expanded; must fail fast
    assert len(text) < 500
    with pytest.raises(DatoonError, match="aliases"):
        read_yaml(text)


def test_read_yaml_refuses_a_recursive_alias() -> None:
    from datoon.readers.yaml import read_yaml

    with pytest.raises(DatoonError, match="aliases") as info:
        read_yaml("rows: &r [{k: *r}]\n")
    # Callers saw ValueError ("Circular reference detected") here before.
    assert isinstance(info.value, ValueError)


def test_read_yaml_allows_heavy_reuse_of_one_anchor() -> None:
    from datoon.readers.yaml import read_yaml

    # One 2000-item anchor reused by 120 rows: about 240k values from about
    # 14 KB, roughly 17 values per character. Valid input; must stay allowed.
    items = ",".join(str(i) for i in range(2000))
    lines = [f"- {{id: 0, tags: &t [{items}]}}"]
    lines += [f"- {{id: {i}, tags: *t}}" for i in range(1, 120)]
    rows = read_yaml("\n".join(lines) + "\n")
    assert len(rows) == 120
    assert len(rows[-1]["tags"]) == 2000


def test_read_yaml_counts_only_the_rows() -> None:
    from datoon.readers.yaml import read_yaml

    # Aliases outside the rows expand to 10**7 values, but rows_to_json never
    # writes them, so they must not count against the budget.
    meta = ['  l0: &a0 ["x","x","x","x","x","x","x","x","x","x"]']
    for i in range(1, 7):
        meta.append(f"  l{i}: &a{i} [" + ",".join([f"*a{i - 1}"] * 10) + "]")
    text = "meta:\n" + "\n".join(meta) + "\nrows:\n  - {id: 1, tag: *a0}\n"
    rows = read_yaml(text)
    assert rows == [{"id": 1, "tag": ["x"] * 10}]


def test_read_yaml_allows_alias_reuse_proportional_to_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datoon.readers import yaml as yaml_reader

    # Drop the floor so only the per-character budget applies: one 50-item
    # anchor reused by 300 rows is about 15k values from about 8 KB of YAML.
    monkeypatch.setattr(yaml_reader, "_MIN_EXPANDED_VALUES", 1)
    items = ",".join(f'"t{i}"' for i in range(50))
    lines = [f"- {{id: 0, tags: &t [{items}]}}"]
    lines += [f"- {{id: {i}, tags: *t}}" for i in range(1, 300)]
    rows = yaml_reader.read_yaml("\n".join(lines) + "\n")
    assert len(rows) == 300
    assert rows[-1]["tags"][-1] == "t49"


def test_read_yaml_without_aliases_is_never_over_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datoon.readers import yaml as yaml_reader

    # A "*" inside a value is not an alias; it runs the check, which plain
    # YAML always passes because it holds fewer values than characters.
    monkeypatch.setattr(yaml_reader, "_MIN_EXPANDED_VALUES", 1)
    text = "".join(f'- {{id: {i}, note: "a*b"}}\n' for i in range(2000))
    assert len(yaml_reader.read_yaml(text)) == 2000


def test_read_yaml_too_deep_is_a_datoon_error() -> None:
    from datoon.readers.yaml import read_yaml

    with pytest.raises(DatoonError, match="nested too deeply") as info:
        read_yaml("[" * 5000 + "]" * 5000)
    # Still the RecursionError that callers saw before.
    assert isinstance(info.value, RecursionError)


# --- Parse failures are DatoonError -----------------------------------------


def test_read_csv_field_over_the_limit_is_a_datoon_error() -> None:
    import csv

    text = "a,b\n" + "x" * (csv.field_size_limit() + 1) + ",1\n"
    with pytest.raises(DatoonError, match="Invalid CSV") as info:
        read_csv(text)
    # Still a csv.Error, for callers that caught it before.
    assert isinstance(info.value, csv.Error)


def test_read_xml_too_deep_is_a_datoon_error() -> None:
    text = "<r><i>" + "<a>" * 3000 + "x" + "</a>" * 3000 + "</i></r>"
    with pytest.raises(DatoonError, match="nested too deeply") as info:
        read_xml(text)
    assert isinstance(info.value, RecursionError)  # what callers saw before


def test_read_jsonl_too_deep_is_a_datoon_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # How deep json.loads can go depends on the Python version and stack size
    # (3.14 checks the real stack), so simulate the parser giving up.
    def too_deep(_: str) -> object:
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr("datoon.readers.jsonl.json.loads", too_deep)
    with pytest.raises(DatoonError, match="line 1 is nested too deeply") as info:
        read_jsonl('{"a": 1}\n')
    assert isinstance(info.value, RecursionError)  # what callers saw before
