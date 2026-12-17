# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_speaking's fail-loud guards: malformed source and
overlays, missing head meta / JSON-LD anchors, a failed body swap, stale
shell copy, and the missing-input exits of ``main``. Sources live in
``tmp_path``."""

from __future__ import annotations

import sys
from pathlib import Path

import build_speaking as bs
import pytest


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "speaking.md"
    monkeypatch.setattr(bs, "SPEAKING_MD", path)
    return path


def test_parse_source_rejects_missing_delimiters(source: Path) -> None:
    source.write_text("no frontmatter here\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="delimiters"):
        bs._parse_source()


def test_parse_source_rejects_invalid_yaml(source: Path) -> None:
    source.write_text("---\ntitle: [unclosed\n---\nBody\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="invalid YAML"):
        bs._parse_source()


@pytest.mark.parametrize(
    ("text", "which"),
    [
        ("---\n# only a comment\n---\nBody text\n", "empty frontmatter"),
        ("---\ntitle: T\n---\n\n", "empty markdown body"),
    ],
)
def test_parse_source_refuses_hollow_page(source: Path, text: str, which: str) -> None:
    source.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=which):
        bs._parse_source()


@pytest.fixture
def overlay_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(bs, "ROOT", tmp_path)
    d = tmp_path / "_data" / "proof" / "i18n" / "fr"
    d.mkdir(parents=True)
    return d / "speaking.md"


def test_missing_overlay_ships_english(overlay_root: Path) -> None:
    assert not overlay_root.exists()
    assert bs._load_overlay("fr", {"title": "EN"}, "<p>bio</p>") == ({"title": "EN"}, "<p>bio</p>")


def test_overlay_without_delimiters_falls_back_to_english(
    overlay_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    overlay_root.write_text("plain text\n", encoding="utf-8")
    assert bs._load_overlay("fr", {"title": "EN"}, "<p>bio</p>") == ({"title": "EN"}, "<p>bio</p>")
    assert "malformed overlay" in capsys.readouterr().err


def test_overlay_with_invalid_yaml_falls_back_to_english(
    overlay_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    overlay_root.write_text("---\ntitle: [x\n---\nCorps\n", encoding="utf-8")
    assert bs._load_overlay("fr", {"title": "EN"}, "<p>bio</p>") == ({"title": "EN"}, "<p>bio</p>")
    assert "invalid YAML in overlay" in capsys.readouterr().err


def test_dedupe_named_meta_fails_when_absent() -> None:
    with pytest.raises(SystemExit, match='no <meta name="robots">'):
        bs._dedupe_named_meta("<head></head>", "robots", None)


def test_strip_articles_jsonld_fails_without_collection_page() -> None:
    with pytest.raises(SystemExit, match="CollectionPage JSON-LD not found"):
        bs._strip_articles_jsonld('<script type="application/ld+json">{}</script>')


@pytest.fixture
def stubbed_pipeline(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace the render/patch steps with identity stubs so each guard in
    ``_emit_one_locale`` can be driven by the swapped-in output alone."""
    swapped: list[str] = []
    monkeypatch.setattr(bs, "_render_body", lambda *a, **k: "BODY")
    monkeypatch.setattr(bs, "_swap_into_shell", lambda *a, **k: swapped[0])
    monkeypatch.setattr(bs, "_unescape_head_metas", lambda out: out)
    monkeypatch.setattr(bs, "_patch_head", lambda out, *a: out)
    monkeypatch.setattr(bs, "_strip_articles_jsonld", lambda out: out)
    return swapped


def test_emit_fails_when_body_swap_lost(stubbed_pipeline: list[str]) -> None:
    stubbed_pipeline.append("<main>shell only</main>")
    with pytest.raises(SystemExit, match="body swap failed for 'en'"):
        bs._emit_one_locale("shell", {}, "", "en", "speaking")


def test_emit_fails_on_stale_articles_copy(stubbed_pipeline: list[str]) -> None:
    stubbed_pipeline.append('<div class="speaking-page"></div>Discover How Technology')
    with pytest.raises(SystemExit, match="stale articles copy remains in the 'de' page"):
        bs._emit_one_locale("shell", {}, "", "de", "vortraege")


def test_main_fails_without_shell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(bs, "SHELL_SRC", tmp_path / "missing.html")
    assert bs.main() == 1
    assert "shell missing" in capsys.readouterr().err


def test_main_fails_without_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shell = tmp_path / "shell.html"
    shell.write_text("<html></html>", encoding="utf-8")
    monkeypatch.setattr(bs, "SHELL_SRC", shell)
    monkeypatch.setattr(bs, "SPEAKING_MD", tmp_path / "absent.md")
    assert bs.main() == 1
    assert "absent.md missing" in capsys.readouterr().err


def test_locale_forks_skip_when_registry_unavailable(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(sys.modules, "_lang_registry", None)
    assert bs._emit_locale_forks("<html></html>", {}, "") == 0
    assert "skip locale forks" in capsys.readouterr().err


def test_meta_description_trims_at_a_word_boundary() -> None:
    import build_speaking

    text = "word " * 60
    out = build_speaking._meta_description(text, limit=23)
    assert out == "word word word word"
    assert build_speaking._meta_description("x" * 30, limit=10) == "x" * 10
    assert build_speaking._meta_description(" short,  text ") == "short, text"
    assert bs._meta_description("short") == "short"
    assert bs._meta_description("alpha beta, gamma", limit=12) == "alpha beta"
    assert bs._meta_description("abcdefghij.", limit=10) == "abcdefghij"
