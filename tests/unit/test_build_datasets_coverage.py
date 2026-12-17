# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Error paths of build_datasets: a post naming a table it does not have,
and a run with no declared datasets at all."""

from __future__ import annotations

from pathlib import Path

import build_datasets as bd
import pytest

_ONE_TABLE = """---
title: "Index"
dataset_table: "2"
---

| Layer | Weight |
| --- | --- |
| Data | 20% |
"""


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    posts = tmp_path / "_posts"
    posts.mkdir()
    monkeypatch.setattr(bd, "POSTS", posts)
    monkeypatch.setattr(bd, "OUT_DIR", tmp_path / "public" / "data")
    monkeypatch.setattr(bd, "MANIFEST", tmp_path / "datasets.json")
    return posts


def test_build_rejects_out_of_range_table(sandbox: Path, capsys: pytest.CaptureFixture) -> None:
    (sandbox / "2026-01-01-index.md").write_text(_ONE_TABLE, encoding="utf-8")

    assert bd.build() == []

    err = capsys.readouterr().err
    assert "2026-01-01-index.md declares table 2, found 1" in err
    assert not (sandbox.parent / "datasets.json").exists()


def test_main_fails_when_no_dataset_declared(sandbox: Path, capsys: pytest.CaptureFixture) -> None:
    (sandbox / "2026-01-01-plain.md").write_text('---\ntitle: "Plain"\n---\nbody\n', "utf-8")

    assert bd.main() == 1

    assert "no datasets declared" in capsys.readouterr().err
    assert (sandbox.parent / "datasets.json").is_file()
