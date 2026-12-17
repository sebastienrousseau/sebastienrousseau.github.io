# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""check_taxonomy: exit codes for a missing PyYAML, a missing taxonomy, a
structurally broken taxonomy, a fully resolved corpus and --strict."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "dev" / "check_taxonomy.py"
sys.path.insert(0, str(SCRIPT.parent))

import check_taxonomy as ct

ENTRY = 'ai:\n  name: AI\n  plural: AI\n  description: d\n  category: ai\n  aliases: ["machine learning"]\n'


def test_missing_pyyaml_exits_2(monkeypatch, capsys) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)  # makes `import yaml` raise
    spec = importlib.util.spec_from_file_location("_check_taxonomy_noyaml", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    with pytest.raises(SystemExit) as exc:
        spec.loader.exec_module(module)
    assert exc.value.code == 2
    assert "PyYAML not installed" in capsys.readouterr().err


def test_missing_taxonomy_exits_2(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(ct, "TAXONOMY", tmp_path / "taxonomy.yml")
    with pytest.raises(SystemExit) as exc:
        ct.load_taxonomy()
    assert exc.value.code == 2
    assert "missing" in capsys.readouterr().err


def _run(tmp_path: Path, monkeypatch, taxonomy: str, posts: dict[str, str], *argv: str) -> int:
    tax = tmp_path / "taxonomy.yml"
    tax.write_text(taxonomy, encoding="utf-8")
    post_dir = tmp_path / "_posts"
    post_dir.mkdir()
    for name, tags in posts.items():
        (post_dir / name).write_text(f'---\ntags: "{tags}"\n---\nBody\n', encoding="utf-8")
    monkeypatch.setattr(ct, "TAXONOMY", tax)
    monkeypatch.setattr(ct, "POSTS", post_dir)
    monkeypatch.setattr(sys, "argv", ["check_taxonomy", *argv])
    return ct.main()


def test_structural_problems_exit_2(tmp_path: Path, monkeypatch, capsys) -> None:
    rc = _run(tmp_path, monkeypatch, "ai:\n  name: AI\n", {})
    assert rc == 2
    out = capsys.readouterr().out
    assert "Taxonomy structural problems:" in out
    assert "ai: missing required field 'plural'" in out


def test_fully_resolved_corpus_exits_0(tmp_path: Path, monkeypatch, capsys) -> None:
    rc = _run(tmp_path, monkeypatch, ENTRY, {"a.md": "AI, machine learning"})
    assert rc == 0
    out = capsys.readouterr().out
    assert "Coverage: 2/2 tag occurrences resolve (100.0%)" in out
    assert "All post tags resolve through aliases." in out


def test_orphans_fail_only_in_strict_mode(tmp_path: Path, monkeypatch, capsys) -> None:
    rc = _run(tmp_path, monkeypatch, ENTRY, {"a.md": "ai, kazoo"}, "--strict")
    assert rc == 1
    captured = capsys.readouterr()
    assert "1  kazoo" in captured.out
    assert "strict mode: failing build on orphan tags" in captured.err
