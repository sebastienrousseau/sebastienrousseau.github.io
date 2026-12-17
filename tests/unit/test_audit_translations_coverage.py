# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""audit_translations.main(): the per-locale summary, the per-file detail
list and the ``--fail`` / ``--summary-only`` switches, run against a tmp tree.
"""

from __future__ import annotations

import sys
from pathlib import Path

import audit_translations as aud
import pytest


def _tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, defective: bool) -> Path:
    posts = tmp_path / "_posts"
    (posts / "fr").mkdir(parents=True)
    (posts / "de").mkdir()
    (posts / "fr" / "2026-01-01-a.md").write_text("Un corps traduit.\n", encoding="utf-8")
    if defective:
        (posts / "de" / "2026-01-01-b.md").write_text(
            "<!-- translation-stub -->\nTranslation pending\n", encoding="utf-8"
        )
        (posts / "fr" / "2026-01-02-c.md").write_text("DRAFT translation\n", encoding="utf-8")
    monkeypatch.setattr(aud, "ROOT", tmp_path)
    monkeypatch.setattr(aud, "POSTS", posts)
    return posts


def test_main_reports_defects_by_locale_and_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _tree(tmp_path, monkeypatch, defective=True)
    monkeypatch.setattr(sys, "argv", ["audit_translations"])
    assert aud.main() == 0, "without --fail a defect is reported, not fatal"
    out = capsys.readouterr().out
    assert "Translation audit defects by locale:\n" in out
    assert "  de: stub_marker=1, translation_pending=1" in out
    assert "  fr: draft_translation=1" in out
    assert "\nFiles:" in out
    assert "  _posts/de/2026-01-01-b.md: stub_marker, translation_pending" in out
    assert "  _posts/fr/2026-01-02-c.md: draft_translation" in out
    assert "2026-01-01-a.md" not in out, "a clean file is never listed"


def test_main_fail_flag_exits_non_zero_on_defects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _tree(tmp_path, monkeypatch, defective=True)
    monkeypatch.setattr(sys, "argv", ["audit_translations", "--fail"])
    assert aud.main() == 1
    capsys.readouterr()


def test_main_summary_only_omits_the_file_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _tree(tmp_path, monkeypatch, defective=True)
    monkeypatch.setattr(sys, "argv", ["audit_translations", "--summary-only"])
    assert aud.main() == 0
    out = capsys.readouterr().out
    assert "  de: " in out
    assert "Files:" not in out


def test_main_clean_tree_reports_none_and_passes_the_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _tree(tmp_path, monkeypatch, defective=False)
    monkeypatch.setattr(sys, "argv", ["audit_translations", "--fail"])
    assert aud.main() == 0
    out = capsys.readouterr().out
    assert out.strip() == "Translation audit defects by locale: none"
