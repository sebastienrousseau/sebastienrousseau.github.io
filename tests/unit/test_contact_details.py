# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Regression coverage for the published contact address."""

from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[2]
find_retired_contacts = run_path(str(ROOT / "tests/validation/test_retired_contact.py"))[
    "find_retired_contacts"
]


def test_retired_contact_detection_covers_encoded_and_obfuscated_forms(tmp_path: Path) -> None:
    local = "sebastian" + "." + "rousseau"
    domain = "gmail" + "." + "com"
    for name, address in (
        ("direct.html", local + "@" + domain),
        ("encoded.html", local + "%40" + domain),
        ("obfuscated.txt", local + " [at] " + domain),
    ):
        (tmp_path / name).write_text(address, encoding="utf-8")
    (tmp_path / "current.html").write_text("contact@sebastienrousseau.com", encoding="utf-8")
    assert {path.name for path in find_retired_contacts(tmp_path)} == {
        "direct.html",
        "encoded.html",
        "obfuscated.txt",
    }
