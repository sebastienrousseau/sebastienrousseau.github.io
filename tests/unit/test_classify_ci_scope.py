# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Unit tests for scripts/dev/classify_ci_scope.py."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import classify_ci_scope as ccs


def test_classify_paths_content_only_pr_extracts_locale_urls() -> None:
    res = ccs.classify_paths(
        [
            "_posts/2026-12-24-quantum-safe-banking.md",
            "_posts/fr/2026-12-24-banque-post-quantique.md",
            "_posts/ja/2026-12-24-quantum-safe-banking.md",
            "_posts/index.md",
            "_drafts/scratch.md",
            "_data/i18n/fr/slugs.json",
            "_data/medium/publications.json",
            "project-docs/facts.json",
            "CHANGELOG.md",
            "pyproject.toml",
            "CITATION.cff",
            "docs/releases/v0.0.87.md",
            "docs/seo-runbook.md",
            "docs/WEBSITE-RUNBOOK.md",
        ],
        event_name="pull_request",
    )
    assert res.content_only is True
    assert res.article_urls == (
        "/",
        "/fr/",
        "/articles/",
        "/quantum-safe-banking/",
        "/fr/banque-post-quantique/",
        "/ja/quantum-safe-banking/",
    )


def test_active_non_en_locales_drives_locale_patterns() -> None:
    assert set(ccs.ACTIVE_NON_EN_LOCALES) == {"fr", "de", "es", "ja"}
    assert "ACTIVE_NON_EN_LOCALES" in ccs.__all__
    for locale in sorted(ccs.ACTIVE_NON_EN_LOCALES):
        res = ccs.classify_paths(
            [
                f"_posts/{locale}/2026-12-24-localized-slug.md",
                f"_data/i18n/{locale}/slugs.json",
            ],
            event_name="pull_request",
        )
        assert res.content_only is True
        assert f"/{locale}/localized-slug/" in res.article_urls


def test_classify_paths_rejects_code_layout_empty_and_non_pr_events() -> None:
    assert ccs.classify_paths([], event_name="pull_request").content_only is False
    assert (
        ccs.classify_paths(
            ["_posts/2026-12-24-post.md"],
            event_name="push",
        ).content_only
        is False
    )
    for non_content in (
        "scripts/editorial/preflight_article.py",
        "_layouts/post.html",
        "workers/lang-router.js",
        ".github/workflows/ci.yml",
        "_posts/zh/2026-12-24-retired-locale.md",
    ):
        res = ccs.classify_paths(
            ["_posts/2026-12-24-post.md", non_content],
            event_name="pull_request",
        )
        assert res.content_only is False


def test_cli_writes_github_output_from_git_diff_and_handles_git_error(
    tmp_path: Path,
) -> None:
    gh_out = tmp_path / "gh_output.txt"
    fake_proc = subprocess.CompletedProcess(
        args=["git"],
        returncode=0,
        stdout="_posts/2026-12-24-fast-lane.md\n_posts/de/2026-12-24-fast-lane-de.md\n\n",
        stderr="",
    )
    with patch.object(ccs.subprocess, "run", return_value=fake_proc):
        rc = ccs.main(
            [
                "--base",
                "FETCH_HEAD",
                "--event",
                "pull_request",
                "--github-output",
                str(gh_out),
            ]
        )
    assert rc == 0
    lines = gh_out.read_text(encoding="utf-8").splitlines()
    assert "content-only=true" in lines
    assert "visual-paths=/,/fr/,/articles/,/fast-lane/,/de/fast-lane-de/" in lines

    gh_out_err = tmp_path / "gh_output_err.txt"
    err_proc = subprocess.CompletedProcess(
        args=["git"],
        returncode=128,
        stdout="",
        stderr="fatal: bad revision",
    )
    with patch.object(ccs.subprocess, "run", return_value=err_proc):
        rc_err = ccs.main(
            [
                "--base",
                "MISSING_REF",
                "--event",
                "pull_request",
                "--github-output",
                str(gh_out_err),
            ]
        )
    assert rc_err == 0
    assert "content-only=false" in gh_out_err.read_text(encoding="utf-8").splitlines()
    assert ccs.main(["--event", "push"]) == 0
