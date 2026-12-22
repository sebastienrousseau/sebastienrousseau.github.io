#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Gate: every indexable HTML page in `public/` has a same-origin `_og/...png`
`og:image` that exists on disk with PNG signature and 1200x630 IHDR dimensions.
"""

from __future__ import annotations

import argparse
import html as _html
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC = ROOT / "public"
BASE_URL = "https://sebastienrousseau.com"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

_HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')


def _parse_attrs(tag: str) -> dict[str, str]:
    return {
        m.group(1).lower(): _html.unescape(m.group(2) or m.group(3) or m.group(4) or "")
        for m in _ATTR_RE.finditer(tag)
    }


def read_png_dimensions(path: Path) -> tuple[int, int] | None:
    """Verify PNG signature + IHDR chunk and return `(width, height)`, or None."""
    try:
        with path.open("rb") as fh:
            header = fh.read(24)
    except OSError:
        return None
    if len(header) < 24 or header[:8] != PNG_SIGNATURE:
        return None
    chunk_len = struct.unpack(">I", header[8:12])[0]
    if chunk_len != 13 or header[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", header[16:24])
    return int(width), int(height)


def _extract_indexable_og_image(head: str) -> tuple[bool, str]:
    if not _HEAD_OPEN_RE.search(head):
        return False, ""
    og_image = ""
    for tag in _META_TAG_RE.findall(head):
        attrs = _parse_attrs(tag)
        if attrs.get("http-equiv", "").lower() == "refresh":
            return False, ""
        if (
            attrs.get("name", "").lower() == "robots"
            and "noindex" in attrs.get("content", "").lower()
        ):
            return False, ""
        if attrs.get("property", "").lower() == "og:image" and not og_image:
            og_image = attrs.get("content", "").strip()
    return True, og_image


def _check_page(page: Path, public: Path, prefix: str) -> str | None:
    head = page.read_text(encoding="utf-8", errors="ignore")[:65536]
    indexable, og_image = _extract_indexable_og_image(head)
    if not indexable:
        return None

    rel = page.relative_to(public).as_posix()
    if not og_image:
        return f"{rel}: missing og:image meta tag"
    if not (og_image.startswith(prefix) and og_image.endswith(".png")):
        return f"{rel}: og:image {og_image!r} is not {prefix}*.png"

    png_file = public / "_og" / og_image[len(prefix) :]
    if not png_file.is_file():
        return f"{rel}: og:image file missing on disk ({png_file.relative_to(public)})"
    dims = read_png_dimensions(png_file)
    if dims != (1200, 630):
        return f"{rel}: invalid PNG or non-1200x630 dimensions ({dims})"
    return None


def offenders(public: Path = DEFAULT_PUBLIC, base_url: str = BASE_URL) -> list[str]:
    """Return all indexable pages whose OG social card is missing or invalid."""
    prefix = f"{base_url.rstrip('/')}/_og/"
    bad: list[str] = []
    for page in sorted(public.rglob("index.html")):
        defect = _check_page(page, public, prefix)
        if defect:
            bad.append(defect)
    return bad


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate generated 1200x630 PNG OG cards.")
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--base-url", default=BASE_URL)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.public.is_dir():
        print(f"error: {args.public} not built, run ./build.sh first", file=sys.stderr)
        return 1
    bad = offenders(args.public, args.base_url)
    if bad:
        print(
            f"og-cards: {len(bad)} indexable page(s) lack valid 1200x630 PNG cards:",
            file=sys.stderr,
        )
        for line in bad[:30]:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print("ok: every indexable HTML page has a valid 1200x630 PNG og:image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
