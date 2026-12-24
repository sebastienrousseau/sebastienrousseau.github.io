#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Isolated < 1s single-article + homepage local preview builder.

Stages a minimal temporary workspace containing `_posts/index.md` (with the
6-card homepage grid refreshed from `root / '_posts'` so Slot #1 reflects the
new article) plus the single target article, compiles it with the pinned Rust
`ssg` binary, fixes SRI and JSON-LD CSP hashes, applies Reader View DOM
promotions, and optionally serves on `http://127.0.0.1:<port>` without
touching `root / 'public'` or any git-tracked file.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[2]
_sys.path[:0] = [
    str(_ROOT / "scripts" / s)
    for s in ("lib", "postbuild", "postbuild/postbuild_lib")
    if str(_ROOT / "scripts" / s) not in _sys.path
]

import argparse
import base64
import functools
import hashlib
import http.server
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import backfill_news_date
import backfill_permalink
import backfill_seo_title
import reader_view
import regen_homepage

ROOT = _ROOT
_SRI_TAG_RE = re.compile(
    r'(<(?:link|script)\b[^>]*?\b(?:href|src)="(/[^"?#]+)[^"]*"[^>]*?\bintegrity=")sha256-[^"]+(")',
    re.IGNORECASE,
)
_JSONLD_RE = re.compile(
    r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>',
    re.IGNORECASE,
)
_META_CSP_RE = re.compile(
    r'(<meta\b[^>]*http-equiv=["\']Content-Security-Policy["\'][^>]*content=")([^"]*)(")',
    re.IGNORECASE,
)


class PreviewBuildError(RuntimeError):
    """Raised when the isolated `ssg` invocation returns a non-zero exit code."""

    def __init__(self, returncode: int) -> None:
        super().__init__(f"ssg preview build exited with code {returncode}")
        self.returncode = returncode


def _sha256_sri(data: bytes) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")


def _default_runner(cmd: list[str]) -> int:
    return subprocess.run(cmd, check=False).returncode


def _default_serve(pub_dir: Path, port: int) -> None:  # pragma: no cover
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(pub_dir))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"preview_article: serving {pub_dir} at http://127.0.0.1:{port}/")
        httpd.serve_forever()


def _stage_markdown(en_path: Path, root: Path, stage_posts: Path) -> None:
    stage_posts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(en_path, stage_posts / en_path.name)

    src_index = root / "_posts" / "index.md"
    if src_index.is_file():
        staged_index = stage_posts / "index.md"
        shutil.copy2(src_index, staged_index)
        orig_posts, orig_index = regen_homepage.POSTS, regen_homepage.INDEX
        try:
            regen_homepage.POSTS = root / "_posts"
            regen_homepage.INDEX = staged_index
            cards = regen_homepage._collect_top_six()
            if cards:
                rendered = (
                    "\n\n" + "\n\n".join(regen_homepage._render_card(*c) for c in cards) + "\n\n\n"
                )
                idx_text = staged_index.read_text(encoding="utf-8")
                staged_index.write_text(
                    regen_homepage._GRID_RE.sub(
                        lambda m: m.group(1) + rendered + m.group(3), idx_text, count=1
                    ),
                    encoding="utf-8",
                )
        finally:
            regen_homepage.POSTS, regen_homepage.INDEX = orig_posts, orig_index

    backfill_permalink.backfill(stage_posts)
    backfill_seo_title.backfill(stage_posts)
    backfill_news_date.backfill(stage_posts)


def _stage_image_assets(img_dir: Path, pub_dir: Path) -> None:
    csp_dir = pub_dir / "_csp"
    csp_dir.mkdir(parents=True, exist_ok=True)
    for asset in sorted(img_dir.glob("*.webp")):
        if asset.name.startswith(("logo-", "hero-portrait-")):
            shutil.copy2(asset, csp_dir / asset.name)
    for icon in ("favicon.ico", "apple-touch-icon.png", "icon-192.png", "icon-512.png"):
        if (img_dir / icon).is_file():
            shutil.copy2(img_dir / icon, pub_dir / icon)


def _stage_static_assets(root: Path, pub_dir: Path) -> None:
    layouts = root / "_layouts"
    for name in ("theme-init.js", "search.js", "search.css"):
        if (layouts / name).is_file():
            shutil.copy2(layouts / name, pub_dir / name)
    for fp_main in sorted(pub_dir.glob("main.*.js")):
        if fp_main.name != "main.js":
            shutil.copy2(fp_main, pub_dir / "main.js")
            break
    if (root / "fonts").is_dir():
        shutil.copytree(root / "fonts", pub_dir / "fonts", dirs_exist_ok=True)
    if (root / "assets" / "clock").is_dir():
        shutil.copytree(root / "assets" / "clock", pub_dir / "api" / "clock", dirs_exist_ok=True)
    if (root / "assets" / "img").is_dir():
        _stage_image_assets(root / "assets" / "img", pub_dir)


def _patch_html_sri_csp_and_reader(html_text: str, pub_dir: Path) -> str:
    def _fix_sri(match: re.Match[str]) -> str:
        target = pub_dir / match.group(2).lstrip("/")
        if not target.is_file():
            return match.group(0)
        return f"{match.group(1)}{_sha256_sri(target.read_bytes())}{match.group(3)}"

    patched = _SRI_TAG_RE.sub(_fix_sri, html_text)
    hashes = [f"'{_sha256_sri(m.group(1).encode('utf-8'))}'" for m in _JSONLD_RE.finditer(patched)]
    if hashes:
        token_str = " ".join(dict.fromkeys(hashes))
        patched = _META_CSP_RE.sub(
            lambda m: (
                m.group(1)
                + re.sub(r"(script-src\s+)", rf"\1{token_str} ", m.group(2), count=1)
                + m.group(3)
            ),
            patched,
            count=1,
        )
    return reader_view.optimise_reader_view_dom(patched)


def build_preview(
    en_path: Path,
    *,
    root: Path = ROOT,
    out_dir: Path | None = None,
    ssg_bin: str = "ssg",
    runner: Callable[[list[str]], int] | None = None,
) -> Path:
    """Compile an isolated preview directory for `en_path` and `index.md`."""
    pub_dir = (
        out_dir
        if out_dir is not None
        else Path(tempfile.gettempdir()) / "sebastienrousseau-preview" / "public"
    )
    if pub_dir.exists():
        shutil.rmtree(pub_dir)
    pub_dir.mkdir(parents=True, exist_ok=True)

    exec_runner = runner or _default_runner
    with tempfile.TemporaryDirectory(prefix="sr-preview-posts-") as tmp_posts_str:
        stage_posts = Path(tmp_posts_str)
        _stage_markdown(en_path, root, stage_posts)
        rc = exec_runner(
            [
                ssg_bin,
                "--no-tag-pages",
                f"-c={stage_posts}",
                f"-t={root / '_layouts'}",
                f"-o={pub_dir}",
            ]
        )
        if rc != 0:
            raise PreviewBuildError(rc)

    _stage_static_assets(root, pub_dir)
    for html_file in sorted(pub_dir.rglob("*.html")):
        raw = html_file.read_text(encoding="utf-8")
        html_file.write_text(_patch_html_sri_csp_and_reader(raw, pub_dir), encoding="utf-8")
    return pub_dir


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", type=Path, help="Path to English _posts/YYYY-MM-DD-*.md")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path, default=None, help="Preview output directory")
    ap.add_argument("--ssg", default="ssg", help="ssg binary name or path")
    ap.add_argument("--serve", action="store_true", help="Serve preview over HTTP on 127.0.0.1")
    ap.add_argument("--port", type=int, default=8090, help="Local preview port (default: 8090)")
    return ap


def main(
    argv: list[str] | None = None,
    *,
    runner: Callable[[list[str]], int] | None = None,
    serve_fn: Callable[[Path, int], None] | None = None,
) -> int:
    args = _build_parser().parse_args(argv)
    if not args.path.is_file():
        print(f"preview_article: {args.path} not found", file=sys.stderr)
        return 1
    try:
        pub_dir = build_preview(
            args.path, root=args.root, out_dir=args.out, ssg_bin=args.ssg, runner=runner
        )
    except PreviewBuildError as exc:
        print(f"preview_article: {exc}", file=sys.stderr)
        return exc.returncode

    print(f"preview_article: built isolated preview -> {pub_dir}/{args.path.stem}/")
    if args.serve:
        (serve_fn or _default_serve)(pub_dir, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
