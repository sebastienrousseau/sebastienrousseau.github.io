#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Classify whether a pull request touches only editorial/release-metadata files.

Used by ``.github/workflows/ci.yml`` to run targeted content-fast-path steps
inside required status-check jobs on ``pull_request`` events while keeping
every required check name active and running the full 100 % suite on ``main``
and on any PR that modifies code, layouts, assets, tests, or workflows.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "ACTIVE_NON_EN_LOCALES",
    "ScopeResult",
    "build_parser",
    "classify_paths",
    "main",
]

ACTIVE_NON_EN_LOCALES: frozenset[str] = frozenset({"fr", "de", "es", "ja"})
_LOCALE_ALT: str = "|".join(sorted(ACTIVE_NON_EN_LOCALES))

_EXACT_CONTENT_FILES: frozenset[str] = frozenset(
    {
        "_data/medium/publications.json",
        "project-docs/facts.json",
        "CHANGELOG.md",
        "pyproject.toml",
        "CITATION.cff",
        "docs/seo-runbook.md",
        "docs/WEBSITE-RUNBOOK.md",
    }
)

_DATED_EN_POST_RE = re.compile(r"^_posts/\d{4}-\d{2}-\d{2}-([a-z0-9-]+)\.md$")
_DATED_LOCALE_POST_RE = re.compile(
    rf"^_posts/({_LOCALE_ALT})/\d{{4}}-\d{{2}}-\d{{2}}-([a-z0-9-]+)\.md$"
)
_OTHER_EN_POST_RE = re.compile(r"^_posts/[^/]+\.md$")
_DRAFT_RE = re.compile(r"^_drafts/.+\.md$")
_SLUGS_JSON_RE = re.compile(rf"^_data/i18n/({_LOCALE_ALT})/slugs\.json$")
_RELEASE_NOTE_RE = re.compile(r"^docs/releases/v\d+\.\d+\.\d+\.md$")

_DEFAULT_VISUAL_URLS: tuple[str, ...] = ("/", "/fr/", "/articles/")


@dataclass(frozen=True)
class ScopeResult:
    """Classification verdict and targeted visual audit paths."""

    content_only: bool
    article_urls: tuple[str, ...]


def _is_allowed_content_path(rel_path: str) -> bool:
    if rel_path in _EXACT_CONTENT_FILES:
        return True
    return any(
        pattern.match(rel_path) is not None
        for pattern in (
            _DATED_EN_POST_RE,
            _DATED_LOCALE_POST_RE,
            _OTHER_EN_POST_RE,
            _DRAFT_RE,
            _SLUGS_JSON_RE,
            _RELEASE_NOTE_RE,
        )
    )


def _article_url_for_path(rel_path: str) -> str | None:
    en_match = _DATED_EN_POST_RE.match(rel_path)
    if en_match is not None:
        return f"/{en_match.group(1)}/"
    loc_match = _DATED_LOCALE_POST_RE.match(rel_path)
    if loc_match is not None:
        return f"/{loc_match.group(1)}/{loc_match.group(2)}/"
    return None


def classify_paths(
    changed_files: Sequence[str],
    *,
    event_name: str = "pull_request",
) -> ScopeResult:
    """Return ``content_only=True`` iff ``event_name == 'pull_request'`` and all paths are editorial."""
    cleaned = [p.strip() for p in changed_files if p.strip()]
    if event_name != "pull_request" or not cleaned:
        return ScopeResult(content_only=False, article_urls=_DEFAULT_VISUAL_URLS)
    if not all(_is_allowed_content_path(path) for path in cleaned):
        return ScopeResult(content_only=False, article_urls=_DEFAULT_VISUAL_URLS)

    urls: list[str] = list(_DEFAULT_VISUAL_URLS)
    for path in cleaned:
        url = _article_url_for_path(path)
        if url is not None and url not in urls:
            urls.append(url)
    return ScopeResult(content_only=True, article_urls=tuple(urls))


def _changed_files_from_git(base_ref: str) -> list[str] | None:
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base_ref}...HEAD"],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        default="",
        help="Git base ref for three-dot diff (e.g. FETCH_HEAD).",
    )
    parser.add_argument(
        "--event",
        default="pull_request",
        help="GitHub event name (only pull_request is eligible for content-only).",
    )
    parser.add_argument(
        "--github-output",
        type=Path,
        default=None,
        help="Optional path to $GITHUB_OUTPUT file.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    files: list[str] = []
    if args.base and args.event == "pull_request":
        diff_files = _changed_files_from_git(args.base)
        files = diff_files if diff_files is not None else []
    result = classify_paths(files, event_name=args.event)
    flag = "true" if result.content_only else "false"
    paths_csv = ",".join(result.article_urls)
    print(f"content-only={flag}")
    print(f"visual-paths={paths_csv}")
    if args.github_output is not None:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write(f"content-only={flag}\n")
            handle.write(f"visual-paths={paths_csv}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
