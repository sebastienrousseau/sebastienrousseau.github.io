# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-C1 (Decision D16): homepage <= 7 sections and primary CTA."""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import pytest
import regen_homepage as rh

_SECTION_OPEN_RE = re.compile(r"<section\b[^>]*>", re.IGNORECASE)
_PRIMARY_PILL_RE = re.compile(
    r'<a\s+class="pill"\s+href="[^"]*">([^<]+)</a>',
    re.IGNORECASE,
)


def _render_home_main(layout_html: str, index_md: str) -> str:
    body = index_md.split("---", 2)[2]
    full = layout_html.replace("{{!content}}", body)
    m = re.search(r"<main\b[^>]*>([\s\S]*?)</main>", full, re.IGNORECASE)
    assert m is not None
    return m.group(1)


def test_homepage_renders_at_most_seven_sections_after_regen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(__file__).resolve().parents[2]
    posts_copy = tmp_path / "_posts"
    posts_copy.mkdir()
    shutil.copy2(root / "_posts" / "index.md", posts_copy / "index.md")
    for post in sorted((root / "_posts").glob("2026-11-*.md"))[:8]:
        shutil.copy2(post, posts_copy / post.name)

    monkeypatch.setattr(sys, "argv", ["regen_homepage", "--dir", str(posts_copy)])
    assert rh.main() == 0

    layout = (root / "_layouts" / "index.html").read_text(encoding="utf-8")
    index_after = (posts_copy / "index.md").read_text(encoding="utf-8")
    main_html = _render_home_main(layout, index_after)

    sections = _SECTION_OPEN_RE.findall(main_html)
    assert len(sections) <= 7, (
        f"expected <= 7 sections in <main>, found {len(sections)}: {sections}"
    )
    assert 'class="proof-rail"' in main_html
    assert 'id="hero-headline"' in main_html


def test_homepage_hero_and_finale_use_get_in_touch_as_primary_cta() -> None:
    root = Path(__file__).resolve().parents[2]
    layout = (root / "_layouts" / "index.html").read_text(encoding="utf-8")

    hero_m = re.search(r'<header class="home-intro[\s\S]*?</header>', layout)
    finale_m = re.search(r'<aside class="feat dark feat-finale[\s\S]*?</aside>', layout)
    assert hero_m and finale_m

    hero_primary = _PRIMARY_PILL_RE.findall(hero_m.group(0))
    finale_primary = _PRIMARY_PILL_RE.findall(finale_m.group(0))
    assert hero_primary == ["Get in touch"]
    assert finale_primary == ["Get in touch"]
