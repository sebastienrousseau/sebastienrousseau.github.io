# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Every dependency manifest in the tree has a Dependabot entry.

Plan finding F10: ``.github/dependabot.yml`` covered only GitHub Actions
and the root pip requirements, so the npm tools under
``.github/ci-tools/``, the fuzz requirements, the hsh-demo Cargo lock and
the devcontainer image never received an update or a security PR. This
test lists the tracked manifests and fails on any directory and ecosystem
with no ``updates`` entry.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

# Manifest file name -> Dependabot package-ecosystem.
ECOSYSTEM = {
    "package.json": "npm",
    "requirements.txt": "pip",
    "pyproject.toml": "pip",
    "Cargo.toml": "cargo",
    "devcontainer.json": "devcontainers",
}


def required_entries(paths: list[str]) -> set[tuple[str, str]]:
    """(ecosystem, directory) pairs the tracked manifests need."""
    needed = set()
    for p in paths:
        path = Path(p)
        eco = ECOSYSTEM.get(path.name)
        if eco is None or "node_modules" in path.parts:
            continue
        if eco == "devcontainers":
            needed.add((eco, "/"))  # Dependabot finds .devcontainer/ from the root
            continue
        parent = path.parent.as_posix()
        needed.add((eco, "/" if parent == "." else f"/{parent}"))
    return needed


def configured_entries(config: dict) -> set[tuple[str, str]]:
    return {(u["package-ecosystem"], u["directory"].rstrip("/") or "/") for u in config["updates"]}


def test_required_entries_maps_manifests() -> None:
    paths = [
        "requirements.txt",
        "fuzz/requirements.txt",
        ".github/ci-tools/pa11y/package.json",
        "labs/hsh-demo/Cargo.toml",
        ".devcontainer/devcontainer.json",
        "x/node_modules/y/package.json",
        "README.md",
    ]
    assert required_entries(paths) == {
        ("pip", "/"),
        ("pip", "/fuzz"),
        ("npm", "/.github/ci-tools/pa11y"),
        ("cargo", "/labs/hsh-demo"),
        ("devcontainers", "/"),
    }


def test_every_manifest_has_a_dependabot_entry() -> None:
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())
    missing = sorted(required_entries(tracked) - configured_entries(config))
    assert not missing, f"manifests with no Dependabot entry: {missing}"


def test_every_entry_is_weekly_and_grouped() -> None:
    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())
    for u in config["updates"]:
        where = f"{u['package-ecosystem']} {u['directory']}"
        assert u["schedule"]["interval"] == "weekly", where
        assert u.get("groups"), f"{where} has no group"
