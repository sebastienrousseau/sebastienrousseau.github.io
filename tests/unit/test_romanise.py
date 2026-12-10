# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Slug derivation — scripts/lib/_romanise.py (ADR-0012)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from lib._romanise import derive_slug, lexicon, romanise, slugify


def test_lexicon_supplies_arabic_short_vowels():
    """Arabic is an abjad: the table alone gives a consonant skeleton."""
    assert lexicon()["ar"]["التقنية"] == "altiqniya"
    assert "altiqniya" in romanise("التقنية", "ar")


def test_lexicon_segments_thai():
    """Thai writes no word boundaries, so lexicon entries are the boundaries."""
    out = slugify("การอ่านขอบฟ้าความเสี่ยง", "th")
    assert "khopfa" in out and "khwamsiang" in out
    assert "khopfakhwamsiang" not in out


def test_lexicon_reads_cjk():
    """Chinese and Japanese have no table at all; readings come from data."""
    assert slugify("读懂银行", "zh-hans") == "dudong-yinhang"
    assert "ginko" in slugify("銀行の新興技術", "ja")


def test_longest_match_wins():
    """A longer entry must beat the shorter one it starts with."""
    assert "xinxing-jishu" in slugify("新兴技术风险", "zh-hans")


def test_zh_hant_gets_the_tw_suffix():
    """All 105 zh-hant posts mark the script variant in the URL."""
    assert derive_slug("讀懂銀行", "zh-hant").endswith("-tw")
    assert not derive_slug("读懂银行", "zh-hans").endswith("-tw")


def test_suffix_is_not_doubled():
    out = derive_slug("讀懂銀行", "zh-hant")
    assert out.count("-tw") == 1


def test_year_is_dropped_because_the_filename_already_carries_it():
    """ "2026'da bankalar…" would otherwise give 2026-07-03-2026-…"""
    assert not derive_slug("2026'da bankalar için risk", "tr", "2026").startswith("2026")


def test_year_dropped_for_locale_digits():
    """Bengali writes its own digits; the check is on the derived token."""
    assert not derive_slug("২০২৬ সালে ব্যাংকগুলির জন্য", "bn", "2026").startswith("2026")


def test_slug_does_not_open_on_a_stopword():
    """Dropping a leading year used to leave "da-bankalar…", "men-bainkon…"."""
    assert not slugify("De los mensajes al mapa corporativo", "es").startswith("de-")


def test_slug_does_not_end_on_a_stopword():
    assert not slugify("Odczytywanie horyzontu ryzyk dla", "pl").endswith("-dla")


def test_vietnamese_capital_d_stroke_folds():
    """NFKD leaves Đ intact, so "Đọc" romanised to "oc"."""
    assert slugify("Đọc chân trời rủi ro", "vi").startswith("doc-")


def test_greek_capitals_survive():
    """Tables are keyed lowercase; without folding "Μια" became "ia"."""
    assert romanise("Μια", "el").strip().startswith("m")


def test_repeated_tokens_are_dropped_once():
    assert slugify("Risk risk horizon banks", "en") == "risk-horizon-banks"


def test_word_cap_and_length_bound():
    out = slugify(
        "A very long headline about programmable liquidity and tokenised deposits "
        "and real time treasury orchestration in twenty twenty six",
        "en",
    )
    assert len(out.split("-")) <= 6
    assert len(out) <= 76


def test_min_words_fallback():
    """A title that is almost all stopwords still yields a usable slug."""
    assert len(slugify("De la el los", "es").split("-")) >= 2


def test_unknown_locale_passes_through():
    assert slugify("Plain English Title", "xx") == "plain-english-title"


def test_an_unbroken_hangul_run_is_bounded():
    """Found by fuzzing: 60 repeated syllables produced a 180-char slug.

    Dropping words cannot go below min_words, and a long hangul or CJK run
    romanises to one enormous token with no word boundary to cut at. The slug
    becomes a filename and a URL, so the bound is hard.
    """
    out = derive_slug("잉" * 60, "ko", "2026")
    assert len(out) <= 79, len(out)
    assert not out.endswith("-")
    assert "--" not in out


def test_an_unromanisable_title_yields_no_slug():
    """Returning the bare suffix would give "-tw", and the caller would build
    "2026-07-03--tw" from it."""
    assert derive_slug("!!!", "ko", "2026") == ""
    assert derive_slug("", "zh-hant", "2026") == ""
    assert not derive_slug("银" * 80, "zh-hant", "2026").startswith("-")


def test_a_real_zh_hant_title_still_derives():
    """The bound and the empty-body guard must not touch normal input."""
    out = derive_slug("讀懂銀行的新興技術風險地平線", "zh-hant", "2026")
    assert out == "dudong-yinhang-xinxing-jishu-fengxian-dipingxian-tw"


def test_latin_letters_nfkd_cannot_fold_are_kept():
    """ł and ß have no decomposition, so NFKD leaves them and the ASCII
    filter used to drop them: "Płatności" lost its first syllable."""
    assert romanise("Płatności Łódź", "pl") == "Platnosci Lodz"
    assert romanise("Großbanken", "de") == "Grossbanken"
    assert slugify("Płatności agentowe w bankowości hurtowej", "pl").startswith("platnosci-")


def test_devanagari_independent_candra_vowels_are_kept():
    """The tables held the vowel signs (ॉ ॅ ॊ) but not the independent
    letters, so "ऑडिट" (audit) romanised to "dit"."""
    assert romanise("ऑडिट", "hi") == "odit"
    assert romanise("ऑडिट", "mr") == "odit"
    assert romanise("ऍ ऒ", "hi") == "e o"
