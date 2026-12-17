# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The Worker's baked-in locale sets equal the language registry.

The router reads ``worker-assets/lang-registry.json`` at run time but keeps
in-code fallbacks: ``ACTIVE_LANGS_FALLBACK`` (lang-router.js) and
``RETIRED_LANGS`` (retired-locales.js, 410 Gone). A registry change that
leaves either behind would route to a locale that is not built, or serve a
retired one, so both are pinned here.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _lang_registry as registry


def _js_set(path: str, name: str) -> set[str]:
    text = (ROOT / path).read_text(encoding="utf-8")
    m = re.search(rf"export const {name} = new Set\(\[(.*?)\]\);", text, re.DOTALL)
    assert m, f"{name} not found in {path}"
    return set(re.findall(r"'([a-z-]+)'", m.group(1)))


def test_active_fallback_matches_the_registry() -> None:
    expected = {lang.code for lang in registry.active()} - {"en"}
    assert _js_set("workers/lang-router.js", "ACTIVE_LANGS_FALLBACK") == expected


def test_retired_set_matches_the_registry() -> None:
    expected = {lang.code for lang in registry.retired()}
    assert _js_set("workers/retired-locales.js", "RETIRED_LANGS") == expected


def test_committed_lang_registry_asset_matches() -> None:
    payload = json.loads((ROOT / "worker-assets" / "lang-registry.json").read_text())
    assert payload["active"] == [lang.code for lang in registry.active()]
    assert payload["retired"] == sorted(lang.code for lang in registry.retired())
