# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""One plan in the repository: docs/IMPLEMENTATION-PLAN.md.

By 2026-11-29 three plans from 2026-10-15 sat in docs/ beside each other,
each partly stale, and none was the plan in force. Earlier plans live in
docs/audits/ with a superseded banner; README links the one plan.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PLAN = "IMPLEMENTATION-PLAN.md"


def test_no_other_plan_in_docs() -> None:
    others = [p.name for p in (ROOT / "docs").glob("*plan*.md") if p.name != PLAN]
    others += [p.name for p in (ROOT / "docs").glob("*PLAN*.md") if p.name != PLAN]
    assert not others, f"move these to docs/audits/ with a superseded banner: {sorted(set(others))}"


def test_plan_exists_and_readme_links_it() -> None:
    assert (ROOT / "docs" / PLAN).is_file()
    assert f"(docs/{PLAN})" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_archived_plans_say_they_are_superseded() -> None:
    for p in sorted((ROOT / "docs" / "audits").glob("*plan*.md")):
        head = p.read_text(encoding="utf-8")[:800]
        assert "**Superseded**" in head and PLAN in head, p.name
