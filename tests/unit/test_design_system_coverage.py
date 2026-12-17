# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""design_system.apply refuses a shell without a style block, and
applied_css returns None when the markers are absent or unterminated."""

from __future__ import annotations

from pathlib import Path

import design_system as ds
import pytest


@pytest.fixture
def core(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "core.css"
    path.write_text("a{}", encoding="utf-8")
    monkeypatch.setattr(ds, "CORE_PATH", path)


def test_apply_requires_style_open(core: None) -> None:
    with pytest.raises(RuntimeError, match="shell <style> block not found"):
        ds.apply("<html><head></head></html>", css="x{}")


def test_apply_requires_style_close(core: None) -> None:
    with pytest.raises(RuntimeError, match="shell </style> not found"):
        ds.apply(f"<head>\n{ds.STYLE_OPEN}body{{}}\n", css="x{}")


def test_applied_css_absent_or_unterminated() -> None:
    assert ds.applied_css("<style>body{}</style>") is None
    assert ds.applied_css(f"<style>{ds.DS_START}x{{}}</style>") is None
    assert ds.applied_css(f"{ds.DS_START}x{{}}{ds.DS_END}") == "x{}"
