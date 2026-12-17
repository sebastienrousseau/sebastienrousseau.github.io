# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Guard against Spanish or French text pasted into another locale's data.

A translated value in ``_data/i18n/<locale>/*.json`` once carried a whole
Spanish sentence inside the Swedish, Czech and Thai files, and French inside
the Indonesian and Ukrainian ones. This scans every translated value, splits
it into text runs between HTML tags, and flags a run that reads as Spanish or
French by a stop-word heuristic built on ``_data/i18n/locale-stopwords.json``.

The marker words for a foreign language are its stop words minus the
locale's own stop words and minus short tokens that many languages share
(``de``, ``la``, ``en``...). A run is flagged when it holds at least
``MIN_HITS`` marker words and they make up at least ``MIN_RATIO`` of it.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

I18N = Path(__file__).resolve().parents[2] / "_data" / "i18n"
STOPWORDS: dict[str, list[str]] = json.loads(
    (I18N / "locale-stopwords.json").read_text(encoding="utf-8")
)
FOREIGN = ("es", "fr")
# Short tokens that are words in several of the site's languages (or in
# English brand names), so they say nothing about which language a run is in.
SHARED = frozenset(
    {"a", "e", "i", "o", "de", "la", "le", "en", "un", "es", "son"}
    | {"su", "se", "que", "des", "du", "et", "plus", "sa", "ne", "entre", "como", "para"}
)
MIN_HITS = 2
MIN_RATIO = 0.15
TAG = re.compile(r"<[^>]+>")
WORD = re.compile(r"[^\W\d_]+")
LOCALES = sorted(p.name for p in I18N.iterdir() if p.is_dir() and p.name != "en")


def markers(locale: str, foreign: str) -> frozenset[str]:
    """Stop words that identify ``foreign`` text inside ``locale`` data."""
    return frozenset(STOPWORDS[foreign]) - set(STOPWORDS.get(locale, ())) - SHARED


def translated_values(node: object) -> Iterator[str]:
    """Yield every translated string; for a [pattern, replacement] pair, the replacement."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        if len(node) == 2 and all(isinstance(item, str) for item in node):
            yield node[1]
            return
        for item in node:
            yield from translated_values(item)
    elif isinstance(node, dict):
        for key, item in node.items():
            if key != "_comment":
                yield from translated_values(item)


def foreign_runs(value: str, marker_words: frozenset[str]) -> list[str]:
    """Text runs of ``value`` that read as the language of ``marker_words``."""
    flagged = []
    for run in TAG.split(value):
        words = WORD.findall(html.unescape(run).lower())
        hits = sum(1 for word in words if word in marker_words)
        if hits >= MIN_HITS and hits / len(words) >= MIN_RATIO:
            flagged.append(run.strip())
    return flagged


def locale_offenders(locale: str) -> list[str]:
    """``file: foreign-language run`` for every flagged run in a locale."""
    offenders = []
    for foreign in FOREIGN:
        if foreign == locale:
            continue
        marker_words = markers(locale, foreign)
        for path in sorted((I18N / locale).glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            for value in translated_values(data):
                offenders.extend(
                    f"{path.name} [{foreign}]: {run[:100]}"
                    for run in foreign_runs(value, marker_words)
                )
    return offenders


@pytest.mark.parametrize("locale", LOCALES)
def test_no_spanish_or_french_in_locale(locale: str) -> None:
    offenders = locale_offenders(locale)
    assert not offenders, f"{locale}: wrong-language text\n" + "\n".join(offenders[:20])


@pytest.mark.parametrize(
    ("locale", "foreign", "value"),
    [
        ("sv", "es", ">Betalningar resistentes al cuántico: por qué el sector debe actuar ya<"),
        ("id", "fr", "Désolé, cette page est introuvable."),
        ("uk", "fr", "<p>Oui, avec les précautions habituelles. Les bibliothèques sont</p>"),
    ],
)
def test_detector_flags_pasted_text(locale: str, foreign: str, value: str) -> None:
    assert foreign_runs(value, markers(locale, foreign))


@pytest.mark.parametrize(
    ("locale", "foreign", "value"),
    [
        ("sv", "es", ">Kvantsäkra betalningar: därför måste branschen agera nu<"),
        ("pt-br", "es", "Posso usar estas bibliotecas em um ambiente bancário regulado?"),
        ("it", "fr", "Inizia da qui. I 7 meta-strumenti del gateway"),
    ],
)
def test_detector_passes_own_language(locale: str, foreign: str, value: str) -> None:
    assert not foreign_runs(value, markers(locale, foreign))
