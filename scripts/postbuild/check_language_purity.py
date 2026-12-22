#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Post-build HTML language purity gate.

Builds an English phrase reference from rendered English HTML pages and scans
non-English HTML pages for unmarked verbatim English leaks across `<body>`,
header, footer, `alt`, `aria-label`, `placeholder`, `<title>`, and
`<meta name="description">`, plus English month names/abbreviations inside
localised date elements.

`[translate="no"]` is honoured on indexable non-English pages for proper names,
product titles, and paper titles. Pages carrying `noindex` are reported as
informational counts only (exit 0); indexable non-English pages fail (exit 1)
if unexempted English fragments remain.
"""

from __future__ import annotations

import argparse
import html as _html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC = ROOT / "public"

_SKIP_TAGS = frozenset(
    {"script", "style", "code", "pre", "kbd", "samp", "svg", "template", "textarea", "noscript"}
)
_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }
)
_CHECKED_ATTRS = ("alt", "aria-label", "placeholder")
_DATE_CLASS_TOKENS = ("date", "published", "updated", "time")

_HTML_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([A-Za-z0-9-]+)', re.IGNORECASE)
_ROBOTS_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_PAIR_RE = re.compile(
    r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))'
)
_ASCII_WORD_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{2,}(?:['-][A-Za-z]+)*(?![A-Za-z0-9])")
_ET_AL_RE = re.compile(r"\bet\s+al\b", re.IGNORECASE)
_CONNECTORS = frozenset({"of", "in", "on", "for", "and", "the", "to", "at", "by", "as", "vs"})
_ALPHA_RE = re.compile(r"[^\W\d_]", re.UNICODE)
_CLAUSE_SPLIT_RE = re.compile(r"(?:[.!?;|]|\u00b7)\s+")
_BULK_STRIP_RE = re.compile(
    r"<(?:style|script|svg)\b[^>]*>[\s\S]*?</(?:style|script|svg)\s*>",
    re.IGNORECASE,
)
_URL_ONLY_RE = re.compile(
    r"^(?:https?://\S+|/\S+|[^@\s]+@[^@\s]+\.[^@\s]+|(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/\S*)?)$",
    re.IGNORECASE,
)

_EN_ABBR_MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
_EN_FULL_NON_DE = "January|February|March|May|June|July|October|December"
_EN_FULL_SHARED_DE = "April|August|September|November"

_EN_DATE_DEFAULT_RE = re.compile(
    rf"\b(?:(?:[1-9]|[12]\d|3[01])\s+(?:{_EN_ABBR_MONTHS}|{_EN_FULL_NON_DE}|{_EN_FULL_SHARED_DE})(?!\.)\s*,?\s*\d{{4}}"
    rf"|(?:{_EN_ABBR_MONTHS}|{_EN_FULL_NON_DE}|{_EN_FULL_SHARED_DE})\s+(?:[1-9]|[12]\d|3[01]),?\s+\d{{4}})\b"
)
_EN_DATE_DE_RE = re.compile(
    rf"\b(?:(?:[1-9]|[12]\d|3[01])\s+(?:{_EN_ABBR_MONTHS}|{_EN_FULL_NON_DE})(?!\.)\s*,?\s*\d{{4}}"
    rf"|(?:{_EN_ABBR_MONTHS}|{_EN_FULL_NON_DE}|{_EN_FULL_SHARED_DE})\s+(?:[1-9]|[12]\d|3[01]),?\s+\d{{4}})\b"
)


class Fragment(NamedTuple):
    """An unexempted English fragment detected on a non-English page."""

    kind: str
    text: str


def _norm(text: str) -> str:
    return " ".join(_html.unescape(text).split())


def _base_lang(tag: str | None) -> str:
    return "" if not tag else tag.strip().lower().split("-", 1)[0]


def page_lang(source: str) -> str:
    match = _HTML_LANG_RE.search(source)
    return match.group(1) if match else ""


def is_noindex(source: str) -> bool:
    """True when `source` carries `<meta name="robots" content="...noindex...">`."""
    for tag in _ROBOTS_TAG_RE.findall(source[:65536]):
        attrs = {
            m.group(1).lower(): (m.group(2) or m.group(3) or m.group(4) or "")
            for m in _ATTR_PAIR_RE.finditer(tag)
        }
        if (
            attrs.get("name", "").lower() == "robots"
            and "noindex" in attrs.get("content", "").lower()
        ):
            return True
    return False


def _has_prose_words(words: list[str], kind: str) -> bool:
    if kind == "body":
        return len(words) >= 4 and any(
            w[0].islower() and w.lower() not in _CONNECTORS for w in words
        )
    if len(words) < 3:
        return False
    return len(words) > 3 or any(w[0].islower() for w in words)


def _is_english_candidate(phrase: str, kind: str = "body") -> bool:
    if _URL_ONLY_RE.match(phrase.strip()) or _ET_AL_RE.search(phrase):
        return False
    words = _ASCII_WORD_RE.findall(phrase)
    if not _has_prose_words(words, kind):
        return False
    alphas = _ALPHA_RE.findall(phrase)
    ascii_alphas = sum(1 for ch in alphas if ch.isascii())
    return (ascii_alphas / len(alphas)) >= 0.85


def _candidate_chunks(text: str) -> list[str]:
    clean = _norm(text)
    parts = [p.strip() for p in _CLAUSE_SPLIT_RE.split(clean) if p.strip()]
    return [clean, *parts] if len(parts) > 1 else ([clean] if clean else [])


class _PurityScanner(HTMLParser):
    """Extract candidate text runs, attributes, head metadata, and date nodes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._tag_stack: list[tuple[str, bool, bool, bool]] = []
        self._in_title = False
        self._in_body = False
        self._buf: list[str] = []
        self._buf_kind = "body"
        self._buf_date = False
        self.items: list[tuple[str, str]] = []
        self.date_texts: list[str] = []

    def _active_flags(self) -> tuple[bool, bool, bool]:
        if not self._tag_stack:
            return False, False, False
        _, skipped, no_tr, is_date = self._tag_stack[-1]
        return skipped, no_tr, is_date

    def _flush(self) -> None:
        if not self._buf:
            return
        raw = _norm("".join(self._buf))
        self._buf.clear()
        if not raw:
            return
        if self._in_title:
            self.items.append(("title", raw))
        elif self._in_body:
            self.items.append((self._buf_kind, raw))
            if self._buf_date:
                self.date_texts.append(raw)

    def handle_data(self, data: str) -> None:
        skipped, no_tr, is_date = self._active_flags()
        if skipped or no_tr:
            return
        if self._in_title or self._in_body:
            self._buf.append(data)
            self._buf_date = is_date

    def handle_comment(self, data: str) -> None:
        self._flush()

    def _record_checked_attrs(self, tag: str, attr_map: dict[str, str], no_tr: bool) -> None:
        if no_tr:
            return
        if tag == "meta" and attr_map.get("name", "").lower() == "description":
            desc = _norm(attr_map.get("content", ""))
            if desc:
                self.items.append(("meta:description", desc))
            return
        for attr_name in _CHECKED_ATTRS:
            val = _norm(attr_map.get(attr_name, ""))
            if val:
                self.items.append((f"attr:{attr_name}", val))

    def _is_date_tag(self, tag_l: str, cls: str) -> bool:
        return tag_l == "time" or any(tok in cls for tok in _DATE_CLASS_TOKENS)

    def _update_section_state(self, tag_l: str, entering: bool) -> None:
        if tag_l == "title":
            self._in_title = entering
        elif tag_l == "body":
            self._in_body = entering

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._flush()
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        parent_skip, parent_notr, parent_date = self._active_flags()
        this_notr = (
            parent_notr
            or attr_map.get("translate", "").strip().lower() == "no"
            or (tag_l != "html" and _base_lang(attr_map.get("lang")) == "en")
        )
        this_skip = parent_skip or tag_l in _SKIP_TAGS
        this_date = parent_date or self._is_date_tag(tag_l, attr_map.get("class", "").lower())

        if not this_skip:
            self._record_checked_attrs(tag_l, attr_map, this_notr)
        self._update_section_state(tag_l, entering=True)
        if tag_l not in _VOID_TAGS:
            self._tag_stack.append((tag_l, this_skip, this_notr, this_date))

    def handle_endtag(self, tag: str) -> None:
        self._flush()
        tag_l = tag.lower()
        self._update_section_state(tag_l, entering=False)
        for idx in range(len(self._tag_stack) - 1, -1, -1):
            if self._tag_stack[idx][0] == tag_l:
                del self._tag_stack[idx:]
                break

    def close(self) -> None:
        self._flush()
        super().close()


def _scan_html(source: str) -> _PurityScanner:
    scanner = _PurityScanner()
    scanner.feed(_BULK_STRIP_RE.sub(" ", source))
    scanner.close()
    return scanner


def english_reference_phrases(html_source: str) -> set[str]:
    """Extract reference English phrases (`>=4` prose words in body, `>=3` in head/attrs)."""
    scanner = _scan_html(html_source)
    phrases: set[str] = set()
    for kind, text in scanner.items:
        for chunk in _candidate_chunks(text):
            if _is_english_candidate(chunk, kind):
                phrases.add(chunk)
    return phrases


def build_english_reference(public: Path) -> set[str]:
    """Collect English reference phrases across all English pages under `public`."""
    reference: set[str] = set()
    for page in sorted(public.rglob("index.html")):
        source = page.read_text(encoding="utf-8", errors="ignore")
        if _base_lang(page_lang(source[:4096])) == "en":
            reference |= english_reference_phrases(source)
    return reference


def _first_reference_match(text: str, reference: set[str], kind: str = "body") -> str | None:
    if _is_english_candidate(text, kind) and text in reference:
        return text
    for chunk in _candidate_chunks(text):
        if _is_english_candidate(chunk, kind) and chunk in reference:
            return chunk
    return None


def _date_fragments(date_texts: list[str], effective_lang: str) -> list[Fragment]:
    date_re = _EN_DATE_DE_RE if effective_lang == "de" else _EN_DATE_DEFAULT_RE
    return [
        Fragment(kind="date", text=match.group(0))
        for date_text in date_texts
        for match in date_re.finditer(date_text)
    ]


def purity_fragments(html: str, reference: set[str], lang: str = "") -> list[Fragment]:
    """Return unexempted English fragments found on a non-English HTML page."""
    effective_lang = _base_lang(lang or page_lang(html))
    if effective_lang == "en":
        return []

    scanner = _scan_html(html)
    candidates: list[Fragment] = []
    for kind, text in scanner.items:
        matched = _first_reference_match(text, reference, kind)
        if matched is not None:
            candidates.append(Fragment(kind=kind, text=matched))
    candidates.extend(_date_fragments(scanner.date_texts, effective_lang))

    seen: set[Fragment] = set()
    unique: list[Fragment] = []
    for frag in candidates:
        if frag not in seen:
            seen.add(frag)
            unique.append(frag)
    return unique


def check_public(public: Path) -> tuple[dict[str, list[Fragment]], dict[str, int]]:
    """Scan `public`; return `(indexable_defects, noindex_summary_counts)`."""
    reference = build_english_reference(public)
    indexable_defects: dict[str, list[Fragment]] = {}
    noindex_counts: dict[str, int] = {}

    for page in sorted(public.rglob("index.html")):
        source = page.read_text(encoding="utf-8", errors="ignore")
        raw_lang = page_lang(source)
        base = _base_lang(raw_lang)
        if not base or base == "en":
            continue
        frags = purity_fragments(source, reference, lang=base)
        if not frags:
            continue
        rel = page.relative_to(public).as_posix()
        if is_noindex(source):
            noindex_counts[rel] = len(frags)
        else:
            indexable_defects[rel] = frags

    return indexable_defects, noindex_counts


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Post-build HTML language purity gate.")
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.public.is_dir():
        print(f"check_language_purity: {args.public} not found", file=sys.stderr)
        return 1

    indexable_defects, noindex_counts = check_public(args.public)
    if noindex_counts:
        total_info = sum(noindex_counts.values())
        print(
            f"info: {len(noindex_counts)} noindex non-English page(s) carry "
            f"{total_info} English fragment(s) (exempt)"
        )

    if indexable_defects:
        total_bad = sum(len(v) for v in indexable_defects.values())
        print(
            f"language-purity: {total_bad} leaking English fragment(s) across "
            f"{len(indexable_defects)} indexable page(s):",
            file=sys.stderr,
        )
        shown = 0
        for rel, frags in indexable_defects.items():
            for frag in frags:
                if shown < 30:
                    print(f"  - {rel} [{frag.kind}]: {frag.text!r}", file=sys.stderr)
                shown += 1
        return 1

    print("ok: indexable non-English pages pass language purity gate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
