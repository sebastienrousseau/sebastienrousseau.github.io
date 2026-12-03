# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""``scripts/security/audit-locks.sh`` covers every lock and fails on an advisory.

Plan WP-S3.5 (finding F11): CI ran pip-audit on ``requirements.txt`` only,
so the dev lock, the fuzz lock and the hsh-demo Cargo lock were never
audited. The offline tests check the script's default lists name every lock
in the tree; the network test (``RUN_NETWORK_TESTS=1``) runs it on a fixture
lock pinning jinja2 2.10, which has published advisories, and expects exit 1.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "security" / "audit-locks.sh"
FIXTURE = ROOT / "tests" / "unit" / "fixtures" / "audit" / "vulnerable.lock"


def _default(name: str) -> set[str]:
    m = re.search(rf'^{name}=\$\{{{name}:-"([^"]*)"\}}$', SCRIPT.read_text(), re.M)
    assert m, f"{name} default not found in {SCRIPT.name}"
    return set(m.group(1).split())


def _tracked(pattern: str) -> set[str]:
    out = subprocess.run(
        ["git", "ls-files", pattern], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return set(out.split())


def test_every_python_lock_is_audited() -> None:
    locks = {
        p for p in _tracked("*.lock") if not p.endswith("Cargo.lock") and not p.startswith("tests/")
    }
    assert locks <= _default("PY_LOCKS"), locks - _default("PY_LOCKS")


def test_every_npm_lock_is_audited() -> None:
    dirs = {str(Path(p).parent) for p in _tracked("*package-lock.json")}
    assert dirs <= _default("NPM_DIRS"), dirs - _default("NPM_DIRS")


@pytest.mark.skipif(
    os.environ.get("RUN_NETWORK_TESTS") != "1",
    reason="queries the advisory database; set RUN_NETWORK_TESTS=1",
)
def test_a_vulnerable_lock_fails() -> None:
    env = {**os.environ, "PY_LOCKS": str(FIXTURE), "NPM_DIRS": " "}
    res = subprocess.run(["bash", str(SCRIPT)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "jinja2" in (res.stdout + res.stderr).lower()
