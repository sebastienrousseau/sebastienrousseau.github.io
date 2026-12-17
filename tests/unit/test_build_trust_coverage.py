# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""build_trust: empty recognition list renders nothing; a missing shell
fails the run without writing the page."""

from __future__ import annotations

from pathlib import Path

import build_trust as btr
import pytest


def test_recognition_section_empty() -> None:
    assert btr._recognition_section([]) == ""


def test_main_fails_without_shell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(btr, "SHELL_SRC", tmp_path / "articles" / "index.html")
    monkeypatch.setattr(btr, "PUBLIC", tmp_path)

    assert btr.main() == 1
    assert "shell missing" in capsys.readouterr().err
    assert not (tmp_path / "trust").exists()
