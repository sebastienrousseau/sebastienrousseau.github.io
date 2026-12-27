# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/seo_and_audit/pageweight.py (P1.24 / WP-S2.5)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "seo_and_audit"))

import pageweight as pw


def _make_site(tmp_path: Path, css_kb: int = 10, jsonld_blocks: int = 1) -> Path:
    pub = tmp_path / "public"
    art = pub / "2026-12-01-sample-article"
    art.mkdir(parents=True)
    (pub / "_csp").mkdir(parents=True)
    css_body = "\n".join(
        f".rule-{i} {{ color: #{i % 999999:06d}; padding: {i}px; }}" for i in range(css_kb * 30)
    )
    (pub / "_csp" / "site.css").write_text(css_body, encoding="utf-8")
    scripts = "".join(
        f'<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Thing","name":"n{i}"}}</script>'
        for i in range(jsonld_blocks)
    )
    (art / "index.html").write_text(
        f'<!doctype html><html><head><link rel="stylesheet" href="/_csp/site.css">{scripts}</head>'
        "<body><main><article><h1>Sample</h1><p>Hello world.</p></article></main></body></html>",
        encoding="utf-8",
    )
    return pub


def test_measure_article_within_budget_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pub = _make_site(tmp_path, css_kb=2, jsonld_blocks=1)
    rc = pw.main(
        [
            "--public-dir",
            str(pub),
            "--max-article-gzip-kb",
            "45",
            "--max-jsonld-blocks",
            "1",
            "--json",
        ]
    )
    assert rc == 0
    report = json.loads(capsys.readouterr().out)
    assert report["articles_checked"] == 1
    assert report["max_total_gzip_kb"] < 45.0
    assert report["max_jsonld_blocks"] == 1


def test_measure_article_over_budget_or_multiple_jsonld_fails(tmp_path: Path) -> None:
    pub = _make_site(tmp_path, css_kb=2, jsonld_blocks=3)
    assert (
        pw.main(
            ["--public-dir", str(pub), "--max-article-gzip-kb", "45", "--max-jsonld-blocks", "1"]
        )
        == 1
    )
    assert pw.main(["--public-dir", str(pub), "--max-article-gzip-kb", "0.1"]) == 1
    assert pw.main(["--public-dir", str(pub), "--p95-article-gzip-kb", "0.1"]) == 1


def test_redirect_stubs_skipped_and_p95_checked(tmp_path: Path) -> None:
    pub = _make_site(tmp_path, css_kb=1, jsonld_blocks=1)
    stub = pub / "2026-12-03-redirect-stub"
    stub.mkdir()
    (stub / "index.html").write_text(
        '<html><head><meta http-equiv="refresh" content="0;url=/"></head></html>',
        encoding="utf-8",
    )
    assert len(pw._article_paths(pub, 0)) == 1
    assert pw.main(["--public-dir", str(pub), "--sample", "0", "--p95-article-gzip-kb", "45"]) == 0


def test_missing_or_empty_public_dir(tmp_path: Path) -> None:
    assert pw.main(["--public-dir", str(tmp_path / "absent")]) == 1
    empty = tmp_path / "empty"
    empty.mkdir()
    assert pw.main(["--public-dir", str(empty)]) == 0
    assert pw.main(["--public-dir", str(empty), "--json"]) == 0


def test_shared_css_cache_and_external_links(tmp_path: Path) -> None:
    pub = _make_site(tmp_path, css_kb=1, jsonld_blocks=1)
    art2 = pub / "2026-12-02-second-article"
    art2.mkdir()
    (art2 / "index.html").write_text(
        '<html><head><link rel="stylesheet" href="/_csp/site.css">'
        '<link rel="stylesheet" href="https://example.com/ext.css"></head><body>Hi</body></html>',
        encoding="utf-8",
    )
    assert pw.main(["--public-dir", str(pub), "--max-article-gzip-kb", "45"]) == 0
