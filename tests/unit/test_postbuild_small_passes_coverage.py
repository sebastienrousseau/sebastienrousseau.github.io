# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Small postbuild passes: fix_cdn_urls, fix_lang_switcher,
mark_untranslated_english, prune_duplicate_sitemaps,
scope_root_search_index and topic_link, each run against a tmp tree."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import fix_cdn_urls as fcu
import fix_lang_switcher as fls
import mark_untranslated_english as mue
import prune_duplicate_sitemaps as pds
import scope_root_search_index as srs
import topic_link as tl

# --- fix_cdn_urls ----------------------------------------------------------


def test_common_images_move_under_clients() -> None:
    assert fcu._stock_rewrites("common/images/x.png") == ["clients/common/images/x.png"]


def _cdn(tmp_path: Path, monkeypatch) -> Path:
    cdn = tmp_path / "cdn"
    (cdn / "clients" / "common" / "images").mkdir(parents=True)
    (cdn / "clients" / "common" / "images" / "x.svg").write_text("<svg/>")
    monkeypatch.setattr(fcu, "CDN_ROOT", cdn)
    return cdn


def test_rewrite_file_replaces_every_occurrence(tmp_path: Path, monkeypatch) -> None:
    _cdn(tmp_path, monkeypatch)
    src = tmp_path / "post.md"
    old = "https://kura.pro/common/images/x.png"
    src.write_text(f"![a]({old}) and ![b]({old})\n", encoding="utf-8")
    missing: dict[str, list[Path]] = {}

    assert fcu._rewrite_file(src, missing) == 2
    new = "https://cloudcdn.pro/clients/common/images/x.svg"
    assert src.read_text(encoding="utf-8") == f"![a]({new}) and ![b]({new})\n"
    assert missing == {}


def test_main_counts_rewritten_files(tmp_path: Path, monkeypatch, capsys) -> None:
    _cdn(tmp_path, monkeypatch)
    repo = tmp_path / "repo"
    (repo / "_posts").mkdir(parents=True)
    changed = repo / "_posts" / "a.md"
    changed.write_text("https://kura.pro/common/images/x.png\n", encoding="utf-8")
    untouched = repo / "_posts" / "b.md"
    untouched.write_text("no urls here\n", encoding="utf-8")
    monkeypatch.setattr(fcu, "REPO", repo)

    assert fcu.main() == 0
    assert "rewrote 1 URL occurrences across 1 file(s)" in capsys.readouterr().out
    assert "cloudcdn.pro/clients/common/images/x.svg" in changed.read_text(encoding="utf-8")
    assert untouched.read_text(encoding="utf-8") == "no urls here\n"


# --- fix_lang_switcher -----------------------------------------------------

SWITCHER_PAGE = (
    '<html><head><link rel="alternate" hreflang="fr" '
    'href="https://sebastienrousseau.com/fr/bonjour/"></head><body>'
    '<a class="ap-lang-item" href="/fr/" data-lang="fr">FR</a></body></html>'
)


def test_fix_one_skips_pages_without_a_switcher(tmp_path: Path) -> None:
    page = tmp_path / "index.html"
    page.write_text("<html><body>plain</body></html>", encoding="utf-8")
    assert fls._fix_one(page) == 0


def test_main_without_public_is_a_noop(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(fls, "PUBLIC", tmp_path / "missing")
    assert fls.main() == 0
    assert "public/ not found" in capsys.readouterr().err


def test_main_rewires_switcher_links(tmp_path: Path, monkeypatch, capsys) -> None:
    page = tmp_path / "hello" / "index.html"
    page.parent.mkdir()
    page.write_text(SWITCHER_PAGE, encoding="utf-8")
    monkeypatch.setattr(fls, "PUBLIC", tmp_path)

    assert fls.main() == 0
    assert "rewrote 1 switcher link(s) across 1 page(s)" in capsys.readouterr().out
    assert 'href="/fr/bonjour/" data-lang="fr"' in page.read_text(encoding="utf-8")

    # Idempotent: the second run has nothing left to rewire.
    assert fls.main() == 0
    assert "rewrote 0 switcher link(s) across 0 page(s)" in capsys.readouterr().out


# --- mark_untranslated_english ---------------------------------------------


def test_marking_counts_char_refs_and_ignores_comments_and_void_tags() -> None:
    english = mue.english_phrases(
        '<html lang="en"><body><main><p>Tom&#39;s quick brown fox</p></main></body></html>'
    )
    assert english == {"Tom's quick brown fox"}
    page = (
        '<html lang="fr"><body><main><!-- note --><br>'
        "<p>Tom&#39;s quick brown fox</p></main></body></html>"
    )
    marked, count = mue.mark_untranslated(page, english)
    assert count == 1
    assert '<p lang="en">Tom&#39;s quick brown fox</p>' in marked
    assert "<!-- note --><br>" in marked


def test_main_without_public_fails(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(mue, "PUBLIC", tmp_path / "missing")
    assert mue.main() == 1
    assert "not found" in capsys.readouterr().err


def test_main_marks_translated_pages(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "fr").mkdir()
    (tmp_path / "index.html").write_text(
        '<html lang="en"><body><main><p>Read the whole story</p></main></body></html>',
        encoding="utf-8",
    )
    fr = tmp_path / "fr" / "index.html"
    fr.write_text(
        '<html lang="fr"><body><main><p>Read the whole story</p></main></body></html>',
        encoding="utf-8",
    )
    monkeypatch.setattr(mue, "PUBLIC", tmp_path)

    assert mue.main() == 0
    assert "marked 1 English text nodes on 1 translated pages" in capsys.readouterr().out
    assert '<p lang="en">Read the whole story</p>' in fr.read_text(encoding="utf-8")


# --- prune_duplicate_sitemaps / scope_root_search_index --------------------


def test_prune_main_removes_stray_copies(tmp_path: Path, monkeypatch, capsys) -> None:
    public = tmp_path / "public"
    (public / "fr").mkdir(parents=True)
    (public / "sitemap.xml").write_text("<urlset/>")
    (public / "fr" / "news-sitemap.xml").write_text("<urlset/>")
    stray = public / "fr" / "sitemap.xml"
    stray.write_text("<urlset/>")
    monkeypatch.chdir(tmp_path)  # prune() defaults to the CWD-relative public/

    assert pds.main() == 0
    assert "removed 1 stray sitemap copies" in capsys.readouterr().out
    assert not stray.exists()
    assert (public / "sitemap.xml").exists()
    assert (public / "fr" / "news-sitemap.xml").exists()


def test_scope_main_drops_locale_entries(tmp_path: Path, monkeypatch, capsys) -> None:
    index = tmp_path / "public" / "search-index.json"
    index.parent.mkdir()
    index.write_text(
        json.dumps({"entries": [{"url": "/about/"}, {"url": "/fr/a-propos/"}]}),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)  # INDEX is the CWD-relative public/search-index.json

    assert srs.main() == 0
    assert "kept 1 English entries, dropped 1 locale entries" in capsys.readouterr().out
    assert json.loads(index.read_text(encoding="utf-8")) == {"entries": [{"url": "/about/"}]}


# --- topic_link ------------------------------------------------------------


def test_process_post_without_frontmatter_adds_nothing(tmp_path: Path) -> None:
    post = tmp_path / "2026-01-01-x.md"
    text = "No front matter, mentions ISO 20022 and stablecoins.\n"
    post.write_text(text, encoding="utf-8")
    assert tl.process_post(post) == 0
    assert post.read_text(encoding="utf-8") == text
