# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/dev/render_docs_facts.py (P1.15 / WP-S5.1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import render_docs_facts as rdf


def _make_repo(tmp_path: Path) -> Path:
    (tmp_path / "_posts" / "fr").mkdir(parents=True)
    (tmp_path / "_posts" / "2026-12-01-sample.md").write_text(
        "---\ntitle: A\n---\n", encoding="utf-8"
    )
    (tmp_path / "_posts" / "index.md").write_text("---\ntitle: Home\n---\n", encoding="utf-8")
    (tmp_path / "_posts" / "fr" / "2026-12-01-exemple.md").write_text(
        "---\ntitle: B\n---\n", encoding="utf-8"
    )
    (tmp_path / "_layouts").mkdir()
    (tmp_path / "_layouts" / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "0001-test.md").write_text("# ADR 1\n", encoding="utf-8")
    (tmp_path / "docs" / "adr" / "README.md").write_text("# ADRs\n", encoding="utf-8")
    (tmp_path / "_data" / "seo").mkdir(parents=True)
    (tmp_path / "_data" / "seo" / "locale-indexing.json").write_text(
        json.dumps({"indexed": ["en", "fr"]}), encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text('version = "0.0.85"\n', encoding="utf-8")
    (tmp_path / "build.sh").write_text(
        "python3 scripts/generators/build_topics.py\npython3 tests/validation/test_csp_strict.py\n",
        encoding="utf-8",
    )
    return tmp_path


def test_collect_and_write_facts(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    manifest = repo / "public" / "build-manifest.json"
    manifest.parent.mkdir()
    manifest.write_text(
        json.dumps({"total_files": 4200, "page_counts_per_locale": {"en": 210, "fr": 190}}),
        encoding="utf-8",
    )
    out = repo / "project-docs" / "facts.json"
    rc = rdf.main(["--root", str(repo), "--out", str(out), "--active-locales", "en,fr,de,es,ja"])
    assert rc == 0
    facts = json.loads(out.read_text(encoding="utf-8"))
    assert facts["version"] == "0.0.85"
    assert facts["english_posts"] == 1
    assert facts["translated_posts"] == 1
    assert facts["active_locales"] == 5
    assert facts["indexed_locales"] == 2
    assert facts["layouts"] == 1
    assert facts["adrs"] == 1
    assert facts["build_scripts"] == 1
    assert facts["validation_gates"] == 1
    assert facts["built_pages"] == 400


def test_check_flag_detects_drift_and_stale_literals(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    out = repo / "project-docs" / "facts.json"
    # Missing facts.json fails --check
    assert rdf.main(["--root", str(repo), "--out", str(out), "--check"]) == 1
    assert rdf.main(["--root", str(repo), "--out", str(out)]) == 0
    assert rdf.main(["--root", str(repo), "--out", str(out), "--check"]) == 0

    # Stale literal in docs/architecture.md, README.md, or ROADMAP.md fails check
    arch = repo / "docs" / "architecture.md"
    arch.write_text("Output: 1,850 pages and 28-lang truth.\n", encoding="utf-8")
    assert rdf.check_doc_literals(repo) != []
    assert rdf.main(["--root", str(repo), "--out", str(out), "--check"]) == 1

    arch.write_text("Clean architecture doc using project-docs/facts.json.\n", encoding="utf-8")
    (repo / "README.md").write_text("A 28-language pipeline.\n", encoding="utf-8")
    assert any("README.md" in p for p in rdf.check_doc_literals(repo))
    (repo / "README.md").write_text("A five-language pipeline.\n", encoding="utf-8")
    (repo / "ROADMAP.md").write_text("Published in 35 languages.\n", encoding="utf-8")
    assert any("ROADMAP.md" in p for p in rdf.check_doc_literals(repo))
    (repo / "ROADMAP.md").write_text("Published in five active languages.\n", encoding="utf-8")

    # Drift in facts.json fails --check
    out.write_text(json.dumps({"version": "0.0.1"}), encoding="utf-8")
    assert rdf.main(["--root", str(repo), "--out", str(out), "--check"]) == 1


def test_default_active_locales_match_lang_registry() -> None:
    import _lang_registry as reg

    assert tuple(lang.code for lang in reg.active()) == rdf.DEFAULT_ACTIVE_LOCALES


def test_render_tokens_replaces_placeholders(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    facts = rdf.collect_facts(repo, active_locales=("en", "fr"))
    rendered = rdf.render_tokens("Version {{facts.version}}, posts {{facts.english_posts}}.", facts)
    assert rendered == "Version 0.0.85, posts 1."
    with pytest.raises(KeyError):
        rdf.render_tokens("Unknown {{facts.nonexistent}}", facts)

    # Exercise empty-directory fallbacks and non-dict page_counts_per_locale
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "public").mkdir()
    (bare / "public" / "build-manifest.json").write_text(
        json.dumps({"page_counts_per_locale": "invalid"}), encoding="utf-8"
    )
    bare_facts = rdf.collect_facts(bare)
    assert bare_facts["version"] == "0.0.0"
    assert bare_facts["indexed_locale_codes"] == ["en"]
    assert bare_facts["built_pages"] == 0
