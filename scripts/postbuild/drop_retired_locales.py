#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Remove retired locales from the build copy of ``_posts``.

``build.sh`` copies the whole of ``_posts`` into ``_posts_build`` and ssg
compiles every Markdown file it finds there, whatever the language
registry says. A retired locale (ADR-0015, amendment of 17 December 2026)
keeps its sources under ``_posts/<code>/`` so it can be restored, but must
not be built: the Worker answers 410 Gone under its prefix, and a page in
``public/<code>/`` would only be dead weight in the deploy.

Runs on the build copy only (``--dir _posts_build``); committed sources are
never touched.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

import _lang_registry


def retired_codes() -> tuple[str, ...]:
    """Codes of the languages the registry marks as retired."""
    return tuple(lang.code for lang in _lang_registry.retired())


def drop(build_dir: Path, codes: tuple[str, ...]) -> list[str]:
    """Delete ``build_dir/<code>`` for each code; return the codes removed."""
    removed = []
    for code in codes:
        target = build_dir / code
        if target.is_dir():
            shutil.rmtree(target)
            removed.append(code)
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", required=True, type=Path, help="build copy of _posts")
    args = parser.parse_args(argv)
    if args.dir.resolve() == (Path(__file__).resolve().parents[2] / "_posts").resolve():
        parser.error("refusing to delete from the committed _posts directory")
    removed = drop(args.dir, retired_codes())
    print(f"drop_retired_locales: removed {len(removed)} retired locale(s) from {args.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
