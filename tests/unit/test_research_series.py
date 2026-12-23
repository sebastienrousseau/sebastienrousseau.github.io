# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-G5 quarterly research series hubs and /media-kit/ expert block."""

from __future__ import annotations

import re
from pathlib import Path

import build_research_series as brs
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

SERIES_SLUGS = (
    "quantum-safe-banking",
    "wholesale-payments-and-iso-20022",
    "agentic-and-cloud-native-banking",
)


def test_research_series_consolidates_all_index_articles_without_moving_urls(
    tmp_path: Path,
) -> None:
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    rc = brs.build_all(
        data_dir=root / "_data",
        posts_dir=root / "_posts",
        public_dir=tmp_path,
        shell_path=shell_path,
    )
    assert rc == 0
    assert (tmp_path / "series" / "index.html").is_file()

    combined_series_html = ""
    for slug in SERIES_SLUGS:
        page = tmp_path / "series" / slug / "index.html"
        assert page.is_file()
        txt = page.read_text(encoding="utf-8")
        combined_series_html += txt
        t_m = re.search(r"<title>([^<]+)</title>", txt)
        d_m = re.search(r'<meta name="description" content="([^"]+)"', txt)
        assert t_m and len(t_m.group(1)) <= 70
        assert d_m and 70 <= len(d_m.group(1)) <= 160
        art_m = re.search(r'<article class="report-article[^"]*"[^>]*>([\s\S]*?)</article>', txt)
        assert art_m is not None
        assert len(re.findall(r"[\w'-]+", re.sub(r"<[^>]+>", " ", art_m.group(1)))) >= 300

    hub_txt = (tmp_path / "series" / "index.html").read_text(encoding="utf-8")
    hub_art = re.search(r'<article class="report-article[^"]*"[^>]*>([\s\S]*?)</article>', hub_txt)
    assert hub_art is not None
    assert len(re.findall(r"[\w'-]+", re.sub(r"<[^>]+>", " ", hub_art.group(1)))) >= 300

    # Every index article keeps its canonical dated URL and is linked from a series hub
    for index_post in sorted((root / "_posts").glob("*index*.md")):
        if index_post.name == "index.md":
            continue
        assert f"/{index_post.stem}/" in combined_series_html


def test_media_kit_renders_profile_facts_and_verified_assets(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    assert (
        brs.build_all(
            data_dir=root / "_data",
            posts_dir=root / "_posts",
            public_dir=tmp_path,
            shell_path=shell_path,
        )
        == 0
    )
    media_kit = tmp_path / "media-kit" / "index.html"
    assert media_kit.is_file()
    html_text = media_kit.read_text(encoding="utf-8")

    assert "Sebastien Rousseau" in html_text
    assert "Senior Product Manager, Wholesale Payments &amp; API" in html_text
    assert "0009-0005-1434-284X" in html_text
    assert 'href="/contact/"' in html_text
    assert "Delivered" not in html_text

    assert all(asset in html_text for asset in brs.MEDIA_KIT_LOCAL_ASSETS)


def test_media_kit_local_assets_exist_in_public_tree() -> None:
    real_public = Path(__file__).resolve().parents[2] / "public"
    assert real_public.is_dir()
    missing = [a for a in brs.MEDIA_KIT_LOCAL_ASSETS if not (real_public / a.lstrip("/")).is_file()]
    assert missing == []


def test_research_series_missing_shell_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert brs.build_all(public_dir=tmp_path, shell_path=tmp_path / "missing.html") == 1
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "shell.html"
    shell_path.write_text(SHELL, encoding="utf-8")
    monkeypatch.setattr(brs, "DATA_DIR", root / "_data")
    monkeypatch.setattr(brs, "POSTS_DIR", root / "_posts")
    monkeypatch.setattr(brs, "PUBLIC", tmp_path)
    monkeypatch.setattr(brs, "SHELL_SRC", shell_path)
    assert brs.main() == 0
