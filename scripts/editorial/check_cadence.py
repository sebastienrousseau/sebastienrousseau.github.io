#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Editorial cadence and consolidation gate.

Every dated English article in `_posts/` with filename date after `2026-12-21`
and every dated draft in `_drafts/` must declare either:
  * `canonical: true` (YAML boolean True) for a net-new canonical piece, OR
  * `displaces: "<existing-slug>"` referencing an existing `_posts/<slug>.md`.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POSTS = ROOT / "_posts"
DEFAULT_DRAFTS = ROOT / "_drafts"
CUTOFF_DATE = "2026-12-21"

DATED_FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)$")


def _parse_frontmatter_yaml(path: Path) -> dict[str, Any] | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        return None
    try:
        parsed = yaml.safe_load("\n".join(lines[1:close]))
    except yaml.YAMLError:
        return None
    return parsed if isinstance(parsed, dict) else None


def check_file(path: Path, posts_dir: Path) -> list[str]:
    """Validate consolidation front matter on a single Markdown file."""
    fm = _parse_frontmatter_yaml(path)
    label = path.name
    if fm is None:
        return [f"{label}: missing or invalid YAML front matter"]

    canonical = fm.get("canonical")
    displaces = fm.get("displaces")

    has_canonical = isinstance(canonical, bool) and canonical is True
    has_displaces = isinstance(displaces, str) and bool(displaces.strip())

    if has_displaces:
        target_slug = str(displaces).strip().removesuffix(".md")
        if target_slug == path.stem:
            return [f"{label}: `displaces` cannot reference itself ({target_slug!r})"]
        target_file = posts_dir / f"{target_slug}.md"
        if not target_file.is_file():
            return [
                f"{label}: `displaces: {target_slug!r}` does not match an existing "
                f"article in {posts_dir}/{target_slug}.md"
            ]
        return []

    if has_canonical:
        return []

    if canonical is not None:
        return [
            f"{label}: `canonical` must be YAML boolean `true` (got {canonical!r}), "
            'or set `displaces: "<existing-slug>"`'
        ]
    return [
        f"{label}: missing consolidation declaration; add `canonical: true` "
        'or `displaces: "<existing-slug>"` to front matter'
    ]


def check_repository(
    posts_dir: Path = DEFAULT_POSTS,
    drafts_dir: Path = DEFAULT_DRAFTS,
    cutoff_date: str = CUTOFF_DATE,
) -> list[str]:
    """Validate all post-cutoff English articles and all queued dated drafts."""
    defects: list[str] = []
    if posts_dir.is_dir():
        for post in sorted(posts_dir.glob("*.md")):
            match = DATED_FILE_RE.match(post.stem)
            if match and match.group(1) > cutoff_date:
                defects.extend(check_file(post, posts_dir))
    if drafts_dir.is_dir():
        for draft in sorted(drafts_dir.glob("*.md")):
            if DATED_FILE_RE.match(draft.stem):
                defects.extend(check_file(draft, posts_dir))
    return defects


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify canonical/displaces consolidation front matter."
    )
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="Optional explicit draft/post file(s) to check.",
    )
    parser.add_argument("--posts-dir", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--drafts-dir", type=Path, default=DEFAULT_DRAFTS)
    parser.add_argument("--cutoff-date", default=CUTOFF_DATE)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    defects: list[str] = []
    if args.files:
        for target in args.files:
            if not target.is_file():
                defects.append(f"{target}: file not found")
            else:
                defects.extend(check_file(target, args.posts_dir))
    else:
        defects = check_repository(args.posts_dir, args.drafts_dir, args.cutoff_date)

    if defects:
        print(f"check_cadence: {len(defects)} consolidation defect(s):", file=sys.stderr)
        for item in defects:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print("ok: cadence and consolidation declarations valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
