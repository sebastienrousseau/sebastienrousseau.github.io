#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Write the ``## Checksums`` section of a release's notes.

Reads the SHA-256 GitHub records for every asset attached to release
``TAG`` (the API's ``digest``, so nothing large is downloaded), checks
each file the SHA256SUMS asset lists against it, and puts the hashes
in the notes between What's Changed and Full Changelog, as the release
standard asks (~/Code/AGENTS.md section 3). An existing section is
replaced, so a rerun after the assets change leaves one current section.
A release with no assets is left alone.

release.yml runs it after attaching the artefacts; run it by hand to
backfill: ``python3 scripts/release/release_checksums.py v0.0.75``.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

REPO = "sebastienrousseau/sebastienrousseau.github.io"
HEADING = "## Checksums"
INTRO = "SHA-256 of every asset attached to this release:"
_SECTION_RE = re.compile(r"^## Checksums\n.*?(?=^## |^\*\*Full Changelog\*\*|\Z)", re.M | re.S)
_FULL_RE = re.compile(r"^\*\*Full Changelog\*\*", re.M)


def section(sums: list[tuple[str, str]]) -> str:
    """The section for ``(sha256, name)`` pairs, sorted by name."""
    lines = [f"{h}  {n}" for h, n in sorted(sums, key=lambda s: s[1])]
    return "\n".join([HEADING, "", INTRO, "", "```text", *lines, "```", "", ""])


def with_checksums(body: str, new: str) -> str:
    """``body`` with its Checksums section replaced by, or given, ``new``."""
    body = _SECTION_RE.sub("", body)
    m = _FULL_RE.search(body)
    if m is None:
        return body.rstrip("\n") + "\n\n" + new
    return body[: m.start()] + new + body[m.start() :]


def digests(assets: list[dict]) -> dict[str, str]:
    """Asset name to SHA-256, from the ``digest`` GitHub records on upload."""
    out = {}
    for a in assets:
        algo, _, value = (a.get("digest") or "").partition(":")
        if algo != "sha256" or not value:
            raise SystemExit(f"{a['name']}: GitHub has no SHA-256 digest for it")
        out[a["name"]] = value
    return out


def mismatches(sums_file: str, actual: dict[str, str]) -> list[str]:
    """Files SHA256SUMS lists whose recorded hash differs or is absent."""
    bad = []
    for line in sums_file.splitlines():
        if not line.strip():
            continue
        want, name = line.split(maxsplit=1)
        if actual.get(name.lstrip("*")) != want:
            bad.append(name)
    return bad


def _gh(*args: str) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True, check=True)
    return r.stdout


def update(tag: str, gh: Callable[..., str] = _gh) -> str:
    """Write the section on ``tag``'s release; returns what happened."""
    release = json.loads(gh("api", f"repos/{REPO}/releases/tags/{tag}"))
    actual = digests(release.get("assets") or [])
    if not actual:
        return f"{tag}: no assets, notes unchanged"
    with tempfile.TemporaryDirectory() as tmp:
        if "SHA256SUMS" in actual:
            gh("release", "download", tag, "-R", REPO, "-p", "SHA256SUMS", "-D", tmp)
            bad = mismatches(Path(tmp, "SHA256SUMS").read_text(), actual)
            if bad:
                raise SystemExit(f"{tag}: SHA256SUMS does not match {', '.join(bad)}")
        body = release.get("body") or ""
        new = with_checksums(body, section([(h, n) for n, h in actual.items()]))
        if new == body:
            return f"{tag}: Checksums already current"
        notes = Path(tmp, "notes.md")
        notes.write_text(new)
        gh("release", "edit", tag, "-R", REPO, "--notes-file", str(notes))
        return f"{tag}: Checksums written for {len(actual)} assets"


def main(argv: list[str] | None = None) -> int:
    tags = (argv if argv is not None else sys.argv[1:]) or []
    if not tags:
        print("usage: release_checksums.py TAG [TAG ...]", file=sys.stderr)
        return 2
    for tag in tags:
        print(update(tag))
    return 0


if __name__ == "__main__":
    sys.exit(main())
