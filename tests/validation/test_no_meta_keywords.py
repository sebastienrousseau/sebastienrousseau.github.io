#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Gate: no built page carries ``<meta name="keywords">`` (plan F19, WP-F8).

Google ignores the tag and ours advertised stale terms. ssg writes it from
front matter; ``finalize_seo`` removes it with
``postbuild_lib.meta_keywords``. This gate fails if any page under
``public/`` still has it, so a new writer cannot bring it back.

Run from repo root: ``python3 tests/validation/test_no_meta_keywords.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

from postbuild_lib.meta_keywords import offenders

PUBLIC = ROOT / "public"


def main(public: Path = PUBLIC) -> int:
    if not public.is_dir():
        print(f"error: {public} not built; run ./build.sh first", file=sys.stderr)
        return 1
    bad = offenders(public)
    if bad:
        print(f'{len(bad)} page(s) carry <meta name="keywords">:', file=sys.stderr)
        for rel in bad[:30]:
            print(f"  {rel}", file=sys.stderr)
        return 1
    print('ok: no page carries <meta name="keywords">')
    return 0


if __name__ == "__main__":
    sys.exit(main())
