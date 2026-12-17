# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Each module's behaviour when PyYAML is missing at import time.

The module is loaded a second time, under a private name, with ``yaml``
blocked in ``sys.modules``; the copy already imported by other tests is
never touched.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _sub in ("scripts/generators", "scripts/postbuild", "scripts/lib", "scripts"):
    if str(ROOT / _sub) not in sys.path:
        sys.path.insert(0, str(ROOT / _sub))


def _load_without_yaml(monkeypatch: pytest.MonkeyPatch, rel: str) -> ModuleType:
    monkeypatch.setitem(sys.modules, "yaml", None)
    name = "_no_yaml_" + Path(rel).stem
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("rel", "message"),
    [
        ("scripts/generators/build_trust.py", "build_trust: pyyaml not installed"),
        ("scripts/generators/build_speaking.py", "build_speaking: pyyaml not installed"),
    ],
)
def test_generators_name_the_missing_dependency_and_fail(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], rel: str, message: str
) -> None:
    with pytest.raises(ImportError):
        _load_without_yaml(monkeypatch, rel)
    assert message in capsys.readouterr().err


def test_internal_links_degrades_to_an_empty_taxonomy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module = _load_without_yaml(monkeypatch, "scripts/postbuild/postbuild_lib/internal_links.py")
    assert module.yaml is None
    taxonomy = tmp_path / "taxonomy.yml"
    taxonomy.write_text("ai:\n  name: AI\n", encoding="utf-8")
    assert not module.load_taxonomy(taxonomy)
