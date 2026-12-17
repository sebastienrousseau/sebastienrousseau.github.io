# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Two more previously untested utilities: the banner picker and the homepage.

pick_banner chooses the image that fronts an article. Its job is to never
reuse one that is already in service, and to bias toward the article's topic
when hints are given. Both properties were unchecked.

regen_homepage renders the cards on the front page. Its escaping is subtle on
purpose — frontmatter is hand-authored and sometimes already contains `&amp;`,
so naive html.escape would double-encode it into `&amp;amp;` on the most
visible page of the site. Nothing tested that.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

import pick_banner as pb
import regen_homepage as rh


def test_newsletter_welcomes_a_broad_audience_in_every_locale() -> None:
    root = Path(__file__).resolve().parents[2]
    home = (root / "_posts/index.md").read_text(encoding="utf-8")
    footer = (root / "scripts/generators/gen_layouts.py").read_text(encoding="utf-8")
    assert "senior banking architects" not in home.lower()
    assert "senior banking architects" not in footer.lower()
    assert 'placeholder="you@bank.com"' not in home + footer
    overlays = list((root / "_data/i18n").glob("*/home_patches.json"))
    assert len(overlays) == 34
    for overlay in overlays:
        patches = json.loads(overlay.read_text(encoding="utf-8"))["patches"]
        matching = [
            (pattern, text) for pattern, text in patches if "AI, payments and quantum" in pattern
        ]
        assert len(matching) == 1, overlay
        pattern, translated = matching[0]
        assert re.search(pattern, home), overlay
        assert translated != ">AI, payments and quantum security, made clear.</h2>", overlay


# ---------------------------------------------------------------------------
# pick_banner — inventory and usage
# ---------------------------------------------------------------------------


def test_collect_inventory_is_empty_for_a_missing_directory(tmp_path: Path) -> None:
    assert pb.collect_inventory(tmp_path / "absent") == []


def test_collect_inventory_takes_webp_only_and_sorts(tmp_path: Path) -> None:
    for name in ("b.webp", "a.webp", "c.png", "d.WEBP"):
        (tmp_path / name).write_bytes(b"x")
    assert pb.collect_inventory(tmp_path) == ["a.webp", "b.webp", "d.WEBP"]


def test_collect_used_banners_is_empty_for_a_missing_directory(tmp_path: Path) -> None:
    assert pb.collect_used_banners(tmp_path / "absent") == set()


def test_collect_used_banners_scans_every_locale(tmp_path: Path) -> None:
    """Locale posts count as usage: a banner in fr/ is not free to reuse."""
    (tmp_path / "fr").mkdir()
    (tmp_path / "a.md").write_text(
        'banner: "https://cloudcdn.pro/stocks/images/one.webp"\n', encoding="utf-8"
    )
    (tmp_path / "fr" / "b.md").write_text(
        'banner: "https://cloudcdn.pro/stocks/images/two.webp"\n', encoding="utf-8"
    )
    assert pb.collect_used_banners(tmp_path) == {"one.webp", "two.webp"}


# ---------------------------------------------------------------------------
# pick_banner — scoring and selection
# ---------------------------------------------------------------------------


def test_score_candidate_is_zero_without_hints() -> None:
    assert pb.score_candidate("anything.webp", []) == 0


def test_score_candidate_rewards_a_hint_appearing_in_the_name() -> None:
    assert pb.score_candidate("quantum-computer.webp", ["quantum"]) >= 1
    assert pb.score_candidate("unrelated.webp", ["quantum"]) == 0


def test_score_candidate_accumulates_across_hints() -> None:
    both = pb.score_candidate("quantum-payments.webp", ["quantum", "payments"])
    one = pb.score_candidate("quantum-payments.webp", ["quantum"])
    assert both > one


def test_pick_returns_none_when_everything_is_used() -> None:
    """Exhausted inventory must return None, never reuse a live banner."""
    assert pb.pick(["a.webp"], {"a.webp"}, []) is None


def test_pick_never_returns_a_used_banner() -> None:
    rng = random.Random(0)
    for _ in range(20):
        chosen = pb.pick(["a.webp", "b.webp", "c.webp"], {"a.webp", "b.webp"}, [], rng=rng)
        assert chosen == "c.webp"


def test_pick_honours_the_exclude_set() -> None:
    chosen = pb.pick(["a.webp", "b.webp"], set(), [], exclude={"a.webp"}, rng=random.Random(1))
    assert chosen == "b.webp"


def test_pick_is_biased_toward_a_matching_hint() -> None:
    inv = ["random-one.webp", "quantum-computer.webp", "random-two.webp"]
    assert pb.pick(inv, set(), ["quantum"], rng=random.Random(7)) == "quantum-computer.webp"


def test_pick_falls_back_to_random_when_no_hint_matches() -> None:
    inv = ["alpha.webp", "beta.webp"]
    chosen = pb.pick(inv, set(), ["nothing-matches-this"], rng=random.Random(3))
    assert chosen in inv


def test_hint_biased_pick_returns_none_without_hints() -> None:
    assert pb._hint_biased_pick(["a.webp"], [], random.Random(0)) is None


def test_hint_biased_pick_returns_none_when_nothing_scores() -> None:
    assert pb._hint_biased_pick(["a.webp"], ["zzz"], random.Random(0)) is None


def test_banner_url_is_the_direct_stocks_path() -> None:
    """/api/transform closed on 2026-06-23; banners link the file itself and
    postbuild adds the -320/-640/-1200/-1920 srcset."""
    assert pb.banner_url("x.webp") == "https://cloudcdn.pro/stocks/images/x.webp"


def test_collect_inventory_leaves_out_responsive_variants(tmp_path: Path) -> None:
    """A -640 or -1920 file is a size of another image, not a banner."""
    for name in ("a.webp", "a-320.webp", "a-640.webp", "a-1200.webp", "a-1920.webp", "b-2026.webp"):
        (tmp_path / name).write_bytes(b"x")
    assert pb.collect_inventory(tmp_path) == ["a.webp", "b-2026.webp"]


def test_collect_inventory_excludes_portrait_and_square_webp(tmp_path: Path) -> None:
    """Article hero banners require landscape images (width > height)."""
    import struct

    def vp8_header(w: int, h: int) -> bytes:
        return b"RIFF" + b"\x00" * 4 + b"WEBP" + b"VP8 " + b"\x00" * 10 + struct.pack("<HH", w, h)

    (tmp_path / "landscape.webp").write_bytes(vp8_header(1920, 1280))
    (tmp_path / "portrait.webp").write_bytes(vp8_header(1280, 1920))
    (tmp_path / "square.webp").write_bytes(vp8_header(1000, 1000))
    assert pb.collect_inventory(tmp_path) == ["landscape.webp"]


def test_webp_dimensions_parses_vp8l_vp8x_and_handles_invalid(tmp_path: Path) -> None:
    # VP8L: 14-bit width-1 and height-1 packed at bytes 21..25
    w_m1, h_m1 = 1919, 1079
    bits = w_m1 | (h_m1 << 14)
    vp8l = b"RIFF\x00\x00\x00\x00WEBPVP8L" + b"\x00" * 5 + bits.to_bytes(4, "little") + b"\x00" * 5
    p_l = tmp_path / "l.webp"
    p_l.write_bytes(vp8l)
    assert pb.webp_dimensions(p_l) == (1920, 1080)

    # VP8X: 24-bit width-1 at 24..27, height-1 at 27..30
    vp8x = (
        b"RIFF\x00\x00\x00\x00WEBPVP8X"
        + b"\x00" * 8
        + (2583).to_bytes(3, "little")
        + (1596).to_bytes(3, "little")
    )
    p_x = tmp_path / "x.webp"
    p_x.write_bytes(vp8x)
    assert pb.webp_dimensions(p_x) == (2584, 1597)

    # Unknown chunk and missing file return None
    p_u = tmp_path / "u.webp"
    p_u.write_bytes(b"RIFF\x00\x00\x00\x00WEBPXXXX" + b"\x00" * 14)
    assert pb.webp_dimensions(p_u) is None
    assert pb.webp_dimensions(tmp_path / "missing.webp") is None


def test_default_inventory_is_the_sibling_cloudcdn_checkout() -> None:
    """cloudcdn.pro sits at Code/Public/JavaScript/, beside Code/Public/Web/."""
    checkout = Path(pb.__file__).resolve().parents[2]  # scripts/editorial/ -> repo
    rel = pb.DEFAULT_INVENTORY.relative_to(checkout.parents[1])
    assert rel == Path("JavaScript/cloudcdn.pro/stocks/images")


# ---------------------------------------------------------------------------
# regen_homepage — frontmatter
# ---------------------------------------------------------------------------


FM = """---
title: "A Title"
description: "A description"
tags: "iso 20022, uk payments, ai"
banner: "https://cdn/b.webp"
---

Body text that is not frontmatter.
"""


def test_parse_minimal_frontmatter_reads_the_block() -> None:
    fm = rh._parse_minimal_frontmatter(FM)
    assert fm["title"] == "A Title"
    assert fm["description"] == "A description"


def test_parse_minimal_frontmatter_stops_at_the_closing_delimiter() -> None:
    """Body content must never leak into the card."""
    fm = rh._parse_minimal_frontmatter(FM)
    assert not any("Body text" in v for v in fm.values())


def test_parse_minimal_frontmatter_on_a_file_without_frontmatter() -> None:
    assert rh._parse_minimal_frontmatter("just body\n") == {}


# ---------------------------------------------------------------------------
# regen_homepage — presentation helpers
# ---------------------------------------------------------------------------


def test_smart_title_preserves_acronyms() -> None:
    """`.title()` would render UK as 'Uk' on the front page."""
    assert rh._smart_title("uk") == "UK"
    assert rh._smart_title("ai") == "AI"


def test_smart_title_trusts_existing_mixed_case() -> None:
    assert rh._smart_title("FedNow") == "FedNow"


def test_smart_title_title_cases_an_ordinary_word() -> None:
    assert rh._smart_title("payments") == "Payments"


def test_eyebrow_takes_the_first_three_tags() -> None:
    out = rh._eyebrow_from_tags("one, two, three, four")
    assert out.count("·") == 2
    assert "Four" not in out


def test_eyebrow_preserves_acronyms_inside_multiword_tags() -> None:
    assert rh._eyebrow_from_tags("uk payments") == "UK Payments"


def test_eyebrow_on_an_empty_tag_line() -> None:
    assert rh._eyebrow_from_tags("") == ""


def test_excerpt_preference_order() -> None:
    assert rh._excerpt_for({"excerpt": "e", "subtitle": "s", "description": "d"}) == "e"
    assert rh._excerpt_for({"subtitle": "s", "description": "d"}) == "s"
    assert rh._excerpt_for({"description": "d"}) == "d"
    assert rh._excerpt_for({"title": "t"}) == "t"
    assert rh._excerpt_for({}) == ""


def test_tldr_prefers_description_over_excerpt() -> None:
    """The description is the SEO-tuned one-liner; that is the card shape."""
    assert rh._tldr_for({"excerpt": "e", "description": "d"}) == "d"
    assert rh._tldr_for({"excerpt": "e"}) == "e"


def test_display_date_is_human_readable() -> None:
    assert rh._display_date(2026, 3, 4) == "March 4, 2026"


# ---------------------------------------------------------------------------
# regen_homepage — escaping, the subtle one
# ---------------------------------------------------------------------------


def test_esc_escapes_a_bare_ampersand() -> None:
    assert rh._esc("Payments & money") == "Payments &amp; money"


def test_esc_does_not_double_encode_an_existing_entity() -> None:
    """Hand-authored frontmatter often already contains &amp;."""
    assert rh._esc("Payments &amp; money") == "Payments &amp; money"


def test_esc_is_idempotent() -> None:
    once = rh._esc("A & B &amp; C")
    assert rh._esc(once) == once


def test_esc_escapes_angle_brackets() -> None:
    assert "<script>" not in rh._esc("<script>alert(1)</script>")


# ---------------------------------------------------------------------------
# regen_homepage — the card
# ---------------------------------------------------------------------------


def _card(**fm: str) -> str:
    base = {"title": "T", "tags": "ai", "banner": "https://cdn/b.webp"}
    base.update(fm)
    return rh._render_card("2026-03-04-slug", 2026, 3, 4, base)


def test_render_card_links_to_the_post_and_dates_it() -> None:
    card = _card()
    assert 'href="/2026-03-04-slug/index.html"' in card
    assert 'datetime="2026-03-04"' in card
    assert "March 4, 2026" in card


def test_render_card_falls_back_to_the_title_for_alt_text() -> None:
    """An image with no alt text is an accessibility failure, so never empty."""
    assert 'alt="T"' in _card(title="T")


def test_render_card_uses_the_supplied_alt_when_present() -> None:
    assert 'alt="Specific alt"' in _card(banner_alt="Specific alt")


def test_render_card_escapes_the_title() -> None:
    assert "&amp;" in _card(title="A & B")


def test_render_card_has_a_default_eyebrow() -> None:
    assert "Banking · Technology" in _card(tags="")


def test_is_pillar_post_matches_banking_and_excludes_summit_banners() -> None:
    assert rh._is_pillar_post(
        {
            "tags": "EU Data Act, DORA, banking",
            "banner": "https://cloudcdn.pro/stocks/images/matheus-natan-3297593.webp",
        }
    )
    assert not rh._is_pillar_post(
        {
            "tags": "open-source, ai, agentic-ai",
            "banner": "https://cloudcdn.pro/stocks/images/pepijn-kooijmans-economist-physical-ai-summit-2026-1200.webp",
        }
    )
    assert not rh._is_pillar_post(
        {
            "tags": "banking, ai",
            "banner": "https://cloudcdn.pro/stocks/images/economist-physical-ai-summit-2026.webp",
        }
    )


def test_is_pillar_post_ignores_spacing_and_case_in_tags() -> None:
    # "AI governance" must match the "ai-governance" pillar tag: the 20 and
    # 21 November 2026 AI governance articles were kept off the homepage
    # because the match was exact.
    banner = "https://cloudcdn.pro/stocks/images/7eaven-HkA-V2dw9yA.webp"
    assert rh._is_pillar_post({"tags": "Bank of England, FCA, AI governance", "banner": banner})
    assert rh._is_pillar_post({"tags": "Financial Services", "banner": banner})
    assert rh._is_pillar_post({"tags": "post_quantum  cryptography", "banner": banner})
    assert not rh._is_pillar_post(
        {"tags": "Bank of England, FCA, AI survey 2026", "banner": banner}
    )


def test_homepage_gallery_collects_six_recent_pillar_posts(tmp_path: Path, monkeypatch) -> None:
    """The gallery uses six cards in date order without losing pillar priority."""
    for day in range(1, 9):
        (tmp_path / f"2026-12-{day:02d}-story.md").write_text(
            f'---\ntitle: "Story {day}"\ntags: "Banking"\nbanner: "https://cloudcdn.pro/stocks/images/example.webp"\n---\n',
            encoding="utf-8",
        )
    (tmp_path / "2026-12-09-unrelated.md").write_text(
        '---\ntitle: "Unrelated"\ntags: "Gardening"\n---\n', encoding="utf-8"
    )
    monkeypatch.setattr(rh, "POSTS", tmp_path)
    rows = rh._collect_top_six()
    assert [row[4]["title"] for row in rows] == [f"Story {day}" for day in range(8, 2, -1)]


def test_render_card_escapes_quotes_in_html_attributes() -> None:
    """Article metadata must not break out of image and link attributes."""
    card = _card(title='A "quoted" title', banner_alt='Image "description"')
    assert 'title="A &quot;quoted&quot; title"' in card
    assert 'aria-label="A &quot;quoted&quot; title"' in card
    assert 'alt="Image &quot;description&quot;"' in card


def test_homepage_generator_preserves_keyboard_gallery_attributes(
    tmp_path: Path, monkeypatch
) -> None:
    """Rotating articles must preserve the gallery's no-script keyboard access."""
    import sys

    (tmp_path / "2026-12-09-story.md").write_text(
        '---\ntitle: "Story"\ntags: "Banking"\n---\n', encoding="utf-8"
    )
    index = tmp_path / "index.md"
    opening = '<div class="newsroom-grid feat-latest-grid" tabindex="0" role="region" aria-labelledby="latest">'
    index.write_text(opening + 'old card</div>\n<div class="feat-cta-row">', encoding="utf-8")
    monkeypatch.setattr(rh, "POSTS", tmp_path)
    monkeypatch.setattr(rh, "INDEX", index)
    monkeypatch.setattr(sys, "argv", ["regen_homepage"])
    assert rh.main() == 0
    rendered = index.read_text(encoding="utf-8")
    assert opening in rendered
    assert "old card" not in rendered
    assert "2026-12-09-story" in rendered


def test_regen_homepage_keeps_extra_grid_classes(tmp_path, monkeypatch):
    """A grid with an extra class (the Reader View hint) is still refreshed."""
    import sys

    (tmp_path / "2026-12-09-story.md").write_text(
        '---\ntitle: "Story"\ntags: "Banking"\n---\n', encoding="utf-8"
    )
    index = tmp_path / "index.md"
    opening = '<div class="newsroom-grid feat-latest-grid section-content" tabindex="0">'
    index.write_text(opening + 'old card</div>\n<div class="feat-cta-row">', encoding="utf-8")
    monkeypatch.setattr(rh, "POSTS", tmp_path)
    monkeypatch.setattr(rh, "INDEX", index)
    monkeypatch.setattr(sys, "argv", ["regen_homepage"])
    assert rh.main() == 0
    rendered = index.read_text(encoding="utf-8")
    assert opening in rendered
    assert "old card" not in rendered
