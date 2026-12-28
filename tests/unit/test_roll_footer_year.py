# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/dev/roll_footer_year.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import roll_footer_year as rfy


def _seed_tree(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir(parents=True)
    (posts / "en.md").write_text(
        "---\n"
        'title: "2026 Banking Report"\n'
        'copyright: "© Copyright 2007 - 2026 - Sebastien Rousseau. All rights reserved."\n'
        "---\n"
        "Body mentions 2007 - 2026 as prose and must not change.\n",
        encoding="utf-8",
    )
    (posts / "bn.md").write_text(
        '---\ncopyright: "© কপিরাইট ২০০৭ - ২০২৬ - Sebastien Rousseau।"\n---\nBody\n',
        encoding="utf-8",
    )
    (posts / "nofm.md").write_text("No frontmatter here.\n", encoding="utf-8")
    (posts / "unclosed.md").write_text("---\ntitle: broken\n", encoding="utf-8")
    (posts / "already.md").write_text(
        '---\ncopyright: "© Copyright 2007 - 2027 - Sebastien Rousseau."\n---\nBody\n',
        encoding="utf-8",
    )

    fr_dir = tmp_path / "_data" / "i18n" / "fr"
    fr_dir.mkdir(parents=True)
    (fr_dir / "strings.json").write_text(
        json.dumps(
            {
                "footer.copyright": "© Copyright 2007 - 2026 - Sebastien Rousseau.",
                "feeds.channelCopyright": "© Copyright 2007 - 2026 - Sebastien Rousseau.",
                "other": "2026",
            }
        ),
        encoding="utf-8",
    )
    (fr_dir / "chrome_patches.json").write_text(
        json.dumps(
            {
                "meta": "ignored",
                "patches": [
                    ["not-a-pair"],
                    ["Other label 2026", "Autre 2026"],
                    [
                        "© Copyright 2007 - 2026 - Sebastien Rousseau\\. All rights reserved\\.",
                        "© Copyright 2007 - 2026 - Sebastien Rousseau. Tous droits réservés.",
                    ],
                ],
            }
        ),
        encoding="utf-8",
    )


def test_dry_run_check_and_apply_roll_footer_year(tmp_path: Path) -> None:
    _seed_tree(tmp_path)

    # Dry-run leaves files untouched; --check reports non-zero while pending
    assert rfy.main(["--root", str(tmp_path), "--check"]) == 1
    assert "2007 - 2026" in (tmp_path / "_posts" / "en.md").read_text(encoding="utf-8")

    # Apply rolls frontmatter copyright, Bengali numerals, strings.json, and chrome_patches.json
    assert rfy.main(["--root", str(tmp_path), "--apply"]) == 0
    en_text = (tmp_path / "_posts" / "en.md").read_text(encoding="utf-8")
    assert (
        'copyright: "© Copyright 2007 - 2027 - Sebastien Rousseau. All rights reserved."' in en_text
    )
    assert 'title: "2026 Banking Report"' in en_text
    assert "Body mentions 2007 - 2026 as prose" in en_text

    bn_text = (tmp_path / "_posts" / "bn.md").read_text(encoding="utf-8")
    assert "২০০৭ - ২০২৭" in bn_text

    strings_data = json.loads(
        (tmp_path / "_data" / "i18n" / "fr" / "strings.json").read_text(encoding="utf-8")
    )
    assert strings_data["footer.copyright"].endswith("2027 - Sebastien Rousseau.")
    assert strings_data["feeds.channelCopyright"].endswith("2027 - Sebastien Rousseau.")
    assert strings_data["other"] == "2026"

    chrome_data = json.loads(
        (tmp_path / "_data" / "i18n" / "fr" / "chrome_patches.json").read_text(encoding="utf-8")
    )
    assert chrome_data["patches"][1] == ["Other label 2026", "Autre 2026"]
    assert "2007 - 2027" in chrome_data["patches"][2][0]
    assert "2007 - 2027" in chrome_data["patches"][2][1]

    # Idempotent: second --check passes with 0 pending
    assert rfy.main(["--root", str(tmp_path), "--check"]) == 0


def test_roll_repo_handles_missing_directories(tmp_path: Path) -> None:
    touched = rfy.roll_repo(tmp_path, 2026, 2027, apply=False)
    assert touched == {"posts": [], "strings": [], "chrome_patches": []}
