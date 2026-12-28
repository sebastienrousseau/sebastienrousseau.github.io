# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/postbuild/recolor_syntect_aaa.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import recolor_syntect_aaa as rsa


def test_recolor_tree_rewrites_syntect_and_skips_plain_pages(tmp_path: Path) -> None:
    plain = tmp_path / "plain.html"
    plain.write_text('<p style="color:#65737e">untouched</p>', encoding="utf-8")

    code = tmp_path / "code.html"
    code.write_text(
        '<pre style="background-color:#2b303b;">'
        '<span style="color:#65737e;">// comment</span>'
        '<span style="color:#bf616a;">err</span></pre>',
        encoding="utf-8",
    )

    assert rsa.main(["--public-dir", str(tmp_path)]) == 0
    assert plain.read_text(encoding="utf-8") == '<p style="color:#65737e">untouched</p>'
    updated = code.read_text(encoding="utf-8")
    assert "background-color:#000000" in updated
    assert "color:#aab8cc" in updated
    assert "color:#ff8a93" in updated
    # Idempotent on second run.
    assert rsa.recolor_tree(tmp_path) == (0, 0)
