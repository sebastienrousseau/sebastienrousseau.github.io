# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""``worker-assets/slugs/<lang>.json``: the locale router's page map.

Plan WP-S1.4 (finding F4): the Worker redirected ``pref-lang=fr`` on
``/about/`` to ``/fr/about/``, a 404, because it never read the locale's
slug map. ``scripts/build_worker_assets.py`` now writes one map per active
locale from ``_data/i18n/<lang>/slugs.json`` (``static`` and ``articles``),
and the router redirects only to a segment the map names.

Checked here: the emitter merges both maps for every active locale, the
committed files match what it would write, and, once ``public/`` is
built, every target the maps name is a page that exists.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _lang_registry as registry
import build_worker_assets as bwa

ACTIVE = [lang.code for lang in registry.active() if lang.code != "en"]


def test_static_slugs_merges_static_and_articles(tmp_path: Path) -> None:
    fr = tmp_path / "fr"
    fr.mkdir()
    (fr / "slugs.json").write_text(
        json.dumps(
            {
                "_comment": "x",
                "static": {"about": "a-propos"},
                "articles": {"2026-01-02-a": "2026-01-02-b"},
            }
        )
    )
    slugs = bwa.static_slugs(tmp_path)
    assert slugs["fr"] == {"2026-01-02-a": "2026-01-02-b", "about": "a-propos"}
    # A locale with no slugs.json still gets an (empty) map.
    assert set(slugs) == set(ACTIVE)
    assert slugs[next(c for c in ACTIVE if c != "fr")] == {}


def test_committed_maps_match_the_emitter() -> None:
    expected = bwa.static_slugs()
    for lang in ACTIVE:
        path = ROOT / "worker-assets" / "slugs" / f"{lang}.json"
        assert path.is_file(), f"{path} missing: run scripts/build_worker_assets.py"
        assert json.loads(path.read_text(encoding="utf-8")) == {
            "version": 1,
            "slugs": expected[lang],
        }, f"{path} is stale: run scripts/build_worker_assets.py"


def test_no_map_is_committed_for_a_retired_locale() -> None:
    committed = {p.stem for p in (ROOT / "worker-assets" / "slugs").glob("*.json")}
    assert committed == set(ACTIVE)


def test_emit_prunes_maps_of_locales_that_are_no_longer_active(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bwa, "OUT_DIR", tmp_path)
    (tmp_path / "slugs").mkdir()
    (tmp_path / "slugs" / "mr.json").write_text("{}", encoding="utf-8")
    written = bwa.emit_static_slugs(tmp_path / "i18n")
    assert sorted(p.stem for p in written) == sorted(ACTIVE)
    assert not (tmp_path / "slugs" / "mr.json").exists()


def missing_targets(public: Path) -> list[str]:
    """``/<lang>/<segment>/`` targets the maps name that were not built."""
    return [
        f"/{lang}/{segment}/"
        for lang, slugs in bwa.static_slugs().items()
        for segment in slugs.values()
        if not (public / lang / segment / "index.html").is_file()
    ]


@pytest.mark.skipif(not (ROOT / "public" / "index.html").is_file(), reason="public/ not built")
def test_every_target_is_a_built_page() -> None:
    missing = missing_targets(ROOT / "public")
    assert not missing, f"{len(missing)} redirect targets do not exist: {missing[:20]}"


def unmapped_locale_pages(public: Path) -> list[str]:
    """Locale pages for a live English page that the maps do not name.

    The router serves English for a segment its map lacks, so a locale page
    missing from the map would never be reached by a redirect. Redirect
    stubs are skipped on both sides: the Worker answers an old English URL
    with a 301 before locale routing runs.
    """
    english = [
        p.name
        for p in public.iterdir()
        if (p / "index.html").is_file() and not bwa.refresh_url(p / "index.html")
    ]
    return [
        f"/{lang}/{segment}/"
        for lang, slugs in bwa.static_slugs().items()
        for segment in english
        if segment not in slugs
        and (public / lang / segment / "index.html").is_file()
        and not bwa.refresh_url(public / lang / segment / "index.html")
    ]


@pytest.mark.skipif(not (ROOT / "public" / "index.html").is_file(), reason="public/ not built")
def test_every_locale_page_is_mapped() -> None:
    unmapped = unmapped_locale_pages(ROOT / "public")
    assert not unmapped, f"{len(unmapped)} locale pages missing from slugs.json: {unmapped[:20]}"
