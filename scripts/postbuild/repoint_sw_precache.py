#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Point the service worker's PRECACHE list at fingerprinted asset filenames.

``sw.js`` lists ``/main.js`` and ``/highlight.css`` by bare name, while asset
fingerprinting emits ``main.<hash>.js`` and ``highlight.<hash>.css``. Because
``cache.addAll()`` is atomic, one missing entry rejects the whole batch. This
pass resolves the fingerprinted filenames on disk and fails the build if any
precache entry is missing.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_PUBLIC = Path("public")
_BARE_TO_GLOB = (("main.js", "main.*.js"), ("highlight.css", "highlight.*.css"))
_PRECACHE_RE = re.compile(r"PRECACHE\s*=\s*\[(.*?)\]", re.DOTALL)
_PATH_RE = re.compile(r'"(/[^"]+)"')


def _resolve_fingerprints(public_dir: Path) -> tuple[dict[str, str], list[str]]:
    subs: dict[str, str] = {}
    errors: list[str] = []
    for bare, pattern in _BARE_TO_GLOB:
        hits = sorted(q.name for q in public_dir.glob(pattern) if q.name != bare)
        if len(hits) == 1:
            subs[bare] = hits[0]
        elif hits:
            errors.append(f"sw precache: ambiguous fingerprint for {bare}: {hits}")
    return subs, errors


def _missing_precache_entries(public_dir: Path) -> list[str]:
    sw = public_dir / "sw.js"
    if not sw.is_file():
        return []
    listed = _PRECACHE_RE.search(sw.read_text(encoding="utf-8"))
    if not listed:
        return []
    return [
        u
        for u in _PATH_RE.findall(listed.group(1))
        if not (public_dir / u.lstrip("/")).exists() and not u.endswith("/")
    ]


def repoint_precache(public_dir: Path = DEFAULT_PUBLIC) -> tuple[int, list[str]]:
    """Rewrite precache URLs in ``sw*.js`` and verify all listed files exist."""
    subs, errors = _resolve_fingerprints(public_dir)
    if errors:
        return 0, errors
    changed = 0
    seen: set[Path] = set()
    for sw in [*sorted(public_dir.glob("sw.*.js")), public_dir / "sw.js"]:
        if sw in seen or not sw.is_file():
            continue
        seen.add(sw)
        src = sw.read_text(encoding="utf-8")
        out = src
        for bare, fp in subs.items():
            out = out.replace(f'"/{bare}"', f'"/{fp}"')
        if out != src:
            sw.write_text(out, encoding="utf-8")
            changed += 1
    missing = _missing_precache_entries(public_dir)
    if missing:
        errors.append(f"sw precache references files not in the build: {missing}")
    return changed, errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--public-dir", type=Path, default=DEFAULT_PUBLIC)
    args = ap.parse_args(argv)
    changed, errors = repoint_precache(args.public_dir)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print(f"    service worker  : precache repointed in {changed} file(s); all entries resolve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
