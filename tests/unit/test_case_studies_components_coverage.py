# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for the case-study component and stage renderers that the
page-level tests do not reach: the empty-input contract (absent data renders
nothing), link ordering, localised URLs and the contact-slug fallback."""

from __future__ import annotations

from pathlib import Path

import case_studies_components as csc
import case_studies_render as csr
import pytest

LBL = {
    "Home": "Home",
    "Case studies": "Case studies",
    "More case studies": "More case studies",
    "Related articles": "Related articles",
    "Verifiable links": "Verifiable links",
    "Role": "Role",
    "Period": "Period",
    "Status": "Status",
    "Sector": "Sector",
    "eyebrow": "Case study",
    "eyebrow_plural": "Case studies",
    "deck": "Evidence, not claims.",
}

STUDIES = [
    {"slug": "alpha", "title": "Alpha", "banner": "https://cdn/a.png", "category_slug": "ai"},
    {"slug": "beta", "title": "Beta <b>", "kicker": "Payments"},
]


# --- case_studies_components ------------------------------------------------


def test_more_case_studies_lists_others_with_media_only_when_bannered() -> None:
    out = csc._render_more_case_studies(STUDIES[1], STUDIES, LBL, "fr", "etudes")
    assert "<h2>More case studies</h2>" in out
    assert 'href="/fr/etudes/alpha/"' in out
    assert 'src="https://cdn/a.png"' in out
    assert 'data-category="ai"' in out
    assert "/fr/etudes/beta/" not in out  # the current study is excluded


def test_more_case_studies_renders_nothing_without_others() -> None:
    assert csc._render_more_case_studies(STUDIES[0], STUDIES[:1], LBL, "en", "") == ""


def test_meta_bar_lists_only_present_fields() -> None:
    out = csc._render_meta_bar({"role": "Lead", "sector": "Banking & co"}, LBL)
    assert "<li><strong>Role</strong> Lead</li>" in out
    assert "<li><strong>Sector</strong> Banking &amp; co</li>" in out
    assert "Period" not in out
    assert csc._render_meta_bar({}, LBL) == ""


def test_contact_slug_falls_back_and_caches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(csc, "ROOT", tmp_path)
    monkeypatch.setattr(csc, "_CONTACT_SLUG_CACHE", {})
    assert csc._contact_slug("zz") == "contact"  # missing file: OSError

    bad = tmp_path / "_data" / "i18n" / "yy"
    bad.mkdir(parents=True)
    (bad / "slugs.json").write_text("{not json", encoding="utf-8")
    assert csc._contact_slug("yy") == "contact"  # bad JSON: ValueError
    assert csc._CONTACT_SLUG_CACHE == {"zz": "contact", "yy": "contact"}


def test_side_links_orders_known_keys_then_extras() -> None:
    assert csc._render_side_links({}, LBL) == ""
    out = csc._render_side_links({"zenodo": "https://z/1", "repo": "https://gh/x"}, LBL)
    assert out.index("GitHub repository") < out.index(">zenodo<")
    assert 'href="https://z/1"' in out


def test_inline_renderers_render_nothing_when_empty() -> None:
    assert csc._render_inline_outcomes([]) == ""
    assert csc._render_inline_pull_quote('  "" ') == ""
    assert csc._render_inline_rigour([], LBL) == ""
    assert csc._render_inline_validation([]) == ""
    assert csc._render_inline_related_articles([], LBL, "en", {}) == ""


def test_inline_pull_quote_strips_quotes_and_escapes() -> None:
    out = csc._render_inline_pull_quote("“Fast & safe”")
    assert "<p>Fast &amp; safe</p>" in out
    assert out.startswith('<aside class="cs-pull-inline">')


def test_prose_body_for_unknown_field_renders_nothing() -> None:
    assert csc._prose_body_for({"other": "x"}, LBL, "en", {}, "other") == ""


# --- case_studies_render ----------------------------------------------------


def test_related_articles_stage_localises_hrefs() -> None:
    assert csr._render_related_articles_stage([], LBL, "en", {}) == ""
    out = csr._render_related_articles_stage(
        ["2026-01-02-quantum-safe-rails"], LBL, "de", {"2026-01-02-quantum-safe-rails": "qs"}
    )
    assert 'href="/de/qs/"' in out
    assert ">Quantum safe rails<" in out
    assert "RELATED ARTICLES" in out


def test_more_studies_stage_renders_nothing_without_others() -> None:
    assert csr._render_more_studies_stage(STUDIES[0], STUDIES[:1], LBL, "en", "") == ""


def test_index_body_without_studies_renders_hero_only() -> None:
    out = csr._render_index_body([], LBL, "fr", "etudes")
    assert "<h1>Case studies</h1>" in out  # locale keeps its translated H1
    assert '<p class="cs-deck">Evidence, not claims.</p>' in out
    assert out.endswith("</div></section></div>")
    en = csr._render_index_body([], LBL, "en", "")
    assert "AI Banking &amp; ISO 20022 Payment Case Studies" in en
