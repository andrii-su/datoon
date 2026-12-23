"""Unit tests for the datoon CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datoon.cli import _resolve_format, main

# ---------------------------------------------------------------------------
# _resolve_format
# ---------------------------------------------------------------------------


def test_resolve_format_explicit_flag_wins() -> None:
    assert _resolve_format("data.csv", "yaml") == "yaml"


def test_resolve_format_detects_csv_from_extension() -> None:
    assert _resolve_format("data.csv", None) == "csv"


def test_resolve_format_detects_parquet_from_extension() -> None:
    assert _resolve_format("data.parquet", None) == "parquet"


def test_resolve_format_defaults_to_json_for_stdin() -> None:
    assert _resolve_format(None, None) == "json"


def test_resolve_format_defaults_to_json_for_unknown_extension() -> None:
    assert _resolve_format("data.txt", None) == "json"


# ---------------------------------------------------------------------------
# JSON path (default behaviour, unchanged)
# ---------------------------------------------------------------------------


def test_main_converts_json_from_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = '{"rows":[{"id":1,"v":"a"},{"id":2,"v":"b"},{"id":3,"v":"c"}]}'
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(payload))
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,v}:\n  1,a\n  2,b\n  3,c\n",
    )
    token_seq = iter([100, 40])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([])
    assert rc == 0
    assert "rows[3]" in capsys.readouterr().out


def test_main_returns_1_on_invalid_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO("{bad}"))
    rc = main([])
    assert rc == 1
    assert "datoon error" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# CSV path
# ---------------------------------------------------------------------------

_CSV = "id,name,role\n1,Ada,admin\n2,Lin,analyst\n3,Grace,viewer\n"


def test_main_converts_csv_via_flag(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "data.csv"
    csv_file.write_text(_CSV)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(csv_file), "--format", "csv"])
    assert rc == 0
    assert "rows[3]" in capsys.readouterr().out


def test_main_auto_detects_csv_from_extension(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "users.csv"
    csv_file.write_text(_CSV)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(csv_file)])
    assert rc == 0
    assert "rows[3]" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# JSONL path
# ---------------------------------------------------------------------------

_JSONL = (
    '{"id":1,"name":"Ada","role":"admin"}\n'
    '{"id":2,"name":"Lin","role":"analyst"}\n'
    '{"id":3,"name":"Grace","role":"viewer"}\n'
)


def test_main_converts_jsonl_from_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(_JSONL))
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main(["--format", "jsonl"])
    assert rc == 0
    assert "rows[3]" in capsys.readouterr().out


def test_main_auto_detects_jsonl_from_extension(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    f = tmp_path / "data.jsonl"
    f.write_text(_JSONL)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(f)])
    assert rc == 0


# ---------------------------------------------------------------------------
# XML path
# ---------------------------------------------------------------------------

_XML = """<users>
  <user><id>1</id><name>Ada</name><role>admin</role></user>
  <user><id>2</id><name>Lin</name><role>analyst</role></user>
  <user><id>3</id><name>Grace</name><role>viewer</role></user>
</users>"""


def test_main_converts_xml_via_flag(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    f = tmp_path / "data.xml"
    f.write_text(_XML)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(f), "--format", "xml"])
    assert rc == 0
    assert "rows[3]" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Binary format without file path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fmt", ["excel", "parquet", "orc", "avro", "numbers"])
def test_main_binary_format_without_path_returns_1(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fmt: str,
) -> None:
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(""))
    rc = main(["--format", fmt])
    assert rc == 1
    assert "requires a file path" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Report output with tabular format
# ---------------------------------------------------------------------------


def test_main_csv_report_stdout(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "data.csv"
    csv_file.write_text(_CSV)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 30])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(csv_file), "--report-stdout"])
    assert rc == 0
    captured = capsys.readouterr()
    report = json.loads(captured.err)
    assert report["decision"] == "convert"


def test_main_csv_skips_when_savings_insufficient(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "data.csv"
    csv_file.write_text(_CSV)
    monkeypatch.setattr(
        "datoon.converter._encode_toon",
        lambda _: "rows[3]{id,name,role}:\n  1,Ada,admin\n",
    )
    token_seq = iter([100, 98])
    monkeypatch.setattr(
        "datoon.converter.estimate_tokens", lambda *_a, **_k: next(token_seq)
    )

    rc = main([str(csv_file), "--report-stdout"])
    assert rc == 0
    report = json.loads(capsys.readouterr().err)
    assert report["decision"] == "skip"
    assert "below threshold" in report["reason"]


# ---------------------------------------------------------------------------
# --sheet / --table passthrough for spreadsheet formats
# ---------------------------------------------------------------------------


def test_main_forwards_sheet_and_table_for_binary(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, int] = {}

    def fake_read_tabular(
        fmt: str,
        *,
        text: str | None = None,
        path: Path | None = None,
        sheet: int = 0,
        table: int = 0,
    ) -> list[dict[str, object]]:
        captured["sheet"] = sheet
        captured["table"] = table
        return [{"id": 1, "v": "a"}]

    monkeypatch.setattr("datoon.cli.read_tabular", fake_read_tabular)
    monkeypatch.setattr("datoon.converter._encode_toon", lambda _: "x\n")
    xlsx = tmp_path / "data.xlsx"
    xlsx.write_bytes(b"")

    rc = main(
        ["--format", "excel", "--sheet", "2", "--table", "1", "--force", str(xlsx)]
    )
    assert rc == 0
    assert captured == {"sheet": 2, "table": 1}


def test_main_forwards_tokenizer_to_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = '{"rows":[{"id":1,"v":"a"},{"id":2,"v":"b"},{"id":3,"v":"c"}]}'
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(payload))

    rc = main(["--force", "--tokenizer", "chars:2", "--report-stdout"])
    assert rc == 0
    report = json.loads(capsys.readouterr().err)
    assert report["tokenizer"] == "chars:2"
    assert report["input_token_estimate"] == (len(payload) + 1) // 2


def test_main_reads_tokenizer_from_env(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = '{"x":1}'
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(payload))
    monkeypatch.setenv("DATOON_TOKENIZER", "chars:4")

    rc = main(["--report-stdout"])
    assert rc == 0
    assert json.loads(capsys.readouterr().err)["tokenizer"] == "chars:4"


def test_main_tokenizer_flag_overrides_env(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO('{"x":1}'))
    monkeypatch.setenv("DATOON_TOKENIZER", "chars:4")

    rc = main(["--tokenizer", "chars:5", "--report-stdout"])
    assert rc == 0
    assert json.loads(capsys.readouterr().err)["tokenizer"] == "chars:5"


def test_main_rejects_unknown_tokenizer(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO('{"x":1}'))

    rc = main(["--tokenizer", "nope"])
    assert rc == 1
    assert "Unknown tokenizer 'nope'" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Unreadable input ends in "datoon error:", never a traceback
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("big.csv", "a,b\n" + "x" * 200_000 + ",1\n"),
        ("deep.xml", "<r><i>" + "<a>" * 3000 + "x" + "</a>" * 3000 + "</i></r>"),
        ("deep.jsonl", '{"a":' + "[" * 100_000 + "]" * 100_000 + "}\n"),
        ("old.xls", "not a workbook"),
        ("broken.xlsx", "not a zip"),
    ],
)
def test_main_reports_unreadable_input_as_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, content: str
) -> None:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")

    rc = main([str(path)])

    err = capsys.readouterr().err
    assert rc == 1
    assert err.startswith("datoon error: ")
    assert "Traceback" not in err


def test_main_reports_a_missing_extra_as_an_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import sys

    monkeypatch.setitem(sys.modules, "yaml", None)  # type: ignore[arg-type]
    path = tmp_path / "rows.yaml"
    path.write_text("- id: 1\n", encoding="utf-8")

    rc = main([str(path)])

    err = capsys.readouterr().err
    assert rc == 1
    assert err.startswith("datoon error: ")
    assert "datoon[yaml]" in err


def test_main_does_not_hide_bugs_outside_reading(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Only reader failures become one-line errors; a datoon bug still raises."""

    def broken(*_: object, **__: object) -> object:
        raise KeyError("bug")

    monkeypatch.setattr("datoon.cli.convert_json_for_llm", broken)
    path = tmp_path / "rows.csv"
    path.write_text("id\n1\n", encoding="utf-8")

    with pytest.raises(KeyError):
        main([str(path)])
