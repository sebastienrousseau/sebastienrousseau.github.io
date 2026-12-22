#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Audit Medium syndication entries against canonical English `_posts/<slug>.md`."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLICATIONS = ROOT / "_data" / "medium" / "publications.json"
DEFAULT_POSTS = ROOT / "_posts"
BASE_URL = "https://sebastienrousseau.com"

STORY_ID_RE = re.compile(r"^[0-9a-f]{8,24}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
EXTRA_PUBLICATIONS = frozenset({"profile", "generative-ai"})


def _is_https_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc) and " " not in value


def _validate_publications_block(pubs: Any) -> tuple[set[str], list[str]]:
    if not isinstance(pubs, dict):
        return set(), ["publications.json: 'publications' must be a JSON object"]
    known: set[str] = set(EXTRA_PUBLICATIONS)
    errors: list[str] = []
    for key, meta in sorted(pubs.items()):
        known.add(str(key))
        if not isinstance(meta, dict):
            errors.append(f"publication {key!r}: entry must be an object")
            continue
        for url_field in ("url", "medium"):
            raw = str(meta.get(url_field) or "")
            if not _is_https_url(raw):
                errors.append(f"publication {key!r}: malformed {url_field} URL {raw!r}")
    return known, errors


def _check_slug_target(slug: str, posts_dir: Path) -> list[str]:
    if not SLUG_RE.match(slug):
        return [f"{slug!r}: malformed article slug"]
    if not (posts_dir / f"{slug}.md").is_file():
        return [f"{slug}: missing canonical post {posts_dir / f'{slug}.md'}"]
    return []


def _check_live_from(slug: str, live_from: Any) -> list[str]:
    if live_from is None:
        return []
    try:
        _dt.date.fromisoformat(str(live_from))
    except ValueError:
        return [f"{slug}: malformed live_from ISO date {live_from!r}"]
    return []


def _validate_story(
    slug: str,
    entry: Any,
    posts_dir: Path,
    known_pubs: set[str],
    base_url: str,
) -> tuple[dict[str, Any] | None, list[str]]:
    errors = _check_slug_target(slug, posts_dir)
    if not isinstance(entry, dict):
        errors.append(f"{slug}: story entry must be a JSON object")
        return None, errors

    story_id = str(entry.get("id") or "").strip()
    if not STORY_ID_RE.match(story_id):
        errors.append(f"{slug}: malformed Medium story id {story_id!r}")

    pub = str(entry.get("publication") or "").strip()
    if pub not in known_pubs:
        errors.append(f"{slug}: unknown publication key {pub!r}")

    live_from = entry.get("live_from")
    errors.extend(_check_live_from(slug, live_from))

    story_url = str(entry.get("url") or f"https://medium.com/p/{story_id}")
    if not _is_https_url(story_url):
        errors.append(f"{slug}: malformed story URL {story_url!r}")

    record = {
        "slug": slug,
        "story_id": story_id,
        "publication": pub,
        "story_url": story_url,
        "expected_canonical": f"{base_url.rstrip('/')}/{slug}/",
        "live_from": str(live_from) if live_from is not None else None,
    }
    return record, errors


def audit_medium_canonicals(
    publications_path: Path = DEFAULT_PUBLICATIONS,
    posts_dir: Path = DEFAULT_POSTS,
    base_url: str = BASE_URL,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Audit Medium stories; return `(sorted_records, errors)`."""
    if not publications_path.is_file():
        return [], [f"missing publications file: {publications_path}"]
    try:
        payload = json.loads(publications_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [], [f"invalid JSON in {publications_path}: {exc}"]

    known_pubs, errors = _validate_publications_block(payload.get("publications"))
    stories = payload.get("stories")
    if not isinstance(stories, dict):
        errors.append("publications.json: 'stories' must be a JSON object")
        return [], errors

    records: list[dict[str, Any]] = []
    for slug, entry in sorted(stories.items()):
        rec, story_errs = _validate_story(str(slug), entry, posts_dir, known_pubs, base_url)
        errors.extend(story_errs)
        if rec is not None:
            records.append(rec)
    return records, errors


def format_table(records: list[dict[str, Any]]) -> str:
    """Format audit records as a deterministic Markdown table."""
    lines = [
        "| story_id | publication | story_url | expected_canonical | live_from |",
        "| --- | --- | --- | --- | --- |",
    ]
    for rec in records:
        live = rec["live_from"] or "-"
        lines.append(
            f"| {rec['story_id']} | {rec['publication']} | {rec['story_url']} "
            f"| {rec['expected_canonical']} | {live} |"
        )
    return "\n".join(lines) + "\n"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit Medium canonical mappings.")
    parser.add_argument("--publications", type=Path, default=DEFAULT_PUBLICATIONS)
    parser.add_argument("--posts-dir", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--format", choices=("json", "table"), default="json")
    parser.add_argument("--table", action="store_true", help="Shorthand for --format table.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    records, errors = audit_medium_canonicals(args.publications, args.posts_dir, args.base_url)
    if errors:
        print(f"medium_canonicals: {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    fmt = "table" if args.table else args.format
    if fmt == "table":
        sys.stdout.write(format_table(records))
    else:
        sys.stdout.write(json.dumps(records, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
