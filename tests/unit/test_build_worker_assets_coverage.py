# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""build_worker_assets.main on an unbuilt tree: the committed redirect map
is kept, and only the registry and slug maps are written."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_worker_assets as bwa


def test_main_keeps_committed_redirects_when_public_is_unbuilt(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    out_dir = tmp_path / "worker-assets"
    monkeypatch.setattr(bwa, "ROOT", tmp_path)
    monkeypatch.setattr(bwa, "OUT_DIR", out_dir)
    monkeypatch.setattr(bwa, "emit_static_slugs", lambda: [])
    monkeypatch.setattr(bwa, "emit_redirects", lambda: None)
    monkeypatch.setattr(bwa, "emit_article_locales", lambda: None)

    assert bwa.main() == 0

    out = capsys.readouterr().out
    assert "skip worker-assets/redirects.json: public/ not built" in out
    assert "wrote worker-assets/lang-registry.json" in out
    assert "article-locales" not in out
    registry = json.loads((out_dir / "lang-registry.json").read_text(encoding="utf-8"))
    assert registry["version"] == 1
    assert registry["active"][0] == "en"
    assert not (out_dir / "redirects.json").exists()
