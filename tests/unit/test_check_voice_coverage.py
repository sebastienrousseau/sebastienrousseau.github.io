# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""check_voice: the network-enabled path of check_article, the ``--today``
lookup and main()'s exit codes. Every socket is replaced by a stub.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import check_voice as cv
import pytest

_BANNER = "https://cloudcdn.pro/stocks/images/x.webp"
_CITE = '[source](https://example.com/a "Title")'
_BODY = (
    "<!-- lead-start -->\n"
    "> **Executive Summary** the summary.\n\n"
    "## One\ntext\n\n"
    "```mermaid\nsequenceDiagram\n    A->>B: request\n    B-->>A: reply\n```\n\n"
    "## Two\ntext\n\n"
    "## Frequently Asked Questions\n\n**A question?**\n\n"
    f"## References\n\n{_CITE}\n"
)


class _Resp:
    def __init__(self, status: int) -> None:
        self.status = status

    def __enter__(self) -> _Resp:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False


def _today() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")


def _write(directory: Path, name: str | None = None) -> Path:
    fm = dict.fromkeys(cv._REQUIRED_FM, "value")
    fm["date"] = dt.datetime.now(dt.UTC).strftime("%B %d, %Y")
    fm["banner"] = _BANNER
    head = "".join(f'{k}: "{v}"\n' for k, v in fm.items())
    directory.mkdir(parents=True, exist_ok=True)
    p = directory / (name or f"{_today()}-a-post.md")
    p.write_text(f"---\n{head}---\n\n# Title\n\n{_BODY}", encoding="utf-8")
    return p


def _record_urlopen(monkeypatch: pytest.MonkeyPatch, status: int = 200) -> list[str]:
    seen: list[str] = []

    def fake(req, timeout):  # type: ignore[no-untyped-def]
        seen.append(req.full_url)
        return _Resp(status)

    monkeypatch.setattr(cv.urllib.request, "urlopen", fake)
    return seen


# --- check_article with the network enabled --------------------------------


def test_check_article_probes_the_banner_and_citations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _record_urlopen(monkeypatch)
    assert cv.check_article(_write(tmp_path), check_links=True) == []
    assert sorted(seen) == sorted([_BANNER, "https://example.com/a"])


def test_check_article_probes_only_the_banner_without_check_links(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _record_urlopen(monkeypatch)
    assert cv.check_article(_write(tmp_path)) == []
    assert seen == [_BANNER]


def test_check_article_reports_a_dead_banner_and_dead_citation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _record_urlopen(monkeypatch, status=404)
    defects = cv.check_article(_write(tmp_path), check_links=True)
    assert f"banner: {_BANNER} returned HTTP 404" in defects
    assert "link-rot: https://example.com/a → HTTP 404" in defects


# --- _today_article --------------------------------------------------------


def test_today_article_picks_the_first_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    posts = tmp_path / "_posts"
    second = _write(posts, f"{_today()}-b.md")
    first = _write(posts, f"{_today()}-a.md")
    _write(posts, "2020-01-01-old.md")
    monkeypatch.setattr(cv, "ROOT", tmp_path)
    assert cv._today_article() == first
    assert second.exists()


def test_today_article_is_none_without_a_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "_posts").mkdir()
    monkeypatch.setattr(cv, "ROOT", tmp_path)
    assert cv._today_article() is None


# --- main ------------------------------------------------------------------


def test_main_today_without_an_article_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "_posts").mkdir()
    monkeypatch.setattr(cv, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["check_voice", "--today"])
    assert cv.main() == 1
    assert f"no _posts/{_today()}-*.md found" in capsys.readouterr().err


def test_main_today_checks_the_picked_article(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "_posts")
    monkeypatch.setattr(cv, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["check_voice", "--today", "--no-network"])
    assert cv.main() == 0
    assert capsys.readouterr().out.strip() == f"check_voice: {path.name} — OK"


def test_main_clean_path_reports_ok_with_network_stubbed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path)
    seen = _record_urlopen(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["check_voice", str(path), "--check-links"])
    assert cv.main() == 0
    assert "— OK" in capsys.readouterr().out
    assert "https://example.com/a" in seen


def test_main_lists_defects_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path, "2020-01-01-old.md")
    monkeypatch.setattr(sys, "argv", ["check_voice", str(path), "--no-network"])
    assert cv.main() == 1
    err = capsys.readouterr().err
    assert f"defect(s) in {path}" in err
    assert "  - date:" in err
