# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""backfill_seo_title: every post gets the ``seo_title`` the layouts'
``<title>`` reads (plan F36, WP-SEO1)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import backfill_seo_title as bst


def test_copies_the_title_line_verbatim() -> None:
    text = '---\n# comment\ntitle: "Bitcoin: \\"A\\" Year"\nlayout: x\n---\nbody title: y\n'
    out = bst.with_seo_title(text)
    assert out == (
        '---\n# comment\ntitle: "Bitcoin: \\"A\\" Year"\n'
        'seo_title: "Bitcoin: \\"A\\" Year"\nlayout: x\n---\nbody title: y\n'
    )


def test_keeps_an_existing_seo_title() -> None:
    text = '---\nseo_title: "Short"\ntitle: "A much longer headline"\n---\nx\n'
    assert bst.with_seo_title(text) == text


def test_leaves_files_without_front_matter_or_title_alone() -> None:
    assert bst.with_seo_title("no front matter\n") == "no front matter\n"
    assert bst.with_seo_title("---\nlayout: x\n---\n") == "---\nlayout: x\n---\n"
    assert bst.with_seo_title("---\ntitle: x\n") == "---\ntitle: x\n"


def test_ignores_keys_that_only_end_in_title() -> None:
    text = '---\nitem_title: "I"\ntitle: "T"\n---\n'
    assert bst.with_seo_title(text) == '---\nitem_title: "I"\ntitle: "T"\nseo_title: "T"\n---\n'


def test_keeps_crlf_line_endings() -> None:
    text = "---\r\ntitle: T\r\n---\r\n"
    assert bst.with_seo_title(text) == "---\r\ntitle: T\r\nseo_title: T\r\n---\r\n"


def test_backfill_counts_and_is_idempotent(tmp_path: Path) -> None:
    (tmp_path / "fr").mkdir()
    (tmp_path / "a.md").write_text('---\ntitle: "A"\n---\n', encoding="utf-8")
    (tmp_path / "fr" / "b.md").write_text(
        '---\nseo_title: "B"\ntitle: "Bb"\n---\n', encoding="utf-8"
    )
    (tmp_path / "README.md").write_text("# readme\n", encoding="utf-8")
    assert bst.backfill(tmp_path) == 1
    assert bst.backfill(tmp_path) == 0
    assert 'seo_title: "A"' in (tmp_path / "a.md").read_text(encoding="utf-8")


def test_main_rejects_missing_dir(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["backfill_seo_title", "--dir", str(tmp_path / "nope")])
    assert bst.main() == 1
    assert "is not a directory" in capsys.readouterr().err


def test_main_reports(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "a.md").write_text('---\ntitle: "A"\n---\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["backfill_seo_title", "--dir", str(tmp_path)])
    assert bst.main() == 0
    assert f"added seo_title to 1 post(s) in {tmp_path}" in capsys.readouterr().out
