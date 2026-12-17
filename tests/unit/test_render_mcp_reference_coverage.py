# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for render_mcp_reference's remaining branches.

Runs ``render_catalog`` and ``main`` against a one-server fixture catalog in
``tmp_path`` so the committed page and captures are never touched.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import render_mcp_reference as ref

_META = {
    "file": "tool_schemas.json",
    "id": "gw",
    "pkg": "gw-mcp",
    "kicker": "gw-mcp · GATEWAY",
    "headline": "Gateway.",
    "role": "Routes things.",
}


def _doc(tools: list[dict]) -> dict:
    return {
        "_meta": {"server": {"version": "1.0"}, "captured": "2026-01-01", "command": "gw"},
        "tools": tools,
    }


@pytest.fixture
def catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data = tmp_path / "mcp"
    data.mkdir()
    (data / "tool_schemas.json").write_text(
        json.dumps(_doc([{"name": "ping", "description": "Ping.", "inputSchema": {}}])),
        encoding="utf-8",
    )
    monkeypatch.setattr(ref, "DATA", data)
    monkeypatch.setattr(ref, "SERVERS", [dict(_META)])
    monkeypatch.setattr(ref, "ROOT", tmp_path)
    page = tmp_path / "page.md"
    page.write_text(f"intro\n{ref.BEGIN}\nstale\n{ref.END}\noutro\n", encoding="utf-8")
    monkeypatch.setattr(ref, "PAGE", page)
    return page


def test_anyof_union_of_two_concrete_types_joins_with_pipe() -> None:
    assert ref._schema_type({"anyOf": [{"type": "string"}, {"type": "integer"}]}) == (
        "string | integer"
    )
    assert ref._schema_type({"anyOf": []}) == "any"


def test_snapshot_without_tools_aborts(catalog: Path) -> None:
    (ref.DATA / "tool_schemas.json").write_text(json.dumps(_doc([])), encoding="utf-8")
    with pytest.raises(SystemExit, match="no tools in"):
        ref.render_catalog()


def test_em_dash_in_curated_metadata_aborts(catalog: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ref, "SERVERS", [dict(_META, headline="Gateway \u2014 all")])
    with pytest.raises(SystemExit, match="em dash"):
        ref.render_catalog()


def test_main_check_reports_drift(catalog: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = catalog.read_text(encoding="utf-8")
    assert ref.main(["--check"]) == 1
    assert "DRIFT: page.md is stale" in capsys.readouterr().err
    assert catalog.read_text(encoding="utf-8") == before


def test_main_writes_then_reports_no_changes(
    catalog: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert ref.main([]) == 0
    assert "wrote page.md" in capsys.readouterr().out
    text = catalog.read_text(encoding="utf-8")
    assert "stale" not in text
    assert 'id="gw-ping"' in text
    assert text.startswith("intro\n") and text.endswith("outro\n")

    assert ref.main([]) == 0
    assert "no changes" in capsys.readouterr().out
    assert ref.main(["--check"]) == 0
    assert "catalog is in sync" in capsys.readouterr().out
