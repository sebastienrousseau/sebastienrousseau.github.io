# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Checks that compare one translated post with its English source.

Each check returns findings; a ``fail`` means the page cannot be indexed
as it stands, a ``warn`` means a reviewer should look. Thresholds are
deliberately loose where languages legitimately differ (length, list
splitting) and strict where a difference means lost or invented content
(headings, tables, numbers, external links, message identifiers).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .markdown import Post

FAIL = "fail"
WARN = "warn"


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    detail: str


# Translated length / English length, measured on prose characters.
LENGTH_BANDS = {
    "fr": (0.95, 1.45),
    "es": (0.95, 1.45),
    "de": (0.90, 1.45),
    "ja": (0.35, 0.75),
}
# Meta description length search engines show without truncation.
DESCRIPTION_BANDS = {"fr": (70, 170), "es": (70, 170), "de": (70, 170), "ja": (35, 110)}
TITLE_MAX = {"fr": 75, "es": 75, "de": 75, "ja": 45}
# Acronyms a language legitimately renders differently.
ACRONYM_EQUIVALENTS = {
    "AI": {"fr": "IA", "es": "IA", "de": "KI"},
    "EU": {"fr": "UE", "es": "UE"},
    "ECB": {"fr": "BCE", "es": "BCE", "de": "EZB"},
    "IMF": {"fr": "FMI", "es": "FMI", "de": "IWF"},
    "BIS": {"fr": "BRI", "es": "BPI", "de": "BIZ"},
    "GDP": {"fr": "PIB", "es": "PIB", "de": "BIP"},
    "UK": {"fr": "R-U", "es": "RU"},
    "US": {"fr": "É-U", "es": "EE. UU."},
    "USA": {"fr": "É-U", "es": "EE. UU."},
    "NATO": {"fr": "OTAN", "es": "OTAN"},
}
# English words that never occur in French, German or Spanish prose.
ENGLISH_MARKERS = frozenset(
    [
        "the",
        "and",
        "of",
        "to",
        "is",
        "that",
        "with",
        "for",
        "are",
        "this",
        "be",
        "from",
        "which",
        "have",
        "not",
        "but",
        "can",
        "their",
        "they",
        "would",
        "should",
        "these",
        "those",
        "been",
        "has",
        "when",
        "what",
        "our",
        "your",
        "more",
        "than",
        "its",
        "into",
        "about",
        "because",
        "while",
    ]
)
ANGLICISMS = {
    "fr": ("deadline", "roadmap", "best practices", "use case", "insights", "mindset"),
    "es": ("deadline", "roadmap", "insights", "workflow", "best practices"),
    "de": (),
    "ja": (),
}

# A group of three digits ends a thousands group only if no digit follows:
# "Q4 2025" is a quarter and a year, not 4 202 and 5.
_NUMBER_RE = re.compile(r"\d+(?:[.,   ]\d{3}(?!\d))*(?:[.,]\d+)?")
_MESSAGE_ID_RE = re.compile(r"\b[a-z]{4}\.\d{3}(?:\.\d{3}\.\d{2})?\b")
_ISO_RE = re.compile(r"\bISO[\s ]?\d{3,5}(?:-\d+)?\b")
_ACRONYM_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,7}\+?(?![a-z])")
_WORD_RE = re.compile(r"[A-Za-z']+")
_SENTENCE_RE = re.compile(r"(?<=[.!?。])\s*")


def _digits(token: str) -> str:
    return re.sub(r"\D", "", token)


def _numbers(text: str) -> set[str]:
    return {_digits(n) for n in _NUMBER_RE.findall(text)}


def check_numbers(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Every number in the English prose appears in the translation."""
    missing = sorted(_numbers(en.prose) - _numbers(tr.prose), key=lambda s: (len(s), s))
    if not missing:
        return []
    # Small numbers are often spelt out, and Japanese folds large ones into
    # 万/億, so only two or more missing figures above ten make a failure.
    figures = [n for n in missing if int(n) > 10]
    severity = FAIL if lang != "ja" and len(figures) > 1 else WARN
    return [Finding("numbers", severity, f"missing {', '.join(missing[:12])}")]


def check_identifiers(en: Post, tr: Post, lang: str) -> list[Finding]:
    """ISO 20022 message ids and ISO standard numbers survive unchanged."""
    text = tr.prose + " " + " ".join(tr.inline_code)
    source = en.prose + " " + " ".join(en.inline_code)
    wanted = set(_MESSAGE_ID_RE.findall(source)) | {
        re.sub(r"\s", " ", m) for m in _ISO_RE.findall(source)
    }
    normal = re.sub(r"[ \s]", " ", text)
    missing = sorted(w for w in wanted if w not in normal)
    return [Finding("identifiers", FAIL, f"missing {', '.join(missing)}")] if missing else []


def check_acronyms(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Acronyms in the English are kept or rendered by their local form."""
    present = set(_ACRONYM_RE.findall(tr.prose)) | set(_ACRONYM_RE.findall(tr.body))
    missing = []
    for acronym in sorted(set(_ACRONYM_RE.findall(en.prose))):
        local = ACRONYM_EQUIVALENTS.get(acronym, {}).get(lang)
        if acronym not in present and not (local and local in tr.prose):
            missing.append(acronym)
    return [Finding("acronyms", WARN, f"missing {', '.join(missing[:12])}")] if missing else []


_SITE = "https://sebastienrousseau.com"


# Sources published in every EU language: the translation may rightly link
# its own language's edition, so the language segment is not compared.
_EU_LANG_RE = re.compile(r"(eur-lex\.europa\.eu/legal-content/)[A-Z]{2}/")


def _external(links: list[str]) -> set[str]:
    """Off-site sources; the site's own absolute URLs count as internal."""
    return {
        _EU_LANG_RE.sub(r"\1xx/", link.split("#")[0])
        for link in links
        if link.startswith("http") and not link.startswith(_SITE)
    }


def check_links(en: Post, tr: Post, lang: str) -> list[Finding]:
    """External sources are kept; internal link counts roughly match."""
    findings = []
    missing = sorted(_external(en.links) - _external(tr.links))
    if missing:
        findings.append(Finding("links", FAIL, f"{len(missing)} source(s) dropped: {missing[0]}"))
    internal = len(en.links) - len(_external(en.links))
    internal_tr = len(tr.links) - len(_external(tr.links))
    if abs(internal - internal_tr) > 1:
        findings.append(Finding("links", WARN, f"internal links {internal_tr} vs {internal}"))
    return findings


def check_structure(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Headings, tables, images and code blocks match; lists nearly match."""
    findings = []
    for name in ("headings", "table_rows", "images"):
        ours, theirs = getattr(tr, name), getattr(en, name)
        if ours != theirs:
            findings.append(Finding("structure", FAIL, f"{name} {ours} vs {theirs}"))
    if len(tr.code_blocks) != len(en.code_blocks):
        detail = f"code blocks {len(tr.code_blocks)} vs {len(en.code_blocks)}"
        findings.append(Finding("structure", FAIL, detail))
    gap = abs(tr.list_items - en.list_items)
    if gap > max(1, en.list_items // 10):
        findings.append(
            Finding("structure", FAIL, f"list items {tr.list_items} vs {en.list_items}")
        )
    return findings


def check_length(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Translated prose is neither truncated nor padded."""
    if not en.prose:
        return []
    ratio = len(tr.prose) / len(en.prose)
    low, high = LENGTH_BANDS[lang]
    if low <= ratio <= high:
        return []
    return [Finding("length", FAIL, f"prose ratio {ratio:.2f} outside {low}-{high}")]


def _is_english(sentence: str, lang: str) -> bool:
    """A run of English: enough English function words among its Latin
    words. Names and product lists, common in Japanese, have none."""
    words = [w.lower() for w in _WORD_RE.findall(sentence)]
    if len(words) < 8:
        return False
    markers = sum(w in ENGLISH_MARKERS for w in words)
    return markers >= 3 and markers / len(words) >= 0.2


def check_leftover_english(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Sentences left in English inside the translated prose."""
    hits = [s for s in _SENTENCE_RE.split(tr.sentences_text) if _is_english(s, lang)]
    if not hits:
        return []
    # One or two hits are usually cited titles or names; three is prose.
    severity = FAIL if len(hits) > 2 else WARN
    return [Finding("english", severity, f"{len(hits)} sentence(s): {hits[0][:90]}")]


def check_anglicisms(en: Post, tr: Post, lang: str) -> list[Finding]:
    """English loanwords a native editor would replace, outside cited sources.

    Matching is case-sensitive: a capitalised form is a name (Evident
    Insights, HSBC Insights), not a loanword."""
    text = tr.sentences_text + " " + tr.front.get("title", "")
    found = [w for w in ANGLICISMS[lang] if re.search(rf"\b{re.escape(w)}\b", text)]
    return [Finding("style", WARN, f"anglicisms: {', '.join(found)}")] if found else []


def _front_same(en: Post, tr: Post, key: str) -> bool:
    value = tr.front.get(key, "").strip()
    return not value or value == en.front.get(key, "").strip()


def check_front_matter(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Title, description and banner text are translated and sized for search."""
    findings = [
        Finding("front", FAIL, f"{key} missing or left in English")
        for key in ("title", "description", "banner_alt")
        if en.front.get(key) and _front_same(en, tr, key)
    ]
    tag = tr.front.get("language", lang)
    if not tag.lower().startswith(lang):
        findings.append(Finding("front", FAIL, f"language is {tag}"))
    elif tag != lang:
        findings.append(Finding("front", WARN, f"language is {tag}, the others use {lang}"))
    low, high = DESCRIPTION_BANDS[lang]
    size = len(tr.front.get("description", ""))
    if size and not low <= size <= high:
        findings.append(Finding("front", WARN, f"description {size} chars, aim {low}-{high}"))
    if len(tr.front.get("title", "")) > TITLE_MAX[lang]:
        findings.append(Finding("front", WARN, f"title over {TITLE_MAX[lang]} chars"))
    return findings


CHECKS = (
    check_front_matter,
    check_structure,
    check_length,
    check_numbers,
    check_identifiers,
    check_acronyms,
    check_links,
    check_leftover_english,
    check_anglicisms,
)


def review(en: Post, tr: Post, lang: str) -> list[Finding]:
    """Run every check on one pair."""
    return [finding for check in CHECKS for finding in check(en, tr, lang)]
