# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for the 90-day screen-reader audit freshness check (C10 / P1.27)."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "validation"))

import test_wcag_manual_criteria as wcag


def test_manual_audit_freshness_enforces_90_day_window(tmp_path: Path) -> None:
    assert wcag.check_manual_audit_freshness(tmp_path / "missing", date(2026, 12, 27)) == []
    assert wcag.check_manual_audit_freshness(tmp_path, date(2026, 12, 27)) == []

    (tmp_path / "screen-reader-2026-11-15.md").write_text("# Audit\n", encoding="utf-8")
    assert wcag.check_manual_audit_freshness(tmp_path, date(2026, 12, 27)) == []

    stale = wcag.check_manual_audit_freshness(tmp_path, date(2027, 4, 1))
    assert len(stale) == 1 and "max 90 days" in stale[0]

    (tmp_path / "screen-reader-2026-99-99.md").write_text("# Bad\n", encoding="utf-8")
    invalid = wcag.check_manual_audit_freshness(tmp_path, date(2026, 12, 27))
    assert len(invalid) == 1 and "invalid date" in invalid[0]
