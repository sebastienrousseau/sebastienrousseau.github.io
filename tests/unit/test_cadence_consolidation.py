# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/editorial/check_cadence.py consolidation gate."""

from __future__ import annotations

from pathlib import Path

import check_cadence as cc


def _write_md(path: Path, extra_fm: str = "") -> Path:
    fm = f'---\ntitle: "Test Article"\ndate: "2026-12-22"\n{extra_fm}---\n\n# Test Article\n\nBody.\n'
    path.write_text(fm, encoding="utf-8")
    return path


def test_posts_on_or_before_cutoff_are_exempt_in_repo_scan(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    drafts = tmp_path / "_drafts"
    posts.mkdir()
    drafts.mkdir()
    _write_md(posts / "2026-12-21-cutoff-day-article.md")
    _write_md(posts / "2026-11-01-older-article.md")

    assert cc.check_repository(posts, drafts) == []


def test_post_after_cutoff_requires_canonical_true_or_valid_displaces(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    drafts = tmp_path / "_drafts"
    posts.mkdir()
    drafts.mkdir()
    _write_md(posts / "2026-10-01-legacy-guide.md")
    _write_md(posts / "2026-12-22-missing-declaration.md")

    defects = cc.check_repository(posts, drafts)
    assert len(defects) == 1
    assert "2026-12-22-missing-declaration.md" in defects[0]

    # String "true" is rejected: must be YAML boolean true
    _write_md(posts / "2026-12-22-missing-declaration.md", 'canonical: "true"\n')
    assert len(cc.check_repository(posts, drafts)) == 1

    # Boolean canonical: true passes
    _write_md(posts / "2026-12-22-missing-declaration.md", "canonical: true\n")
    assert cc.check_repository(posts, drafts) == []


def test_displaces_must_reference_existing_post_slug(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    drafts = tmp_path / "_drafts"
    posts.mkdir()
    drafts.mkdir()
    _write_md(posts / "2026-05-01-old-post.md")

    # Missing target slug fails
    _write_md(drafts / "2026-12-04-queued-draft.md", 'displaces: "2026-05-01-does-not-exist"\n')
    defects = cc.check_repository(posts, drafts)
    assert len(defects) == 1
    assert "2026-05-01-does-not-exist" in defects[0]

    # Valid existing target slug passes
    _write_md(drafts / "2026-12-04-queued-draft.md", 'displaces: "2026-05-01-old-post"\n')
    assert cc.check_repository(posts, drafts) == []


def test_every_dated_draft_is_checked_even_if_dated_before_cutoff(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    drafts = tmp_path / "_drafts"
    posts.mkdir()
    drafts.mkdir()
    draft = _write_md(drafts / "2026-12-04-early-draft.md")

    assert cc.main(["--posts-dir", str(posts), "--drafts-dir", str(drafts)]) == 1
    _write_md(draft, "canonical: true\n")
    assert cc.main(["--posts-dir", str(posts), "--drafts-dir", str(drafts)]) == 0
    assert cc.main([str(draft), "--posts-dir", str(posts)]) == 0


def test_real_repository_passes_cadence_gate() -> None:
    real_root = Path(__file__).resolve().parents[2]
    assert cc.check_repository(real_root / "_posts", real_root / "_drafts") == []


def test_malformed_frontmatter_self_displaces_and_missing_cli_file(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()

    # Unreadable path (directory instead of file triggers OSError)
    assert cc.check_file(posts, posts) != []

    no_fm = tmp_path / "2026-12-25-no-fm.md"
    no_fm.write_text("# No frontmatter\n", encoding="utf-8")
    assert "missing or invalid YAML" in cc.check_file(no_fm, posts)[0]

    unclosed = tmp_path / "2026-12-25-unclosed.md"
    unclosed.write_text("---\ntitle: Unclosed\n", encoding="utf-8")
    assert "missing or invalid YAML" in cc.check_file(unclosed, posts)[0]

    bad_yaml = tmp_path / "2026-12-25-bad-yaml.md"
    bad_yaml.write_text("---\ntitle: [unterminated\n---\n", encoding="utf-8")
    assert "missing or invalid YAML" in cc.check_file(bad_yaml, posts)[0]

    self_disp = posts / "2026-12-25-self.md"
    _write_md(self_disp, 'displaces: "2026-12-25-self"\n')
    assert "cannot reference itself" in cc.check_file(self_disp, posts)[0]

    assert cc.main([str(tmp_path / "missing.md"), "--posts-dir", str(posts)]) == 1
