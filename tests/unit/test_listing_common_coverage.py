# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""listing_common fallbacks: untagged posts have no pillars; missing or
malformed slug maps and unbuilt locales yield empty indexes."""

from __future__ import annotations

from pathlib import Path

import listing_common as lc
import pytest


def test_post_pillars_without_tags_line() -> None:
    assert lc._post_pillars("---\ntitle: x\n---\n", {}, {}) == []


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(lc, "ROOT", tmp_path)
    return tmp_path


def test_missing_slug_map_and_locale_dir(root: Path) -> None:
    assert lc._load_fr_to_en_slug_map("fr") == {}
    assert lc._load_locale_article_slugs("fr") == {}
    assert lc._load_locale_post_index("fr") == {}


def test_malformed_slug_map(root: Path) -> None:
    slugs = root / "_data" / "i18n" / "fr" / "slugs.json"
    slugs.parent.mkdir(parents=True)
    slugs.write_text("{oops", encoding="utf-8")

    assert lc._load_fr_to_en_slug_map("fr") == {}
    assert lc._load_locale_article_slugs("fr") == {}
