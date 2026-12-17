# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Branch coverage for build_agent_api.collect_posts: a dated post whose
frontmatter does not parse is skipped rather than published empty."""

from __future__ import annotations

from pathlib import Path

import build_agent_api as baa
import pytest


def test_collect_posts_skips_dated_post_without_frontmatter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-01-01-kept.md").write_text("---\ntitle: Kept\n---\nbody\n", encoding="utf-8")
    (posts / "2026-01-02-broken.md").write_text("no frontmatter\n", encoding="utf-8")
    (posts / "index.md").write_text("---\ntitle: Hub\n---\n", encoding="utf-8")
    monkeypatch.setattr(baa, "POSTS", posts)
    monkeypatch.setattr(baa, "PUBLIC", tmp_path / "public")
    monkeypatch.setattr(baa, "SIGSTORE", tmp_path / "sigstore")
    monkeypatch.setattr(baa, "TOPICS", {})
    monkeypatch.setattr(
        baa, "read_frontmatter", lambda stem: {"title": "Kept"} if stem.endswith("kept") else {}
    )

    records = baa.collect_posts()

    assert [r["slug"] for r in records] == ["2026-01-01-kept"]
    assert records[0]["title"] == "Kept"
