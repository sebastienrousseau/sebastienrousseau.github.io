# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_case_studies' loaders and guard paths: malformed or
slug-less YAML, missing / broken overlays and metrics, the locale-fork import
guard, the missing-shell exit and the PyYAML import guard. All inputs live in
``tmp_path``."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import build_case_studies as bcs
import pytest


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    d = tmp_path / "case-studies"
    d.mkdir()
    monkeypatch.setattr(bcs, "DATA_DIR", d)
    return d


def test_load_studies_returns_empty_without_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bcs, "DATA_DIR", tmp_path / "absent")
    assert bcs._load_studies() == []


def test_load_studies_skips_bad_yaml_and_missing_slug(
    data_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (data_dir / "a-good.yml").write_text("slug: good\ntitle: Good\n", encoding="utf-8")
    (data_dir / "b-broken.yml").write_text("slug: [unclosed\n", encoding="utf-8")
    (data_dir / "c-noslug.yml").write_text("title: No slug\n", encoding="utf-8")
    (data_dir / "d-empty.yml").write_text("", encoding="utf-8")

    assert bcs._load_studies() == [{"slug": "good", "title": "Good"}]
    err = capsys.readouterr().err
    assert "skip b-broken.yml" in err
    assert "skip c-noslug.yml — missing slug" in err
    assert "skip d-empty.yml — missing slug" in err


def test_load_overlay_missing_and_broken(
    data_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert bcs._load_overlay("fr", "good") == {}  # no overlay file
    od = data_dir / "i18n" / "fr"
    od.mkdir(parents=True)
    (od / "good.yml").write_text("title: [unclosed\n", encoding="utf-8")
    assert bcs._load_overlay("fr", "good") == {}
    assert "overlay parse failed" in capsys.readouterr().err
    (od / "good.yml").write_text("title: Bon\n", encoding="utf-8")
    assert bcs._load_overlay("fr", "good") == {"title": "Bon"}


def test_load_metrics_missing_broken_and_valid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "metrics.json"
    monkeypatch.setattr(bcs, "METRICS_PATH", path)
    assert bcs._load_metrics() == {}
    path.write_text("{bad", encoding="utf-8")
    assert bcs._load_metrics() == {}
    path.write_text(json.dumps({"stars": 3}), encoding="utf-8")
    assert bcs._load_metrics() == {"stars": 3}


def test_hero_variant_is_stable_and_rotates() -> None:
    assert bcs._hero_variant("a") == ("centre", "left", "split")[ord("a") % 3]
    assert bcs._hero_variant("abc") == bcs._hero_variant("abc")
    assert {bcs._hero_variant(s) for s in ("a", "b", "c")} == {"centre", "left", "split"}


def test_unescape_head_metas_is_noop_without_head() -> None:
    text = "&lt;meta name=x&gt; body only"
    assert bcs._unescape_head_metas(text) == text


def test_locale_forks_skip_when_registry_unavailable(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(sys.modules, "_lang_registry", None)
    assert bcs._emit_locale_forks([]) == (0, 0)
    assert "skip locale forks" in capsys.readouterr().err


def test_main_returns_zero_when_shell_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(bcs, "SHELL_SRC", tmp_path / "missing.html")
    monkeypatch.setattr(sys, "argv", ["build_case_studies.py"])
    assert bcs.main() == 0
    assert "missing shell" in capsys.readouterr().err


def test_import_exits_2_without_pyyaml(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)
    spec = importlib.util.spec_from_file_location("_bcs_no_yaml", bcs.__file__)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    with pytest.raises(SystemExit) as exc:
        spec.loader.exec_module(module)
    assert exc.value.code == 2
    assert "PyYAML not installed" in capsys.readouterr().err
