#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Prevent a retired personal contact address from appearing in site output."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote

PUBLIC = Path("public")
_TEXT_EXTENSIONS = {".html", ".txt", ".xml", ".json", ".js", ".css", ".svg", ".webmanifest"}
_RETIRED = re.compile(
    r"sebastian\s*[.]\s*rousseau\s*(?:@|\[at\]|\(at\))\s*gmail\s*(?:[.]|\[dot\])\s*com",
    re.IGNORECASE,
)


def find_retired_contacts(root: Path) -> list[Path]:
    """Return text files containing a direct, encoded or obfuscated address."""
    matches: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in _TEXT_EXTENSIONS:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "sebastian" not in text.lower() and "%40gmail" not in text.lower():
            continue
        if _RETIRED.search(html.unescape(unquote(text))):
            matches.append(path.relative_to(root))
    return matches


def main() -> int:
    if not PUBLIC.is_dir():
        print("public/ not built; no generated contact addresses to check")
        return 0
    matches = find_retired_contacts(PUBLIC)
    if matches:
        print("Retired contact address found in:", file=sys.stderr)
        for path in matches:
            print(f"  {path}", file=sys.stderr)
        return 1
    print("contact address: no retired personal address in generated text files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
