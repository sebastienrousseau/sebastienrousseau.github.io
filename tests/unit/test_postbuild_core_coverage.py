# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""postbuild, postbuild_assets, postbuild_transforms: counter bumps the
real build tree never triggers, the CSP-layout failure modes, the CNAME
normaliser report and the duplicate-asset sweep."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import postbuild as pb
import postbuild_assets as _pa
import postbuild_transforms as _pt
import pytest

SITE = "https://sebastienrousseau.com"


@pytest.fixture
def fake_public(tmp_path: Path, monkeypatch) -> Path:
    """A tmp public/ tree every postbuild module resolves PUBLIC to."""
    pub = tmp_path / "public"
    pub.mkdir()
    import postbuild_lib.article_furniture as af
    import postbuild_lib.navigation as navigation
    import postbuild_lib.schemas as schemas
    import postbuild_lib.seo as seo

    for mod in (pb, _pa, _pt, af, navigation, schemas, seo):
        monkeypatch.setattr(mod, "PUBLIC", pub)
    return pub


def _page(title: str = "Test") -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="UTF-8">'
        f"<title>{title}</title>"
        f'<meta name="description" content="{title}">'
        f'<link rel="canonical" href="{SITE}/{title}/">'
        '<link rel="stylesheet" href="/_csp/b.css">'
        '<meta http-equiv="Content-Security-Policy" content="'
        "default-src 'self'; base-uri 'self'; object-src 'none'; "
        "script-src 'self' 'inline-speculation-rules';"
        '">'
        f"</head><body><main><h1>{title}</h1><p>Body.</p></main></body></html>"
    )


# --- postbuild.py --------------------------------------------------------------


def _marking(tag: str):
    def _inject(*args):
        html = next(a for a in args if isinstance(a, str))
        return html.replace("</body>", f"<!--{tag}--></body>", 1)

    return _inject


def test_schema_subtype_pass_counts_a_news_article(monkeypatch) -> None:
    monkeypatch.setattr(pb, "inject_tech_article", lambda page, html: html)
    monkeypatch.setattr(pb, "inject_news_article", _marking("news"))
    monkeypatch.setattr(pb, "inject_dataset", lambda page, html: html)
    monkeypatch.setattr(pb, "inject_software_source_code", lambda page, html: html)
    ctr = pb._PostbuildCounters()
    out = pb._apply_schema_subtype_passes("<body></body>", Path("x/index.html"), ctr)
    assert out == "<body><!--news--></body>"
    assert ctr.newsarticle_patched == 1
    assert ctr.techarticle_patched == ctr.dataset_patched == 0


def test_schema_subtype_pass_counts_a_dataset(monkeypatch) -> None:
    monkeypatch.setattr(pb, "inject_tech_article", lambda page, html: html)
    monkeypatch.setattr(pb, "inject_news_article", lambda page, html: html)
    monkeypatch.setattr(pb, "inject_dataset", _marking("dataset"))
    monkeypatch.setattr(pb, "inject_software_source_code", lambda page, html: html)
    ctr = pb._PostbuildCounters()
    out = pb._apply_schema_subtype_passes("<body></body>", Path("x/index.html"), ctr)
    assert out == "<body><!--dataset--></body>"
    assert ctr.dataset_patched == 1
    assert ctr.techarticle_patched == ctr.newsarticle_patched == 0


def test_internal_link_pass_counts_a_contextual_link(monkeypatch) -> None:
    monkeypatch.setattr(pb, "canonicalise_absolute_self_links", lambda html: html)

    def contextual(page, html, corpus, taxonomy, *, patterns):
        return html.replace("</body>", "<!--ctx--></body>", 1)

    monkeypatch.setattr(pb, "inject_contextual_links", contextual)
    monkeypatch.setattr(pb, "inject_related_cluster", lambda page, html, corpus: html)
    monkeypatch.setattr(pb, "inject_pillar_hub_link", lambda html: html)
    ctx = SimpleNamespace(
        counters=pb._PostbuildCounters(), corpus=None, taxonomy=None, alias_patterns=None
    )
    out = pb._apply_internal_link_passes("<body></body>", Path("x/index.html"), ctx)
    assert out == "<body><!--ctx--></body>"
    assert ctx.counters.contextual_links_added == 1
    assert ctx.counters.self_links_canonicalised == ctx.counters.cluster_blocks_added == 0


def test_final_schema_pass_counts_faq(monkeypatch) -> None:
    monkeypatch.setattr(pb, "inject_faq_schema", _marking("faq"))
    monkeypatch.setattr(pb, "align_article_identity", lambda html: html)
    ctr = pb._PostbuildCounters()
    out = pb._apply_final_schema_passes("<body></body>", Path("x/index.html"), ctr)
    assert out == "<body><!--faq--></body>"
    assert ctr.faq_schema_patched == 1
    assert ctr.article_identity_aligned == 0


def test_process_page_counts_switcher_beacon_and_asset_dedupe(
    fake_public: Path, monkeypatch
) -> None:
    page = fake_public / "a" / "index.html"
    page.parent.mkdir()
    page.write_text(_page("a"), encoding="utf-8")
    ctx = pb._PostbuildContext([page])
    ctx.analytics_token = "0123456789abcdef" * 2  # a fake 32-hex beacon id
    ctx.asset_dupes = {"/_csp/b.css": "/_csp/a.css"}
    monkeypatch.setattr(
        pb, "inject_lang_switcher", lambda html, *_: html.replace("<main>", "<main><!--ls-->", 1)
    )

    pb._process_page(page, ctx)

    assert ctx.counters.langswitch_patched == 1
    assert ctx.counters.analytics_injected == 1
    assert ctx.counters.asset_dupes_rewritten == 1
    out = page.read_text(encoding="utf-8")
    assert "<!--ls-->" in out
    assert "static.cloudflareinsights.com/beacon.min.js" in out
    assert "/_csp/a.css" in out
    assert "/_csp/b.css" not in out


def test_process_page_normalises_a_weak_listing_policy(fake_public: Path) -> None:
    """ssg's own listing pages ship style-src 'unsafe-inline'; the page pass
    swaps in the site policy and counts it."""
    page = fake_public / "tags" / "index.html"
    page.parent.mkdir()
    strict = "script-src 'self' 'inline-speculation-rules';"
    weak = _page("tags").replace(strict, strict + " style-src 'self' 'unsafe-inline';")
    assert weak != _page("tags")
    page.write_text(weak, encoding="utf-8")
    ctx = pb._PostbuildContext([page])

    pb._process_page(page, ctx)

    assert ctx.counters.csp_normalised == 1
    assert "'unsafe-inline'" not in page.read_text(encoding="utf-8")


def test_sweep_duplicate_assets_removes_dupes(fake_public: Path, capsys) -> None:
    csp = fake_public / "_csp"
    csp.mkdir()
    (csp / "a.css").write_text("x", encoding="utf-8")
    (csp / "b.css").write_text("x", encoding="utf-8")
    ctx = SimpleNamespace(asset_dupes={"/_csp/b.css": "/_csp/a.css"})

    pb._sweep_duplicate_assets(ctx, had_failures=True)
    assert (csp / "b.css").exists()

    pb._sweep_duplicate_assets(ctx, had_failures=False)
    assert not (csp / "b.css").exists()
    assert (csp / "a.css").exists()
    assert "1 byte-identical /_csp/ asset(s) removed" in capsys.readouterr().out


def test_finalize_build_reports_cname_normalisation(fake_public: Path, capsys) -> None:
    (fake_public / "index.html").write_text(_page("home"), encoding="utf-8")
    (fake_public / "sitemap.xml").write_text(
        '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{SITE}/</loc></url></urlset>",
        encoding="utf-8",
    )
    (fake_public / "CNAME").write_text("sebastienrousseau.com 300 IN CNAME x.\n")

    result = pb._finalize_build()

    assert isinstance(result, tuple)
    assert "CNAME              : normalised to bare hostname" in capsys.readouterr().out
    assert (fake_public / "CNAME").read_text() == "sebastienrousseau.com\n"


# --- postbuild_assets.py -------------------------------------------------------


def test_snap_to_variant_caps_at_the_largest_width() -> None:
    assert _pa._snap_to_variant(100) == _pa._VARIANT_WIDTHS[0]
    assert _pa._snap_to_variant(10_000) == _pa._VARIANT_WIDTHS[-1]


def test_canonical_csp_requires_a_meta(tmp_path: Path, monkeypatch) -> None:
    layout = tmp_path / "report.html"
    layout.write_text("<html><head></head></html>", encoding="utf-8")
    monkeypatch.setattr(_pa, "_LAYOUT_WITH_CSP", layout)
    with pytest.raises(RuntimeError, match="no CSP meta"):
        _pa.canonical_csp()


def test_canonical_csp_requires_a_content_attribute(tmp_path: Path, monkeypatch) -> None:
    layout = tmp_path / "report.html"
    layout.write_text(
        '<html><head><meta http-equiv="Content-Security-Policy"></head></html>',
        encoding="utf-8",
    )
    monkeypatch.setattr(_pa, "_LAYOUT_WITH_CSP", layout)
    with pytest.raises(RuntimeError, match="has no content attribute"):
        _pa.canonical_csp()


def test_merge_script_hashes_without_hashes_is_identity() -> None:
    policy = "default-src 'self'; script-src 'self'"
    assert _pa._merge_script_hashes(policy, []) == policy


# --- postbuild_transforms.py ---------------------------------------------------


def test_persisted_transform_with_unparseable_width_falls_back_to_1200() -> None:
    # int() refuses digit strings past sys.get_int_max_str_digits (4300).
    url = f"{_pa._CDN_HOST}/api/transform?url=/stocks/images/x.webp&w={'9' * 5000}"
    out, n = _pt.rewrite_persisted_transforms(f'<img src="{url}">')
    assert n == 1
    assert out == f'<img src="{_pa._build_cdn_transform_url("/stocks/images/x.webp", 1200, 80)}">'


def test_parse_lastmod_date_keeps_iso_dates() -> None:
    assert _pt._parse_lastmod_date("2026-01-02") == "2026-01-02"
    assert _pt._parse_lastmod_date("Jan 02, 2026") == "2026-01-02"
    # Unrecognised input is passed through rather than guessed at.
    assert _pt._parse_lastmod_date("someday") == "someday"


def test_lastmod_index_is_empty_without_posts(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert _pt.build_comprehensive_lastmod_index() == {}
