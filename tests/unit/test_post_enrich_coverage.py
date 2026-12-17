# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""post_enrich: paragraph boundaries in key-takeaway derivation, the
no-index related-post scan, front-matter stamping and the idempotent
re-run of the whole per-post pipeline."""

from __future__ import annotations

from pathlib import Path

import post_enrich as pe


def test_takeaway_paragraph_ends_at_structural_lines() -> None:
    body = "\n".join(
        [
            "## Alpha",
            "First alpha line",
            "> a quote ends the paragraph",
            "## Beta",
            "Beta text here",
            "- a list item ends the paragraph",
            "## Gamma",
            "[01]: https://example.com/a",
            "Gamma text.",
            "[02]: https://example.com/b",
            "## Delta",
            "[03]: https://example.com/c",
        ]
    )
    assert pe.derive_key_takeaways(body) == [
        "**Alpha.** First alpha line.",
        "**Beta.** Beta text here.",
        "**Gamma.** Gamma text.",
    ]


def test_load_post_without_closing_delimiter_is_skipped(tmp_path: Path) -> None:
    md = tmp_path / "2026-01-01-open.md"
    md.write_text("---\ntitle: never closed\n", encoding="utf-8")
    assert pe._load_post(md) is None


def _write_post(path: Path, title: str, tags: str, extra: str = "") -> dict:
    path.write_text(
        f'---\ntitle: "{title}"\ntags: "{tags}"\n{extra}---\n\n# {title}\n\n'
        "An opening paragraph that says what the post is about.\n",
        encoding="utf-8",
    )
    post = pe._load_post(path)
    assert post is not None
    return post


def test_update_frontmatter_stamps_missing_last_reviewed(tmp_path: Path) -> None:
    post = _write_post(tmp_path / "2026-01-01-a.md", "A", "ai")
    fm, reviewed = pe._update_frontmatter(post)
    assert reviewed == max(pe.TODAY, "2026-01-01")
    assert pe.fm_get(fm, "last_reviewed") == reviewed
    assert pe.fm_get(fm, "excerpt").startswith("An opening paragraph")


def test_related_posts_scan_without_index(tmp_path: Path) -> None:
    own = _write_post(tmp_path / "2026-01-01-own.md", "Own", "AI, Payments")
    both = _write_post(tmp_path / "2026-01-02-both.md", "Both", "ai, payments")
    one = _write_post(tmp_path / "2026-01-03-one.md", "One", "payments")
    none = _write_post(tmp_path / "2026-01-04-none.md", "None", "music")
    related = pe._related_posts(own, [own, both, one, none])
    assert [r["title"] for r in related] == ["Both", "One"]


def test_enrich_one_is_idempotent_without_an_h1(tmp_path: Path) -> None:
    path = tmp_path / "2026-01-01-a.md"
    path.write_text(
        '---\ntitle: "A"\ntags: "ai"\n---\n\n'
        "An opening paragraph that says what the post is about.\n",
        encoding="utf-8",
    )
    post = pe._load_post(path)
    changed, led = pe._enrich_one(post, [post])
    assert (changed, led) == (True, True)
    first = path.read_text(encoding="utf-8")
    assert "<!-- lead-start -->" in first
    assert "<!-- enrich-start -->" in first

    again = pe._load_post(path)
    changed, led = pe._enrich_one(again, [again])
    assert (changed, led) == (False, True)
    assert path.read_text(encoding="utf-8") == first


def test_enrich_one_is_idempotent_after_an_h1(tmp_path: Path) -> None:
    """build_lead opens with a newline; removing the block must take that
    newline too, or every re-run adds a blank line under the H1."""
    path = tmp_path / "2026-01-01-a.md"
    path.write_text(
        '---\ntitle: "A"\ntags: "ai"\n---\n\n# A heading\n\n'
        "An opening paragraph that says what the post is about.\n",
        encoding="utf-8",
    )
    outputs = []
    for _ in range(3):
        post = pe._load_post(path)
        pe._enrich_one(post, [post])
        outputs.append(path.read_text(encoding="utf-8"))
    assert "<!-- lead-start -->" in outputs[0]
    assert outputs[0] == outputs[1] == outputs[2]
