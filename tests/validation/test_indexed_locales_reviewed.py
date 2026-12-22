#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Gate: every non-English locale in `_data/seo/locale-indexing.json` (`indexed`)
must have zero `"reviewed": false` flags in `_data/i18n/<lang>/*.json` and complete
translated articles in `_posts/<lang>/` for every active dated English post.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATED_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+$")
STUB_MARKER = "<!-- translation-stub -->"


def _find_unreviewed_paths(node: Any, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        for key, val in node.items():
            if str(key).startswith("_"):
                continue
            path = f"{prefix}.{key}" if prefix else str(key)
            if key == "reviewed" and val is not True:
                found.append(f"{path}={val!r}")
            else:
                found.extend(_find_unreviewed_paths(val, path))
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            found.extend(_find_unreviewed_paths(item, f"{prefix}[{idx}]"))
    return found


def _check_i18n_review_flags(i18n_lang_dir: Path, lang: str) -> list[str]:
    if not i18n_lang_dir.is_dir():
        return [f"[{lang}] missing i18n directory: {i18n_lang_dir}"]
    json_files = sorted(i18n_lang_dir.glob("*.json"))
    if not json_files:
        return [f"[{lang}] no JSON files under {i18n_lang_dir}"]
    defects: list[str] = []
    for jf in json_files:
        try:
            payload = json.loads(jf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            defects.append(f"[{lang}] {jf.name}: invalid JSON ({exc})")
            continue
        defects.extend(
            f"[{lang}] {jf.name}: unreviewed entry {hit}" for hit in _find_unreviewed_paths(payload)
        )
    return defects


def _check_translated_articles(root: Path, lang: str, en_slugs: list[str]) -> list[str]:
    slugs_path = root / "_data" / "i18n" / lang / "slugs.json"
    if not slugs_path.is_file():
        return [f"[{lang}] missing slug map: {slugs_path}"]
    try:
        slug_data = json.loads(slugs_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"[{lang}] invalid slugs.json ({exc})"]

    article_map = slug_data.get("articles")
    if not isinstance(article_map, dict):
        return [f"[{lang}] slugs.json missing 'articles' object"]

    defects: list[str] = []
    lang_posts = root / "_posts" / lang
    for en_slug in en_slugs:
        native_slug = article_map.get(en_slug)
        if not isinstance(native_slug, str) or not native_slug.strip():
            defects.append(f"[{lang}] missing article slug mapping for {en_slug}")
            continue
        tr_file = lang_posts / f"{native_slug}.md"
        if not tr_file.is_file():
            defects.append(f"[{lang}] missing translated post file _posts/{lang}/{native_slug}.md")
            continue
        text = tr_file.read_text(encoding="utf-8", errors="ignore")
        if STUB_MARKER in text:
            defects.append(f"[{lang}] translation stub remains in _posts/{lang}/{native_slug}.md")
    return defects


def check_indexed_locales(root: Path = ROOT) -> list[str]:
    """Return human-readable defects for any unreviewed or incomplete indexed locale."""
    policy_path = root / "_data" / "seo" / "locale-indexing.json"
    if not policy_path.is_file():
        return [f"missing locale indexing policy: {policy_path}"]
    try:
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid locale-indexing.json ({exc})"]

    indexed = policy.get("indexed")
    if not isinstance(indexed, list) or "en" not in indexed:
        return ["locale-indexing.json must contain an 'indexed' list including 'en'"]

    posts_dir = root / "_posts"
    en_slugs = (
        sorted(p.stem for p in posts_dir.glob("*.md") if DATED_SLUG_RE.match(p.stem))
        if posts_dir.is_dir()
        else []
    )

    defects: list[str] = []
    for raw_code in indexed:
        code = str(raw_code).strip()
        if code == "en":
            continue
        defects.extend(_check_i18n_review_flags(root / "_data" / "i18n" / code, code))
        defects.extend(_check_translated_articles(root, code, en_slugs))
    return defects


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify indexed locales are reviewed and complete."
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    defects = check_indexed_locales(args.root)
    if defects:
        print(
            f"indexed-locales-reviewed: {len(defects)} review/completeness defect(s):",
            file=sys.stderr,
        )
        for line in defects[:40]:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print("ok: all indexed non-English locales are reviewed and complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
