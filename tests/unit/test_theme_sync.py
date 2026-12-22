# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""theme-sync never overwrites the layouts with unfilled placeholders."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "dev"))

import theme_sync

_FLATTEN = """\
import sys
from pathlib import Path
src, dst = Path(sys.argv[2]), Path(sys.argv[3])
dst.mkdir(parents=True, exist_ok=True)
for page in src.glob("*.html"):
    (dst / page.name).write_text(page.read_text())
"""


def _theme(tmp_path: Path, body: str) -> Path:
    theme = tmp_path / "theme"
    (theme / "_layouts").mkdir(parents=True)
    (theme / "tools").mkdir()
    (theme / "tools" / "flatten.py").write_text(_FLATTEN, encoding="utf-8")
    (theme / "_layouts" / "page.html").write_text(body, encoding="utf-8")
    return theme


def _site(tmp_path: Path, body: str) -> Path:
    layouts = tmp_path / "_layouts"
    layouts.mkdir()
    (layouts / "page.html").write_text(body, encoding="utf-8")
    return layouts


def test_refuses_and_keeps_layouts_when_keys_are_missing(tmp_path: Path) -> None:
    theme = _theme(tmp_path, "<h1>{{brand_name}}</h1>{{else}}{{!schema_graph}}{{title}}")
    layouts = _site(tmp_path, "<h1>Site</h1>{{title}}")
    assert theme_sync.sync(theme, layouts) == ["brand_name", "schema_graph"]
    assert (layouts / "page.html").read_text() == "<h1>Site</h1>{{title}}"


def test_copies_when_every_key_is_supplied(tmp_path: Path) -> None:
    theme = _theme(tmp_path, "<h1>{{title}}</h1><main>{{!content}}</main>")
    layouts = _site(tmp_path, "<h2>{{title}}</h2>{{content}}")
    assert theme_sync.sync(theme, layouts) == []
    assert (layouts / "page.html").read_text() == "<h1>{{title}}</h1><main>{{!content}}</main>"


def test_main_reports_a_missing_theme(tmp_path: Path, capsys) -> None:
    assert theme_sync.main(["--theme", str(tmp_path / "absent")]) == 1
    assert "theme not found" in capsys.readouterr().err


def test_main_refuses_against_the_profile_theme_shape(tmp_path: Path, capsys) -> None:
    theme = _theme(tmp_path, "{{brand_name}}")
    _site(tmp_path, "Site")
    original = theme_sync.LAYOUTS
    theme_sync.LAYOUTS = tmp_path / "_layouts"
    try:
        assert theme_sync.main(["--theme", str(theme)]) == 1
    finally:
        theme_sync.LAYOUTS = original
    assert "brand_name" in capsys.readouterr().err


def test_main_refreshes_when_every_key_is_supplied(tmp_path: Path, capsys) -> None:
    theme = _theme(tmp_path, "<h1>{{title}}</h1>")
    layouts = _site(tmp_path, "{{title}}")
    original = theme_sync.LAYOUTS
    theme_sync.LAYOUTS = layouts
    try:
        assert theme_sync.main(["--theme", str(theme)]) == 0
    finally:
        theme_sync.LAYOUTS = original
    assert (layouts / "page.html").read_text() == "<h1>{{title}}</h1>"
    assert "refreshed" in capsys.readouterr().out
