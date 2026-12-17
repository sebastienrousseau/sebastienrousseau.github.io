# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""validate_jsonld: sitemap, news-sitemap and CLI branches on small fixtures.

Everything runs against XML and HTML written to ``tmp_path``, never against
the built ``public/`` tree.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

import validate_jsonld as vj

SM = vj._SITEMAP_NS
NEWS = vj._NEWS_NS


def _sitemap(tmp_path: Path, urls: str) -> Path:
    p = tmp_path / "sitemap.xml"
    p.write_text(
        f'<?xml version="1.0"?><urlset xmlns="{SM}" xmlns:news="{NEWS}">{urls}</urlset>',
        encoding="utf-8",
    )
    return p


def _news(title: str = "T", date: str = "2026-01-01", keywords: str | None = None) -> str:
    kw = f"<news:keywords>{keywords}</news:keywords>" if keywords is not None else ""
    return (
        "<news:news><news:publication><news:name>N</news:name>"
        "<news:language>en</news:language></news:publication>"
        f"<news:publication_date>{date}</news:publication_date>"
        f"<news:title>{title}</news:title>{kw}</news:news>"
    )


def test_sitemap_optional_fields_and_duplicates(tmp_path) -> None:
    urls = (
        "<url><loc>https://example.org/a/</loc><lastmod>yesterday</lastmod>"
        "<priority>high</priority></url>"
        "<url><loc>https://example.org/a/</loc><priority>0.5</priority></url>"
        "<url><loc> </loc></url>"
    )
    errors, warnings = vj.validate_feed(_sitemap(tmp_path, urls))
    assert errors == ["sitemap: url[2] missing <loc>"]
    assert "sitemap: url[0] <lastmod> not ISO 8601: 'yesterday'" in warnings
    assert "sitemap: url[0] <priority> not numeric: 'high'" in warnings
    assert "sitemap: url[1] duplicate <loc> (also at url[0])" in warnings


def test_news_sitemap_checks_every_url(tmp_path) -> None:
    eleven = ",".join(f"k{i}" for i in range(11))
    urls = (
        f"<url><loc>https://example.org/a/</loc>{_news(date='May 1st', keywords=eleven)}</url>"
        f"<url><loc>https://example.org/b/</loc>{_news(keywords='a, b')}</url>"
        f"<url><loc>https://example.org/c/</loc>{_news(keywords='')}</url>"
        "<url><loc>https://example.org/d/</loc></url>"
        "<url><loc>https://example.org/e/</loc><news:news><news:title>T</news:title>"
        "<news:publication><news:name>N</news:name><news:language>en</news:language>"
        "</news:publication></news:news></url>"
    )
    errors, warnings = vj.validate_feed(_sitemap(tmp_path, urls))
    assert errors == [
        "news-sitemap: url[3] missing <news:news>",
        "news-sitemap: url[4] missing <news:publication_date>",
    ]
    assert "news-sitemap: url[0] <news:publication_date> not ISO 8601: 'May 1st'" in warnings
    assert any("url[0] <news:keywords> has 11 items" in w for w in warnings)
    assert not any("url[1]" in w or "url[2]" in w for w in warnings)


def test_sitemap_over_limits_errors(tmp_path) -> None:
    root = ET.Element(f"{{{SM}}}urlset")
    for i in range(50001):
        url = ET.SubElement(root, f"{{{SM}}}url")
        ET.SubElement(url, f"{{{SM}}}loc").text = f"https://example.org/{i}/"
    huge = SimpleNamespace(stat=lambda: SimpleNamespace(st_size=50 * 1024 * 1024 + 1))
    errors: list[str] = []
    vj._validate_sitemap(root, huge, errors, [])
    assert errors == [
        "sitemap: 50001 URLs exceeds Google's 50,000 limit",
        "sitemap: file size exceeds 50MB limit",
    ]


def test_unknown_feed_root_is_skipped_with_warning(tmp_path) -> None:
    p = tmp_path / "other.xml"
    p.write_text("<opml><body/></opml>", encoding="utf-8")
    assert vj.validate_feed(p) == (
        [],
        ["unknown root element <opml>; skipped feed-specific checks"],
    )


def test_report_prints_warnings(capsys) -> None:
    vj._report("a/index.html", ["bad"], ["meh"])
    assert capsys.readouterr().out == "ERROR  a/index.html: bad\nWARN   a/index.html: meh\n"


def test_main_missing_base_dir(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["validate_jsonld.py", "--base-dir", str(tmp_path / "nope")])
    assert vj.main() == 2
    assert "not found" in capsys.readouterr().err


def test_main_clean_fixture_tree_passes(monkeypatch, tmp_path, capsys) -> None:
    base = tmp_path / "site"
    base.mkdir()
    (base / "x.html").write_text("<p>x</p>", encoding="utf-8")
    _sitemap(base, "<url><loc>https://example.org/a/</loc></url>")
    monkeypatch.setattr(vj, "validate_page", lambda path: ([], []))
    monkeypatch.setattr(sys, "argv", ["validate_jsonld.py", "--base-dir", str(base), "-j", "1"])
    assert vj.main() == 0
    out = capsys.readouterr().out
    assert "1 HTML pages, 0 with structured-data errors" in out
    assert "1 XML feeds, 0 with errors" in out


def test_page_without_jsonld_has_only_markup_checks(tmp_path) -> None:
    raw = (
        '<html><body><!-- <script type="application/ld+json">{}</script> --><p>x</p></body></html>'
    )
    p = tmp_path / "plain.html"
    p.write_text(raw, encoding="utf-8")
    expected = vj.validate_meta_csp(raw) + vj.validate_article_furniture(raw)
    assert vj.validate_page(p) == (expected, [])


def test_atom_entry_link_is_checked_for_taint_and_scheme(tmp_path) -> None:
    p = tmp_path / "atom.xml"
    p.write_text(
        f'<feed xmlns="{vj._ATOM_NS}"><entry><id>urn:x:1</id>'
        '<link href="http://localhost:4000/a/"/></entry></feed>',
        encoding="utf-8",
    )
    errors, warnings = vj.validate_feed(p)
    assert any("entry[0] <link>[0] href contains dev artefact" in e for e in errors)
    assert any("entry[0] <link>[0] href uses http://" in w for w in warnings)


def _index(tmp_path: Path, entries: str) -> Path:
    p = tmp_path / "sitemap.xml"
    p.write_text(f'<?xml version="1.0"?><sitemapindex xmlns="{SM}">{entries}</sitemapindex>')
    return p


def test_sitemap_index_clean(tmp_path) -> None:
    p = _index(
        tmp_path,
        "<sitemap><loc>https://example.org/sitemaps/en-pages.xml</loc>"
        "<lastmod>2026-12-09</lastmod></sitemap>"
        "<sitemap><loc>https://example.org/news-sitemap.xml</loc></sitemap>",
    )
    assert vj.validate_feed(p) == ([], [])


def test_sitemap_index_problems(tmp_path) -> None:
    errors, _ = vj.validate_feed(_index(tmp_path, ""))
    assert errors == ["sitemapindex: no <sitemap> entries"]
    p = _index(
        tmp_path,
        "<sitemap><loc>/sitemaps/en-pages.xml</loc><lastmod>yesterday</lastmod></sitemap>",
    )
    errors, warnings = vj.validate_feed(p)
    assert errors == [
        "sitemapindex: sitemap[0] <loc> is not an absolute URL: '/sitemaps/en-pages.xml'"
    ]
    assert warnings == ["sitemapindex: sitemap[0] <lastmod> not ISO 8601: 'yesterday'"]


def test_sitemap_index_entry_limit(tmp_path, monkeypatch) -> None:
    entry = ET.Element(f"{{{SM}}}sitemap")
    ET.SubElement(entry, f"{{{SM}}}loc").text = "https://example.org/s.xml"
    root = SimpleNamespace(findall=lambda _tag: [entry] * 50001)
    errors: list[str] = []
    vj._validate_sitemap_index(root, tmp_path, errors, [])
    assert errors == ["sitemapindex: 50001 entries exceeds Google's 50,000 limit"]


def test_main_validates_the_index_children(monkeypatch, tmp_path, capsys) -> None:
    base = tmp_path / "site"
    (base / "sitemaps").mkdir(parents=True)
    _index(base, "<sitemap><loc>https://example.org/sitemaps/en-pages.xml</loc></sitemap>")
    (base / "sitemaps" / "en-pages.xml").write_text(
        f'<urlset xmlns="{SM}"><url><loc>/relative/</loc></url></urlset>', encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["validate_jsonld.py", "--base-dir", str(base), "-j", "1"])
    assert vj.main() == 1
    out = capsys.readouterr().out
    assert "ERROR  sitemaps/en-pages.xml: sitemap: url[0] <loc> is not an absolute URL" in out
    assert "2 XML feeds, 1 with errors" in out
