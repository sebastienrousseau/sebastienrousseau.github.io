# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""build_search_ui skips unbuilt locales and fails without public/."""

from __future__ import annotations

from pathlib import Path

import build_search_ui as bsu
import pytest


def test_main_fails_without_public(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(bsu, "PUBLIC", tmp_path / "public")

    assert bsu.main() == 1
    assert "public/ not found" in capsys.readouterr().err


def test_main_skips_unbuilt_locale_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    public = tmp_path / "public"
    public.mkdir()
    monkeypatch.setattr(bsu, "PUBLIC", public)
    active = bsu._lang_registry.active()

    assert bsu.main() == 0

    assert (public / "search-ui.json").is_file()
    assert not any(p.is_dir() for p in public.iterdir())
    out = capsys.readouterr().out
    assert f"wrote 1 search-ui.json file(s), skipped {len(active) - 1}" in out
