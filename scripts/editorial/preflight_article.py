#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Source-only 14-point article preflight validator (< 2s, zero full build).

Validates a dated English Markdown post (`_posts/YYYY-MM-DD-*.md` or `_drafts/`)
and its four active locale counterparts (`fr`, `de`, `es`, `ja`) against every
source-level invariant enforced by `build.sh`, `check_language_purity.py`,
`test_slug_derivable.py`, `test_reader_view_and_seo.py`, `check_unique_titles.py`,
and `regen_homepage.py` without running a full `ssg` build.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[2]
_sys.path[:0] = [
    str(_ROOT / "scripts" / s)
    for s in ("lib", "editorial", "postbuild")
    if str(_ROOT / "scripts" / s) not in _sys.path
]

import argparse
import datetime as _dt
import html as _html
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

import _lang_registry
import check_cadence
import check_language_purity as clp
import check_voice
import regen_homepage
import strip_em_dashes
from _core import parse_frontmatter
from _romanise import derive_slug

ROOT = _ROOT
TITLE_MAX = 70
DESC_MIN = 70
DESC_MAX = 160
READER_MIN_WORDS = 300
DIAGRAM_ADOPTED = "2026-12-17"
CADENCE_CUTOFF = "2026-12-21"
VALID_TOPIC_CLUSTERS: frozenset[str] = frozenset(
    {
        "agentic-ai-banking",
        "ai-governance-regulation",
        "applied-ai-banking",
        "blockchain-digital-assets",
        "cloud-native-banking",
        "culture-society",
        "cybersecurity-secure-engineering",
        "generative-ai-llms",
        "iso-20022-payments",
        "open-finance-digital-identity",
        "operational-resilience-dora",
        "physical-ai-robotics",
        "post-quantum-cryptography",
        "quantum-computing-science",
        "rust-open-source",
        "stablecoins-tokenisation",
        "treasury-automation",
        "voice-speech-ai",
        "wholesale-payments-rails",
    }
)
DATED_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(.+)$")
STUB_RE = re.compile(r"<!--\s*translation-stub", re.IGNORECASE)
SPATIAL_RE = re.compile(
    r"\b(?:see the chart on the right|as shown in the sidebar|timeline on the right|"
    r"chronologie ci-contre|dans la barre lat[eé]rale)\b",
    re.IGNORECASE,
)
FENCE_RE = re.compile(r"```[\s\S]*?```")
CODE_RE = re.compile(r"`[^`]+`")
TAG_RE = re.compile(r"<[^>]+>")


class PreflightResult(NamedTuple):
    """Structured result of running preflight on a dated English article."""

    en_slug: str
    homepage_slot: int | None
    homepage_top_six: tuple[str, ...]
    locale_files: dict[str, Path]
    defects: tuple[str, ...]


def _active_non_en_codes() -> tuple[str, ...]:
    return tuple(lang.code for lang in _lang_registry.active() if lang.code != "en")


def _plain_word_count(body: str) -> int:
    cleaned = FENCE_RE.sub(" ", body)
    cleaned = CODE_RE.sub(" ", cleaned)
    cleaned = TAG_RE.sub(" ", cleaned)
    return len(re.findall(r"[\w'-]+", cleaned))


def _check_or_fix_dashes(path: Path, label: str, *, fix: bool) -> list[str]:
    text = path.read_text(encoding="utf-8")
    count = strip_em_dashes.count_in(path, text)
    if not count:
        return []
    if fix:
        rewritten = strip_em_dashes.fix_file(path, text)
        if rewritten is not None and strip_em_dashes.count_in(path, rewritten) == 0:
            path.write_text(rewritten, encoding="utf-8")
            return []
    return [f"{label}: contains {count} forbidden em dash(es) (U+2014/U+2015)"]


def _check_reader_view_markdown(body: str, label: str, *, require_words: bool) -> list[str]:
    defects: list[str] = []
    if SPATIAL_RE.search(body):
        defects.append(f"{label}: contains spatial layout phrasing forbidden in Reader View")
    h1_match = re.search(r"^#\s+\S", body, re.MULTILINE)
    img_match = re.search(r"(?:!\[[^\]]*\]\(|<img\b)", body, re.IGNORECASE)
    if h1_match and img_match and img_match.start() < h1_match.start():
        defects.append(f"{label}: image appears before H1, breaking Reader View DOM order")
    if require_words:
        wc = _plain_word_count(body)
        if wc < READER_MIN_WORDS:
            defects.append(f"{label}: {wc} prose words (< {READER_MIN_WORDS} Reader View minimum)")
    return defects


def _effective_title(fm: dict[str, str]) -> str:
    return _html.unescape((fm.get("seo_title") or fm.get("title") or "").strip())


def _check_snippet_lengths(title: str, desc: str, label: str) -> list[str]:
    defects: list[str] = []
    if len(title) > TITLE_MAX:
        defects.append(f"{label}: seo_title/<title> length {len(title)} exceeds {TITLE_MAX} chars")
    if len(desc) < DESC_MIN or len(desc) > DESC_MAX:
        defects.append(
            f"{label}: description length {len(desc)} outside {DESC_MIN}..{DESC_MAX} chars"
        )
    return defects


def _check_corpus_uniqueness(
    target_path: Path, title: str, desc: str, posts_dir: Path, label: str
) -> list[str]:
    defects: list[str] = []
    resolved = target_path.resolve()
    for other in sorted(posts_dir.glob("20*.md")):
        if other.resolve() == resolved:
            continue
        other_fm, _ = parse_frontmatter(other.read_text(encoding="utf-8", errors="ignore"))
        if title and _effective_title(other_fm) == title:
            defects.append(f"{label}: duplicate title/seo_title with {other.name}")
        other_desc = _html.unescape((other_fm.get("description") or "").strip())
        if desc and other_desc == desc:
            defects.append(f"{label}: duplicate description with {other.name}")
    return defects


def _check_snippet_bounds_and_uniqueness(
    target_path: Path, fm: dict[str, str], posts_dir: Path, label: str
) -> list[str]:
    title = _effective_title(fm)
    desc = _html.unescape((fm.get("description") or "").strip())
    return _check_snippet_lengths(title, desc, label) + _check_corpus_uniqueness(
        target_path, title, desc, posts_dir, label
    )


def _resolve_locale_file(root: Path, lang: str, en_slug: str, date_prefix: str) -> Path | None:
    lang_dir = root / "_posts" / lang
    if not lang_dir.is_dir():
        return None
    slugs_file = root / "_data" / "i18n" / lang / "slugs.json"
    if slugs_file.is_file():
        data = json.loads(slugs_file.read_text(encoding="utf-8"))
        mapped = (data.get("articles") or {}).get(en_slug)
        if isinstance(mapped, str) and (lang_dir / f"{mapped}.md").is_file():
            return lang_dir / f"{mapped}.md"
    same_date = sorted(lang_dir.glob(f"{date_prefix}-*.md"))
    return same_date[0] if len(same_date) == 1 else None


def _update_slug_entry(root: Path, lang: str, en_slug: str, loc_slug: str) -> None:
    slugs_file = root / "_data" / "i18n" / lang / "slugs.json"
    if not slugs_file.is_file():
        return
    payload = json.loads(slugs_file.read_text(encoding="utf-8"))
    articles = dict(payload.get("articles") or {})
    articles[en_slug] = loc_slug
    payload["articles"] = dict(sorted(articles.items()))
    slugs_file.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _check_or_fix_locale_slug(
    root: Path,
    lang: str,
    en_slug: str,
    date_prefix: str,
    loc_path: Path,
    loc_title: str,
    *,
    fix: bool,
) -> tuple[Path, list[str]]:
    want_stem = f"{date_prefix}-{derive_slug(loc_title, lang, date_prefix[:4])}"
    defects: list[str] = []
    if want_stem == en_slug:
        defects.append(f"[{lang}] derived slug equals English slug {en_slug!r} (translate title)")
        return loc_path, defects
    if loc_path.stem != want_stem:
        if fix:
            old_stem = loc_path.stem
            updated = loc_path.read_text(encoding="utf-8").replace(
                f"/{lang}/{old_stem}", f"/{lang}/{want_stem}"
            )
            loc_path.write_text(updated, encoding="utf-8")
            target = loc_path.with_name(f"{want_stem}.md")
            loc_path.rename(target)
            _update_slug_entry(root, lang, en_slug, want_stem)
            return target, []
        defects.append(
            f"[{lang}] {loc_path.name}: slug is not derivable from title (expected {want_stem}.md)"
        )
    return loc_path, defects


def _english_phrase_set(en_fm: dict[str, str], en_body: str) -> set[str]:
    clean_body = CODE_RE.sub(" ", FENCE_RE.sub(" ", en_body))
    pseudo_html = (
        f'<html lang="en"><head><title>{_html.escape(_effective_title(en_fm))}</title>'
        f'<meta name="description" content="{_html.escape(en_fm.get("description", ""), quote=True)}">'
        f"</head><body>"
        f'<img alt="{_html.escape(en_fm.get("banner_alt", ""), quote=True)}">'
        f"<p>{clean_body}</p></body></html>"
    )
    return clp.english_reference_phrases(pseudo_html)


def _check_french_purity(fr_fm: dict[str, str], fr_body: str, en_phrases: set[str]) -> list[str]:
    clean_body = CODE_RE.sub(" ", FENCE_RE.sub(" ", fr_body))
    pseudo_html = (
        f'<html lang="fr"><head><title>{_html.escape(_effective_title(fr_fm))}</title>'
        f'<meta name="description" content="{_html.escape(fr_fm.get("description", ""), quote=True)}">'
        f"</head><body>"
        f'<img alt="{_html.escape(fr_fm.get("banner_alt", ""), quote=True)}">'
        f'<span class="date">{clean_body}</span></body></html>'
    )
    frags = clp.purity_fragments(pseudo_html, en_phrases, lang="fr")
    return [f"[fr] language purity leak ({f.kind}): {f.text!r}" for f in frags[:10]]


def _check_one_locale(
    root: Path,
    lang: str,
    en_slug: str,
    date_prefix: str,
    en_fm: dict[str, str],
    en_phrases: set[str],
    *,
    fix_dashes: bool,
    fix_slugs: bool,
) -> tuple[Path | None, list[str]]:
    loc_path = _resolve_locale_file(root, lang, en_slug, date_prefix)
    if loc_path is None:
        return None, [f"[{lang}] missing active locale translation for {en_slug}"]

    defects = _check_or_fix_dashes(loc_path, f"[{lang}] {loc_path.name}", fix=fix_dashes)
    raw = loc_path.read_text(encoding="utf-8")
    if STUB_RE.search(raw):
        defects.append(f"[{lang}] {loc_path.name}: contains untranslated translation-stub marker")
    loc_fm, loc_body = parse_frontmatter(raw)
    loc_title = (loc_fm.get("title") or "").strip()
    en_title = (en_fm.get("title") or "").strip()
    if not loc_title or loc_title == en_title:
        defects.append(f"[{lang}] {loc_path.name}: title is empty or identical to English title")
    else:
        loc_path, slug_defects = _check_or_fix_locale_slug(
            root, lang, en_slug, date_prefix, loc_path, loc_title, fix=fix_slugs
        )
        defects.extend(slug_defects)

    if date_prefix >= DIAGRAM_ADOPTED and check_voice.check_diagram(loc_body):
        defects.append(f"[{lang}] {loc_path.name}: missing valid Mermaid diagram")

    if lang == "fr":
        defects.extend(
            _check_snippet_bounds_and_uniqueness(
                loc_path, loc_fm, root / "_posts" / "fr", f"[fr] {loc_path.name}"
            )
        )
        defects.extend(
            _check_reader_view_markdown(loc_body, f"[fr] {loc_path.name}", require_words=True)
        )
        defects.extend(_check_french_purity(loc_fm, loc_body, en_phrases))
    return loc_path, defects


def _evaluate_homepage_promotion(
    posts_dir: Path, en_slug: str, en_fm: dict[str, str], *, allow_non_pillar: bool
) -> tuple[int | None, tuple[str, ...], list[str]]:
    orig_posts = regen_homepage.POSTS
    try:
        regen_homepage.POSTS = posts_dir
        top_six = regen_homepage._collect_top_six()
    finally:
        regen_homepage.POSTS = orig_posts

    slugs = tuple(row[0] for row in top_six)
    slot = (slugs.index(en_slug) + 1) if en_slug in slugs else None
    defects: list[str] = []
    if not allow_non_pillar and not regen_homepage._is_pillar_post(en_fm):
        defects.append(
            f"{en_slug}: tags/banner do not qualify as a homepage pillar post "
            "(add a banking/payments/PQC/AI pillar tag and avoid 'summit' banners)"
        )
    elif not allow_non_pillar and slot is None:
        defects.append(f"{en_slug}: not ranked in the top-6 homepage newsroom cards")
    return slot, slugs, defects


def _check_topic_clusters(en_fm: dict[str, str], label: str) -> list[str]:
    raw = (en_fm.get("topic_clusters") or "").strip()
    clusters = [c.strip() for c in raw.split(",") if c.strip()]
    if not clusters:
        return [f"{label}: missing `topic_clusters` frontmatter key (required by build_topics)"]
    unknown = sorted(c for c in clusters if c not in VALID_TOPIC_CLUSTERS)
    if unknown:
        return [f"{label}: unknown `topic_clusters` value(s): {', '.join(unknown)}"]
    return []


def run_preflight(
    en_path: Path,
    *,
    root: Path = ROOT,
    fix_dashes: bool = False,
    fix_slugs: bool = False,
    skip_date: bool = False,
    skip_network: bool = False,
    allow_non_pillar: bool = False,
) -> PreflightResult:
    """Run all 14 source-only preflight checks on `en_path` and its 4 active locales."""
    posts_dir = root / "_posts"
    en_slug = en_path.stem
    match = DATED_RE.match(en_slug)
    if match is None:
        return PreflightResult(
            en_slug, None, (), {}, (f"{en_path.name}: filename must start with YYYY-MM-DD-",)
        )
    date_prefix = f"{match.group(1)}-{match.group(2)}-{match.group(3)}"

    defects = _check_or_fix_dashes(en_path, en_path.name, fix=fix_dashes)
    if date_prefix > CADENCE_CUTOFF or en_path.parent.name == "_drafts":
        defects.extend(check_cadence.check_file(en_path, posts_dir))
    defects.extend(
        check_voice.check_article(en_path, skip_date=skip_date, skip_network=skip_network)
    )

    en_fm, en_body = parse_frontmatter(en_path.read_text(encoding="utf-8"))
    defects.extend(_check_topic_clusters(en_fm, en_path.name))
    defects.extend(_check_snippet_bounds_and_uniqueness(en_path, en_fm, posts_dir, en_path.name))
    defects.extend(_check_reader_view_markdown(en_body, en_path.name, require_words=True))

    en_phrases = _english_phrase_set(en_fm, en_body)
    locale_files: dict[str, Path] = {}
    for lang in _active_non_en_codes():
        loc_file, loc_defects = _check_one_locale(
            root,
            lang,
            en_slug,
            date_prefix,
            en_fm,
            en_phrases,
            fix_dashes=fix_dashes,
            fix_slugs=fix_slugs,
        )
        if loc_file is not None:
            locale_files[lang] = loc_file
        defects.extend(loc_defects)

    slot, top_six, home_defects = _evaluate_homepage_promotion(
        posts_dir, en_slug, en_fm, allow_non_pillar=allow_non_pillar
    )
    defects.extend(home_defects)
    return PreflightResult(en_slug, slot, top_six, locale_files, tuple(defects))


def _resolve_target(path_arg: Path | None, today_flag: bool, root: Path) -> Path | None:
    if path_arg is not None:
        return path_arg
    if not today_flag:
        return None
    today = _dt.datetime.now(_dt.UTC).strftime("%Y-%m-%d")
    for folder in (root / "_posts", root / "_drafts"):
        hits = sorted(folder.glob(f"{today}-*.md")) if folder.is_dir() else []
        if hits:
            return hits[0]
    return None


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", type=Path, nargs="?", help="Path to English _posts/YYYY-MM-DD-*.md")
    ap.add_argument("--today", action="store_true", help="Auto-select today's UTC article")
    ap.add_argument("--root", type=Path, default=ROOT, help="Repository root override")
    ap.add_argument(
        "--fix-dashes", action="store_true", help="Auto-replace U+2014/U+2015 em dashes"
    )
    ap.add_argument(
        "--fix-slugs", action="store_true", help="Auto-rename locale slugs via derive_slug"
    )
    ap.add_argument("--no-date-check", action="store_true", help="Skip filename vs today UTC check")
    ap.add_argument("--no-network", action="store_true", help="Skip CDN banner HTTP check")
    ap.add_argument("--allow-non-pillar", action="store_true", help="Allow non-pillar tags")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    target = _resolve_target(args.path, args.today, args.root)
    if target is None or not target.is_file():
        print("preflight_article: target English Markdown file not found", file=sys.stderr)
        return 1
    res = run_preflight(
        target,
        root=args.root,
        fix_dashes=args.fix_dashes,
        fix_slugs=args.fix_slugs,
        skip_date=args.no_date_check,
        skip_network=args.no_network,
        allow_non_pillar=args.allow_non_pillar,
    )
    if res.defects:
        print(f"preflight_article: {len(res.defects)} defect(s) in {res.en_slug}:", file=sys.stderr)
        for item in res.defects:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(
        f"preflight_article: {res.en_slug}: OK "
        f"(locales={','.join(sorted(res.locale_files))}, homepage_slot={res.homepage_slot})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
