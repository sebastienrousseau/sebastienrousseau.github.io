# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""A minimal DeepL API client: usage, glossary and batched translation.

The key comes from the desktop keyring (``secret-tool lookup service deepl
account api``), or ``DEEPL_AUTH_KEY`` in CI; it is never logged. A key
ending in ``:fx`` is a free-plan key and uses ``api-free.deepl.com``.
Standard library only, so the editorial scripts need no new dependency.
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path

BATCH_TEXTS = 50  # DeepL's limit per request
BATCH_BYTES = 100_000  # under the 128 KiB request limit

Opener = Callable[[urllib.request.Request], bytes]


class DeepLError(RuntimeError):
    """The API refused a request, or no key is available."""


def auth_key() -> str:
    """The API key from the environment or the keyring."""
    key = os.environ.get("DEEPL_AUTH_KEY", "")
    if not key:
        result = subprocess.run(
            ["secret-tool", "lookup", "service", "deepl", "account", "api"],
            capture_output=True,
            text=True,
            check=False,
        )
        key = result.stdout.strip()
    if not key:
        raise DeepLError("no DeepL key: set DEEPL_AUTH_KEY or store it in the keyring")
    return key


def _urlopen(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


class Client:
    def __init__(self, key: str, opener: Opener = _urlopen) -> None:
        self._key = key
        self._open = opener
        host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
        self.base = f"https://{host}/v2"

    def _call(self, method: str, path: str, payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(f"{self.base}{path}", data=data, method=method)
        request.add_header("Authorization", f"DeepL-Auth-Key {self._key}")
        request.add_header("Content-Type", "application/json")
        try:
            body = self._open(request)
        except OSError as err:  # urllib's HTTPError and URLError
            raise DeepLError(f"{method} {path} failed: {err}") from None
        return json.loads(body) if body else {}

    def usage(self) -> tuple[int, int]:
        """(characters used, character limit) for this period."""
        out = self._call("GET", "/usage")
        return int(out["character_count"]), int(out["character_limit"])

    def glossary(self, name: str, target: str, tsv: Path) -> str:
        """The id of glossary ``name``, created from ``tsv`` or replaced if it changed."""
        entries = tsv.read_text("utf-8")
        for g in self._call("GET", "/glossaries").get("glossaries", []):
            if g["name"] != name:
                continue
            if g["entry_count"] == len(entries.strip().splitlines()):
                return g["glossary_id"]
            self._call("DELETE", f"/glossaries/{g['glossary_id']}")
        made = self._call(
            "POST",
            "/glossaries",
            {
                "name": name,
                "source_lang": "en",
                "target_lang": target.lower(),
                "entries": entries,
                "entries_format": "tsv",
            },
        )
        return made["glossary_id"]

    def translate(self, texts: list[str], target: str, *, html: bool, glossary: str) -> list[str]:
        """Translate ``texts`` in order, in as few requests as the limits allow."""
        out: list[str] = []
        for batch in _batches(texts):
            payload = {
                "text": batch,
                "source_lang": "EN",
                "target_lang": target.upper(),
                "tag_handling": "html" if html else "xml",
                "preserve_formatting": True,
                "formality": "prefer_more",
                "split_sentences": "nonewlines",
            }
            if not html:
                payload["ignore_tags"] = ["x"]
            if glossary:
                payload["glossary_id"] = glossary
            result = self._call("POST", "/translate", payload)
            out.extend(t["text"] for t in result["translations"])
        return out


def _batches(texts: list[str]) -> Iterator[list[str]]:
    batch: list[str] = []
    size = 0
    for text in texts:
        weight = len(text.encode())
        if batch and (len(batch) == BATCH_TEXTS or size + weight > BATCH_BYTES):
            yield batch
            batch, size = [], 0
        batch.append(text)
        size += weight
    if batch:
        yield batch
