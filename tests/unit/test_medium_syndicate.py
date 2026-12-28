# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/editorial/medium_syndicate.py."""

from __future__ import annotations

import io
import json
from pathlib import Path

import medium_syndicate as ms
import pytest

# Every story ID the recording tests below treat as published.
_PUBLISHED = ("a1b2c3d4e5f6", "abcdef012345", "112233445566")


def _feed(*ids: str) -> str:
    return "".join(
        f'<item><guid isPermaLink="false">https://medium.com/p/{i}</guid></item>' for i in ids
    )


@pytest.fixture(autouse=True)
def feed_urls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve a canned feed, so no test reaches Medium; returns the URLs asked for."""
    urls: list[str] = []

    def read(url: str) -> str:
        urls.append(url)
        return _feed(*_PUBLISHED)

    monkeypatch.setattr(ms, "_read_feed", read)
    return urls


def _seed_medium_repo(tmp_path: Path) -> tuple[Path, Path]:
    (tmp_path / "_posts").mkdir(parents=True)
    (tmp_path / "_data" / "medium").mkdir(parents=True)
    (tmp_path / "_data" / "medium" / "publications.json").write_text(
        json.dumps(
            {
                "_comment": "Medium stories",
                "publications": {
                    "ai": {
                        "slug": "banking-on-ai",
                        "name": "Banking On AI",
                        "url": "https://news.bankingonai.co/",
                        "medium": "https://medium.com/banking-on-ai",
                    },
                    "quantum": {
                        "slug": "banking-on-quantum",
                        "name": "Banking On Quantum",
                        "url": "https://news.bankingonquantum.com/",
                        "medium": "https://medium.com/banking-on-quantum",
                    },
                    "cloud-native": {
                        "slug": "banking-on-cloud-native",
                        "name": "Banking On Cloud Native",
                        "url": "https://news.bankingoncloudnative.com/",
                        "medium": "https://medium.com/banking-on-cloud-native",
                    },
                },
                "stories": {},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    post = tmp_path / "_posts" / "2026-12-24-quantum-safe-iso20022.md"
    post.write_text(
        '---\ntitle: "Quantum-Safe ISO 20022 Settlement Controls"\n'
        'seo_title: "Quantum-Safe ISO 20022 Settlement (2027)"\n'
        'subtitle: "Eliminating cryptographic inventory drift across RTGS gateways"\n'
        'description: "How wholesale banks align NIST FIPS 203 ML-KEM with ISO 20022 gateways."\n'
        'banner: "https://cloudcdn.pro/stocks/images/circuit_board_cityscape.webp"\n'
        'banner_alt: "Circuit board skyline"\n'
        'tags: "post-quantum-cryptography, pqc, payments"\n---\n\n'
        "# Quantum-Safe ISO 20022 Settlement Controls\n\n"
        "<!-- lead-start -->\n"
        '<section class="post-lead"><p>Key summary for treasury leaders.</p></section>\n'
        "<!-- lead-end -->\n\n"
        "## Architecture Flow\n\n"
        '```mermaid\nflowchart LR\n    A["Payment Gateway"] --> B["ML-KEM Envelope"]\n    B --> C["RTGS Settlement"]\n```\n\n'
        "<!-- enrich-start -->\n<div>Related cards</div>\n<!-- enrich-end -->\n",
        encoding="utf-8",
    )
    return tmp_path, post


def test_export_converts_mermaid_and_classifies_quantum_cloud_and_ai(tmp_path: Path) -> None:
    _root, post = _seed_medium_repo(tmp_path)
    pkg = ms.export_medium_package(post)
    assert pkg.publication == "quantum"
    assert pkg.canonical_url == "https://sebastienrousseau.com/2026-12-24-quantum-safe-iso20022/"
    assert len(pkg.topics) == 5
    assert len(pkg.headline_options) == 3
    assert "```mermaid" not in pkg.markdown
    assert "Payment Gateway -> ML-KEM Envelope" in pkg.markdown
    assert "<!-- enrich-start -->" not in pkg.markdown
    assert "https://sebastienrousseau.com/2026-12-24-quantum-safe-iso20022/" in pkg.markdown

    assert ms.classify_publication("kubernetes, dora, cloud") == "cloud-native"
    assert ms.classify_publication("agentic-ai, payments, iso-20022") == "ai"


def test_record_medium_story_validates_and_writes_publications_json(tmp_path: Path) -> None:
    root, post = _seed_medium_repo(tmp_path)
    entry = ms.record_medium_story(
        post.stem,
        "a1b2c3d4e5f6",
        "quantum",
        live_from="2026-12-24",
        root=root,
        refresh_listings=False,
    )
    assert entry["id"] == "a1b2c3d4e5f6"
    saved = json.loads(
        (root / "_data" / "medium" / "publications.json").read_text(encoding="utf-8")
    )
    assert saved["stories"][post.stem] == {
        "id": "a1b2c3d4e5f6",
        "live_from": "2026-12-24",
        "publication": "quantum",
    }

    with pytest.raises(ValueError, match="medium_canonicals"):
        ms.record_medium_story(post.stem, "NOT-HEX!", "quantum", root=root, refresh_listings=False)


def test_cli_export_and_record_subcommands(tmp_path: Path) -> None:
    root, post = _seed_medium_repo(tmp_path)
    out_md = tmp_path / "medium-ready.md"
    assert ms.main(["export", post.stem, "--root", str(root), "--out", str(out_md)]) == 0
    assert out_md.is_file()
    assert ms.main(["export", "2026-12-99-missing", "--root", str(root)]) == 1

    assert (
        ms.main(
            [
                "record",
                post.stem,
                "--id",
                "abcdef012345",
                "--root",
                str(root),
                "--no-refresh",
            ]
        )
        == 0
    )
    assert (
        ms.main(
            [
                "record",
                post.stem,
                "--id",
                "bad_id",
                "--root",
                str(root),
                "--no-refresh",
            ]
        )
        == 1
    )


def test_stdout_export_edgeless_mermaid_and_refresh_listings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _post = _seed_medium_repo(tmp_path)
    # Minimal post without subtitle/banner and with non-arrow Mermaid statements
    plain = root / "_posts" / "2026-12-25-plain.md"
    plain.write_text(
        '---\ntitle: "Plain Title"\n---\n\n# Plain Title\n\n'
        '```mermaid\npie title Allocation\n    "PQC" : 60\n    "Legacy" : 40\n```\n',
        encoding="utf-8",
    )
    assert ms.main(["export", str(plain), "--root", str(root)]) == 0
    captured = capsys.readouterr().out
    assert '"PQC" : 60' in captured

    # Cover refresh_listings=True when scripts/generators/gen_articles.py exists
    gen_dir = root / "scripts" / "generators"
    gen_dir.mkdir(parents=True)
    (gen_dir / "gen_articles.py").write_text("print('ok')\n", encoding="utf-8")
    calls: list[list[str]] = []
    monkeypatch.setattr(
        ms.subprocess,
        "run",
        lambda cmd, cwd=None, check=False: calls.append(list(cmd)),
    )
    ms.record_medium_story(plain.stem, "112233445566", root=root, refresh_listings=True)
    assert len(calls) == 1


def test_mermaid_callout_resolves_every_label_and_edge() -> None:
    """Labels holding parentheses, line breaks and entities resolve; no node ID leaks."""
    src = (
        "flowchart LR\n"
        '    ISO["ISO 20022 Messages (pacs.008 / SCT Inst)"]\n'
        '    ISO --> CBPR["CBPR+ Client &amp; Contract (arXiv:2407.19283)"]\n'
        "    CBPR -->|Data Complete| D{Address<br/>check} --> E((Done))\n"
        "    D -- Invalid token --> X[403 Forbidden: rejected]\n"
        "    %% ISO --> GHOST[comment]\n"
        "    X & E -.-> Z[(Audit log)]\n"
    )
    assert ms._mermaid_steps(src) == [
        "ISO 20022 Messages (pacs.008 / SCT Inst) -> CBPR+ Client & Contract (arXiv:2407.19283)",
        "CBPR+ Client & Contract (arXiv:2407.19283) -> Address check (Data Complete)",
        "Address check -> Done",
        "Address check -> 403 Forbidden: rejected (Invalid token)",
        "403 Forbidden: rejected -> Audit log",
        "Done -> Audit log",
    ]


def test_mermaid_callout_reads_sequence_diagrams() -> None:
    src = (
        "sequenceDiagram\n    participant A as Payments Agent\n    participant MCP\n"
        "    A->>MCP: Call tool\n    MCP-->>A: Access Denied (403)\n"
    )
    assert ms._mermaid_steps(src) == [
        "Payments Agent -> MCP (Call tool)",
        "MCP -> Payments Agent (Access Denied (403))",
    ]


def test_every_article_flowchart_exports_without_bare_node_ids() -> None:
    """Differential guard over the real corpus: a labelled node never exports as its ID."""
    checked = 0
    for post in sorted((ms.ROOT / "_posts").glob("2026-12-*.md")):
        for block in ms._MERMAID_RE.findall(post.read_text(encoding="utf-8")):
            _edges, labels = ms._flow_edges(block)
            ends = {end for step in ms._mermaid_steps(block) for end in step.split(" -> ")}
            assert ends
            assert not ends & {key for key, label in labels.items() if key != label}, post.name
            checked += 1
    assert checked >= 3


def test_lead_block_keeps_tldr_takeaways_and_code() -> None:
    lead = (
        "<!-- lead-start: manual -->\n"
        '<aside class="post-lead"><p class="post-lead-tldr"><strong>TL;DR.</strong> Uses '
        "<code>epsilon &lt; eta</code> &amp; more.</p>\n"
        '<p class="post-lead-heading"><strong>Key takeaways</strong></p>\n'
        '<ul class="post-lead-takeaways">\n  <li><strong>One.</strong> First.</li>\n'
        "  <li><strong>Two.</strong> Second.</li>\n</ul></aside>\n<!-- lead-end -->"
    )
    assert ms._LEAD_BLOCK_RE.sub(ms._clean_lead_block, lead) == (
        "**TL;DR.** Uses `epsilon < eta` & more.\n\n"
        "## Key takeaways\n\n- **One.** First.\n- **Two.** Second."
    )


def _publications(root: Path) -> str:
    return (root / "_data" / "medium" / "publications.json").read_text(encoding="utf-8")


def test_record_refuses_a_story_that_is_still_a_draft(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Regression: draft b7307bb6d578 was recorded and linked on 2026-12-28."""
    root, post = _seed_medium_repo(tmp_path)
    before = _publications(root)
    args = ["record", post.stem, "--id", "b7307bb6d578", "--root", str(root), "--no-refresh"]
    assert ms.main(args) == 1
    assert "b7307bb6d578 is not in https://medium.com/feed/" in capsys.readouterr().err
    assert _publications(root) == before


@pytest.mark.parametrize(
    ("publication", "feed"),
    [
        ("quantum", "https://medium.com/feed/banking-on-quantum"),
        ("ai", "https://medium.com/feed/banking-on-ai"),
        ("profile", "https://medium.com/feed/@BankingOnQuantum"),
        ("generative-ai", "https://medium.com/feed/@BankingOnQuantum"),
    ],
)
def test_record_reads_the_feed_of_the_target_publication(
    tmp_path: Path, feed_urls: list[str], publication: str, feed: str
) -> None:
    root, post = _seed_medium_repo(tmp_path)
    ms.record_medium_story(
        post.stem, "a1b2c3d4e5f6", publication, root=root, refresh_listings=False
    )
    assert feed_urls == [feed]


def test_record_fails_closed_when_the_feed_cannot_be_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, post = _seed_medium_repo(tmp_path)
    before = _publications(root)

    def unreadable(url: str) -> str:
        raise OSError("HTTP Error 403: Forbidden")

    monkeypatch.setattr(ms, "_read_feed", unreadable)
    with pytest.raises(ValueError, match=r"cannot confirm .* 403"):
        ms.record_medium_story(post.stem, "a1b2c3d4e5f6", root=root, refresh_listings=False)
    assert _publications(root) == before


@pytest.mark.parametrize(("live_from", "checked"), [("2026-12-29", False), ("2026-12-28", True)])
def test_only_a_story_scheduled_for_a_later_day_skips_the_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    feed_urls: list[str],
    live_from: str,
    checked: bool,
) -> None:
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1798459200")  # 2026-12-28T12:00:00Z
    root, post = _seed_medium_repo(tmp_path)
    ms.record_medium_story(
        post.stem, "a1b2c3d4e5f6", live_from=live_from, root=root, refresh_listings=False
    )
    assert bool(feed_urls) is checked


def test_read_feed_names_a_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """Medium answers 403 to urllib's default User-Agent."""
    monkeypatch.undo()
    seen: list[ms.urllib.request.Request] = []

    def opened(request: ms.urllib.request.Request, timeout: float) -> io.BytesIO:
        seen.append(request)
        return io.BytesIO(_feed("a1b2c3d4e5f6").encode())

    monkeypatch.setattr(ms.urllib.request, "urlopen", opened)
    assert "a1b2c3d4e5f6" in ms._read_feed("https://medium.com/feed/banking-on-ai")
    assert seen[0].get_header("User-agent") == ms.USER_AGENT
