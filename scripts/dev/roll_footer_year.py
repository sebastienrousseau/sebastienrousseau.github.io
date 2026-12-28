#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Prepare and execute the annual footer copyright year rollover.

Updates only copyright lines in:
- Markdown frontmatter (``copyright:`` lines under ``_posts/``)
- Locale string tables (``_data/i18n/*/strings.json`` keys ``footer.copyright``
  and ``feeds.channelCopyright``)
- Locale chrome patch tables (``_data/i18n/*/chrome_patches.json`` entries that
  match copyright year ranges)

Never touches article prose, publication dates, or ``SPDX-FileCopyrightText``
headers. Supports both ASCII digits and Bengali digits (e.g. ``2026`` and
``২০২৬``) so every locale rolls cleanly in one deterministic pass.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_BENGALI_TRANS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_COPYRIGHT_KEYS = ("footer.copyright", "feeds.channelCopyright")


def _year_pairs(from_year: int, to_year: int) -> tuple[tuple[str, str], tuple[str, str]]:
    """Return ``(from, to)`` year strings in ASCII and Bengali numerals."""
    src_ascii, dst_ascii = str(from_year), str(to_year)
    return (
        (src_ascii, dst_ascii),
        (src_ascii.translate(_BENGALI_TRANS), dst_ascii.translate(_BENGALI_TRANS)),
    )


def _replace_year_in_line(line: str, pairs: tuple[tuple[str, str], tuple[str, str]]) -> str:
    """Replace end-year tokens inside a single copyright string."""
    out = line
    for src, dst in pairs:
        out = re.sub(rf"(-\s*){re.escape(src)}\b", rf"\g<1>{dst}", out)
    return out


def _roll_markdown_file(
    path: Path, pairs: tuple[tuple[str, str], tuple[str, str]], apply: bool
) -> bool:
    """Update only the ``copyright:`` frontmatter line of a Markdown file."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return False
    end = text.find("\n---\n", 4)
    if end == -1:
        return False
    fm = text[4:end]
    new_lines: list[str] = []
    changed = False
    for line in fm.splitlines():
        if line.startswith("copyright:"):
            updated = _replace_year_in_line(line, pairs)
            if updated != line:
                changed = True
            new_lines.append(updated)
        else:
            new_lines.append(line)
    if changed and apply:
        path.write_text("---\n" + "\n".join(new_lines) + text[end:], encoding="utf-8")
    return changed


def _roll_strings_json(
    path: Path, pairs: tuple[tuple[str, str], tuple[str, str]], apply: bool
) -> bool:
    """Update ``footer.copyright`` and ``feeds.channelCopyright`` in strings.json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = False
    for key in _COPYRIGHT_KEYS:
        val = data.get(key)
        if isinstance(val, str):
            updated = _replace_year_in_line(val, pairs)
            if updated != val:
                data[key] = updated
                changed = True
    if changed and apply:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def _roll_patch_entry(pair: object, pairs: tuple[tuple[str, str], tuple[str, str]]) -> bool:
    """Update a single ``[pattern, replacement]`` copyright entry in place."""
    if not (isinstance(pair, list) and len(pair) == 2):
        return False
    left, right = str(pair[0]), str(pair[1])
    if "Copyright" not in left and "2007" not in left:
        return False
    new_left = _replace_year_in_line(left, pairs)
    new_right = _replace_year_in_line(right, pairs)
    if new_left == left and new_right == right:
        return False
    pair[0], pair[1] = new_left, new_right
    return True


def _roll_chrome_patches(
    path: Path, pairs: tuple[tuple[str, str], tuple[str, str]], apply: bool
) -> bool:
    """Update copyright year replacements inside ``chrome_patches.json``."""
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = False
    for entries in data.values():
        if isinstance(entries, list):
            for pair in entries:
                changed = _roll_patch_entry(pair, pairs) or changed
    if changed and apply:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def roll_repo(
    root: Path, from_year: int, to_year: int, *, apply: bool = False
) -> dict[str, list[Path]]:
    """Scan (and optionally update) footer copyright lines under ``root``."""
    pairs = _year_pairs(from_year, to_year)
    touched: dict[str, list[Path]] = {"posts": [], "strings": [], "chrome_patches": []}

    posts_dir = root / "_posts"
    if posts_dir.is_dir():
        for md in sorted(posts_dir.rglob("*.md")):
            if _roll_markdown_file(md, pairs, apply):
                touched["posts"].append(md)

    i18n_dir = root / "_data" / "i18n"
    if i18n_dir.is_dir():
        for strings_path in sorted(i18n_dir.glob("*/strings.json")):
            if _roll_strings_json(strings_path, pairs, apply):
                touched["strings"].append(strings_path)
        for chrome_path in sorted(i18n_dir.glob("*/chrome_patches.json")):
            if _roll_chrome_patches(chrome_path, pairs, apply):
                touched["chrome_patches"].append(chrome_path)

    return touched


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--from-year", type=int, default=2026)
    parser.add_argument("--to-year", type=int, default=2027)
    parser.add_argument("--apply", action="store_true", help="Write changes to disk")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if any footer copyright still carries --from-year",
    )
    args = parser.parse_args(argv)

    touched = roll_repo(args.root, args.from_year, args.to_year, apply=args.apply)
    total = sum(len(v) for v in touched.values())
    mode = "updated" if args.apply else "pending"
    print(
        f"roll-footer-year ({args.from_year} -> {args.to_year}): "
        f"{total} files {mode} "
        f"(posts={len(touched['posts'])}, "
        f"strings={len(touched['strings'])}, "
        f"chrome_patches={len(touched['chrome_patches'])})"
    )
    if args.check and total > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
