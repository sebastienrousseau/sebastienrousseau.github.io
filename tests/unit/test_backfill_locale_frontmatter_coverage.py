# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""backfill_locale_frontmatter.main() over a tmp ``_posts`` tree: which
files it skips, and that a candidate still in English is never written.
"""

from __future__ import annotations

from pathlib import Path

import backfill_locale_frontmatter as bf
import pytest

_FR_POST = """---
title: "The future of payments in the bank"
excerpt: "The future of payments is in the cloud and the bank"
---

# Le futur des paiements à la banque

<p class="post-lead-tldr"><strong>TL;DR</strong> The future of payments is in the cloud.</p>
"""


@pytest.fixture
def posts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "_posts"
    (root / "fr").mkdir(parents=True)
    monkeypatch.setattr(bf, "ROOT", tmp_path)
    monkeypatch.setattr(bf, "POSTS", root)
    monkeypatch.setattr(bf, "LOCALES", ["fr", "de"])  # de has no directory
    return root


def test_fix_one_returns_none_without_frontmatter(posts: Path) -> None:
    md = posts / "fr" / "2026-01-01-x.md"
    md.write_text("# Titre\n\nPas de frontmatter.\n", encoding="utf-8")
    assert bf._fix_one(md, "fr") is None
    assert md.read_text(encoding="utf-8") == "# Titre\n\nPas de frontmatter.\n"


def test_english_excerpt_candidate_is_dropped_but_title_is_written(posts: Path) -> None:
    md = posts / "fr" / "2026-01-01-x.md"
    md.write_text(_FR_POST, encoding="utf-8")
    summary = bf._fix_one(md, "fr")
    assert summary == 'title→"Le futur des paiements à la banque"'
    text = md.read_text(encoding="utf-8")
    assert 'title: "Le futur des paiements à la banque"' in text
    # The TL;DR is still English, so the English excerpt stays as it was.
    assert 'excerpt: "The future of payments is in the cloud and the bank"' in text


def test_locale_candidates_rejects_an_english_tldr() -> None:
    fm, body = bf._split_frontmatter(_FR_POST)
    title, excerpt = bf._locale_candidates(fm, body, "fr")
    assert title == "Le futur des paiements à la banque"
    assert excerpt is None


def test_main_skips_undated_files_and_counts_only_dated_ones(
    posts: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    undated = posts / "fr" / "index.md"
    undated.write_text(_FR_POST, encoding="utf-8")
    (posts / "fr" / "2026-01-01-x.md").write_text(_FR_POST, encoding="utf-8")
    (posts / "fr" / "2026-01-02-y.md").write_text("no frontmatter\n", encoding="utf-8")
    assert bf.main() == 0
    out = capsys.readouterr().out
    assert "_posts/fr/2026-01-01-x.md: title→" in out
    assert "rewrote 1 file(s) out of 2 scanned" in out
    assert undated.read_text(encoding="utf-8") == _FR_POST, "an undated file is never touched"
