#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Smoke test: every render-data file matches the FR source on shape.

build_translations.py ingests four lang-keyed data files at module
load:

    * home_patches.json   — homepage chrome patches
    * static_bodies.json  — static-page body HTML
    * static_patches.json — static-page chrome patches
    * chrome_patches.json — inline (non-strings-derived) chrome patches

The French file is the canonical reference (extracted from the
original inline literals in build_translations.py). Every other
language file must carry:

    * the same number of entries for home_patches.json and the inline
      chrome_patches.json
    * the same regex patterns as FR for home_patches.json and the inline
      chrome_patches.json (a count can match while the patterns do not:
      32 locales carried an older home set of the same length and served
      23 English strings on their home page)
    * every static_patches.json pattern FR and DE share (the English-source
      patterns; each locale may add its own patterns over its curated body
      text, so static files are not compared by count)
    * the same keys for static_bodies.json

Missing/extra entries fail the build. This is what prevents a DE
home-patches file with 76 entries (vs FR's 77) from silently leaving
one EN string unmasked on /de/.

Run from repo root: ``python3 scripts/test_i18n_render_data.py``.
Exits non-zero on any defect. Wired into ``build.sh``.
"""

from __future__ import annotations

import sys as _sys  # path bootstrap — scripts reorg (scripts/lib/ on sys.path)
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "scripts" / "lib"))

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import _lang_registry  # type: ignore[import-not-found]
import _locale_indexing  # type: ignore[import-not-found]

ROOT = Path(__file__).resolve().parents[2]
I18N_DIR = ROOT / "_data" / "i18n"


# Placeholder rows a draft translation used to pad its list up to the FR
# count. They satisfy a count check while translating nothing, which is
# exactly how bn/ha/ro/yo shipped 151 padded rows apiece and left their
# static pages leaking English inside <main> — where the EN-leakage gate,
# scoped to chrome, could not see it.
_PLACEHOLDER = "__draft_static_pad_"


def check_patches(code: str, name: str, loader, fr_count: int) -> list[str]:
    try:
        entries = loader(code)
    except _lang_registry.LanguageError as e:
        return [str(e)]
    if len(entries) != fr_count:
        return [f"[{code}/{name}] count mismatch: {len(entries)} vs FR reference {fr_count}"]
    pads = [i for i, (pattern, _) in enumerate(entries) if _PLACEHOLDER in pattern]
    if pads:
        return [
            f"[{code}/{name}] {len(pads)} placeholder row(s) padding the count "
            f"(first at index {pads[0]}) — translate them or shorten the FR reference"
        ]
    return []


def check_pattern_set(code: str, name: str, entries, fr_patterns: list[str]) -> list[str]:
    """Every FR pattern present, and no pattern FR does not carry."""
    patterns = {pattern for pattern, _ in entries}
    missing = [p for p in fr_patterns if p not in patterns]
    extra = sorted(patterns - set(fr_patterns))
    if not (missing or extra):
        return []
    sample = (missing or extra)[0][:60]
    return [
        f"[{code}/{name}] patterns differ from FR: {len(missing)} missing, "
        f"{len(extra)} extra (first: {sample!r})"
    ]


def check_required_patterns(code: str, name: str, entries, required: list[str]) -> list[str]:
    """Every required pattern present; patterns of the locale's own allowed."""
    patterns = {pattern for pattern, _ in entries}
    missing = [p for p in required if p not in patterns]
    if not missing:
        return []
    return [
        f"[{code}/{name}] {len(missing)} shared FR/DE pattern(s) missing "
        f"(first: {missing[0][:60]!r})"
    ]


def check_bodies(code: str, fr_keys: set[str]) -> list[str]:
    try:
        bodies = _lang_registry.load_static_bodies(code)
    except _lang_registry.LanguageError as e:
        return [str(e)]
    keys = set(bodies)
    required = fr_keys
    if not _locale_indexing.is_indexed(code):
        # A noindex locale may leave the indexed-only pages untranslated.
        required = fr_keys - _locale_indexing.indexed_only_pages()
    problems: list[str] = [
        f"[{code}/static_bodies] missing key: {missing!r}" for missing in sorted(required - keys)
    ]
    problems.extend(
        f"[{code}/static_bodies] extra key (not in FR ref): {extra!r}"
        for extra in sorted(keys - fr_keys)
    )
    return problems


def render_targets() -> list[str]:
    """Rendered locales to compare with FR: the registry's active ones.

    A retired locale keeps its data files but is never rendered, so its
    patches no longer have to follow FR's."""
    active = {lang.code for lang in _lang_registry.active()}
    return sorted(
        d.name
        for d in I18N_DIR.iterdir()
        if d.name in active - {"fr", "en"} and (d / "home_patches.json").is_file()
    )


def main() -> int:
    # FR is the canonical reference.
    try:
        fr_home = _lang_registry.load_home_patches("fr")
        fr_static = _lang_registry.load_static_patches("fr")
        fr_chrome = _lang_registry.load_chrome_patches_inline("fr")
        fr_bodies = _lang_registry.load_static_bodies("fr")
    except _lang_registry.LanguageError as e:
        print(f"error loading FR reference: {e}", file=sys.stderr)
        return 1

    fr_body_keys = set(fr_bodies)
    de_static = {p for p, _ in _lang_registry.load_static_patches("de")}
    static_shared = [p for p, _ in fr_static if p in de_static]

    targets = render_targets()
    if not targets:
        print("warn: no non-FR languages with home_patches.json", file=sys.stderr)
        return 0

    all_problems: list[str] = []
    for code in targets:
        all_problems.extend(
            check_patches(code, "home_patches", _lang_registry.load_home_patches, len(fr_home))
        )
        all_problems.extend(
            check_required_patterns(
                code, "static_patches", _lang_registry.load_static_patches(code), static_shared
            )
        )
        all_problems.extend(
            check_patches(
                code, "chrome_patches", _lang_registry.load_chrome_patches_inline, len(fr_chrome)
            )
        )
        all_problems.extend(
            check_pattern_set(
                code,
                "home_patches",
                _lang_registry.load_home_patches(code),
                [p for p, _ in fr_home],
            )
        )
        all_problems.extend(
            check_pattern_set(
                code,
                "chrome_patches",
                _lang_registry.load_chrome_patches_inline(code),
                [p for p, _ in fr_chrome],
            )
        )
        all_problems.extend(check_bodies(code, fr_body_keys))

    if all_problems:
        print("render-data parity defects:", file=sys.stderr)
        for line in all_problems[:50]:
            print(f"  - {line}", file=sys.stderr)
        if len(all_problems) > 50:
            print(f"  …and {len(all_problems) - 50} more", file=sys.stderr)
        return 1

    print(
        f"ok: render-data parity passes for {len(targets)} language(s) "
        f"({', '.join(targets)}); FR has home={len(fr_home)} "
        f"static={len(fr_static)} chrome={len(fr_chrome)} "
        f"bodies={len(fr_bodies)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
