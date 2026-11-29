# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The Medium publications that syndicate this site's articles.

``_data/medium/publications.json`` holds the three publications (Banking On
AI, Banking On Quantum, Banking On Cloud Native) and which Medium story
copies which English article. Each Medium copy carries a canonical link
back to the article here, so search engines credit this site; these
helpers let the build link the other way.
"""

from __future__ import annotations

import json
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

from _build_clock import build_today

DATA = Path(__file__).resolve().parents[2] / "_data" / "medium" / "publications.json"
STORY_URL = "https://medium.com/p/{id}"
PUBLICATION_ORDER = ("ai", "quantum", "cloud-native")


@cache
def _payload() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(DATA.read_text(encoding="utf-8"))
    return data


def publications() -> dict[str, dict[str, str]]:
    """The three publications, in display order."""
    pubs = _payload()["publications"]
    return {key: pubs[key] for key in PUBLICATION_ORDER}


def _live(entry: dict[str, str]) -> bool:
    """False while a story scheduled on Medium is not yet published.

    An entry may carry ``live_from`` (YYYY-MM-DD), the day Medium is set to
    publish it; its /p/<id> URL does not resolve before then, so the build
    leaves it out until the build date reaches that day.
    """
    when = entry.get("live_from")
    return when is None or date.fromisoformat(when) <= build_today()


def story(slug: str) -> dict[str, str] | None:
    """The Medium story for an English article slug, with its ``url``."""
    entry = _payload()["stories"].get(slug)
    if entry is None or not _live(entry):
        return None
    return {**entry, "url": STORY_URL.format(id=entry["id"])}


def slugs_by_publication() -> dict[str, list[str]]:
    """Article slugs per publication key, newest first."""
    out: dict[str, list[str]] = {key: [] for key in PUBLICATION_ORDER}
    for slug, entry in sorted(_payload()["stories"].items(), reverse=True):
        if entry["publication"] in out and _live(entry):
            out[entry["publication"]].append(slug)
    return out
