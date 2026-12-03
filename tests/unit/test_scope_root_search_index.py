# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The root search index must hold English pages only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import scope_root_search_index as scoper

ENTRIES = [
    {"title": "EN post", "url": "/2026-12-03-a-post/index.html", "content": "", "headings": []},
    {"title": "About", "url": "/about/index.html", "content": "", "headings": []},
    {
        "title": "FR post",
        "url": "/fr/2026-12-03-un-article/index.html",
        "content": "",
        "headings": [],
    },
    {"title": "zh", "url": "/zh-hans/2026-12-03-x/index.html", "content": "", "headings": []},
    {"title": "abs", "url": "https://sebastienrousseau.com/de/x/", "content": "", "headings": []},
    {"title": "lookalike", "url": "/french-fintech/index.html", "content": "", "headings": []},
]


def _write(path: Path) -> Path:
    path.write_text(json.dumps({"entries": ENTRIES}), encoding="utf-8")
    return path


def _urls(path: Path) -> list[str]:
    return [e["url"] for e in json.loads(path.read_text(encoding="utf-8"))["entries"]]


def test_locale_entries_are_dropped(tmp_path: Path) -> None:
    index = _write(tmp_path / "search-index.json")
    assert scoper.scope(index) == (3, 3)
    assert _urls(index) == [
        "/2026-12-03-a-post/index.html",
        "/about/index.html",
        "/french-fintech/index.html",
    ]


def test_idempotent(tmp_path: Path) -> None:
    index = _write(tmp_path / "search-index.json")
    scoper.scope(index)
    assert scoper.scope(index) == (3, 0)


def test_missing_index_is_a_no_op(tmp_path: Path) -> None:
    assert scoper.scope(tmp_path / "absent.json") == (0, 0)


def test_every_active_locale_is_a_prefix() -> None:
    prefixes = scoper.locale_prefixes()
    assert "en" not in prefixes
    assert {"fr", "zh-hans", "pt-br"} <= prefixes
