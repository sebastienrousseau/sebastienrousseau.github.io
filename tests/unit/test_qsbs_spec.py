# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-S8.3 Quantum-Safe Banking Scorecard Specification v1.0."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import build_qsbs_spec as qsbs
import pytest

SHELL = (
    '<!DOCTYPE html><html lang="en-GB"><head>'
    "<title>Articles | Sebastien Rousseau</title>"
    '<meta name="description" content="Placeholder description">'
    '<meta property="og:title" content="Articles">'
    '<meta property="og:description" content="Placeholder description">'
    '<meta property="og:url" content="https://sebastienrousseau.com/articles/">'
    '<link rel="canonical" href="https://sebastienrousseau.com/articles/">'
    '</head><body><main id="main" class="content"><div class="wrap report-wrap">OLD</div></main>'
    '<script type="application/ld+json">{"@type":"ItemList"}</script></body></html>'
)


def test_schema_has_expected_draft_2020_12_id_and_finos_note_in_spec() -> None:
    root = Path(__file__).resolve().parents[2]
    schema_path = root / "spec" / "qsbs-1.0.schema.json"
    md_path = root / "spec" / "qsbs-1.0.md"
    assert schema_path.is_file() and md_path.is_file()

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == "https://sebastienrousseau.com/spec/qsbs-1.0.schema.json"

    md_text = md_path.read_text(encoding="utf-8")
    assert "FINOS" in md_text
    assert "qsbs-spec" in md_text
    for term in ("ICP", "HER", "MPR", "CARI"):
        assert term in md_text


def test_valid_and_invalid_self_assessment_fixtures() -> None:
    valid: dict[str, Any] = {
        "spec_version": "1.0",
        "organisation": "Example Tier-1 Bank",
        "assessed_at": "2026-12-15",
        "metrics": {
            "icp": 98.5,
            "her": 4.0,
            "mpr": 65.0,
            "cari": 88.0,
        },
        "dimension_scores": [98.5, 96.0, 65.0, 88.0],
        "composite_score": 89,
        "band": "governed",
    }
    assert qsbs.validate_self_assessment(valid) == []

    out_of_bounds = {
        **valid,
        "metrics": {**valid["metrics"], "icp": 105.0},
    }
    assert any("icp" in e for e in qsbs.validate_self_assessment(out_of_bounds))

    wrong_composite = {**valid, "composite_score": 42}
    assert any("composite_score" in e for e in qsbs.validate_self_assessment(wrong_composite))

    bool_smuggled = {**valid, "composite_score": True}
    assert qsbs.validate_self_assessment(bool_smuggled) != []

    missing_key = {k: v for k, v in valid.items() if k != "organisation"}
    assert any("organisation" in e for e in qsbs.validate_self_assessment(missing_key))


def test_python_composite_formula_matches_scoring_js_identically() -> None:
    root = Path(__file__).resolve().parents[2]
    scoring_js = (root / "assets" / "js" / "index-scorecard" / "scoring.js").as_posix()
    vectors: list[list[float]] = [
        [0, 0, 0, 0],
        [100, 100, 100, 100],
        [98.5, 96.0, 65.0, 88.0],
        [50, 50, 50, 50],
        [99, 95, 61, 86],
        [12.4, 77.6, 33.3, 44.8],
    ]
    script = (
        f'import {{ compositeScore }} from "file://{scoring_js}";'
        f"const spec = {json.dumps(qsbs.QSBS_SCORECARD_SPEC)};"
        f"const vecs = {json.dumps(vectors)};"
        "console.log(JSON.stringify(vecs.map(v => compositeScore(spec, v))));"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        check=True,
    )
    js_scores = json.loads(proc.stdout.strip())
    py_scores = [qsbs.compute_composite_score(v) for v in vectors]
    assert py_scores == js_scores


def test_build_qsbs_spec_emits_schema_and_html_page(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    rc = qsbs.build_all(
        spec_dir=root / "spec",
        public_dir=tmp_path,
        shell_path=shell_path,
    )
    assert rc == 0
    assert (tmp_path / "spec" / "qsbs-1.0.schema.json").is_file()
    html_page = tmp_path / "spec" / "qsbs-1.0" / "index.html"
    assert html_page.is_file()
    rendered = html_page.read_text(encoding="utf-8")
    assert "Quantum-Safe Banking Scorecard" in rendered
    assert "/spec/qsbs-1.0.schema.json" in rendered


def test_qsbs_validator_edge_cases() -> None:
    base: dict[str, Any] = {
        "spec_version": "1.0",
        "organisation": "Example Tier-1 Bank",
        "assessed_at": "2026-12-15",
        "metrics": {"icp": 98.5, "her": 4.0, "mpr": 65.0, "cari": 88.0},
        "dimension_scores": [98.5, 96.0, 65.0, 88.0],
        "composite_score": 89,
        "band": "governed",
    }
    assert qsbs.clamp_score(float("nan")) == 0.0
    assert qsbs.resolve_band(-5) == "exposed"
    invalid_payloads: tuple[Any, ...] = (
        "not-a-dict",
        {**base, "spec_version": "2.0"},
        {**base, "organisation": "   "},
        {**base, "assessed_at": 123},
        {**base, "assessed_at": "not-a-date"},
        {**base, "metrics": {"icp": 1}},
        {**base, "metrics": {**base["metrics"], "icp": True}},
        {**base, "dimension_scores": [1, 2]},
        {**base, "dimension_scores": [True, 0, 0, 0]},
        {**base, "dimension_scores": [0.0, 0.0, 0.0, 0.0]},
        {**base, "band": "exposed"},
    )
    for bad in invalid_payloads:
        assert qsbs.validate_self_assessment(bad) != []


def test_qsbs_fallback_spec_dir_missing_shell_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    resolved = qsbs._resolve_spec_dir(tmp_path / "absent-spec")
    assert (resolved / "qsbs-1.0.md").is_file()
    assert qsbs.build_all(public_dir=tmp_path, shell_path=tmp_path / "missing.html") == 1

    shell_path = tmp_path / "shell.html"
    shell_path.write_text(SHELL, encoding="utf-8")
    monkeypatch.setattr(qsbs, "SPEC_DIR", tmp_path / "absent-spec")
    monkeypatch.setattr(qsbs, "PUBLIC", tmp_path)
    monkeypatch.setattr(qsbs, "SHELL_SRC", shell_path)
    assert qsbs.main() == 0
