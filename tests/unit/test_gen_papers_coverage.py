# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""gen_papers.main refuses a research.md without frontmatter delimiters."""

from __future__ import annotations

from pathlib import Path

import gen_papers as gp
import pytest


def test_main_requires_frontmatter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "research.md"
    src.write_text("---\ntitle: only one delimiter\n", encoding="utf-8")
    monkeypatch.setattr(gp, "SRC", src)

    with pytest.raises(SystemExit, match=r"frontmatter delimiters in research\.md"):
        gp.main()
    assert src.read_text(encoding="utf-8") == "---\ntitle: only one delimiter\n"
