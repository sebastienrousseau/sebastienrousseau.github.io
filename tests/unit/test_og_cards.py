# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/postbuild/og_cards.py and tests/validation/test_og_cards.py."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import og_cards as og

from tests.validation import test_og_cards as gate


def _parse_png_chunks(png_bytes: bytes) -> tuple[list[bytes], bytes]:
    offset = 8
    idat = bytearray()
    chunks: list[bytes] = []
    while offset < len(png_bytes):
        length = struct.unpack(">I", png_bytes[offset : offset + 4])[0]
        ctype = png_bytes[offset + 4 : offset + 8]
        cdata = png_bytes[offset + 8 : offset + 8 + length]
        crc_actual = struct.unpack(">I", png_bytes[offset + 8 + length : offset + 12 + length])[0]
        if crc_actual != (zlib.crc32(ctype + cdata) & 0xFFFFFFFF):
            raise ValueError(f"CRC mismatch in chunk {ctype!r}")
        chunks.append(ctype)
        if ctype == b"IDAT":
            idat.extend(cdata)
        offset += 12 + length
    return chunks, bytes(idat)


def test_render_card_png_has_valid_signature_ihdr_1200x630_and_is_deterministic() -> None:
    png_a = og.render_card_png(
        "Agentic Payments in Wholesale Finance: Delegated Decisions",
        pillar="PAYMENTS",
        locale="EN",
    )
    png_b = og.render_card_png(
        "Agentic Payments in Wholesale Finance: Delegated Decisions",
        pillar="PAYMENTS",
        locale="EN",
    )
    assert png_a == png_b
    assert png_a.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack(">IIBB", png_a[16:26]) == (1200, 630, 8, 2)

    chunks, idat = _parse_png_chunks(png_a)
    assert (chunks[0], chunks[-1]) == (b"IHDR", b"IEND")
    assert b"tIME" not in chunks
    assert len(zlib.decompress(idat)) == 630 * (1 + 1200 * 3)

    png_fr = og.render_card_png(
        "Paiements agentiques en finance de gros",
        pillar="PAIEMENTS",
        locale="FR",
    )
    assert png_fr != png_a


def _seed_public_pages(public: Path) -> None:
    pages = (
        (
            "index.html",
            '<html lang="en-GB"><head><title>Sebastien Rousseau</title>'
            '<meta property="og:image" content="https://cloudcdn.pro/old.webp"></head><body>Home</body></html>',
        ),
        (
            "about/index.html",
            '<html lang="en-GB"><head><title>About Sebastien Rousseau</title></head><body>About</body></html>',
        ),
        (
            "fr/index.html",
            '<html lang="fr-FR"><head><title>Accueil \u00b7 Sebastien Rousseau</title>'
            '<meta property="og:image" content="/_csp/logo-hsbc.webp"></head><body>Accueil</body></html>',
        ),
        (
            "de/index.html",
            '<html lang="de-DE"><head><meta name="robots" content="noindex, follow">'
            "<title>Startseite</title></head><body>DE</body></html>",
        ),
    )
    for rel, html in pages:
        target = public / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")


def test_generate_og_cards_writes_pngs_and_skips_noindex(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _seed_public_pages(public)
    assert gate.main(["--public", str(public)]) == 1

    assert og.generate_og_cards(public) == 3
    assert (public / "_og" / "index.png").is_file()
    assert (public / "_og" / "about.png").is_file()
    assert (public / "_og" / "fr" / "index.png").is_file()
    assert not (public / "_og" / "de" / "index.png").exists()
    assert gate.main(["--public", str(public)]) == 0


def test_inject_og_tags_sets_required_meta_and_is_idempotent(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _seed_public_pages(public)
    og.generate_og_cards(public)

    fr_html = (public / "fr" / "index.html").read_text(encoding="utf-8")
    expected_tokens = (
        'content="https://sebastienrousseau.com/_og/fr/index.png"',
        'property="og:image:type" content="image/png"',
        'property="og:image:width" content="1200"',
        'property="og:image:height" content="630"',
        'property="og:image:alt"',
        'name="twitter:image" content="https://sebastienrousseau.com/_og/fr/index.png"',
    )
    assert all(tok in fr_html for tok in expected_tokens)

    second = og.inject_og_tags(fr_html, "https://sebastienrousseau.com/_og/fr/index.png", "Accueil")
    assert (second.count('property="og:image"'), second.count('name="twitter:image"')) == (1, 1)


def test_unicode_glyphs_long_wrapping_and_head_fallbacks() -> None:
    long_unicode_title = (
        "L\u2019\u00e9conomie \u201cquantique\u201d 2025\u20132026 \u6f22: "
        + "architecture resiliente pour les infrastructures bancaires critiques " * 2
    )
    png = og.render_card_png(long_unicode_title, pillar="PAYMENTS", locale="FR")
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert og.is_indexable_html("<div>no head</div>") is False
    assert (
        og.is_indexable_html('<head><meta http-equiv="refresh" content="0;url=/"></head>') is False
    )
    assert 'property="og:image"' in og.inject_og_tags(
        "<head><title>Open</title>", "https://x.test/a.png", "Alt"
    )
    assert (
        og.inject_og_tags("<body>no head</body>", "https://x.test/a.png", "Alt")
        == "<body>no head</body>"
    )


def test_section_inference_nested_slugs_and_cli(tmp_path: Path) -> None:
    public = tmp_path / "public"
    for rel, html in (
        (
            "2026-12-09-sample-post/index.html",
            '<html lang="en"><head><meta property="og:title" content="Sample">'
            '<meta property="article:section" content="AI"></head></html>',
        ),
        (
            "2026-12-10-inferred-article/index.html",
            '<html lang="en"><head><title>Inferred Article</title></head></html>',
        ),
        (
            "topics/quantum/index.html",
            '<html lang="en"><head><title>Quantum Topic</title></head></html>',
        ),
    ):
        page = public / rel
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(html, encoding="utf-8")

    assert og.og_rel_slug(public / "custom.html", public) == "custom"
    assert og.main(["--public", str(tmp_path / "missing")]) == 1
    assert og.main(["--public", str(public)]) == 0
    assert (public / "_og" / "topics" / "quantum.png").is_file()
