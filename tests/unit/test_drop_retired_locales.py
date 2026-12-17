# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""drop_retired_locales removes retired locales from the build copy only."""

from __future__ import annotations

from pathlib import Path

import drop_retired_locales as drl
import pytest


def test_retired_codes_match_the_registry() -> None:
    codes = drl.retired_codes()
    assert len(codes) == 30
    assert not {"en", "fr", "de", "es", "ja"} & set(codes)
    assert {"ar", "ko", "zh-hant", "mr"} <= set(codes)


def test_drop_removes_only_the_named_locale_folders(tmp_path: Path) -> None:
    for name in ("mr", "fr", "ko"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "post.md").write_text("x", encoding="utf-8")
    (tmp_path / "2026-01-01-post.md").write_text("x", encoding="utf-8")
    assert drl.drop(tmp_path, ("mr", "ko", "yo")) == ["mr", "ko"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["2026-01-01-post.md", "fr"]


def test_main_drops_retired_locales_from_the_build_copy(tmp_path: Path, capsys) -> None:
    (tmp_path / "mr").mkdir()
    (tmp_path / "ja").mkdir()
    assert drl.main(["--dir", str(tmp_path)]) == 0
    assert not (tmp_path / "mr").exists()
    assert (tmp_path / "ja").is_dir()
    assert "removed 1 retired locale(s)" in capsys.readouterr().out


def test_main_refuses_the_committed_posts_directory() -> None:
    posts = Path(drl.__file__).resolve().parents[2] / "_posts"
    with pytest.raises(SystemExit):
        drl.main(["--dir", str(posts)])
