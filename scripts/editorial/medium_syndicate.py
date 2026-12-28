#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Medium syndication exporter and single-PR story ID recorder.

Exports clean Medium-ready Markdown for an English `_posts/<slug>.md` article
(converting Mermaid blocks and `<section class="post-lead">` summaries into
Medium-native structured callouts so raw Mermaid syntax never renders on
Medium, selecting the canonical Medium publication and 5 fixed topics, and
emitting the exact trailing-slash canonical link) and records 12-hex Medium
story IDs in `_data/medium/publications.json`, once Medium's own feed shows
the story is published: a draft has an ID too, but its link answers nobody.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[2]
_sys.path[:0] = [
    str(_ROOT / "scripts" / s)
    for s in ("lib", "editorial", "generators")
    if str(_ROOT / "scripts" / s) not in _sys.path
]

import argparse
import html
import json
import re
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, NamedTuple

import _medium
import medium_canonicals as mc
from _build_clock import build_today
from _core import parse_frontmatter

ROOT = _ROOT
BASE_URL = "https://sebastienrousseau.com"
FEED_URL = "https://medium.com/feed/{source}"
# Lists every story of the author, whichever publication holds it.
AUTHOR_FEED = "@BankingOnQuantum"
# Medium answers 403 to urllib's default User-Agent.
USER_AGENT = "sebastienrousseau.github.io"

PUBLICATION_META: dict[str, tuple[str, tuple[str, ...]]] = {
    "quantum": (
        "Banking On Quantum",
        (
            "Post Quantum Cryptography",
            "Cryptography",
            "Quantum Computing",
            "Cybersecurity",
            "Banking",
        ),
    ),
    "cloud-native": (
        "Banking On Cloud Native",
        (
            "Cloud Native",
            "Cloud Computing",
            "Kubernetes",
            "Banking",
            "Platform Engineering",
        ),
    ),
    "ai": (
        "Banking On AI",
        (
            "Artificial Intelligence",
            "Agentic Ai",
            "Banking",
            "Ai Governance",
            "Payments",
        ),
    ),
    "profile": (
        "Author Profile",
        ("Banking", "Payments", "Software Engineering", "Open Source", "Technology"),
    ),
}

_QUANTUM_TOKENS = (
    "quantum",
    "pqc",
    "kyber",
    "ml-kem",
    "ml-dsa",
    "fips 203",
    "fips 204",
    "crypto-agility",
    "cryptography",
)
_CLOUD_TOKENS = (
    "cloud-native",
    "cloud native",
    "kubernetes",
    "dora",
    "platform engineering",
    "container",
    "sovereign cloud",
)
_MERMAID_RE = re.compile(r"```mermaid\s*\n([\s\S]*?)```", re.IGNORECASE)
_ENRICH_RE = re.compile(r"<!--\s*enrich-start\s*-->[\s\S]*?<!--\s*enrich-end\s*-->", re.IGNORECASE)
_LEAD_BLOCK_RE = re.compile(
    r"<!--\s*lead-start(?::\s*manual)?\s*-->([\s\S]*?)<!--\s*lead-end\s*-->",
    re.IGNORECASE,
)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_LEAD_TLDR_RE = re.compile(r'<p class="post-lead-tldr">([\s\S]*?)</p>')
_LEAD_HEADING_RE = re.compile(r'<p class="post-lead-heading">([\s\S]*?)</p>')
_LEAD_ITEM_RE = re.compile(r"<li>([\s\S]*?)</li>")
_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
# A flowchart node: an ID with its shape, `A["x"]`, `A[x]`, `A(x)`, `A{x}`,
# `A((x))`, `A[(x)]`. A quoted label runs to its closing quote, so it may hold
# the brackets that would otherwise end the shape.
_NODE_RE = re.compile(
    r"\b(\w+)(?:"
    r'[\[({]+"([^"]*)"[\])}]+'
    r"|\[\(([^\n]*?)\)\]|\(\(([^\n]*?)\)\)"
    r"|\[([^\]\n]*)\]|\(([^)\n]*)\)|\{([^}\n]*)\})"
)
# An arrow and its optional text: `-->`, `-.->`, `==>`, `-->|text|`, `-- text -->`.
_ARROW_RE = re.compile(
    r"\s*(?:--\s+(?P<mid>[^\n]*?)\s+-->|(?:-{2,}|-\.+-|={2,})>)\s*(?:\|(?P<pipe>[^|]*)\|\s*)?"
)
_PARTICIPANT_RE = re.compile(r"^\s*(?:participant|actor)\s+(\w+)\s+as\s+(.+?)\s*$", re.MULTILINE)
_MESSAGE_RE = re.compile(
    r"^\s*(\w+)\s*-{1,2}(?:>>|>|x|\))[+-]?\s*(\w+)\s*:\s*(.+?)\s*$", re.MULTILINE
)

Edge = tuple[str, str, str]


class MediumPackage(NamedTuple):
    """Exported Medium syndication bundle for an English article."""

    slug: str
    canonical_url: str
    publication: str
    publication_name: str
    topics: tuple[str, ...]
    headline_options: tuple[str, ...]
    markdown: str


def classify_publication(tags_or_title: str) -> str:
    """Classify an article into `quantum`, `cloud-native`, or `ai`."""
    hay = tags_or_title.lower()
    if any(tok in hay for tok in _QUANTUM_TOKENS):
        return "quantum"
    if any(tok in hay for tok in _CLOUD_TOKENS):
        return "cloud-native"
    return "ai"


def _plain_label(raw: str) -> str:
    """A Mermaid label as one line of plain text."""
    text = html.unescape(_BR_RE.sub(" ", raw)).strip().strip('"')
    return " ".join(text.split())


def _line_edges(line: str) -> list[Edge]:
    """Edges on one flowchart line, chains (`A --> B --> C`) and groups (`A & B`) included."""
    arrows = list(_ARROW_RE.finditer(line))
    stops = [0, *(m.end() for m in arrows)]
    ends = [*(m.start() for m in arrows), len(line)]
    groups = [
        [part.strip(" ;") for part in line[start:end].split("&")]
        for start, end in zip(stops, ends, strict=True)
    ]
    return [
        (lhs, rhs, _plain_label(arrow["pipe"] or arrow["mid"] or ""))
        for arrow, left, right in zip(arrows, groups, groups[1:], strict=False)
        for lhs in left
        for rhs in right
    ]


def _flow_edges(mermaid_src: str) -> tuple[list[Edge], dict[str, str]]:
    """Every flowchart edge as (from ID, to ID, text), and the label of each node ID."""
    labels: dict[str, str] = {}

    def keep_id(match: re.Match[str]) -> str:
        label = next((g for g in match.groups()[1:] if g is not None), "")
        labels[match[1]] = _plain_label(label)
        return match[1]

    edges: list[Edge] = []
    for line in mermaid_src.splitlines():
        if not line.strip().startswith("%%"):
            edges += _line_edges(_NODE_RE.sub(keep_id, line))
    return edges, labels


def _mermaid_steps(mermaid_src: str) -> list[str]:
    """One readable `from -> to (text)` line per edge or message of a diagram."""
    if mermaid_src.lstrip().startswith("sequenceDiagram"):
        labels = {key: _plain_label(label) for key, label in _PARTICIPANT_RE.findall(mermaid_src)}
        edges = [(a, b, _plain_label(text)) for a, b, text in _MESSAGE_RE.findall(mermaid_src)]
    else:
        edges, labels = _flow_edges(mermaid_src)
    return [
        f"{labels.get(lhs, lhs)} -> {labels.get(rhs, rhs)}" + (f" ({text})" if text else "")
        for lhs, rhs, text in edges
    ]


def _mermaid_to_callout(mermaid_src: str, canonical_url: str) -> str:
    steps = [f"- **{step}**" for step in _mermaid_steps(mermaid_src)]
    if not steps:
        steps = [
            f"- {line.strip()}"
            for line in mermaid_src.splitlines()[1:]
            if line.strip() and not line.strip().startswith("%%")
        ][:6]
    flow_block = "\n".join(steps)
    return (
        f"> **Architecture Flow Summary** *(interactive diagram at [{canonical_url}]({canonical_url}))*\n\n"
        f"{flow_block}"
    )


def _inline_markdown(fragment: str) -> str:
    """Inline HTML from a lead block as Markdown: bold and code kept, other tags dropped."""
    text = re.sub(r"</?strong>", "**", fragment)
    text = re.sub(r"</?code>", "`", text)
    return " ".join(html.unescape(_HTML_TAG_RE.sub("", text)).split())


def _clean_lead_block(match: re.Match[str]) -> str:
    """The lead as a TL;DR paragraph, a heading and a list, the layout Medium stories use."""
    lead = match.group(1)
    tldr = _LEAD_TLDR_RE.search(lead)
    if tldr is None:
        inner = " ".join(_HTML_TAG_RE.sub(" ", lead).split())
        return f"> **Key Takeaway:** {inner}" if inner else ""
    parts = [_inline_markdown(tldr[1])]
    items = [f"- {_inline_markdown(item)}" for item in _LEAD_ITEM_RE.findall(lead)]
    if items:
        heading = _LEAD_HEADING_RE.search(lead)
        title = _inline_markdown(heading[1]).strip("*") if heading else "Key takeaways"
        parts += [f"## {title}", "\n".join(items)]
    return "\n\n".join(parts)


def _headline_options(fm: dict[str, str], slug: str) -> tuple[str, ...]:
    title = (fm.get("title") or slug).strip()
    seo = (fm.get("seo_title") or title).strip()
    sub = (fm.get("subtitle") or fm.get("description") or title).strip()
    opt3 = f"{seo}: {sub}" if seo != sub else f"How Regulated Banks Implement {title}"
    return (title, seo if seo != title else f"Why {title} Matters Now", opt3[:120])


def export_medium_package(en_path: Path, *, base_url: str = BASE_URL) -> MediumPackage:
    """Build a Medium-ready syndication Markdown document for `en_path`."""
    slug = en_path.stem
    canonical_url = f"{base_url.rstrip('/')}/{slug}/"
    fm, body = parse_frontmatter(en_path.read_text(encoding="utf-8"))
    pub_key = classify_publication(f"{fm.get('tags', '')} {fm.get('title', '')}")
    pub_name, topics = PUBLICATION_META[pub_key]
    headlines = _headline_options(fm, slug)

    cleaned = _ENRICH_RE.sub("", body)
    cleaned = _LEAD_BLOCK_RE.sub(_clean_lead_block, cleaned)
    cleaned = _MERMAID_RE.sub(lambda m: _mermaid_to_callout(m.group(1), canonical_url), cleaned)
    cleaned = re.sub(r"^#\s+.+\n+", "", cleaned.lstrip(), count=1)

    title = (fm.get("title") or slug).strip()
    subtitle = (fm.get("subtitle") or fm.get("description") or "").strip()
    banner = (fm.get("banner") or "").strip()
    banner_alt = (fm.get("banner_alt") or title).strip()

    parts = [
        f"<!-- Medium Syndication Package\n"
        f"Canonical Link (Story Settings -> Advanced): {canonical_url}\n"
        f"Target Publication: {pub_name} ({pub_key})\n"
        f"Fixed 5 Topics: {', '.join(topics)}\n"
        f"Headline Option 1: {headlines[0]}\n"
        f"Headline Option 2: {headlines[1]}\n"
        f"Headline Option 3: {headlines[2]}\n-->",
        f"# {title}",
    ]
    if subtitle:
        parts.append(f"## {subtitle}")
        # The article opens with its subtitle in bold; the export already shows it.
        cleaned = cleaned.lstrip().removeprefix(f"**{subtitle}**")
    if banner:
        parts.append(f"![{banner_alt}]({banner})")
    parts.append(f"*Originally published at [{canonical_url}]({canonical_url}).*")
    parts.append(cleaned.strip())
    markdown = "\n\n".join(parts) + "\n"

    return MediumPackage(slug, canonical_url, pub_key, pub_name, topics, headlines, markdown)


def _read_feed(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        body: bytes = response.read()
    return body.decode("utf-8")


def _require_published(story_id: str, publication: str, publications: dict[str, Any]) -> None:
    """Raise ValueError unless Medium's feed lists the story in its publication.

    Story pages answer 403 to scripts whether or not the story exists, so the
    feed is the evidence: it holds the 10 latest published stories and never a
    draft. An unreadable feed confirms nothing, so it refuses too.
    """
    source = publications.get(publication, {}).get("slug", AUTHOR_FEED)
    feed = FEED_URL.format(source=source)
    try:
        listed = f"/p/{story_id}</guid>" in _read_feed(feed)
    except OSError as exc:
        raise ValueError(f"cannot confirm story {story_id} is published: {feed}: {exc}") from exc
    if not listed:
        raise ValueError(
            f"story {story_id} is not in {feed}: it is a draft, sits in another publication, "
            "or is older than the 10 stories listed. Just published? Retry in a few minutes"
        )


def _scheduled(entry: dict[str, str]) -> bool:
    """True when Medium publishes the story on a later day than today."""
    return "live_from" in entry and date.fromisoformat(entry["live_from"]) > build_today()


def _publication_of(post_path: Path) -> str:
    """The publication an article belongs in, from its tags and title."""
    fm: dict[str, str] = (
        parse_frontmatter(post_path.read_text(encoding="utf-8"))[0] if post_path.is_file() else {}
    )
    return classify_publication(f"{fm.get('tags', '')} {fm.get('title', '')}")


def record_medium_story(
    slug: str,
    story_id: str,
    publication: str | None = None,
    *,
    live_from: str | None = None,
    root: Path = ROOT,
    refresh_listings: bool = True,
) -> dict[str, str]:
    """Record or update a Medium story mapping in `_data/medium/publications.json`.

    The story must be published, unless `live_from` schedules it for a later
    day: the build holds such a link back until then.
    """
    clean_slug = slug.removesuffix(".md").strip("/")
    post_path = root / "_posts" / f"{clean_slug}.md"
    pub_file = root / "_data" / "medium" / "publications.json"
    original_bytes = pub_file.read_text(encoding="utf-8")
    payload: dict[str, Any] = json.loads(original_bytes)

    resolved_pub = publication or _publication_of(post_path)
    entry: dict[str, str] = {"publication": resolved_pub, "id": story_id.strip()}
    if live_from:
        entry["live_from"] = live_from.strip()
    # A malformed ID is left to the audit below, which names the problem.
    if mc.STORY_ID_RE.match(entry["id"]) and not _scheduled(entry):
        _require_published(entry["id"], resolved_pub, payload["publications"])

    stories = dict(payload.get("stories") or {})
    stories[clean_slug] = dict(sorted(entry.items()))
    payload["stories"] = dict(sorted(stories.items()))
    pub_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    _, errors = mc.audit_medium_canonicals(pub_file, root / "_posts")
    if errors:
        pub_file.write_text(original_bytes, encoding="utf-8")
        raise ValueError(f"medium_canonicals validation failed: {'; '.join(errors)}")

    _medium._payload.cache_clear()
    if refresh_listings and (root / "scripts" / "generators" / "gen_articles.py").is_file():
        subprocess.run(
            [sys.executable, str(root / "scripts" / "generators" / "gen_articles.py")],
            cwd=root,
            check=True,
        )
    return entry


def _resolve_post_path(slug_or_path: str, root: Path) -> Path | None:
    direct = Path(slug_or_path)
    if direct.is_file():
        return direct
    candidate = root / "_posts" / f"{slug_or_path.removesuffix('.md')}.md"
    return candidate if candidate.is_file() else None


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    exp = sub.add_parser("export", help="Export Medium-ready Markdown bundle")
    exp.add_argument("target", help="English post path or slug")
    exp.add_argument("--root", type=Path, default=ROOT)
    exp.add_argument("--out", type=Path, default=None, help="Output Markdown path")

    rec = sub.add_parser("record", help="Record Medium 12-hex story ID in publications.json")
    rec.add_argument("slug", help="English article slug")
    rec.add_argument("--id", required=True, dest="story_id", help="Medium 12-hex story ID")
    rec.add_argument("--publication", default=None, help="ai | quantum | cloud-native | profile")
    rec.add_argument("--live-from", default=None, help="Optional scheduled YYYY-MM-DD")
    rec.add_argument("--root", type=Path, default=ROOT)
    rec.add_argument("--no-refresh", action="store_true", help="Skip gen_articles.py refresh")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "export":
        post = _resolve_post_path(args.target, args.root)
        if post is None:
            print(f"medium_syndicate: English post {args.target!r} not found", file=sys.stderr)
            return 1
        pkg = export_medium_package(post)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(pkg.markdown, encoding="utf-8")
            print(
                f"medium_syndicate: wrote {args.out} "
                f"(publication={pkg.publication_name}, canonical={pkg.canonical_url})"
            )
        else:
            sys.stdout.write(pkg.markdown)
        return 0

    try:
        entry = record_medium_story(
            args.slug,
            args.story_id,
            args.publication,
            live_from=args.live_from,
            root=args.root,
            refresh_listings=not args.no_refresh,
        )
    except ValueError as exc:
        print(f"medium_syndicate: {exc}", file=sys.stderr)
        return 1
    print(f"medium_syndicate: recorded {args.slug} -> https://medium.com/p/{entry['id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
