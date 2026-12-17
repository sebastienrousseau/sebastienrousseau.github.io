# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""The site-wide manifest check must reject missing and invalid data."""

import importlib.util
import json
import struct
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "validation/test_shared_manifest.py"
_SPEC = importlib.util.spec_from_file_location("shared_manifest", _PATH)
assert _SPEC and _SPEC.loader
shared_manifest = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(shared_manifest)


def test_shared_manifest_audits_every_page_and_icon(tmp_path: Path) -> None:
    manifest = {
        "name": "Example",
        "scope": "/",
        "start_url": ".",
        "icons": [{"src": f"/icon-{size}.png", "sizes": f"{size}x{size}"} for size in (192, 512)],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    for size in (192, 512):
        (tmp_path / f"icon-{size}.png").write_bytes(
            b"\x89PNG\r\n\x1a\n" + b"\0" * 8 + struct.pack(">II", size, size)
        )
    (tmp_path / "index.html").write_text('<head><link rel="manifest" href="/manifest.json"></head>')
    missing = tmp_path / "lab.html"
    missing.write_text("<head></head>")
    count, errors = shared_manifest.validate(tmp_path)
    assert count == 2
    assert len(errors) == 1 and "lab.html" in errors[0]
    missing.write_text('<head><link rel="manifest" href="/manifest.json"></head>')
    assert shared_manifest.validate(tmp_path) == (2, [])
    (tmp_path / "icon-512.png").write_bytes(b"invalid")
    assert any("invalid 512x512 icon" in error for error in shared_manifest.validate(tmp_path)[1])
