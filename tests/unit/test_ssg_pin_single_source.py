# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The ssg version policy must have exactly one value across the repo.

`.github/workflows/ci.yml` is the single source of truth (ADR-0002): it is
what actually builds the deployed site. Every other mention: the Makefile
bootstrap target, the README quick-start, the mise.toml policy note: is
documentation of that value and must agree with it.

This drifted in production. The Makefile installed 0.0.46 while CI built
with 0.0.39 and README documented 0.0.39, so `make bootstrap` handed new
contributors a toolchain CI would reject. A skipped `cargo install` prints
nothing, so nobody noticed. These tests make the drift a build failure.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

# Any "0.0.x"-style ssg version literal, wherever it appears.
_SSG_VERSION_LITERAL = re.compile(r"\bssg\b[^\n]{0,80}?(\d+\.\d+\.\d+)", re.IGNORECASE)


def _ci_pin() -> str:
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    m = re.search(r'^\s*SSG_VERSION:\s*"([^"]+)"', text, re.MULTILINE)
    assert m, "ci.yml must declare SSG_VERSION: it is the single source of truth"
    return m.group(1)


def test_ci_pins_an_exact_version() -> None:
    """An exact MAJOR.MINOR.PATCH. `latest` let an upstream release change
    the output mid-PR (0.0.48 altered the CSP, 0.0.50 broke the Linux
    build) and let a developer build with 0.0.73 while CI used 0.0.75; a
    range or a partial version would do the same."""
    assert re.fullmatch(r"\d+\.\d+\.\d+", _ci_pin()), f"ci.yml SSG_VERSION is {_ci_pin()!r}"


_WORKFLOW_PIN = re.compile(r'^\s*SSG_VERSION:\s*"([^"]+)"', re.MULTILINE)


def test_every_workflow_builds_with_the_ci_pin() -> None:
    """Lighthouse, link audit, schema diff and the translation summary each
    install ssg. One that floats measures a site CI never built."""
    pins = {
        wf.name: m.group(1)
        for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        if (m := _WORKFLOW_PIN.search(wf.read_text(encoding="utf-8")))
    }
    drift = {name: pin for name, pin in pins.items() if pin != _ci_pin()}
    assert len(pins) > 1, "expected SSG_VERSION in ci.yml and the workflows that rebuild the site"
    assert not drift, f"workflows disagree with ci.yml ({_ci_pin()}): {drift}"


def test_mise_tracks_the_same_policy_as_ci() -> None:
    """mise.toml decides which ssg a *developer* build uses. When it and CI
    disagree, local output silently stops matching CI, which is exactly how
    a 14,045-page tree got measured as if it were production's 6,856."""
    mise = (ROOT / "mise.toml").read_text(encoding="utf-8")
    m = re.search(r'^"cargo:ssg"\s*=\s*"([^"]+)"', mise, re.MULTILINE)
    assert m, "mise.toml must declare cargo:ssg so a global mise config cannot shadow it"
    assert m.group(1) == _ci_pin(), f"mise.toml tracks ssg {m.group(1)} but ci.yml says {_ci_pin()}"


# A version number is *binding* when its line reads as an instruction to
# install or a statement of what is pinned. Versions quoted as history
# ("ssg 0.0.45 emits a known lang-leakage false positive", "0.0.48+ altered
# the CSP") are legitimate prose and must stay writable.
_BINDING_LINE = re.compile(r"cargo install|--version|\bpinned\b|\bHeld at\b", re.IGNORECASE)


def _binding_versions(text: str) -> set[str]:
    return {
        m.group(1)
        for line in text.splitlines()
        if _BINDING_LINE.search(line) and "SSG_VERSION" not in line
        for m in _SSG_VERSION_LITERAL.finditer(line)
    }


def test_makefile_derives_the_pin_rather_than_restating_it() -> None:
    """The Makefile must parse ci.yml, not hard-code a version."""
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "SSG_VERSION := $(shell" in text, "Makefile must derive SSG_VERSION from ci.yml"
    stray = _binding_versions(text)
    assert not stray, (
        f"Makefile hard-codes ssg {sorted(stray)} on a binding line; "
        f"it must use $(SSG_VERSION), derived from ci.yml ({_ci_pin()})"
    )


@pytest.mark.parametrize("relpath", ["README.md", "mise.toml"])
def test_docs_agree_with_the_ci_pin(relpath: str) -> None:
    pin = _ci_pin()
    text = (ROOT / relpath).read_text(encoding="utf-8")
    drift = _binding_versions(text) - {pin}
    assert not drift, f"{relpath} states ssg {sorted(drift)} as the pin; ci.yml pins {pin}"


_RUST_WORKFLOW_PIN = re.compile(r'^\s*RUST_TOOLCHAIN:\s*"([^"]+)"', re.MULTILINE)
_RUST_ACTION_BLOCK = re.compile(r"uses:\s*dtolnay/rust-toolchain@[^\n]+\n((?:[ \t]+[^\n]+\n)*)")


def _ci_rust_pin() -> str:
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    m = _RUST_WORKFLOW_PIN.search(text)
    assert m, "ci.yml must declare RUST_TOOLCHAIN (ADR-0002) so WASM builds are reproducible"
    return m.group(1)


def test_ci_pins_an_exact_rust_toolchain() -> None:
    """Run 51598627896 failed Reproducible build because floating `stable`
    compiled hsh_demo_bg.wasm with rustc 1.100.1 in Build and 1.101.0 in
    Reproducible build 12 minutes later."""
    pin = _ci_rust_pin()
    assert re.fullmatch(r"\d+\.\d+\.\d+", pin), f"ci.yml RUST_TOOLCHAIN must be X.Y.Z, got {pin!r}"


def test_every_rust_toolchain_action_uses_the_ci_pin() -> None:
    """Every workflow calling dtolnay/rust-toolchain must pass an explicit
    `toolchain:` input bound to ci.yml's RUST_TOOLCHAIN."""
    ci_pin = _ci_rust_pin()
    checked = 0
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = wf.read_text(encoding="utf-8")
        if "dtolnay/rust-toolchain@" not in text:
            continue
        checked += 1
        blocks = _RUST_ACTION_BLOCK.findall(text)
        assert blocks, f"{wf.name} uses dtolnay/rust-toolchain without inputs"
        for block in blocks:
            assert "toolchain:" in block, (
                f"{wf.name} invokes dtolnay/rust-toolchain without an explicit `toolchain:` pin"
            )
        if wf.name == "release.yml":
            assert "RUST_TOOLCHAIN" in text, "release.yml must derive RUST_TOOLCHAIN from ci.yml"
        else:
            m = _RUST_WORKFLOW_PIN.search(text)
            assert m, f"{wf.name} must declare RUST_TOOLCHAIN"
            assert m.group(1) == ci_pin, (
                f"{wf.name} pins RUST_TOOLCHAIN={m.group(1)!r}, expected {ci_pin!r}"
            )
    assert checked >= 4, f"expected >= 4 workflows using dtolnay/rust-toolchain, found {checked}"


def test_release_drift_waits_for_release_artefacts_workflow() -> None:
    """Run 51598675767 failed because `on: release: [published, edited]` raced
    `release.yml` before the 6 assets were uploaded, and GITHUB_TOKEN edits do
    not re-trigger `on: release`."""
    text = (ROOT / ".github" / "workflows" / "release-drift.yml").read_text(encoding="utf-8")
    assert not re.search(r"^\s*release:\s*$", text, re.MULTILINE), (
        "release-drift.yml must not trigger directly on `release:` (races release.yml)"
    )
    assert "workflow_run:" in text and '"Release / Site artefacts"' in text, (
        "release-drift.yml must trigger via workflow_run after 'Release / Site artefacts' completes"
    )
