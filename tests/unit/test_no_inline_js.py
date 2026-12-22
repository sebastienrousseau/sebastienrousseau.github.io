# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for tests/validation/test_no_inline_js.py (ADR-0017)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_GATE_PATH = Path(__file__).resolve().parents[1] / "validation" / "test_no_inline_js.py"
_SPEC = importlib.util.spec_from_file_location("validation_no_inline_js", _GATE_PATH)
assert _SPEC and _SPEC.loader
gate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(gate)


def test_bare_inline_script_fails() -> None:
    html = "<!doctype html><html><head><script>alert(1)</script></head><body></body></html>"
    defects, styles = gate.scan_html(html, "index.html")
    assert len(defects) == 1
    assert "inline executable <script>" in defects[0]
    assert styles == (0, 0)


def test_typed_javascript_without_src_fails() -> None:
    for script_type in ("text/javascript", "application/javascript", "module", ""):
        html = f'<html><body><script type="{script_type}">console.log(1)</script></body></html>'
        defects, _ = gate.scan_html(html, "page.html")
        assert len(defects) == 1, script_type
        assert "inline executable <script>" in defects[0]


def test_empty_or_javascript_scheme_src_fails() -> None:
    defects_empty, _ = gate.scan_html('<html><script src="  ">x()</script></html>', "a.html")
    assert len(defects_empty) == 1
    defects_js, _ = gate.scan_html(
        '<html><script src="javascript:alert(1)"></script></html>', "b.html"
    )
    assert len(defects_js) == 1
    assert "javascript:" in defects_js[0]
    defects_data, _ = gate.scan_html(
        '<html><script src="data:text/javascript,alert(1)"></script></html>', "c.html"
    )
    assert len(defects_data) == 1
    assert "data:" in defects_data[0]


def test_inline_event_handlers_fail() -> None:
    html = (
        '<html><body onload="init()">'
        "<button onclick='run()'>Go</button>"
        '<img src="/a.png" onerror="fallback()" />'
        "</body></html>"
    )
    defects, _ = gate.scan_html(html, "events.html")
    assert len(defects) == 3
    assert any("onload" in d for d in defects)
    assert any("onclick" in d for d in defects)
    assert any("onerror" in d for d in defects)


def test_external_scripts_jsonld_and_speculationrules_pass() -> None:
    html = (
        "<!doctype html><html><head>"
        '<script src="/theme-init.cd7cf5b3.js"></script>'
        '<script type="application/ld+json">{"@context":"https://schema.org"}</script>'
        '<script type="speculationrules">{"prerender":[]}</script>'
        "<!-- <script>commentedOut()</script> <div onclick='ignored()'></div> -->"
        "</head><body>"
        "<pre><code>&lt;script&gt;alert(1)&lt;/script&gt;</code></pre>"
        '<script type="module" src="/_csp/web-vitals.js"></script>'
        '<script src="/main.90ce4946.js" defer></script>'
        "</body></html>"
    )
    defects, styles = gate.scan_html(html, "clean.html")
    assert defects == []
    assert styles == (0, 0)

    # Also exercise full HTMLParser path on unquoted external src and unclosed <script text
    unquoted = "<html><head><script src=/main.js></script></head><body>x <scripty</body></html>"
    defects_u, styles_u = gate.scan_html(unquoted, "unquoted.html")
    assert defects_u == []
    assert styles_u == (0, 0)


def test_inline_style_reporting_counts_tags_and_attributes() -> None:
    html = (
        "<html><head><style>body{margin:0}</style></head>"
        '<body style="color:black"><p style="padding:0">ok</p></body></html>'
    )
    defects, styles = gate.scan_html(html, "styled.html")
    assert defects == []
    assert styles == (1, 2)


def test_main_passes_on_clean_tree_and_reports_styles(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "public"
    root.mkdir()
    (root / "index.html").write_text(
        '<html><head><style>a{}</style><script src="/main.js"></script></head>'
        '<body style="margin:0"><script type="application/ld+json">{}</script></body></html>',
        encoding="utf-8",
    )
    rc = gate.main(["--root", str(root), "--report-inline-styles"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "ok: no inline executable JS" in captured.out
    assert "inline-styles:" in captured.out
    assert "1 <style>" in captured.out
    assert "1 style=" in captured.out


def test_main_fails_on_inline_js_tree_and_truncates_over_thirty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "public"
    root.mkdir()
    buttons = "".join(f'<button onclick="f{i}()">x</button>' for i in range(32))
    (root / "bad.html").write_text(
        f"<html><body><script>evil()</script>{buttons}</body></html>",
        encoding="utf-8",
    )
    rc = gate.main(["--root", str(root)])
    captured = capsys.readouterr()
    assert rc == 1
    assert "no-inline-js: 33 defect(s)" in captured.err
    assert "...and 3 more" in captured.err


def test_main_handles_missing_or_empty_root(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc_missing = gate.main(["--root", str(tmp_path / "does-not-exist")])
    assert rc_missing == 1
    assert "not built" in capsys.readouterr().err

    empty = tmp_path / "empty"
    empty.mkdir()
    rc_empty = gate.main(["--root", str(empty)])
    assert rc_empty == 0
    assert "no HTML pages found" in capsys.readouterr().err
