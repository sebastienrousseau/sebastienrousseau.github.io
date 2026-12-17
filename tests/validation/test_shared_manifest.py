# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Verify every generated page references the site's usable PWA manifest."""

from __future__ import annotations

import json
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin


class ManifestLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "link" and "manifest" in (values.get("rel") or "").lower().split():
            self.links.append(values.get("href") or "")


def validate_icons(root: Path, manifest: dict) -> list[str]:
    errors: list[str] = []
    icons = manifest.get("icons", [])
    if not isinstance(icons, list):
        icons = []
    for size in (192, 512):
        icon = next(
            (
                i
                for i in icons
                if isinstance(i, dict) and f"{size}x{size}" in i.get("sizes", "").split()
            ),
            None,
        )
        src = icon.get("src", "") if isinstance(icon, dict) else ""
        if not src.startswith("/") or ".." in Path(src).parts:
            errors.append(f"missing local {size}x{size} icon")
            continue
        try:
            data = (root / src.lstrip("/")).read_bytes()
            if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", data[16:24]) != (
                size,
                size,
            ):
                raise ValueError("incorrect PNG dimensions")
        except (OSError, ValueError, struct.error) as exc:
            errors.append(f"invalid {size}x{size} icon {src}: {exc}")
    return errors


def validate(root: Path) -> tuple[int, list[str]]:
    errors: list[str] = []
    try:
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return 0, [f"root manifest cannot be read: {exc}"]
    if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
        errors.append("root manifest requires a nonempty name")
    if manifest.get("scope") != "/":
        errors.append("root manifest must cover the site with scope /")
    start_url = manifest.get("start_url")
    if not isinstance(start_url, str) or not urljoin(
        "https://example.invalid/", start_url
    ).startswith("https://example.invalid/"):
        errors.append("root manifest start_url must resolve within the site")
    errors.extend(validate_icons(root, manifest))
    pages = list(root.rglob("*.html"))
    if not pages:
        errors.append("no rendered HTML pages were found")
    for path in pages:
        page = path.read_text(encoding="utf-8", errors="replace")
        parser = ManifestLinks()
        parser.feed(page.split("</head", 1)[0])
        if parser.links != ["/manifest.json"]:
            errors.append(f"{path.relative_to(root)}: manifest links {parser.links!r}")
    return len(pages), errors


def main() -> int:
    count, errors = validate(Path("public"))
    if errors:
        print("shared manifest validation failed:")
        for error in errors[:50]:
            print(f"  {error}")
        print(f"{len(errors)} issue(s)")
        return 1
    print(f"shared manifest: {count} pages reference a valid site-wide manifest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
