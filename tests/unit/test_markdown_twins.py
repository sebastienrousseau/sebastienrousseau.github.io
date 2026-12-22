# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/postbuild/markdown_twins.py and validation gate."""

from __future__ import annotations

from pathlib import Path

import markdown_twins as mt

from tests.validation import test_markdown_twins as gate


def _seed_markdown_twins_tree(tmp_path: Path) -> tuple[Path, Path]:
    posts = tmp_path / "_posts"
    (posts / "fr").mkdir(parents=True)
    public = tmp_path / "public"
    for sub in (
        "2026-12-09-agentic-payments",
        "about",
        "papers",
        "fr/2026-12-09-paiements-agentiques",
    ):
        (public / sub).mkdir(parents=True)

    (posts / "2026-12-09-agentic-payments.md").write_text(
        '---\ntitle: "Agentic Payments"\nlayout: "report"\n---\n\n'
        "# Agentic Payments\n\nWholesale payment rails require deterministic controls.\n",
        encoding="utf-8",
    )
    (public / "2026-12-09-agentic-payments" / "index.html").write_text(
        '<html lang="en-GB"><head><title>Agentic Payments</title></head><body>Article</body></html>',
        encoding="utf-8",
    )

    (posts / "about.md").write_text(
        '---\ntitle: "About Sebastien Rousseau"\nlayout: "about"\n---\n\n'
        "<section><p>Biography and research areas.</p></section>\n",
        encoding="utf-8",
    )
    (public / "about" / "index.html").write_text(
        '<html lang="en-GB"><head><title>About</title></head><body>About</body></html>',
        encoding="utf-8",
    )

    (posts / "README.md").write_text("# Internal notes\n", encoding="utf-8")
    (posts / "papers.md").write_text(
        '---\ntitle: "Papers"\nurl: "https://sebastienrousseau.com/research"\n---\nMoved.\n',
        encoding="utf-8",
    )
    (public / "papers" / "index.html").write_text(
        '<html lang="en-GB"><head><meta http-equiv="refresh" content="0; url=https://sebastienrousseau.com/research/"></head></html>',
        encoding="utf-8",
    )
    (posts / "fr" / "2026-12-09-paiements-agentiques.md").write_text(
        '---\ntitle: "Paiements agentiques"\n---\n# Paiements agentiques\n',
        encoding="utf-8",
    )
    (public / "fr" / "2026-12-09-paiements-agentiques" / "index.html").write_text(
        '<html lang="fr-FR"><head><title>Paiements</title></head><body>FR</body></html>',
        encoding="utf-8",
    )
    (public / "llms.txt").write_text(
        "# Sebastien Rousseau\n\n## Feeds\n\n- RSS\n", encoding="utf-8"
    )
    return posts, public


def test_generate_markdown_twins_writes_clean_md_and_skips_redirects_and_locales(
    tmp_path: Path,
) -> None:
    posts, public = _seed_markdown_twins_tree(tmp_path)
    assert gate.main(["--public", str(public), "--posts-dir", str(posts)]) == 1
    assert mt.generate_markdown_twins(posts, public) == 2

    art_md = (public / "2026-12-09-agentic-payments" / "index.md").read_text(encoding="utf-8")
    assert "---" not in art_md
    assert art_md.startswith("# Agentic Payments\n")
    assert art_md.count("# Agentic Payments") == 1

    about_md = (public / "about" / "index.md").read_text(encoding="utf-8")
    assert about_md.startswith("# About Sebastien Rousseau\n\n<section>")
    assert not (public / "papers" / "index.md").exists()
    assert not (public / "fr" / "2026-12-09-paiements-agentiques" / "index.md").exists()
    assert gate.main(["--public", str(public), "--posts-dir", str(posts)]) == 0


def test_markdown_twins_link_and_llms_txt_are_idempotent(tmp_path: Path) -> None:
    posts, public = _seed_markdown_twins_tree(tmp_path)
    mt.generate_markdown_twins(posts, public)

    llms_first = (public / "llms.txt").read_text(encoding="utf-8")
    assert "## Markdown Twins" in llms_first
    assert "https://sebastienrousseau.com/2026-12-09-agentic-payments/index.md" in llms_first

    mt.generate_markdown_twins(posts, public)
    art_html = (public / "2026-12-09-agentic-payments" / "index.html").read_text(encoding="utf-8")
    assert art_html.count('type="text/markdown"') == 1
    assert (public / "llms.txt").read_text(encoding="utf-8") == llms_first


def test_markdown_twins_frontmatter_and_head_fallbacks(tmp_path: Path) -> None:
    assert mt.render_twin_markdown("Plain body", "slug-a") == "# slug-a\n\nPlain body\n"
    assert mt.render_twin_markdown("---\ntitle: Unclosed\nBody", "slug-b").startswith("# slug-b\n")
    assert mt.render_twin_markdown("---\nbad: [yaml\n---\nBody", "slug-c").startswith("# slug-c\n")
    assert mt.render_twin_markdown('---\ntitle: "Empty"\n---\n') == "# Empty\n"

    open_only = "<head><title>Open</title>"
    assert 'type="text/markdown"' in mt.inject_markdown_alternate(open_only, "https://x.test/a.md")
    assert (
        mt.inject_markdown_alternate("<body>No head</body>", "https://x.test/a.md")
        == "<body>No head</body>"
    )
    assert (
        mt.update_llms_txt(tmp_path / "missing-llms.txt", [("A", "https://x.test/a.md")]) is False
    )


def test_markdown_twins_ineligible_pages_root_index_and_cli(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    public = tmp_path / "public"
    posts.mkdir()
    for sub in ("nohead", "refresh", "noindex"):
        (public / sub).mkdir(parents=True)

    (posts / "index.md").write_text('---\ntitle: "Home"\n---\nWelcome.\n', encoding="utf-8")
    (public / "index.html").write_text("<head><title>Home</title></head>", encoding="utf-8")
    (posts / "unbuilt.md").write_text('---\ntitle: "Unbuilt"\n---\nBody.\n', encoding="utf-8")
    (posts / "nohead.md").write_text('---\ntitle: "NoHead"\n---\nBody.\n', encoding="utf-8")
    (public / "nohead" / "index.html").write_text("<div>fragment</div>", encoding="utf-8")
    (posts / "refresh.md").write_text('---\ntitle: "Refresh"\n---\nBody.\n', encoding="utf-8")
    (public / "refresh" / "index.html").write_text(
        '<head><meta http-equiv="refresh" content="0; url=/"></head>', encoding="utf-8"
    )
    (posts / "noindex.md").write_text('---\ntitle: "NoIndex"\n---\nBody.\n', encoding="utf-8")
    (public / "noindex" / "index.html").write_text(
        '<head><meta name="robots" content="noindex"></head>', encoding="utf-8"
    )

    assert mt.main(["--posts-dir", str(posts), "--public", str(public)]) == 0
    assert (public / "index.md").is_file()
    assert not (public / "noindex" / "index.md").exists()
    assert mt.main(["--posts-dir", str(tmp_path / "missing"), "--public", str(public)]) == 1
