# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""postbuild_lib.meta_keywords: the keywords meta tag leaves every page."""

from __future__ import annotations

from pathlib import Path

from postbuild_lib import meta_keywords as mk

from tests.validation import test_no_meta_keywords as gate

HEAD = (
    '<head><meta name="description" content="d">\n'
    '<meta name="keywords" content="bitcoin, blockchain technology">\n'
    "<title>t</title></head>"
)


def test_strip_removes_the_tag_and_its_line() -> None:
    out = mk.strip_meta_keywords(HEAD)
    assert "keywords" not in out
    assert out == '<head><meta name="description" content="d">\n<title>t</title></head>'


def test_strip_matches_any_attribute_order_and_quoting() -> None:
    html = '<meta content=\'a, b\' NAME=keywords /><meta name="keywords" content="x">'
    assert mk.strip_meta_keywords(html) == ""


def test_strip_leaves_other_metas_and_json_ld_alone() -> None:
    html = (
        '<meta name="news_keywords" content="a">'
        '<script type="application/ld+json">{"keywords":"a, b"}</script>'
    )
    assert mk.strip_meta_keywords(html) == html
    assert mk.has_meta_keywords(html) is False


def test_has_meta_keywords() -> None:
    assert mk.has_meta_keywords(HEAD) is True


def test_strip_tree_rewrites_only_pages_that_carry_it(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    dirty = tmp_path / "a" / "index.html"
    clean = tmp_path / "404.html"
    dirty.write_text(HEAD, encoding="utf-8")
    clean.write_text("<head><title>t</title></head>", encoding="utf-8")
    assert mk.strip_tree(tmp_path) == 1
    assert mk.has_meta_keywords(dirty.read_text(encoding="utf-8")) is False
    assert mk.strip_tree(tmp_path) == 0


def test_offenders_lists_relative_paths(tmp_path: Path) -> None:
    (tmp_path / "fr").mkdir()
    (tmp_path / "fr" / "index.html").write_text(HEAD, encoding="utf-8")
    (tmp_path / "index.html").write_text("<title>t</title>", encoding="utf-8")
    assert mk.offenders(tmp_path) == ["fr/index.html"]


def test_gate_fails_on_an_offender_and_passes_when_clean(tmp_path: Path, capsys) -> None:
    (tmp_path / "index.html").write_text(HEAD, encoding="utf-8")
    assert gate.main(tmp_path) == 1
    assert "index.html" in capsys.readouterr().err
    mk.strip_tree(tmp_path)
    assert gate.main(tmp_path) == 0
    assert "no page carries" in capsys.readouterr().out


def test_gate_refuses_an_unbuilt_tree(tmp_path: Path, capsys) -> None:
    assert gate.main(tmp_path / "public") == 1
    assert "not built" in capsys.readouterr().err
