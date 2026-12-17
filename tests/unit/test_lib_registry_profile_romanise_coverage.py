# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""scripts/lib: _lang_registry (planned languages, English loaders, unknown
patch kinds), _profile (experience figure guard) and _romanise (slug length
bound, Thai pre-posed vowels)."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _lang_registry as lr
import _profile
import _romanise

# --- _lang_registry --------------------------------------------------------


def test_planned_lists_inactive_languages_but_never_english(monkeypatch) -> None:
    en, fr = lr.get("en"), lr.get("fr")
    planned = dataclasses.replace(fr, code="xx", active=False)
    inactive_en = dataclasses.replace(en, active=False)
    monkeypatch.setattr(lr, "LANGUAGES", (inactive_en, fr, planned))
    assert lr.planned() == (planned,)


def test_english_projects_copy_is_empty() -> None:
    assert lr.load_projects("en") == {}


def test_english_playlists_copy_is_the_reference() -> None:
    assert lr.load_playlists("en") == lr.playlist_reference()


def test_unknown_patch_kind_builds_no_patch() -> None:
    assert lr._build_one_patch("text-marquee", "Hello", "Bonjour") is None
    assert lr._build_one_patch("text-a", "Hello", "Bonjour") == (
        ">Hello</a>",
        ">Bonjour</a>",
    )


# --- _profile --------------------------------------------------------------


def test_experience_figure_needs_a_number(monkeypatch) -> None:
    monkeypatch.setattr(_profile, "load", lambda: {"experience_phrase": "many years"})
    with pytest.raises(_profile.ProfileError, match="must contain a number"):
        _profile.experience_figure()


def test_experience_figure_from_phrase(monkeypatch) -> None:
    monkeypatch.setattr(_profile, "load", lambda: {"experience_phrase": "more than 20 years"})
    assert _profile.experience_figure() == "20+"


# --- _romanise -------------------------------------------------------------


def test_shorten_drops_words_until_the_slug_fits() -> None:
    words = ["a" * 40, "b" * 40, "c" * 40]
    out = _romanise._shorten(list(words), set(), 1)
    assert out == "a" * 40
    assert len(out) <= _romanise._MAX_SLUG


def test_thai_pre_posed_vowel_follows_its_consonants() -> None:
    # เ is written before ก but spoken after it.
    assert _romanise.th_romanise("เก") == "ke"
    # A two-consonant cluster: the vowel sits between them when spoken.
    assert _romanise.th_romanise("เกล") == "kel"
    # A stray pre-posed vowel with no consonant still romanises.
    assert _romanise.th_romanise("เ") == "e"
