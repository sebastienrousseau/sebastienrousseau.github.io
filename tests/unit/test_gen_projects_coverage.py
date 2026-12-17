# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""gen_projects: featured sections, the hero strip, proof-rail fallbacks
and number formatting, and main's frontmatter guard."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gen_projects as gpj
import pytest


def test_section_block_featured_renders_single_featured_item() -> None:
    item = gpj.CATEGORIES[0]["items"][0]
    cat = {"kicker": "K", "title": "Featured", "is_featured": True, "items": [item]}

    html = gpj.section_block(cat)

    assert html == (
        '<header class="newsroom-section-head"><p class="newsroom-kicker">K</p>'
        "<h2>Featured</h2></header>\n\n" + gpj.featured_block(item)
    )
    assert "newsroom-grid" not in html


def test_setup_hero_block_loops_first_word() -> None:
    html = gpj.setup_hero_block()

    assert html.count("<span>banks.</span>") == 2
    assert "<span>small business.</span>" in html
    assert 'href="/contact/index.html"' in html


def _metrics(root: Path, text: str) -> None:
    path = root / "_data" / "proof" / "metrics.json"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")


def test_proof_rail_falls_back_on_unreadable_metrics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gpj, "ROOT", tmp_path)
    _metrics(tmp_path, json.dumps({"stats": [{"value": 1}]}))  # entry without "key"

    html = gpj.proof_rail_block()

    for fallback in ("51.2M", "694", "115", "20+"):
        assert fallback in html


def test_proof_rail_formats_thousands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gpj, "ROOT", tmp_path)
    stats = [{"key": "github_stars", "value": 12_400, "format": "compact"}]
    _metrics(tmp_path, json.dumps({"stats": stats}))

    html = gpj.proof_rail_block()

    assert "12k" in html
    assert "51.2M" in html  # absent key keeps its fallback


def test_main_requires_frontmatter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "projects.md"
    src.write_text("body only\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["gen_projects.py", "--dir", str(tmp_path)])

    with pytest.raises(SystemExit, match=r"frontmatter delimiters in projects\.md"):
        gpj.main()
    assert src.read_text(encoding="utf-8") == "body only\n"
