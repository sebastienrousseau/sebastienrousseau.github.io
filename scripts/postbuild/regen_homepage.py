#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Regenerate the homepage's 6-card "latest news" grid in
``_posts/index.md`` from the top-6 most recent dated EN posts.

Why: each article PR used to commit a hand-edited 6-card rotation in
``_posts/index.md``: every stacked PR collided on that file. By
deriving the cards from the actual ``_posts/YYYY-MM-DD-*.md`` files at
build time, article PRs become additive-only and the rotation always
reflects the on-disk truth.

Algorithm:
    1. Glob ``_posts/YYYY-MM-DD-*.md``, prioritise the site pillars,
       then sort by date descending and take the first 6.
    2. For each, parse just enough frontmatter to populate one card:
       title, banner, banner_alt, tags (→ eyebrow), excerpt, date.
    3. Render the canonical ``<article class="newsroom-card">`` block
       used by Sebastien's existing homepage layout.
    4. Find the ``newsroom-grid feat-latest-grid`` block
       in ``_posts/index.md`` and replace its inner cards with the
       freshly-rendered set. Outer wrapper + surrounding markup are
       preserved verbatim.

Stable rendering means the diff on a no-op rebuild is empty. Run as
part of ``build.sh`` before ``ssg``.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POSTS = ROOT / "_posts"
INDEX = POSTS / "index.md"

_DATED_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-.+\.md$")
_GRID_RE = re.compile(
    r'(<div class="newsroom-grid feat-latest-grid(?: [^"]*)?"(?:\s+[^>]*)?>)(.*?)(</div>\s*\n\s*<div class="feat-cta-row">)',
    re.DOTALL,
)
_PROOF_RAIL_SECTION_RE = re.compile(
    r'<section(\s+class="proof-rail"[^>]*)>([\s\S]*?)</section>',
    re.IGNORECASE,
)
_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _display_date(y: int, m: int, d: int) -> str:
    return f"{_MONTHS[m - 1]} {d}, {y}"


def _parse_minimal_frontmatter(text: str) -> dict[str, str]:
    """Pick out only the fields we need for the card. Lightweight: no
    YAML library, because the publish flow's check_voice.py already
    validates the frontmatter shape.
    """
    out: dict[str, str] = {}
    in_fm = False
    delim_count = 0
    for line in text.splitlines():
        if line.strip() == "---":
            delim_count += 1
            in_fm = delim_count == 1
            if delim_count == 2:
                break
            continue
        if not in_fm:
            continue
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*"?(.*?)"?\s*$', line)
        if m:
            key, val = m.group(1), m.group(2)
            if key in {
                "title",
                "banner",
                "banner_alt",
                "tags",
                "excerpt",
                "subtitle",
                "description",
            }:
                out[key] = val
    return out


_ACRONYMS = {
    "AI",
    "AML",
    "API",
    "BIS",
    "BoE",
    "CBDC",
    "CBPR",
    "CSP",
    "CTO",
    "DLT",
    "DORA",
    "DSS",
    "ECB",
    "EU",
    "EUR",
    "FCA",
    "FedNow",
    "FX",
    "G20",
    "G7",
    "GDPR",
    "GENIUS",
    "GMT",
    "GBP",
    "HMRC",
    "HMT",
    "HM",
    "HSBC",
    "HSM",
    "ICT",
    "IETF",
    "ISO",
    "JP",
    "JPM",
    "KYC",
    "LLM",
    "ML",
    "MPP",
    "MT",
    "MTS",
    "MX",
    "NCSC",
    "NIS2",
    "NIST",
    "PIN",
    "PISP",
    "PoC",
    "PQC",
    "PSP",
    "PSR",
    "PSU",
    "QKD",
    "RTGS",
    "RTP",
    "SaaS",
    "SEPA",
    "SFTP",
    "SLA",
    "SWIFT",
    "SDX",
    "TIC",
    "TMS",
    "TLS",
    "T+0",
    "T+1",
    "T+2",
    "UK",
    "UN",
    "US",
    "USD",
    "UX",
    "VC",
    "WCAG",
    "XML",
    "JSON-LD",
    "PII",
    "JSON",
    "YAML",
    "TOML",
    "HTML",
    "CSS",
    "PWA",
    "BST",
    "UTC",
    "USDC",
    "USDT",
    "BRSRV",
    "BSTBL",
    "MMF",
    "CRA",
    "ENISA",
    "CBOM",
    "EUDI",
    "FIDA",
    "TLPT",
    "VOP",
    "IPR",
}

_PILLAR_TAGS = {
    "ai",
    "agentic-ai",
    "generative-ai",
    "ai-governance",
    "banking",
    "payments",
    "iso 20022",
    "iso-20022",
    "post-quantum cryptography",
    "post-quantum-cryptography",
    "pqc",
    "quantum-safe",
    "cryptography",
    "cybersecurity",
    "financial-services",
    "regulation",
    "compliance",
    "dora",
    "swift",
    "sepa",
    "cbdc",
    "wholesale payments",
    "treasury",
    "open banking",
    "open finance",
    "fida",
    "eidas 2",
    "model risk",
    "cyber resilience act",
    "eu ai act",
    "eu data act",
}


def _tag_key(tag: str) -> str:
    """Case and separator-blind form of a tag: "AI governance",
    "ai-governance" and "AI_Governance" are one tag."""
    return re.sub(r"[\s_-]+", "-", tag.strip().lower())


_PILLAR_KEYS = frozenset(_tag_key(t) for t in _PILLAR_TAGS)


def _is_pillar_post(fm: dict[str, str]) -> bool:
    """Return True when a post belongs to the core banking, payments,
    post-quantum cryptography, or financial-regulation pillars and uses
    an editorial banner without cropped stage/slide text."""
    banner = fm.get("banner", "").lower()
    if "summit" in banner:
        return False
    tags = {_tag_key(t) for t in fm.get("tags", "").split(",") if t.strip()}
    return bool(tags & _PILLAR_KEYS)


def _smart_title(token: str) -> str:
    """Title-case a token but preserve known acronyms in their canonical
    casing. ``.title()`` would butcher ``UK`` into ``Uk``."""
    if token.upper() in _ACRONYMS:
        return token.upper()
    if "-" in token:
        return " ".join(_smart_title(sub) for sub in token.split("-") if sub)
    # If the token already has mixed-case (e.g. "FedNow"), trust it.
    if any(c.isupper() for c in token[1:]):
        return token
    return token.title()


def _eyebrow_from_tags(tags: str) -> str:
    """First three comma-separated tags, smart-cased, joined with ' · '.
    Mirrors gen_articles.py's convention but preserves acronyms (UK, AI,
    UX, BoE, …) instead of butchering them via ``.title()``."""
    parts = [t.strip() for t in tags.split(",") if t.strip()][:3]
    return " · ".join(" ".join(_smart_title(w) for w in p.split()) for p in parts)


def _excerpt_for(fm: dict[str, str]) -> str:
    """Excerpt preference order: excerpt → subtitle → description → title."""
    return fm.get("excerpt") or fm.get("subtitle") or fm.get("description") or fm.get("title", "")


def _tldr_for(fm: dict[str, str]) -> str:
    """TL;DR preference order: description → subtitle → excerpt → title.

    Description is the SEO-tuned 140-160 char punchline at the top of
    the frontmatter: exactly the right shape for a homepage card's
    one-line summary. Falls back to subtitle (editorial) or excerpt
    (longer) if a post lacks a description."""
    return fm.get("description") or fm.get("subtitle") or fm.get("excerpt") or fm.get("title", "")


def _esc(s: str) -> str:
    """Escape user text for HTML, idempotent w.r.t. already-escaped
    ampersands. Frontmatter is hand-authored Markdown and sometimes
    already contains ``&amp;``: naive ``html.escape`` would turn that
    into ``&amp;amp;``, which is wrong. Unescape first, then re-escape."""
    return html.escape(html.unescape(s), quote=False)


def _esc_attr(value: str) -> str:
    """Escape a frontmatter value for use inside a quoted HTML attribute."""
    return html.escape(html.unescape(value), quote=True)


def _render_card(slug: str, year: int, month: int, day: int, fm: dict[str, str]) -> str:
    date_iso = f"{year:04d}-{month:02d}-{day:02d}"
    href = f"/{slug}/index.html"
    title = fm.get("title", slug)
    banner = fm.get("banner", "")
    banner_alt = fm.get("banner_alt", title)
    eyebrow = _eyebrow_from_tags(fm.get("tags", "")) or "Banking · Technology"
    tldr = _tldr_for(fm)
    return (
        f'<article class="newsroom-card">\n'
        f'<a class="newsroom-card-media" href="{_esc_attr(href)}" title="{_esc_attr(title)}" aria-label="{_esc_attr(title)}">\n'
        f'<img alt="{_esc_attr(banner_alt)}" src="{_esc_attr(banner)}" loading="lazy" decoding="async" width="600" height="600" />\n'
        f"</a>\n"
        f'<div class="newsroom-card-body">\n'
        f'<span class="newsroom-eyebrow">{_esc(eyebrow)}</span>\n'
        f'<h3><a href="{_esc_attr(href)}">{_esc(title)}</a></h3>\n'
        f'<p class="newsroom-meta"><time datetime="{date_iso}">{_display_date(year, month, day)}</time></p>\n'
        f'<p class="newsroom-tldr"><span class="newsroom-tldr-label">TL;DR</span> {_esc(tldr)}</p>\n'
        f"</div>\n"
        f"</article>"
    )


def _collect_top_six() -> list[tuple[str, int, int, int, dict[str, str]]]:
    """Return up to six posts, prioritising pillars and then newest dates.

    Each row is ``(slug, y, m, d, frontmatter)``. Banking, payments,
    post-quantum cryptography and financial-regulation posts come first;
    other posts fill any remaining spaces in the gallery.
    """
    rows: list[tuple[str, int, int, int, dict[str, str]]] = []
    for md in POSTS.glob("*.md"):
        m = _DATED_RE.match(md.name)
        if not m:
            continue
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        slug = md.stem
        fm = _parse_minimal_frontmatter(md.read_text(encoding="utf-8"))
        if not fm.get("title"):
            # No title means the article isn't fit to advertise.
            continue
        rows.append((slug, y, mo, d, fm))
    rows.sort(key=lambda r: (_is_pillar_post(r[4]), r[1], r[2], r[3], r[0]), reverse=True)
    return rows[:6]


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Regenerate homepage newsroom grid.")
    parser.add_argument("--dir", default=None, help="Custom posts directory")
    args = parser.parse_args()

    global POSTS, INDEX
    if args.dir:
        POSTS = Path(args.dir)
        INDEX = POSTS / "index.md"

    if not INDEX.exists():
        print(f"regen_homepage: {INDEX} not found; nothing to do.")
        return 0
    cards = _collect_top_six()
    if not cards:
        print("regen_homepage: no dated EN posts found; nothing to do.")
        return 0
    rendered = "\n\n" + "\n\n".join(_render_card(*c) for c in cards) + "\n\n\n"
    text = INDEX.read_text(encoding="utf-8")
    if not _GRID_RE.search(text):
        print(
            f"regen_homepage: newsroom-grid block not found in {INDEX}; "
            "nothing replaced. (Layout markup may have changed.)",
            file=sys.stderr,
        )
        return 1
    new_text = _GRID_RE.sub(
        lambda m: m.group(1) + rendered + m.group(3),
        text,
        count=1,
    )
    new_text = _PROOF_RAIL_SECTION_RE.sub(
        lambda m: f'<div{m.group(1)} role="group">{m.group(2)}</div>',
        new_text,
        count=1,
    )
    if new_text == text:
        print(f"regen_homepage: {len(cards)} cards rendered, no change.")
        return 0
    INDEX.write_text(new_text, encoding="utf-8")
    top_titles = [c[4].get("title", c[0])[:40] for c in cards]
    print(f"regen_homepage: rewrote {len(cards)}-card grid with {top_titles[0]} on top")
    return 0


if __name__ == "__main__":
    sys.exit(main())
