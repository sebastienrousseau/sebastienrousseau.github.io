# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_topics' remaining branches: frontmatter discovery over a
temp ``_posts/``, unknown-cluster warnings, unknown-slug hard failure, the
legacy newsroom swap, banner-less hub cards and the missing-shell exit.
``TOPICS`` is replaced per test so the module-level dict is never mutated."""

from __future__ import annotations

from pathlib import Path

import build_topics as bt
import pytest


@pytest.fixture
def posts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    d = tmp_path / "_posts"
    d.mkdir()
    monkeypatch.setattr(bt, "POSTS", d)
    return d


def test_dated_post_frontmatter_without_posts_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bt, "POSTS", tmp_path / "absent")
    assert bt._dated_post_frontmatter() == []


def test_merge_skips_unparseable_posts_and_warns_on_unknown_cluster(
    posts: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (posts / "2026-01-01-old.md").write_text(
        '---\ntitle: "Old"\ntopic_clusters: "known, typo-cluster"\n---\nx\n', encoding="utf-8"
    )
    (posts / "2026-02-01-new.md").write_text(
        '---\ntitle: "New"\ntopic_clusters: "known"\n---\nx\n', encoding="utf-8"
    )
    (posts / "2026-03-01-nofm.md").write_text("no frontmatter at all\n", encoding="utf-8")
    (posts / "about.md").write_text('---\ntitle: "About"\n---\n', encoding="utf-8")
    topics = {"known": {"title": "K", "lede": "L", "slugs": ["2026-01-01-old", "curated"]}}
    monkeypatch.setattr(bt, "TOPICS", topics)

    bt._merge_frontmatter_assignments_into_topics()

    assert topics["known"]["slugs"] == ["2026-02-01-new", "2026-01-01-old", "curated"]
    err = capsys.readouterr().err
    assert "unknown topic_cluster 'typo-cluster'" in err


def test_render_topic_fails_on_unknown_slugs(
    posts: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = {"title": "T", "lede": "L", "slugs": ["2026-09-09-missing", "also-missing"]}
    with pytest.raises(SystemExit) as exc:
        bt.render_topic("t", spec, "<html></html>")
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "topic 't' references unknown slug(s)" in err
    assert "  - 2026-09-09-missing" in err and "  - also-missing" in err


def test_swap_main_body_uses_legacy_newsroom_section() -> None:
    shell = '<main><section class="newsroom">old</section></main>'
    assert bt._swap_main_body(shell, "<p>new</p>") == "<main><p>new</p></main>"


def test_topic_card_unknown_and_bannerless(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(bt, "TOPICS", {"plain": {"title": "Plain", "lede": "L", "slugs": []}})
    assert bt._render_topic_card("nope") == ""
    assert "PILLARS references unknown topic 'nope'" in capsys.readouterr().err
    card = bt._render_topic_card("plain")
    assert "linear-gradient" in card and "<img" not in card
    assert '<h3><a href="/topics/plain/index.html">Plain</a></h3>' in card


def test_main_aborts_without_shell(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bt, "SHELL_SRC", tmp_path / "missing.html")
    with pytest.raises(SystemExit, match="shell template missing"):
        bt.main()
