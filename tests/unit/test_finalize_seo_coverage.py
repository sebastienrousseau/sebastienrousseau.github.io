# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""finalize_seo.main: the last SEO pass, run against a tiny synthetic tree.

English is the only indexed locale (``_data/seo/locale-indexing.json``), so
a French page must come out noindexed, lose its hreflang cluster and drop
out of the sitemap, while the English home page stays indexable.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import finalize_seo

SITE = "https://sebastienrousseau.com"


def _page(lang: str, title: str, canonical: str) -> str:
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f"<title>{title}</title>"
        f'<meta name="description" content="{title} description text">'
        '<meta name="keywords" content="blockchain technology">'
        f'<link rel="canonical" href="{canonical}">'
        f'<link rel="alternate" hreflang="en" href="{SITE}/">'
        f'<link rel="alternate" hreflang="de" href="{SITE}/de/">'
        f"</head><body><main><h1>{title}</h1></main></body></html>"
    )


def _tree(tmp_path: Path) -> Path:
    public = tmp_path / "public"
    (public / "de").mkdir(parents=True)
    (public / "index.html").write_text(_page("en", "Home", f"{SITE}/"), encoding="utf-8")
    (public / "de" / "index.html").write_text(
        _page("de", "Startseite", f"{SITE}/de/"), encoding="utf-8"
    )
    (public / "de" / "news-sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
    (public / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"<url><loc>{SITE}/</loc></url>\n"
        f"<url><loc>{SITE}/de/</loc></url>\n"
        "</urlset>\n",
        encoding="utf-8",
    )
    return public


def test_main_refuses_an_unbuilt_tree(tmp_path: Path, capsys) -> None:
    assert finalize_seo.main(tmp_path / "public") == 1
    assert "public/ not built" in capsys.readouterr().err


def test_entries_reports_locale_and_indexability(tmp_path: Path) -> None:
    public = _tree(tmp_path)
    entries = finalize_seo._entries(public)
    by_rel = {rel: (locale, indexable) for _page, rel, locale, indexable in entries}
    assert by_rel["index.html"] == ("en", True)
    assert by_rel["de/index.html"][0] == "de"


def test_main_noindexes_the_unindexed_locale(tmp_path: Path, monkeypatch, capsys) -> None:
    public = _tree(tmp_path)
    # build_comprehensive_lastmod_index reads _posts/ relative to the CWD.
    monkeypatch.chdir(tmp_path)
    assert finalize_seo.main(public) == 0
    out = capsys.readouterr().out
    assert out.startswith("finalize_seo: 1 page(s) set noindex")

    de = (public / "de" / "index.html").read_text(encoding="utf-8")
    assert "noindex" in de
    assert "hreflang" not in de
    en = (public / "index.html").read_text(encoding="utf-8")
    assert "noindex" not in en
    assert 'name="keywords"' not in en
    assert 'name="keywords"' not in de
    assert "meta keywords removed from 2 page(s)" in out
    index = (public / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{SITE}/sitemaps/en-pages.xml</loc>" in index
    assert "de-pages" not in index
    assert not (public / "sitemaps" / "de-pages.xml").exists()
    assert not (public / "de" / "news-sitemap.xml").exists()
    sitemap = (public / "sitemaps" / "en-pages.xml").read_text(encoding="utf-8")
    assert f"<loc>{SITE}/</loc>" in sitemap
    assert f"{SITE}/de/" not in sitemap
    assert out.rstrip().endswith("1 child sitemap(s) in the sitemap index")

    # Idempotent: a second run sets nothing new and rewrites the same index.
    assert finalize_seo.main(public) == 0
    assert capsys.readouterr().out.startswith("finalize_seo: 0 page(s) set noindex")
    assert (public / "sitemap.xml").read_text(encoding="utf-8") == index
    assert (public / "sitemaps" / "en-pages.xml").read_text(encoding="utf-8") == sitemap
