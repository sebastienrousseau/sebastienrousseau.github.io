# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""translate_stubs_gemini / translate_stubs_ollama: the raw POST helper, the
retry budget running out, ``--limit``, an empty match and the locale filter.
No request leaves the process: urlopen and the model calls are stubbed.
"""

from __future__ import annotations

import io
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import translate_stubs_gemini as gem
import translate_stubs_ollama as olla

TRANSLATED = '---\ntitle: "Le titre"\n---\n\nLe corps traduit.\n'


def _tree(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Two defective locale stubs (fr, de), each mapped to an English post."""
    posts = tmp / "_posts"
    for lang in ("fr", "de"):
        (posts / lang).mkdir(parents=True)
        (posts / lang / f"2026-01-01-{lang}.md").write_text(
            '---\ntitle: "T"\n---\n\nTranslation pending\n', encoding="utf-8"
        )
    (posts / "2026-01-01-en.md").write_text('---\ntitle: "E"\n---\n\nBody.\n', encoding="utf-8")
    monkeypatch.setattr(gem, "ROOT", tmp)
    monkeypatch.setattr(olla, "ROOT", tmp)
    monkeypatch.setattr(olla, "POSTS", posts)
    monkeypatch.setattr(olla.audit_translations, "POSTS", posts)
    monkeypatch.setattr(
        olla,
        "reverse_slug_map",
        lambda lang: {f"2026-01-01-{lang}": "2026-01-01-en"},
    )
    return posts


# --- gemini transport ------------------------------------------------------


class _Body:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _Body:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False


def test_post_json_decodes_the_response_and_passes_the_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, object] = {}

    def fake(request, timeout):  # type: ignore[no-untyped-def]
        seen["request"], seen["timeout"] = request, timeout
        return _Body('{"ok": "é"}'.encode())

    monkeypatch.setattr(gem.urllib.request, "urlopen", fake)
    req = urllib.request.Request("https://example.invalid/x")
    assert gem._post_json(req, 7) == '{"ok": "é"}'
    assert seen == {"request": req, "timeout": 7}


def test_post_raises_once_transport_retries_run_out(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}
    sleeps: list[float] = []

    def down(*_a: object) -> str:
        calls["n"] += 1
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(gem, "_post_json", down)
    monkeypatch.setattr(gem.time, "sleep", sleeps.append)
    with pytest.raises(RuntimeError, match=r"Gemini API request failed: .*connection refused"):
        gem._post_with_retries(object(), 5, retries=2)
    assert calls["n"] == 3
    assert sleeps == [2, 6]


def test_post_with_a_negative_budget_never_calls_out(monkeypatch: pytest.MonkeyPatch) -> None:
    def must_not_run(*_a: object) -> str:
        raise AssertionError("posted with no attempts allowed")

    monkeypatch.setattr(gem, "_post_json", must_not_run)
    with pytest.raises(RuntimeError, match="failed after retries"):
        gem._post_with_retries(object(), 5, retries=-1)


def test_post_http_error_body_is_in_the_message(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_a: object) -> str:
        raise urllib.error.HTTPError("u", 403, "no", {}, io.BytesIO(b"denied"))  # type: ignore[arg-type]

    monkeypatch.setattr(gem, "_post_json", forbidden)
    with pytest.raises(RuntimeError, match="HTTP 403: denied"):
        gem._post_with_retries(object(), 5, retries=0)


# --- gemini main -----------------------------------------------------------


def test_gemini_main_honours_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    posts = _tree(tmp_path, monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    calls: list[str] = []

    def fake(model, prompt, timeout, api_key):  # type: ignore[no-untyped-def]
        calls.append(api_key)
        return TRANSLATED

    monkeypatch.setattr(gem, "gemini_generate", fake)
    monkeypatch.setattr(sys, "argv", ["translate_stubs_gemini", "--limit", "1"])
    assert gem.main() == 0
    assert calls == ["k"]
    written = [p for p in posts.glob("*/*.md") if "Le corps traduit." in p.read_text("utf-8")]
    assert len(written) == 1
    capsys.readouterr()


def test_gemini_main_reports_when_nothing_matches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _tree(tmp_path, monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(sys, "argv", ["translate_stubs_gemini", "--langs", "ja"])
    assert gem.main() == 0
    assert capsys.readouterr().out.strip() == "No incomplete locale posts matched."


# --- ollama locale filter --------------------------------------------------


def test_defect_paths_keeps_only_the_requested_locales(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    posts = _tree(tmp_path, monkeypatch)
    assert olla.defect_paths({"de"}) == [posts / "de" / "2026-01-01-de.md"]
    assert olla.defect_paths(None) == [
        posts / "de" / "2026-01-01-de.md",
        posts / "fr" / "2026-01-01-fr.md",
    ]
