#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Keep only English pages in the root ``search-index.json``.

ssg's search plugin indexes every page it renders, and it renders the
locale posts under ``/<code>/`` too, so the root index (the English shard
in ``search-ui.json``'s locale manifest) carried all 35 languages: 4,857
entries and 41 MiB, of which English was 1 MiB. An English visitor
downloaded about 10 MB to search, and "Search all languages", which
loads every locale's own shard, got each locale twice. The file was also
over the 25 MiB per-file limit of Workers static assets, so the site
Worker could not deploy.

Each locale's shard (``/<code>/search-index.json``, written by
build_translations) already covers that locale's pages, so dropping them
here loses nothing. Idempotent.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "lib"))

import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

import _lang_registry  # type: ignore[import-not-found]

INDEX = Path("public/search-index.json")


def locale_prefixes() -> frozenset[str]:
    """First path segments that mark a non-English page, retired or not."""
    return frozenset(lang.code for lang in _lang_registry.LANGUAGES if lang.code != "en")


def is_english(url: str, prefixes: frozenset[str]) -> bool:
    """True unless the URL's first path segment is a locale code."""
    first = urlsplit(url).path.lstrip("/").split("/", 1)[0]
    return first not in prefixes


def scope(index: Path = INDEX) -> tuple[int, int]:
    """Rewrite ``index`` with English entries only: (kept, dropped)."""
    if not index.is_file():
        return (0, 0)
    data = json.loads(index.read_text(encoding="utf-8"))
    entries = data.get("entries", [])
    prefixes = locale_prefixes()
    kept = [e for e in entries if is_english(str(e.get("url", "")), prefixes)]
    data["entries"] = kept
    index.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return (len(kept), len(entries) - len(kept))


def main() -> int:
    kept, dropped = scope()
    print(f"scope_root_search_index: kept {kept} English entries, dropped {dropped} locale entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
