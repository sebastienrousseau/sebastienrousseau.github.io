# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_changelog's bad-month fallback, git PR back-links and
missing-shell guard. Git is mocked; nothing touches the real repository."""

from __future__ import annotations

import subprocess
from pathlib import Path

import build_changelog as bc
import pytest


def test_month_label_passes_bad_input_through() -> None:
    assert bc._month_label("garbage") == "garbage"  # ValueError: no dash
    assert bc._month_label("2026-13-01") == "2026-13"  # IndexError: month 13


class _Done:
    def __init__(self, stdout: str) -> None:
        self.stdout = stdout


def _fake_git(shallow: str, log: str, calls: list[list[str]]):
    def run(cmd, **_kwargs):
        calls.append(cmd)
        if "rev-parse" in cmd:
            return _Done(shallow + "\n")
        return _Done(log)

    return run


def test_pr_links_returns_empty_on_shallow_clone(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(bc.subprocess, "run", _fake_git("true", "", calls))
    assert bc.pr_links() == {}
    assert len(calls) == 1  # git log is never reached


def test_pr_links_swallows_git_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(cmd, **_kwargs):
        raise subprocess.CalledProcessError(128, cmd)

    monkeypatch.setattr(bc.subprocess, "run", boom)
    assert bc.pr_links() == {}


def test_pr_links_maps_newest_pr_per_slug(monkeypatch: pytest.MonkeyPatch) -> None:
    log = "\n".join(
        [
            "\x1ffeat: newer post (#42)",
            "_posts/2026-03-01-alpha.md",
            "_posts/notes.md",
            "",
            "\x1fdocs: no pr number",
            "_posts/2026-02-01-beta.md",
            "\x1ffeat: older (#7)",
            "_posts/2026-03-01-alpha.md",
            "_posts/2026-01-01-gamma.md",
        ]
    )
    calls: list[list[str]] = []
    monkeypatch.setattr(bc.subprocess, "run", _fake_git("false", log, calls))
    assert bc.pr_links() == {"2026-03-01-alpha": 42, "2026-01-01-gamma": 7}
    assert calls[1][:2] == ["git", "log"]


def test_main_aborts_without_shell_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bc, "SHELL_SRC", tmp_path / "missing.html")
    with pytest.raises(SystemExit, match="shell template missing"):
        bc.main()
