# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""DeepL tooling: the Markdown segmenter and the API client.

No test reaches DeepL: the client takes an ``opener``, replaced by a fake
that records what would be sent."""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "editorial"))

from deepl import client as dc
from deepl import segments as sg

# -- segments: protecting a line ---------------------------------------------------


_EXAMPLE_HOST_RE = re.compile(r"\bexample\.com\b")


def test_protect_turns_markdown_syntax_into_placeholders():
    unit = sg.protect(
        'Run `cargo test` and read [the guide](https://x.dev "Guide"), '
        "![a chart](c.webp) and [the paper][00] at <https://a.b> or https://c.d "
        "with <kbd>Ctrl</kbd>, **bold** & *italic* < 3."
    )
    assert unit.xml == (
        'Run <x i="0"/> and read <a i="2">the guide</a>, <m i="1">a chart</m> and '
        '<r i="3">the paper</r> at <x i="4"/> or <x i="5"/> with <x i="6"/>Ctrl<x i="7"/>, '
        "<b>bold</b> &amp; <e>italic</e> &lt; 3."
    )
    assert unit.keep["2"] == ("a", "https://x.dev", ' "Guide"')
    assert unit.keep["3"] == ("r", "00")


def test_restore_is_the_inverse_of_protect():
    line = (
        'A `<h1>` tag, a [link *with* emphasis](/x/ "t"), ![alt](i.png), '
        "[ref][1], **strong** and *em* & more."
    )
    unit = sg.protect(line)
    assert sg.restore(unit.xml, unit) == line


def test_restore_puts_translated_text_inside_the_original_targets():
    unit = sg.protect("See [the guide](https://x.dev) and `code`.")
    out = sg.restore('Voir <a i="1">le guide</a> et <x i="0"/>.', unit)
    assert out == "Voir [le guide](https://x.dev) et `code`."


@pytest.mark.parametrize(
    ("xml", "message"),
    [
        ("Voir le guide.", "placeholders"),
        ('Voir <a i="1">le guide</a> <x i="0"/> <x i="9"/>.', "placeholders"),
        ('Voir <m i="1">le guide</m> <x i="0"/>.', "unknown placeholder"),
        ('Voir <a i="1">le guide</a> <x i="0"/> <b>gras.', "stray tag"),
    ],
)
def test_restore_refuses_damaged_output(xml, message):
    unit = sg.protect("See [the guide](https://x.dev) and `code`.")
    with pytest.raises(sg.SegmentError, match=message):
        sg.restore(xml, unit)


def test_dedupe_keeps_the_first_copy_of_a_repeated_placeholder():
    xml = '<a i="0">un</a> et <a i="0">deux</a> <x i="1"/><x i="1"/>'
    assert sg.dedupe(xml) == '<a i="0">un</a> et deux <x i="1"/>'


# -- segments: cutting and joining a body ---------------------------------------

BODY = """## A heading

A paragraph that is
soft wrapped.

- One item
- Two `items`
-

> A quote

```python
print("untouched")
```

| Name | Note |
|---|---|
| A |  |
| B | text  |

<aside class="note"><p>Raw HTML</p></aside>

[00]: https://example.com "Example"
"""


def test_split_keeps_code_definitions_and_syntax_out_of_units():
    doc = sg.split(BODY)
    xml = [u.xml for u in doc.units]
    assert xml == [
        "A heading",
        "A paragraph that is soft wrapped.",
        "One item",
        'Two <x i="0"/>',
        "A quote",
        "Name",
        "Note",
        "A",
        "B",
        "text",
        '<aside class="note"><p>Raw HTML</p></aside>',
    ]
    assert [u.prefix for u in doc.units][:5] == ["## ", "", "- ", "- ", "> "]
    assert doc.units[-1].kind == "html"
    assert not any("untouched" in u.xml or _EXAMPLE_HOST_RE.search(u.xml) for u in doc.units)


def test_join_rebuilds_the_body_from_translations():
    doc = sg.split(BODY)
    upper = [u.xml.upper().replace("<X I=", "<x i=") for u in doc.units]
    out = sg.join(doc, upper)
    assert "## A HEADING" in out
    assert "A PARAGRAPH THAT IS SOFT WRAPPED." in out
    assert "- TWO `items`" in out
    assert "| B | TEXT  |" in out
    assert "|---|---|" in out
    assert 'print("untouched")' in out
    assert '[00]: https://example.com "Example"' in out


def test_join_with_identity_translation_reproduces_the_body_modulo_wrapping():
    doc = sg.split(BODY)
    out = sg.join(doc, [u.xml for u in doc.units])
    assert out == BODY.replace("is\nsoft", "is soft")


def test_join_retries_a_damaged_unit_then_keeps_the_english():
    doc = sg.split("First [link](/a).\n\nSecond [link](/b).\n")
    damaged = ["Premier lien.", "Second lien."]
    sent: list[str] = []

    def retry(unit: sg.Unit) -> str:
        sent.append(unit.xml)
        return 'Premier <a i="0">lien</a>.' if len(sent) == 1 else "still broken"

    failed: list[sg.Unit] = []
    out = sg.join(doc, damaged, retry, failed)
    assert out == "Premier [lien](/a).\n\nSecond [link](/b).\n"
    assert sent == ['First <a i="0">link</a>.', 'Second <a i="0">link</a>.']
    assert [u.xml for u in failed] == ['Second <a i="0">link</a>.']


def test_join_without_a_failure_list_raises_on_a_damaged_unit():
    doc = sg.split("A [link](/a).\n")
    with pytest.raises(sg.SegmentError, match="cannot restore"):
        sg.join(doc, ["Un lien."])


def test_source_returns_the_original_markdown():
    doc = sg.split("A [link](/a).\n\n<p>Raw</p>\n")
    assert [sg.source(u) for u in doc.units] == ["A [link](/a).", "<p>Raw</p>\n"]


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_round_trip_holds_for_every_english_post():
    """Identity translation must rebuild every post body exactly (modulo soft wraps)."""
    from translation_review import markdown

    for path in sorted((ROOT / "_posts").glob("*.md")):
        _, body = markdown.front_matter(path.read_text("utf-8"))
        body = markdown.content(body)
        doc = sg.split(body)
        out = sg.join(doc, [u.xml for u in doc.units])
        assert _squash(out) == _squash(body), path.name


# -- client -------------------------------------------------------------------


class FakeOpener:
    """Records requests and answers from a list of canned JSON bodies."""

    def __init__(self, *answers: object) -> None:
        self.answers = list(answers)
        self.requests: list[urllib.request.Request] = []

    def __call__(self, request: urllib.request.Request) -> bytes:
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return b"" if answer is None else json.dumps(answer).encode()

    def payload(self, i: int) -> dict:
        return json.loads(self.requests[i].data)


def test_auth_key_prefers_the_environment(monkeypatch):
    monkeypatch.setenv("DEEPL_AUTH_KEY", "env-key:fx")
    assert dc.auth_key() == "env-key:fx"


def test_auth_key_falls_back_to_the_keyring(monkeypatch):
    monkeypatch.delenv("DEEPL_AUTH_KEY", raising=False)
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="ring-key\n", stderr="")

    monkeypatch.setattr(dc.subprocess, "run", run)
    assert dc.auth_key() == "ring-key"
    assert calls == [["secret-tool", "lookup", "service", "deepl", "account", "api"]]


def test_auth_key_without_any_key_is_an_error(monkeypatch):
    monkeypatch.delenv("DEEPL_AUTH_KEY", raising=False)
    monkeypatch.setattr(
        dc.subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, stdout="", stderr=""),
    )
    with pytest.raises(dc.DeepLError, match="no DeepL key"):
        dc.auth_key()


def test_urlopen_reads_the_response(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen["timeout"] = timeout
        return io.BytesIO(b'{"ok": 1}')

    monkeypatch.setattr(dc.urllib.request, "urlopen", urlopen)
    assert dc._urlopen(urllib.request.Request("https://api.deepl.com/v2/usage")) == b'{"ok": 1}'
    assert seen["timeout"] == 120


def test_free_and_pro_keys_use_their_own_hosts():
    assert dc.Client("k:fx").base == "https://api-free.deepl.com/v2"
    assert dc.Client("k").base == "https://api.deepl.com/v2"


def test_usage_sends_the_key_as_a_header():
    opener = FakeOpener({"character_count": 5, "character_limit": 10})
    assert dc.Client("secret:fx", opener).usage() == (5, 10)
    request = opener.requests[0]
    assert request.get_method() == "GET"
    assert request.full_url == "https://api-free.deepl.com/v2/usage"
    assert request.get_header("Authorization") == "DeepL-Auth-Key secret:fx"
    assert "secret" not in request.full_url


def test_a_refused_request_raises_without_the_key():
    error = urllib.error.HTTPError("https://x", 403, "Forbidden", {}, None)
    with pytest.raises(dc.DeepLError, match="GET /usage failed") as info:
        dc.Client("secret:fx", FakeOpener(error)).usage()
    assert "secret" not in str(info.value)


def test_glossary_reuses_an_unchanged_glossary(tmp_path):
    tsv = tmp_path / "g.tsv"
    tsv.write_text("a\tb\nc\td\n", "utf-8")
    listing = {
        "glossaries": [
            {"name": "other", "glossary_id": "x", "entry_count": 2},
            {"name": "site", "glossary_id": "g1", "entry_count": 2},
        ]
    }
    opener = FakeOpener(listing)
    assert dc.Client("k", opener).glossary("site", "fr", tsv) == "g1"
    assert len(opener.requests) == 1


def test_glossary_replaces_a_changed_glossary(tmp_path):
    tsv = tmp_path / "g.tsv"
    tsv.write_text("a\tb\nc\td\n", "utf-8")
    listing = {"glossaries": [{"name": "site", "glossary_id": "old", "entry_count": 1}]}
    opener = FakeOpener(listing, None, {"glossary_id": "new"})
    assert dc.Client("k", opener).glossary("site", "FR", tsv) == "new"
    assert opener.requests[1].get_method() == "DELETE"
    assert opener.requests[1].full_url.endswith("/glossaries/old")
    assert opener.payload(2) == {
        "name": "site",
        "source_lang": "en",
        "target_lang": "fr",
        "entries": "a\tb\nc\td\n",
        "entries_format": "tsv",
    }


def test_glossary_is_created_when_absent(tmp_path):
    tsv = tmp_path / "g.tsv"
    tsv.write_text("a\tb\n", "utf-8")
    opener = FakeOpener({}, {"glossary_id": "made"})
    assert dc.Client("k", opener).glossary("site", "fr", tsv) == "made"


def _echo(n: int) -> dict:
    return {"translations": [{"text": f"t{i}"} for i in range(n)]}


def test_translate_sends_xml_with_the_ignored_tag_and_glossary():
    opener = FakeOpener(_echo(2))
    out = dc.Client("k", opener).translate(["a", "b"], "fr", html=False, glossary="g1")
    assert out == ["t0", "t1"]
    payload = opener.payload(0)
    assert payload["target_lang"] == "FR"
    assert payload["tag_handling"] == "xml"
    assert payload["ignore_tags"] == ["x"]
    assert payload["glossary_id"] == "g1"
    assert payload["formality"] == "prefer_more"


def test_translate_html_without_glossary():
    opener = FakeOpener(_echo(1))
    dc.Client("k", opener).translate(["<p>a</p>"], "fr", html=True, glossary="")
    payload = opener.payload(0)
    assert payload["tag_handling"] == "html"
    assert "ignore_tags" not in payload
    assert "glossary_id" not in payload


def test_translate_nothing_sends_nothing():
    opener = FakeOpener()
    assert dc.Client("k", opener).translate([], "fr", html=False, glossary="") == []
    assert opener.requests == []


def test_translate_batches_by_count_and_by_size(monkeypatch):
    monkeypatch.setattr(dc, "BATCH_TEXTS", 2)
    monkeypatch.setattr(dc, "BATCH_BYTES", 10)
    opener = FakeOpener(_echo(2), _echo(1), _echo(1))
    texts = ["a", "b", "c", "x" * 20]
    assert len(dc.Client("k", opener).translate(texts, "fr", html=False, glossary="")) == 4
    assert [opener.payload(i)["text"] for i in range(3)] == [["a", "b"], ["c"], ["x" * 20]]
