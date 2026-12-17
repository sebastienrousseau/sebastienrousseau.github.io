# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""A paper's format line names the language the PDF is written in.

Both papers on /research/ are English PDFs, so a translated page must
say "English" in its own language. The patches once turned the label
into the page's language ("Français · PDF"), which told French readers
the download was in French.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ENGLISH = {"fr": "Anglais", "de": "Englisch", "es": "Inglés", "ja": "英語"}


def _patches(lang: str) -> list[list[str]]:
    data = json.loads((ROOT / "_data" / "i18n" / lang / "static_patches.json").read_text("utf-8"))
    return data["patches"] if isinstance(data, dict) else data


@pytest.mark.parametrize(("lang", "word"), sorted(ENGLISH.items()))
def test_the_pdf_language_reads_english(lang: str, word: str) -> None:
    targets = [new for old, new in _patches(lang) if old == ">English · PDF"]
    assert targets == [f">{word} · PDF"]
