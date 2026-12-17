# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""/insights/ opens on a featured card with a photograph, as /suite/ does.

The card leads with the flagship white paper; its photograph is set in
the stylesheet (one image per width, served from cloudcdn.pro) so the
English page and every translated body share it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CARD = '<article class="book book-no-cover">'
GRID = '<div class="newsroom-grid newsroom-grid-tight">'
PHOTO = "https://cloudcdn.pro/stocks/images/robert-haverly-_kmr5wKVW7E"
ENGLISH = {"en": "English", "fr": "Anglais", "de": "Englisch", "es": "Inglés", "ja": "英語"}


def _body(lang: str) -> str:
    if lang == "en":
        return (ROOT / "_posts" / "insights.md").read_text("utf-8").split("\n---\n", 1)[1]
    path = ROOT / "_data" / "i18n" / lang / "static_bodies.json"
    return json.loads(path.read_text("utf-8"))["bodies"]["insights"]


@pytest.mark.parametrize("lang", sorted(ENGLISH))
def test_the_featured_card_leads_the_page(lang: str) -> None:
    body = _body(lang)
    assert body.count(CARD) == 1
    assert body.index(CARD) < body.index(GRID)
    card = body[body.index(CARD) : body.index("</article>", body.index(CARD))]
    assert f"{ENGLISH[lang]} &middot; PDF" in card
    assert 'href="/research/index.html"' in card
    assert "Quantum-Safe-Payments" in card


def test_the_photo_comes_from_the_cdn_at_each_width() -> None:
    css = (ROOT / "assets" / "css" / "design-system.css").read_text("utf-8")
    rules = re.findall(r"\.insights-hub \.book\.book-no-cover::after \{[^}]*\}", css)
    assert any(f"{PHOTO}-1200.webp" in rule for rule in rules)
    assert any(f"{PHOTO}-640.webp" in rule for rule in rules)
