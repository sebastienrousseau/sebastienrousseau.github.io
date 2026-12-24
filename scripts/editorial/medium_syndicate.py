#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Medium syndication exporter and single-PR story ID recorder.

Exports clean Medium-ready Markdown for an English `_posts/<slug>.md` article
(converting Mermaid blocks and `<section class="post-lead">` summaries into
Medium-native structured callouts so raw Mermaid syntax never renders on
Medium, selecting the canonical Medium publication and 5 fixed topics, and
emitting the exact trailing-slash canonical link) and records 12-hex Medium
story IDs in `_data/medium/publications.json`.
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
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, NamedTuple

import _medium
import medium_canonicals as mc
from _core import parse_frontmatter

ROOT = _ROOT
BASE_URL = "https://sebastienrousseau.com"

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
_NODE_LABEL_RE = re.compile(r"([A-Za-z0-9_]+)\s*(?:\[\"|\[|\(\")([^\"\]\)]+)(?:\"\]|\]|\"\))")
_EDGE_RE = re.compile(
    r"([A-Za-z0-9_]+)(?:\s*(?:\[\"[^\"\]]*\"\]|\[[^\]]*\]|\(\"[^\")]*\"\)|\([^\)]*\)))?\s*"
    r"[-=.]+>+\s*(?:\|[^|]*\|\s*)?([A-Za-z0-9_]+)"
)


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


def _mermaid_to_callout(mermaid_src: str, canonical_url: str) -> str:
    labels = {m.group(1): m.group(2).strip() for m in _NODE_LABEL_RE.finditer(mermaid_src)}
    steps: list[str] = []
    for edge in _EDGE_RE.finditer(mermaid_src):
        lhs = labels.get(edge.group(1), edge.group(1))
        rhs = labels.get(edge.group(2), edge.group(2))
        steps.append(f"- **{lhs} -> {rhs}**")
    if not steps:
        steps = [
            f"- {line.strip()}"
            for line in mermaid_src.splitlines()[1:]
            if line.strip() and not line.strip().startswith("%%")
        ][:6]
    flow_block = "\n".join(steps)
    return (
        f"> **Architecture Flow Summary** *(interactive diagram at [{canonical_url}]({canonical_url}))*\n"
        f"{flow_block}"
    )


def _clean_lead_block(match: re.Match[str]) -> str:
    inner = " ".join(_HTML_TAG_RE.sub(" ", match.group(1)).split())
    return f"> **Key Takeaway:** {inner}" if inner else ""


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
    if banner:
        parts.append(f"![{banner_alt}]({banner})")
    parts.append(f"*Originally published at [{canonical_url}]({canonical_url}).*")
    parts.append(cleaned.strip())
    markdown = "\n\n".join(parts) + "\n"

    return MediumPackage(slug, canonical_url, pub_key, pub_name, topics, headlines, markdown)


def record_medium_story(
    slug: str,
    story_id: str,
    publication: str | None = None,
    *,
    live_from: str | None = None,
    root: Path = ROOT,
    refresh_listings: bool = True,
) -> dict[str, str]:
    """Record or update a Medium story mapping in `_data/medium/publications.json`."""
    clean_slug = slug.removesuffix(".md").strip("/")
    post_path = root / "_posts" / f"{clean_slug}.md"
    pub_file = root / "_data" / "medium" / "publications.json"
    original_bytes = pub_file.read_text(encoding="utf-8")
    payload: dict[str, Any] = json.loads(original_bytes)

    resolved_pub = publication
    if not resolved_pub:
        fm: dict[str, str] = (
            parse_frontmatter(post_path.read_text(encoding="utf-8"))[0]
            if post_path.is_file()
            else {}
        )
        resolved_pub = classify_publication(f"{fm.get('tags', '')} {fm.get('title', '')}")

    entry: dict[str, str] = {"publication": resolved_pub, "id": story_id.strip()}
    if live_from:
        entry["live_from"] = live_from.strip()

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
