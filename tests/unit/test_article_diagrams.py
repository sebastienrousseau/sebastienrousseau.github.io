# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Every article from the rule's adoption on carries a Mermaid diagram.

WEBSITE-STANDARD.md section 4, "A diagram for every article", enforced
here on every locale, with the same test ``check_voice.check_diagram``
applies before publishing. Articles dated before the adoption predate
the rule and are not back-filled by this gate.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import check_voice as cv

ROOT = Path(__file__).resolve().parents[2]
ADOPTED = dt.date(2026, 12, 17)
_DATED_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-")
_DIAGRAM = "```mermaid\nflowchart LR\n    A --> B\n    B --> C\n```\n"


def _date_of(path: Path) -> dt.date | None:
    match = _DATED_RE.match(path.name)
    return dt.date(*map(int, match.groups())) if match else None


def missing_diagrams(posts: Path, adopted: dt.date) -> list[str]:
    """Dated articles on or after ``adopted``, in any locale, with no diagram."""
    missing = []
    for path in sorted(posts.rglob("*.md")):
        day = _date_of(path)
        if day is None or day < adopted:
            continue
        if cv.check_diagram(path.read_text(encoding="utf-8")):
            missing.append(path.relative_to(posts).as_posix())
    return missing


def test_every_new_article_has_a_diagram() -> None:
    missing = missing_diagrams(ROOT / "_posts", ADOPTED)
    assert not missing, (
        "articles without a Mermaid diagram (WEBSITE-STANDARD.md section 4): " + ", ".join(missing)
    )


def test_the_gate_flags_new_articles_in_any_locale(tmp_path: Path) -> None:
    (tmp_path / "fr").mkdir()
    (tmp_path / "2026-12-16-before.md").write_text("# Old\n", encoding="utf-8")
    (tmp_path / "2026-12-17-with.md").write_text("# New\n\n" + _DIAGRAM, encoding="utf-8")
    (tmp_path / "2026-12-18-without.md").write_text("# New\n", encoding="utf-8")
    (tmp_path / "fr" / "2026-12-18-sans.md").write_text("# Neuf\n", encoding="utf-8")
    (tmp_path / "about.md").write_text("# About\n", encoding="utf-8")
    assert missing_diagrams(tmp_path, ADOPTED) == ["2026-12-18-without.md", "fr/2026-12-18-sans.md"]


def test_a_stub_block_is_not_a_diagram() -> None:
    assert cv.check_diagram(_DIAGRAM) == []
    assert cv.check_diagram("```mermaid\nflowchart LR\n```\n")
    assert cv.check_diagram("```mermaid\nflowchart LR\n%% A --> B\n%% B --> C\n```\n")
    assert cv.check_diagram("```text\nflowchart LR\n    A --> B\n    B --> C\n```\n")
