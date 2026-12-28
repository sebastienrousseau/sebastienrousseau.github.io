#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Validation gate for C12 conversion form and CTA hygiene across built HTML.

Asserts on every non-redirect HTML page in ``public/``:
1. No ``<form>`` containing an ``<input type="email">`` submits by GET or
   omits ``method``.
2. At most one ``.ap-newsletter`` form appears per page, and the site
   ``<footer>`` never adds an ``.ap-newsletter`` when ``<main>`` already
   contains an email form.
3. No duplicate ``id`` appears across ``<input type="email">`` elements.
4. Every non-redirect page outside ``labs/`` and error pages ends with a
   site ``<footer>`` carrying both a human CTA (contact link) and a
   developer CTA (GitHub, MCP suite, projects, or build manifest link).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"

_FORM_RE = re.compile(r"<form\b([^>]*)>(.*?)</form>", re.DOTALL | re.IGNORECASE)
_GET_RE = re.compile(r"""\bmethod\s*=\s*["']?get\b""", re.IGNORECASE)
_EMAIL_RE = re.compile(r"""<input\b[^>]*\btype\s*=\s*["']?email\b[^>]*>""", re.IGNORECASE)
_ID_RE = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
_NEWSLETTER_CLASS_RE = re.compile(r"""\bclass\s*=\s*["'][^"']*\bap-newsletter\b""", re.IGNORECASE)
_MAIN_RE = re.compile(r"<main\b[^>]*>[\s\S]*?</main>", re.IGNORECASE)
_FOOTER_RE = re.compile(r"<footer\b[^>]*>[\s\S]*?</footer>", re.IGNORECASE)
_REFRESH_RE = re.compile(r'http-equiv=["\']?refresh["\']?', re.IGNORECASE)
_HUMAN_CTA_RE = re.compile(
    r"""href=["'][^"']*(?:/contact/|/kontakt/|/contacto/|/otoiawase/)[^"']*["']""",
    re.IGNORECASE,
)
_DEV_CTA_RE = re.compile(
    r"""href=["'][^"']*(?:github\.com/sebastienrousseau|iso20022-mcp|/build-manifest\.json|/projects/|/projets/)[^"']*["']""",
    re.IGNORECASE,
)
_CTA_EXEMPT = frozenset({"404.html", "offline.html"})


def _audit_email_forms(rel: str, html: str) -> list[str]:
    """Return email-form method, count, and duplicate-ID defects."""
    defects: list[str] = []
    newsletter_forms = 0
    seen_ids: set[str] = set()
    for attrs, body in _FORM_RE.findall(html):
        email_inputs = _EMAIL_RE.findall(body)
        if not email_inputs:
            continue
        if _NEWSLETTER_CLASS_RE.search(attrs):
            newsletter_forms += 1
        if _GET_RE.search(attrs) or "method" not in attrs.lower():
            defects.append(f"{rel}: email form must POST")
        for tag in email_inputs:
            id_m = _ID_RE.search(tag)
            if id_m:
                ident = id_m.group(1)
                if ident in seen_ids:
                    defects.append(f"{rel}: duplicate email input id={ident!r}")
                seen_ids.add(ident)
    if newsletter_forms > 1:
        defects.append(f"{rel}: renders {newsletter_forms} .ap-newsletter forms (max 1)")
    return defects


def _audit_site_footer(rel: str, html: str) -> list[str]:
    """Return redundant footer form and missing human/developer CTA defects."""
    defects: list[str] = []
    footers = _FOOTER_RE.findall(html)
    site_footer = footers[-1] if footers else ""
    main_m = _MAIN_RE.search(html)
    if (
        main_m
        and site_footer
        and _EMAIL_RE.search(main_m.group(0))
        and _NEWSLETTER_CLASS_RE.search(site_footer)
    ):
        defects.append(f"{rel}: footer renders redundant .ap-newsletter when <main> has email form")
    if rel.startswith("labs/") or rel in _CTA_EXEMPT:
        return defects
    if not site_footer:
        defects.append(f"{rel}: missing site <footer>")
        return defects
    if not _HUMAN_CTA_RE.search(site_footer):
        defects.append(f"{rel}: site <footer> missing human CTA link")
    if not _DEV_CTA_RE.search(site_footer):
        defects.append(f"{rel}: site <footer> missing developer CTA link")
    return defects


def audit_html(rel: str, html: str) -> list[str]:
    """Return conversion-form and CTA defects for one built HTML document."""
    if _REFRESH_RE.search(html):
        return []
    return _audit_email_forms(rel, html) + _audit_site_footer(rel, html)


def audit_tree(public_dir: Path = PUBLIC) -> list[str]:
    """Audit every built HTML file under ``public_dir``."""
    if not public_dir.is_dir():
        return [f"missing build directory: {public_dir}"]
    defects: list[str] = []
    for page in sorted(public_dir.rglob("*.html")):
        rel = page.relative_to(public_dir).as_posix()
        defects.extend(audit_html(rel, page.read_text(encoding="utf-8", errors="ignore")))
    return defects


def main(public_dir: Path = PUBLIC) -> int:
    defects = audit_tree(public_dir)
    if defects:
        for item in defects[:25]:
            print(f"conversion-forms: {item}", file=sys.stderr)
        if len(defects) > 25:
            print(f"conversion-forms: ... and {len(defects) - 25} more", file=sys.stderr)
        return 1
    print(
        "conversion-forms: OK (all email forms POST, <=1 newsletter form, "
        "no redundant footer form, unique email input IDs, paired human+dev CTAs)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
