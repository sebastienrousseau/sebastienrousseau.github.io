#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Refresh ``_layouts/`` from the academic theme, or refuse when unsafe.

The site's layouts come from ``themes/academic`` in ssg-themes.github.io
(ADR-0014). Since that theme was made anonymous, every site value in it
(brand, portrait, social links, CSP hosts, schema graph, hero copy) is a
``{{key}}`` placeholder filled from each page's front matter. This site
does not supply those keys yet, so copying the flattened theme over the
committed layouts would replace the branding with empty placeholders.

The sync therefore flattens the theme into a scratch directory first and
compares the placeholder keys it needs with the keys the committed
layouts already use. If the theme needs a key the site has never
supplied, nothing is written and the missing keys are listed.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYOUTS = ROOT / "_layouts"
_PLACEHOLDER_RE = re.compile(r"\{\{[!&]?\s*([a-z][a-z0-9_]*)\s*\}\}")


def placeholder_keys(directory: Path) -> set[str]:
    """Every ``{{key}}`` (or raw ``{{!key}}``) used by the HTML layouts."""
    keys: set[str] = set()
    for page in directory.glob("*.html"):
        keys.update(_PLACEHOLDER_RE.findall(page.read_text(encoding="utf-8")))
    keys.discard("else")
    return keys


def missing_keys(flattened: Path, layouts: Path) -> list[str]:
    """Keys the flattened theme needs that the site's layouts never use."""
    return sorted(placeholder_keys(flattened) - placeholder_keys(layouts))


def flatten(theme: Path, destination: Path) -> None:
    tool = theme / "tools" / "flatten.py"
    if not (theme / "_layouts").is_dir() or not tool.is_file():
        raise FileNotFoundError(f"theme not found at {theme} (set THEME_DIR)")
    subprocess.run(
        [sys.executable, str(tool), "--site", str(theme / "_layouts"), str(destination)],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def sync(theme: Path, layouts: Path | None = None) -> list[str]:
    """Copy the flattened theme into ``layouts``; return the missing keys.

    A non-empty result means nothing was copied."""
    layouts = LAYOUTS if layouts is None else layouts
    with tempfile.TemporaryDirectory() as scratch:
        flattened = Path(scratch)
        flatten(theme, flattened)
        missing = missing_keys(flattened, layouts)
        if not missing:
            for path in flattened.iterdir():
                shutil.copyfile(path, layouts / path.name)
    return missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        missing = sync(args.theme.resolve())
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1
    if missing:
        print(
            "theme-sync refused: the theme needs front-matter keys this site does "
            f"not supply yet ({len(missing)}): {', '.join(missing)}. "
            "See the key map in themes/academic/INTEGRATION.md; "
            "_layouts/ is unchanged.",
            file=sys.stderr,
        )
        return 1
    print(f"theme-sync: _layouts/ refreshed from {args.theme}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
