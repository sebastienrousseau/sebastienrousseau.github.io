# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The labs inherit the rendered navigation and fingerprinted site assets."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts/postbuild/sync_lab_chrome.py"
_SPEC = importlib.util.spec_from_file_location("sync_lab_chrome", _PATH)
assert _SPEC and _SPEC.loader
chrome = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(chrome)

HOME = (
    '<link rel="stylesheet" href="/fonts/fonts.css">'
    '<link rel="stylesheet" href="/_csp/site.css" integrity="sha256-test">'
    '<script src="/theme-init.123.js" defer></script>'
    '<header class="ap-nav"><nav aria-label="Primary navigation"></nav></header>'
    '<footer class="ap-foot">Footer navigation</footer>'
    '<script src="/main.123.js" defer></script>'
)
LAB = (
    '<html><head><!-- site-chrome:head --><link rel="stylesheet" href="demo.css"></head>'
    '<body><!-- site-chrome:header --><main id="main"></main><!-- site-chrome:footer -->'
    '<script src="demo.js"></script><!-- site-chrome:scripts --></body></html>'
)


def test_labs_share_navigation_and_assets_without_losing_their_script() -> None:
    shared = chrome.rendered_chrome(HOME)
    out = chrome.sync_lab(LAB, shared)
    assert '<header class="ap-nav">' in out
    assert 'href="/_csp/site.css"' in out
    assert out.index('href="/_csp/site.css"') < out.index('href="demo.css"')
    assert 'href="#main"' in out
    assert '<footer class="ap-foot">' in out
    assert 'src="demo.js"' in out and 'src="/main.123.js"' in out
    assert chrome.sync_lab(out, shared) == out


def test_fails_when_rendered_navigation_is_missing() -> None:
    with pytest.raises(ValueError, match="expected rendered site chrome"):
        chrome.rendered_chrome('<link rel="stylesheet" href="/_csp/site.css">')


def test_fails_when_lab_placeholder_is_missing() -> None:
    with pytest.raises(ValueError, match="header placeholder"):
        chrome.sync_lab(
            LAB.replace("<!-- site-chrome:header -->", ""), chrome.rendered_chrome(HOME)
        )


def test_fails_when_a_fingerprinted_script_is_duplicated() -> None:
    with pytest.raises(ValueError, match="expected rendered site chrome"):
        chrome.rendered_chrome(HOME + '<script src="/main.456.js" defer></script>')


def test_fails_when_no_shared_stylesheet_is_rendered() -> None:
    home = HOME.replace("/fonts/fonts.css", "/x.css").replace("/_csp/site.css", "/y.css")
    with pytest.raises(ValueError, match="expected rendered site chrome"):
        chrome.rendered_chrome(home)


def _public(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, labs: tuple[str, ...]) -> Path:
    public = tmp_path / "public"
    public.mkdir()
    (public / "index.html").write_text(HOME, encoding="utf-8")
    for name in labs:
        (public / name).parent.mkdir(parents=True, exist_ok=True)
        (public / name).write_text(LAB, encoding="utf-8")
    monkeypatch.setattr(chrome, "PUBLIC", public)
    return public


def test_main_syncs_every_lab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    public = _public(tmp_path, monkeypatch, chrome.LABS)
    chrome.main()
    for name in chrome.LABS:
        assert '<header class="ap-nav">' in (public / name).read_text(encoding="utf-8")
    assert f"on {len(chrome.LABS)} labs" in capsys.readouterr().out


def test_main_fails_when_a_lab_output_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _public(tmp_path, monkeypatch, chrome.LABS[:1])
    with pytest.raises(FileNotFoundError, match="lab output missing"):
        chrome.main()
