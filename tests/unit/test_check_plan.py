# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/dev/check_plan.py (AGENTS.md section 13.10)."""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import check_plan as cp

VALID_PLAN = """<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# demo-repo - Plan

**Headline summary.**

Lede text.

| Field | Value |
| --- | --- |
| Status | Accepted |
| As of | 2026-12-21 |
| Baseline | `sebastienrousseau/demo-repo` at `abc1234`, release v0.0.1 |
| Owner | Sebastien Rousseau |
| Next review | 2027-01-15 |

**Engineering Scorecard:**

| Category | Score | Gap to 10 |
| --- | --- | --- |
| Architecture and Features | 8 | 2 |
| Performance and Resources | 8 | 2 |
| Security and Supply Chain | 8 | 2 |
| Verification and Reliability | 8 | 2 |
| Product, DX and Observability | 8 | 2 |
| **Average** | **8.0** | |

## 1. Status

| Item | State | Evidence | What Is Left |
| --- | --- | --- | --- |
| P0.1 Item | Open | branch | work |

## 2. Decisions

### Open

| ID | Question | Options | Recommendation | Blocks |
| --- | --- | --- | --- | --- |
| D1 | Choose? | A; B | A | P0.1 |

### Made

| ID | Decision | Date | Effect on the Plan |
| --- | --- | --- | --- |
| D2 | Done (`docs/adr/0001.md`) | 2026-12-01 | Kept |

## 3. Snapshot

Snapshot body line 1.
Snapshot body line 2.

## 4. Commercial Lens

Commercial body line 1.
Commercial body line 2.

## 5. Scored Audit

| # | Category | Score | Evidence | Gate That Holds It |
| --- | --- | --- | --- | --- |
| C1 | Identity and README | 8 | ok | gate |
| C2 | Documentation | 8 | ok | gate |
| C3 | Build and Install UX | 8 | ok | gate |
| C4 | Releases and Pre-built Binaries | 8 | ok | gate |
| C5 | Packaging and Distribution | n/a | site | none |
| C6 | Quality Gates in CI | 8 | ok | gate |
| C7 | Supply Chain and Security | 8 | ok | gate |
| C8 | Community and Governance | 8 | ok | gate |
| | **Average** | **8.0** | | |

## 6. Findings

| ID | Severity | Category | Finding | Evidence | Provenance | Fixed By |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | High | C1 | Defect | file:1 | Verified | P0.1 |
| F2 | Low | C2 | Old claim | doc | Read | wrong premise |

## 7. The Plan

| Item | Mark | State | Change | Done When |
| --- | --- | --- | --- | --- |
| P0.1 Fix defect | Kept | Open | D1 change | passes |
| P0.2 Done item | Kept | Done | shipped | done |

#### P0.1. Fix defect

- **Problem:** F1.
- **Done when:** test passes.

### Release Map

| Release | Phase | Items | Breaking | Categories Lifted | Target |
| --- | --- | --- | --- | --- | --- |
| 0.0.2 | P0 | P0.1 | No | C1 | 2027-01 |

## 8. Risks and Trade-offs

Risks line 1.
Risks line 2.

## 9. Not to Build

Not to build line 1.
Not to build line 2.

## 10. Definition of Done

DoD line 1.
DoD line 2.

## 11. Method and Evidence

Method line 1.
Method line 2.

## 12. Family Members

Family line 1.
Family line 2.

## 13. Sources

Sources line 1.
Sources line 2.

## 14. Plan History

History line 1.
History line 2.
"""


def test_valid_plan_passes_standard_core_and_incubator(tmp_path: Path) -> None:
    today = dt.date(2026, 12, 21)
    assert cp.check(VALID_PLAN, today, "standard") == []
    assert cp.check(VALID_PLAN, today, "core") == []
    assert cp.check(VALID_PLAN, today, "incubator") == []

    plan_file = tmp_path / "IMPLEMENTATION-PLAN.md"
    plan_file.write_text(VALID_PLAN, encoding="utf-8")
    comp = tmp_path / ".compliance.yml"
    comp.write_text("tier: L2\ncriticality: standard\n", encoding="utf-8")
    assert cp.main([str(plan_file), "--compliance", str(comp), "--today", "2026-12-21"]) == 0
    assert cp.main([str(tmp_path / "missing.md")]) == 1
    bad_file = tmp_path / "bad.md"
    bad_file.write_text("# Wrong\n", encoding="utf-8")
    assert cp.main([str(bad_file), "--today", "2026-12-21"]) == 1


def test_plan_error_branches(tmp_path: Path) -> None:
    today = dt.date(2026, 12, 21)
    bad = (
        VALID_PLAN.replace("# demo-repo - Plan", "# Wrong Title")
        .replace("2027-01-15", "2026-11-01")
        .replace("Kept | Open", "Invented | Weird")
        .replace(
            "Fixed By |\n| --- | --- | --- | --- | --- | --- | --- |\n| F1 | High | C1 | Defect | file:1 | Verified | P0.1 |",
            "Fixed By |\n| --- | --- | --- | --- | --- | --- | --- |\n| F1 | High | C1 | Defect | file:1 | Verified | P2.99 |\n| F3 | Low | C1 | Orphan | f | Read | none |",
        )
        .replace("#### P0.1. Fix defect", "#### P0.99. Wrong detail")
        .replace("D1 change", "D99 change")
        .replace("| **Average** | **8.0** |", "| **Average** | **9.5** |")
        .replace("docs/adr/0001.md", "no-adr")
        + "\nLine with \u2014 em dash.\n"
    )
    errs = cp.check(bad, today, "core")
    assert any("title is" in e for e in errs)
    assert any("in the past" in e for e in errs)
    assert any("em dash" in e for e in errs)
    assert any("is not one of" in e for e in errs)
    assert any("unknown item" in e for e in errs)
    assert any("names no plan item" in e for e in errs)
    assert any("no detail block" in e for e in errs)
    assert any("D99" in e for e in errs)
    assert any("average shown" in e for e in errs)
    assert any("core plan links an ADR" in e for e in errs)

    # Empty / minimal text exercises missing tables, bad dates, section mismatch, short sections
    minimal = "# x\n\n## 1. Wrong\nOne line.\n"
    m_errs = cp.check(minimal, today, "standard")
    assert any("Baseline" in e for e in m_errs)
    assert any("sections are" in e for e in m_errs)
    assert any("ISO dates" in e for e in m_errs)
    assert any("Engineering Scorecard" in e for e in m_errs)
    assert any("Repository Standard" in e for e in m_errs)
    assert any("one line" in e for e in m_errs)

    inc_errs = cp.check(minimal, today, "incubator", repo="x")
    assert any("required in full" in e for e in inc_errs)

    # Test criticality fallback and NOT_APPLICABLE
    assert cp.criticality(tmp_path / "no.yml") == "standard"
    na_sec = cp.Section(3, "Snapshot", "This section does not apply: test.\n")
    assert cp._short_error(na_sec, "standard") is None
    inc_opt = cp.Section(3, "Snapshot", "Short.\n")
    assert cp._short_error(inc_opt, "incubator") is None

    # Test date future & >30 days & bad scorecards
    future = VALID_PLAN.replace("2026-12-21", "2026-12-25").replace("2027-01-15", "2027-03-01")
    f_errs = cp.check(future, today, "standard")
    assert any("more than 30 days" in e for e in f_errs)
    assert any("in the future" in e for e in f_errs)

    bad_score = VALID_PLAN.replace(
        "| Architecture and Features | 8 |", "| Architecture and Features | bogus |"
    )
    assert any("whole numbers" in e for e in cp.check(bad_score, today))

    all_na = VALID_PLAN
    for cat in cp.ENGINEERING:
        all_na = all_na.replace(f"| {cat} | 8 |", f"| {cat} | n/a |")
    assert any("no category is scored" in e for e in cp.check(all_na, today))

    no_avg = VALID_PLAN.replace("| **Average** | **8.0** | |\n", "")
    assert any("no Average row" in e for e in cp.check(no_avg, today))

    wrong_cats = VALID_PLAN.replace("Architecture and Features", "Wrong Cat")
    assert any("scorecard categories" in e for e in cp.check(wrong_cats, today))

    unmapped = VALID_PLAN.replace("| 0.0.2 | P0 | P0.1 |", "| 0.0.2 | P0 | P0.2 |")
    assert any("not in the release map" in e for e in cp.check(unmapped, today))

    extra_table = VALID_PLAN.replace(
        "## 6. Findings\n", "## 6. Findings\n\n| ColA | ColB |\n| --- | --- |\n| 1 | 2 |\n"
    )
    assert cp.check(extra_table, today) == []

    no_crit = tmp_path / "nocrit.yml"
    no_crit.write_text("tier: L2\n", encoding="utf-8")
    assert cp.criticality(no_crit) == "standard"
