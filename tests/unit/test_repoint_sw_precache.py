# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/postbuild/repoint_sw_precache.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import repoint_sw_precache as rsw


def test_repoint_precache_rewrites_and_verifies_entries(tmp_path: Path) -> None:
    (tmp_path / "main.abc123.js").write_text("console.log(1);", encoding="utf-8")
    (tmp_path / "highlight.def456.css").write_text("body{}", encoding="utf-8")
    sw_src = 'const PRECACHE = ["/", "/main.js", "/highlight.css"];\n'
    (tmp_path / "sw.js").write_text(sw_src, encoding="utf-8")
    (tmp_path / "sw.999.js").write_text(sw_src, encoding="utf-8")

    assert rsw.main(["--public-dir", str(tmp_path)]) == 0
    assert '"/main.abc123.js"' in (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert '"/highlight.def456.css"' in (tmp_path / "sw.999.js").read_text(encoding="utf-8")
    # Idempotent on second run.
    assert rsw.repoint_precache(tmp_path) == (0, [])


def test_repoint_precache_handles_ambiguous_missing_and_absent_sw(tmp_path: Path) -> None:
    assert rsw.main(["--public-dir", str(tmp_path)]) == 0

    (tmp_path / "sw.js").write_text("const OTHER = 1;\n", encoding="utf-8")
    assert rsw.repoint_precache(tmp_path) == (0, [])

    (tmp_path / "sw.js").write_text('const PRECACHE = ["/missing.js"];\n', encoding="utf-8")
    assert rsw.main(["--public-dir", str(tmp_path)]) == 1

    (tmp_path / "main.aaa.js").write_text("", encoding="utf-8")
    (tmp_path / "main.bbb.js").write_text("", encoding="utf-8")
    assert rsw.main(["--public-dir", str(tmp_path)]) == 1
