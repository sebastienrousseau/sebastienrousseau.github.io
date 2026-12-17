# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_iso20022_mcp's helpers and fail-loud guards that the
full-pipeline tests do not reach: image helpers, icon slots past the end of a
section's list, empty evidence / schema inputs, the 15-section ceiling, head
tag upsert/dedupe helpers, and the missing-shell exit of ``main``."""

from __future__ import annotations

import json
from pathlib import Path

import build_iso20022_mcp as mcp
import pytest


def test_imgband_renders_decorative_responsive_image() -> None:
    out = mcp._imgband("vault", alt="ignored")
    assert out.startswith('<div class="mcp-imgband"><div class="spk-wrap"><img ')
    assert f'src="{mcp.CDN}/vault-1920.webp"' in out
    assert f"{mcp.CDN}/vault-640.webp 640w" in out
    assert 'alt="" role="presentation"' in out  # decorative: alt dropped
    assert 'width="1920" height="720"' in out
    assert 'loading="lazy"' in out


def test_img_eager_and_described() -> None:
    out = mcp._img("hero", 'A "bank"', "mcp-hero-img", "100vw", eager=True)
    assert 'fetchpriority="high"' in out and 'loading="lazy"' not in out
    assert 'alt="A &quot;bank&quot;"' in out and "role=" not in out
    assert 'width="1920" height="960"' in out


def test_icon_past_end_of_slots_is_empty() -> None:
    assert mcp._icon("mcp-arc", 3) == ""
    assert mcp._icon("no-such-section", 0) == ""
    assert "<svg" in mcp._icon("mcp-arc", 0)


def test_evidence_is_empty_without_captures_or_metrics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(mcp, "SCHEMAS_SRC", tmp_path / "absent.json")
    assert mcp._evidence(mcp.C["capability"], mcp.C["proof"], mcp.C["adoption"], None) == ""
    err = capsys.readouterr().err
    assert "skipping capability strip" in err
    assert "skipping proof strip" in err and "skipping adoption strip" in err


def test_schemas_is_empty_when_snapshot_has_no_tools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    snap = tmp_path / "tool_schemas.json"
    snap.write_text(json.dumps({"tools": []}), encoding="utf-8")
    monkeypatch.setattr(mcp, "SCHEMAS_SRC", snap)
    assert mcp._schemas(mcp.C["schemas"]) == ""


def test_render_body_rejects_more_than_fifteen_sections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(mcp, "_hub_finale", lambda: "<section></section>" * 16)
    with pytest.raises(SystemExit, match=r"hub section count \d+ exceeds maximum 15"):
        mcp._render_body(mcp.C)


def test_lang_switcher_without_items_aborts() -> None:
    with pytest.raises(SystemExit, match=r"no \.ap-lang-item switcher links"):
        mcp._lang_switcher_home("<nav></nav>")


def test_sub_required_aborts_when_anchor_missing() -> None:
    with pytest.raises(SystemExit, match="_fix_metas anchor missing: og:thing"):
        mcp._sub_required("<head></head>", r"<meta property=\"og:thing\"[^>]*>", "x", "og:thing")


def test_upsert_head_tag_replaces_inserts_or_aborts() -> None:
    tag = '<meta name="robots" content="index">'
    pattern = r'<meta name="robots"[^>]*>'
    replaced = mcp._upsert_head_tag(
        '<head><meta name="robots" content="noindex"></head>', pattern, tag, "robots"
    )
    assert replaced == f"<head>{tag}</head>"
    inserted = mcp._upsert_head_tag("<head><title>t</title></head>", pattern, tag, "robots")
    assert inserted == f"<head><title>t</title>{tag}\n</head>"
    with pytest.raises(SystemExit, match="no </head> to insert robots"):
        mcp._upsert_head_tag("<body></body>", pattern, tag, "robots")


def test_keep_first_tag_drops_differing_repeats() -> None:
    html = '<meta name="viewport" content="a"><meta name="viewport" content="b">'
    assert mcp._keep_first_tag(html, r'<meta name="viewport"[^>]*>') == (
        '<meta name="viewport" content="a">'
    )


def test_dedupe_exact_tags_keeps_distinct_and_drops_identical() -> None:
    light = '<meta name="theme-color" content="#fff" media="light">'
    dark = '<meta name="theme-color" content="#000" media="dark">'
    out = mcp._dedupe_exact_tags(light + dark + light, r'<meta name="theme-color"[^>]*>')
    assert out == light + dark


def test_main_fails_without_shell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(mcp, "SHELL_SRC", tmp_path / "missing.html")
    assert mcp.main() == 1
    assert "shell missing" in capsys.readouterr().err
