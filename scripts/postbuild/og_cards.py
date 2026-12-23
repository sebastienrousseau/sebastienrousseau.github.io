#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Pure-Python 1200x630 PNG Open Graph social card generator.

Uses 100% Python stdlib (`zlib`, `struct`) with precomputed row-slice blitting
for fast, deterministic, reproducible 1200x630 RGB PNGs across all indexable
HTML pages under `public/`.
"""

from __future__ import annotations

import argparse
import html as _html
import re
import struct
import sys
import textwrap
import unicodedata
import zlib
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC = ROOT / "public"
BASE_URL = "https://sebastienrousseau.com"

WIDTH = 1200
HEIGHT = 630
STRIDE = 1 + WIDTH * 3
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

BG_RGB = b"\x0b\x1f\x4b"
PANEL_RGB = b"\x10\x28\x5e"
BORDER_RGB = b"\x26\x43\x80"
ACCENT_RGB = b"\xe0\x11\x5f"
WHITE_RGB = b"\xff\xff\xff"
MUTED_RGB = b"\xb8\xc7\xe6"

FOOTER_TEXT = "Sebastien Rousseau \u00b7 sebastienrousseau.com"

KNOWN_LOCALES = frozenset(
    (
        "ar",
        "bn",
        "cs",
        "de",
        "el",
        "es",
        "fa",
        "fil",
        "fr",
        "ha",
        "he",
        "hi",
        "hu",
        "id",
        "it",
        "ja",
        "ko",
        "mr",
        "ms",
        "nl",
        "pl",
        "pt-br",
        "ro",
        "ru",
        "sv",
        "ta",
        "te",
        "th",
        "tr",
        "uk",
        "vi",
        "yo",
        "zh-hans",
        "zh-hant",
    )
)

# Compact 8x8 bitmap font (MSB = leftmost pixel) for ASCII 32..126 + middle dot.
_ASCII_GLYPH_TABLE = (
    "0000000000000000 183C3C1818001800 6666240000000000 6C6CFE6CFE6C6C00 183E603C067C1800 "
    "00C6CC183066C600 386C3876DCCC7600 1818300000000000 0C18303030180C00 30180C0C0C183000 "
    "00663CFF3C660000 0018187E18180000 0000000000181830 0000007E00000000 0000000000181800 "
    "060C183060C08000 3C666E7666663C00 1838181818187E00 3C66061C30667E00 3C66061C06663C00 "
    "0C1C3C6CFE0C0C00 7E607C0606663C00 1C30607C66663C00 7E66060C18181800 3C66663C66663C00 "
    "3C66663E060C3800 0018180000181800 0018180000181830 0C18306030180C00 00007E007E000000 "
    "30180C060C183000 3C66061C18001800 3C666E6E60623C00 183C66667E666600 7C66667C66667C00 "
    "3C66606060663C00 786C6666666C7800 7E60607860607E00 7E60607860606000 3C66606E66663E00 "
    "6666667E66666600 3C18181818183C00 1E0C0C0C6C6C3800 666C7870786C6600 6060606060607E00 "
    "C6EEFEFED6C6C600 66767E7E6E666600 3C66666666663C00 7C66667C60606000 3C6666666A6C3600 "
    "7C66667C6C666600 3C66603C06663C00 7E18181818181800 6666666666663C00 66666666663C1800 "
    "C6C6C6D6FEEEC600 66663C183C666600 6666663C18181800 7E060C1830607E00 3C30303030303C00 "
    "C06030180C060200 3C0C0C0C0C0C3C00 10386CC600000000 00000000000000FF 30180C0000000000 "
    "00003C063E663E00 60607C6666667C00 00003C6660663C00 06063E6666663E00 00003C667E603C00 "
    "1C36307830303000 00003E66663E063C 60607C6666666600 1800381818183C00 06000E060666663C "
    "6060666C786C6600 3818181818183C00 0000ECFEFED6C600 00007C6666666600 00003C6666663C00 "
    "00007C66667C6060 00003E66663E0606 00007C6660606000 00003E603C067C00 18307C3030361C00 "
    "0000666666663E00 00006666663C1800 0000C6D6FEFE6C00 0000663C183C6600 00006666663E063C "
    "00007E0C18307E00 0E18187018180E00 1818181818181800 7018180E18187000 76DC000000000000"
)
_GLYPHS: dict[str, bytes] = {
    chr(32 + idx): bytes.fromhex(tok) for idx, tok in enumerate(_ASCII_GLYPH_TABLE.split())
}
_GLYPHS["\u00b7"] = bytes.fromhex("0000001818000000")

_HTML_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([A-Za-z0-9-]+)', re.IGNORECASE)
_HEAD_CLOSE_RE = re.compile(r"</head>", re.IGNORECASE)
_HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
_TITLE_RE = re.compile(r"<title>([\s\S]*?)</title>", re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')

_REPLACED_OG_PROPS = frozenset(
    {
        "og:image",
        "og:image:secure_url",
        "og:image:width",
        "og:image:height",
        "og:image:type",
        "og:image:alt",
        "twitter:image",
    }
)
_REPLACED_TWITTER_NAMES = frozenset({"twitter:image", "twitter:image:src"})


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def _fill_rect(
    buf: bytearray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    rgb: bytes,
) -> None:
    cx0 = max(0, min(WIDTH, x0))
    cx1 = max(cx0, min(WIDTH, x1))
    cy0 = max(0, min(HEIGHT, y0))
    cy1 = max(cy0, min(HEIGHT, y1))
    run = rgb * (cx1 - cx0)
    off0 = 1 + cx0 * 3
    off1 = 1 + cx1 * 3
    for y in range(cy0, cy1):
        row_start = y * STRIDE
        buf[row_start + off0 : row_start + off1] = run


@cache
def _base_canvas() -> bytes:
    row = b"\x00" + BG_RGB * WIDTH
    buf = bytearray(row * HEIGHT)
    # Outer frame border + inner panel
    _fill_rect(buf, 46, 46, WIDTH - 46, HEIGHT - 46, BORDER_RGB)
    _fill_rect(buf, 48, 48, WIDTH - 48, HEIGHT - 48, PANEL_RGB)
    # Top magenta accent bar
    _fill_rect(buf, 48, 48, WIDTH - 48, 60, ACCENT_RGB)
    # Subtle footer divider line
    _fill_rect(buf, 88, 512, WIDTH - 88, 514, BORDER_RGB)
    return bytes(buf)


@cache
def _row_lut(scale: int, fg: bytes, bg: bytes) -> tuple[bytes, ...]:
    fg_px = fg * scale
    bg_px = bg * scale
    return tuple(
        b"".join(fg_px if (val & (0x80 >> bit)) else bg_px for bit in range(8))
        for val in range(256)
    )


def _glyph_for(ch: str) -> bytes:
    direct = _GLYPHS.get(ch)
    if direct is not None:
        return direct
    if ch in ("\u2018", "\u2019"):
        return _GLYPHS["'"]
    if ch in ("\u201c", "\u201d", "\u00ab", "\u00bb"):
        return _GLYPHS['"']
    if ch == "\u2013":
        return _GLYPHS["-"]
    decomp = unicodedata.normalize("NFKD", ch)
    for base in decomp:
        if base in _GLYPHS:
            return _GLYPHS[base]
    return _GLYPHS["?"]


def _blit_strip_rows(
    buf: bytearray,
    strip: bytes,
    x_off: int,
    y_base: int,
    scale: int,
) -> None:
    strip_len = len(strip)
    y_end = min(HEIGHT, y_base + scale)
    for py in range(y_base, y_end):
        start = py * STRIDE + x_off
        buf[start : start + strip_len] = strip


def _blit_text(
    buf: bytearray,
    text: str,
    x: int,
    y: int,
    scale: int,
    fg: bytes,
    bg: bytes,
) -> None:
    glyphs = [_glyph_for(ch) for ch in text]
    lut = _row_lut(scale, fg, bg)
    gap = bg * scale
    max_bytes = (WIDTH - x) * 3
    x_off = 1 + x * 3

    for gy in range(8):
        strip = gap.join(lut[g[gy]] for g in glyphs)[:max_bytes]
        _blit_strip_rows(buf, strip, x_off, y + gy * scale, scale)


def _wrap_title(title: str, width_chars: int = 36, max_lines: int = 3) -> list[str]:
    clean = " ".join(title.split()) or "Sebastien Rousseau"
    wrapped = textwrap.wrap(clean, width=width_chars, break_long_words=True)
    if len(wrapped) <= max_lines:
        return wrapped
    kept = wrapped[:max_lines]
    last = kept[-1]
    kept[-1] = (
        (last[: width_chars - 3].rstrip() + "...")
        if len(last) > width_chars - 3
        else (last + "...")
    )
    return kept


def render_card_png(title: str, pillar: str = "RESEARCH", locale: str = "EN") -> bytes:
    """Render a deterministic 1200x630 RGB PNG social card using stdlib only."""
    buf = bytearray(_base_canvas())

    badge = (locale.strip().upper() or "EN")[:6]
    eyebrow = (pillar.strip().upper() or "RESEARCH")[:32]

    # Magenta locale badge pill + eyebrow
    badge_w = len(badge) * 18 + 24
    _fill_rect(buf, 88, 102, 88 + badge_w, 138, ACCENT_RGB)
    _blit_text(buf, badge, 100, 112, scale=2, fg=WHITE_RGB, bg=ACCENT_RGB)
    _blit_text(buf, eyebrow, 88 + badge_w + 20, 112, scale=2, fg=MUTED_RGB, bg=PANEL_RGB)

    # Word-wrapped title (up to 3 lines, scale=3 -> 24px glyph height)
    lines = _wrap_title(title, width_chars=36, max_lines=3)
    for idx, line in enumerate(lines):
        _blit_text(buf, line, 88, 200 + idx * 54, scale=3, fg=WHITE_RGB, bg=PANEL_RGB)

    # Footer
    _blit_text(buf, FOOTER_TEXT, 88, 538, scale=2, fg=MUTED_RGB, bg=PANEL_RGB)

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(buf), level=1)
    return (
        PNG_SIGNATURE
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def _parse_attrs(tag: str) -> dict[str, str]:
    return {
        m.group(1).lower(): _html.unescape(m.group(2) or m.group(3) or m.group(4) or "")
        for m in _ATTR_RE.finditer(tag)
    }


def is_indexable_html(html_source: str) -> bool:
    """True when `html_source` has `<head>`, is not a redirect, and is not `noindex`."""
    head_slice = html_source[:65536]
    if not _HEAD_OPEN_RE.search(head_slice):
        return False
    for tag in _META_TAG_RE.findall(head_slice):
        attrs = _parse_attrs(tag)
        if attrs.get("http-equiv", "").lower() == "refresh":
            return False
        if (
            attrs.get("name", "").lower() == "robots"
            and "noindex" in attrs.get("content", "").lower()
        ):
            return False
    return True


def og_rel_slug(page: Path, public: Path) -> str:
    """Map `public/<...>/index.html` onto `_og/<rel_slug>.png` stem."""
    rel = page.relative_to(public)
    parts = rel.parts
    if parts == ("index.html",):
        return "index"
    if len(parts) == 2 and parts[1] == "index.html":
        return f"{parts[0]}/index" if parts[0] in KNOWN_LOCALES else parts[0]
    if rel.name == "index.html":
        return "/".join(parts[:-1])
    return rel.with_suffix("").as_posix()


def _meta_title_and_section(head_slice: str) -> tuple[str, str]:
    og_title = ""
    section = ""
    for tag in _META_TAG_RE.findall(head_slice):
        attrs = _parse_attrs(tag)
        prop = attrs.get("property", "").lower()
        if prop == "og:title" and not og_title:
            og_title = attrs.get("content", "").strip()
        elif prop == "article:section" and not section:
            section = attrs.get("content", "").strip()
    return og_title, section


def _clean_card_title(title: str) -> str:
    for sep in (" \u00b7 Sebastien Rousseau", " | Sebastien Rousseau"):
        if title.endswith(sep) and len(title) > len(sep):
            return title[: -len(sep)].strip()
    return title


def _infer_section(rel_slug: str) -> str:
    leaf = rel_slug.split("/")[-1]
    if re.match(r"^\d{4}-\d{2}-\d{2}-", leaf):
        return "ARTICLE"
    if rel_slug.startswith("topics/") or "/sujets/" in rel_slug:
        return "TOPICS"
    if rel_slug in ("index", "fr/index"):
        return "RESEARCH PLATFORM"
    return "SEBASTIEN ROUSSEAU"


def _extract_card_meta(html_source: str, rel_slug: str) -> tuple[str, str, str]:
    """Return `(title, pillar, locale)` extracted from rendered HTML."""
    head_slice = html_source[:65536]
    lang_m = _HTML_LANG_RE.search(head_slice)
    locale = lang_m.group(1).split("-", 1)[0].upper() if lang_m else "EN"

    og_title, section = _meta_title_and_section(head_slice)
    if not og_title:
        title_m = _TITLE_RE.search(head_slice)
        og_title = _html.unescape(title_m.group(1)).strip() if title_m else rel_slug

    clean_title = _clean_card_title(og_title) or "Sebastien Rousseau"
    return clean_title, (section or _infer_section(rel_slug)), locale


def _should_drop_og_meta(tag: str) -> bool:
    attrs = _parse_attrs(tag)
    prop = attrs.get("property", "").lower()
    name = attrs.get("name", "").lower()
    return prop in _REPLACED_OG_PROPS or name in _REPLACED_TWITTER_NAMES


def inject_og_tags(html_source: str, image_url: str, alt_text: str) -> str:
    """Idempotently set `og:image*` and `twitter:image` tags in `<head>`."""
    close_m = _HEAD_CLOSE_RE.search(html_source)
    head_end = close_m.start() if close_m else len(html_source)
    head = html_source[:head_end]
    rest = html_source[head_end:]

    cleaned_head = _META_TAG_RE.sub(
        lambda m: "" if _should_drop_og_meta(m.group(0)) else m.group(0),
        head,
    )
    cleaned_head = re.sub(r"\n[ \t]*\n+", "\n", cleaned_head)

    esc_url = _html.escape(image_url, quote=True)
    esc_alt = _html.escape(alt_text, quote=True)
    block = (
        f'<meta property="og:image" content="{esc_url}">'
        f'<meta property="og:image:width" content="{WIDTH}">'
        f'<meta property="og:image:height" content="{HEIGHT}">'
        f'<meta property="og:image:type" content="image/png">'
        f'<meta property="og:image:alt" content="{esc_alt}">'
        f'<meta name="twitter:image" content="{esc_url}">'
    )
    if close_m:
        return cleaned_head + block + rest
    open_m = _HEAD_OPEN_RE.search(cleaned_head)
    if open_m:
        pos = open_m.end()
        return cleaned_head[:pos] + block + cleaned_head[pos:] + rest
    return html_source


def generate_og_cards(public: Path = DEFAULT_PUBLIC, base_url: str = BASE_URL) -> int:
    """Generate `_og/<rel_slug>.png` and update `<head>` for every indexable page."""
    base = base_url.rstrip("/")
    generated = 0
    for page in sorted(public.rglob("index.html")):
        source = page.read_text(encoding="utf-8", errors="ignore")
        if not is_indexable_html(source):
            continue
        rel_slug = og_rel_slug(page, public)
        title, pillar, locale = _extract_card_meta(source, rel_slug)
        png_bytes = render_card_png(title=title, pillar=pillar, locale=locale)

        png_path = public / "_og" / f"{rel_slug}.png"
        png_path.parent.mkdir(parents=True, exist_ok=True)
        if not png_path.is_file() or png_path.read_bytes() != png_bytes:
            png_path.write_bytes(png_bytes)

        img_url = f"{base}/_og/{rel_slug}.png"
        alt = f"{title} ({locale})"
        updated = inject_og_tags(source, img_url, alt)
        if updated != source:
            page.write_text(updated, encoding="utf-8")
        generated += 1
    return generated


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate pure-Python 1200x630 PNG OG cards.")
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--base-url", default=BASE_URL)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.public.is_dir():
        print(f"og_cards: {args.public} not found", file=sys.stderr)
        return 1
    count = generate_og_cards(args.public, args.base_url)
    print(f"og_cards: generated {count} 1200x630 PNG social card(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
