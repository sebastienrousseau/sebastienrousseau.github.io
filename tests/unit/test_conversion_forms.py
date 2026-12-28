# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for duplicate footer newsletter removal and conversion-form gate."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "tests" / "validation"))

import test_conversion_forms as tcf
from postbuild_lib.html_passes import strip_duplicate_footer_newsletter

_CTA_FOOTER = '<footer><a href="/contact/">Contact</a><a href="/iso20022-mcp/">MCP</a></footer>'


def test_strip_duplicate_footer_newsletter_drops_footer_form_only() -> None:
    html = (
        '<main><form class="ap-form" method="post">'
        '<input type="email" name="email"></form></main>'
        '<footer><form class="ap-newsletter" method="post">'
        '<input id="ap-newsletter-email" type="email"></form><p>copy</p></footer>'
    )
    cleaned = strip_duplicate_footer_newsletter(html)
    assert 'class="ap-form"' in cleaned
    assert 'class="ap-newsletter"' not in cleaned
    assert "<p>copy</p>" in cleaned


def test_strip_duplicate_footer_newsletter_keeps_footer_when_main_has_no_email() -> None:
    html = (
        "<main><p>Article body</p></main>"
        '<footer><form class="ap-newsletter" method="post">'
        '<input id="ap-newsletter-email" type="email"></form></footer>'
    )
    assert strip_duplicate_footer_newsletter(html) == html


def test_conversion_forms_audit_catches_get_duplicate_and_redundant_footer(tmp_path: Path) -> None:
    assert tcf.audit_html("stub.html", '<meta http-equiv="refresh" content="0;url=/">') == []
    bad = (
        '<main><form class="ap-newsletter" action="/contact/" method="get">'
        '<input id="ap-newsletter-email" type="email"></form></main>'
        '<footer><form class="ap-newsletter" method="post">'
        '<input id="ap-newsletter-email" type="email"></form></footer>'
    )
    defects = tcf.audit_html("bad/index.html", bad)
    assert len(defects) == 6
    assert any("human CTA" in d for d in defects)
    assert any("developer CTA" in d for d in defects)

    assert tcf.audit_html("nofoot/index.html", "<main><p>hi</p></main>") == [
        "nofoot/index.html: missing site <footer>"
    ]
    assert tcf.audit_html("404.html", "<main><p>Not found</p></main>") == []
    assert tcf.audit_html("labs/demo/index.html", "<main><p>Demo</p></main>") == []

    good = (
        "<main><article><footer><p>card</p></footer></article>"
        '<form class="mcp-cp-form" method="post">'
        '<input id="mcp-cp-email" type="email"></form>'
        '<form class="ap-newsletter" method="post">'
        '<input id="ap-newsletter-email" type="email"></form></main>' + _CTA_FOOTER
    )
    assert tcf.audit_html("ok/index.html", good) == []

    (tmp_path / "index.html").write_text(good, encoding="utf-8")
    assert tcf.main(tmp_path) == 0
    (tmp_path / "bad.html").write_text(bad, encoding="utf-8")
    assert tcf.main(tmp_path) == 1
    assert tcf.audit_tree(tmp_path / "missing") != []
