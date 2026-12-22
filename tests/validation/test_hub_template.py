#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Validation gate: flagship pillar hubs conform to the WP-G1 authority template."""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"

PILLAR_SLUGS: tuple[str, ...] = (
    "iso-20022-payments",
    "post-quantum-cryptography",
    "ai-governance-regulation",
    "rust-open-source",
)

_TAG_RE = re.compile(r"<[^>]+>")
_SUMMARY_RE = re.compile(
    r'<p\b[^>]*\bclass="[^"]*\bpillar-answer-summary\b[^"]*"[^>]*>([\s\S]*?)</p>',
    re.IGNORECASE,
)
_KEY_DATES_RE = re.compile(
    r'<table\b[^>]*\bclass="[^"]*\bpillar-key-dates\b[^"]*"[^>]*>([\s\S]*?)</table>',
    re.IGNORECASE,
)
_EXPLAINER_RE = re.compile(
    r'<section\b[^>]*\bclass="[^"]*\bpillar-explainer\b[^"]*"[^>]*>([\s\S]*?)</section>',
    re.IGNORECASE,
)
_FAQ_RE = re.compile(
    r'<section\b[^>]*\bclass="[^"]*\bpillar-faq\b[^"]*"[^>]*>([\s\S]*?)</section>',
    re.IGNORECASE,
)
_SOURCES_RE = re.compile(
    r'<section\b[^>]*\bclass="[^"]*\bpillar-sources\b[^"]*"[^>]*>([\s\S]*?)</section>',
    re.IGNORECASE,
)
_UPDATED_RE = re.compile(
    r'<p\b[^>]*\bclass="[^"]*\bpillar-updated\b[^"]*"[^>]*>[\s\S]*?<time\b[^>]*datetime="\d{4}-\d{2}-\d{2}"',
    re.IGNORECASE,
)
_FORM_POST_RE = re.compile(
    r'<form\b[^>]*\bclass="[^"]*\bpillar-newsletter\b[^"]*"[^>]*>',
    re.IGNORECASE,
)
_LDJSON_RE = re.compile(
    r'<script\b[^>]*type="application/ld\+json"[^>]*>([\s\S]*?)</script>',
    re.IGNORECASE,
)


def _plain_words(fragment: str) -> list[str]:
    text = unescape(_TAG_RE.sub(" ", fragment))
    return [w for w in text.split() if w]


def _has_faqpage_jsonld(page_html: str) -> bool:
    for block in _LDJSON_RE.findall(page_html):
        try:
            raw = json.dumps(json.loads(block))
        except ValueError:
            raw = block
        if '"FAQPage"' in raw:
            return True
    return False


def _check_summary_and_dates(page_html: str) -> list[str]:
    defects: list[str] = []
    if len(re.findall(r"<h1\b", page_html, flags=re.IGNORECASE)) != 1:
        defects.append("expected exactly one <h1>")
    m_sum = _SUMMARY_RE.search(page_html)
    if not m_sum:
        defects.append("missing .pillar-answer-summary")
    else:
        wc = len(_plain_words(m_sum.group(1)))
        if not (40 <= wc <= 60):
            defects.append(f"answer-first summary has {wc} words (expected 40..60)")
    m_dates = _KEY_DATES_RE.search(page_html)
    if not m_dates:
        defects.append("missing table.pillar-key-dates")
    elif 'href="https://' not in m_dates.group(1):
        defects.append("key-dates table lacks primary https:// source links")
    return defects


def _check_explainers_and_faq(page_html: str) -> list[str]:
    defects: list[str] = []
    explainers = _EXPLAINER_RE.findall(page_html)
    if not explainers or not any("<h2" in block.lower() for block in explainers):
        defects.append("missing .pillar-explainer section with <h2>")
    m_faq = _FAQ_RE.search(page_html)
    faq_body = m_faq.group(1).lower() if m_faq else ""
    if not faq_body or ("<dl" not in faq_body and "<details" not in faq_body):
        defects.append("missing visible .pillar-faq with <dl> or <details>")
    if _has_faqpage_jsonld(page_html):
        defects.append("pillar hub must NOT emit FAQPage JSON-LD markup")
    return defects


def _check_cluster_sources_and_cta(page_html: str) -> list[str]:
    defects: list[str] = []
    if 'class="newsroom-card"' not in page_html:
        defects.append("missing auto-generated cluster article cards")
    m_src = _SOURCES_RE.search(page_html)
    if not m_src or 'href="https://' not in m_src.group(1):
        defects.append("missing .pillar-sources with primary https:// links")
    if not _UPDATED_RE.search(page_html):
        defects.append("missing visible .pillar-updated <time datetime='YYYY-MM-DD'>")
    m_form = _FORM_POST_RE.search(page_html)
    tag = m_form.group(0).lower() if m_form else ""
    if not tag:
        defects.append("missing .pillar-newsletter form")
    elif 'method="post"' not in tag or "https://formspree.io/f/" not in tag:
        defects.append("pillar newsletter form must POST to Formspree")
    return defects


def hub_defects(page_html: str) -> list[str]:
    """Return all template defects found in a rendered pillar-hub HTML document."""
    return (
        _check_summary_and_dates(page_html)
        + _check_explainers_and_faq(page_html)
        + _check_cluster_sources_and_cta(page_html)
    )


def main(public: Path = PUBLIC) -> int:
    if not public.is_dir():
        print(f"test_hub_template: missing directory {public}", file=sys.stderr)
        return 1
    problems: list[str] = []
    for slug in PILLAR_SLUGS:
        page = public / "topics" / slug / "index.html"
        if not page.is_file():
            problems.append(f"/topics/{slug}/: page missing")
            continue
        problems.extend(
            f"/topics/{slug}/: {defect}" for defect in hub_defects(page.read_text(encoding="utf-8"))
        )
    if problems:
        print(f"test_hub_template: {len(problems)} defect(s):", file=sys.stderr)
        for item in problems:
            print(f"  {item}", file=sys.stderr)
        return 1
    print(f"ok: {len(PILLAR_SLUGS)} pillar hubs satisfy WP-G1 template")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
