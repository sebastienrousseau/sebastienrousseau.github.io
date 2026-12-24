# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/dev/preview_article.py."""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import preview_article as pv


def _fake_ssg_runner(cmd: list[str]) -> int:
    c_arg = next(a.split("=", 1)[1] for a in cmd if a.startswith("-c="))
    o_arg = next(a.split("=", 1)[1] for a in cmd if a.startswith("-o="))
    posts_dir = Path(c_arg)
    pub_dir = Path(o_arg)
    (pub_dir / "_csp").mkdir(parents=True, exist_ok=True)
    css_path = pub_dir / "_csp" / "abcd1234.css"
    css_path.write_text("body{margin:0}", encoding="utf-8")
    (pub_dir / "main.1234abcd.js").write_text("console.log(1);", encoding="utf-8")

    for md in sorted(posts_dir.glob("*.md")):
        raw = md.read_text(encoding="utf-8")
        out_html = (
            pub_dir / "index.html" if md.name == "index.md" else (pub_dir / md.stem / "index.html")
        )
        out_html.parent.mkdir(parents=True, exist_ok=True)
        out_html.write_text(
            '<!DOCTYPE html><html lang="en"><head>'
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; script-src 'self'; style-src 'self';\">"
            '<link rel="stylesheet" href="/_csp/abcd1234.css" integrity="sha256-deadbeef">'
            '<script type="application/ld+json">{"@type":"BlogPosting"}</script>'
            "</head><body><main>"
            '<article class="report-article"><aside class="post-lead"><p>Lead</p></aside>'
            f"<div>{raw}</div></article>"
            "</main></body></html>",
            encoding="utf-8",
        )
    return 0


def _seed_mini_repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    (repo / "_posts").mkdir(parents=True)
    (repo / "_layouts").mkdir(parents=True)
    (repo / "_layouts" / "theme-init.js").write_text("// theme", encoding="utf-8")
    (repo / "_layouts" / "search.js").write_text("// search", encoding="utf-8")
    (repo / "_layouts" / "search.css").write_text("/* search */", encoding="utf-8")
    (repo / "fonts").mkdir()
    (repo / "fonts" / "fonts.css").write_text("/* fonts */", encoding="utf-8")
    (repo / "assets" / "clock").mkdir(parents=True)
    (repo / "assets" / "clock" / "clock-light.svg").write_text("<svg/>", encoding="utf-8")
    (repo / "assets" / "img").mkdir(parents=True)
    (repo / "assets" / "img" / "hero-portrait-192.webp").write_bytes(b"WEBP")
    (repo / "assets" / "img" / "favicon.ico").write_bytes(b"ICO")

    (repo / "_posts" / "index.md").write_text(
        '---\ntitle: "Home"\n---\n'
        '<div class="newsroom-grid feat-latest-grid">\n</div>\n<div class="feat-cta-row"></div>\n',
        encoding="utf-8",
    )
    post = repo / "_posts" / "2026-12-24-pqc-treasury.md"
    post.write_text(
        '---\ntitle: "PQC Treasury Architecture"\n'
        'description: "Post-quantum treasury controls for wholesale banking infrastructure."\n'
        'tags: "payments, pqc"\n'
        'banner: "https://cloudcdn.pro/stocks/images/rustlogs.webp"\n'
        'date: "December 24, 2026"\n---\n\n# PQC Treasury Architecture\n\nBody copy.\n',
        encoding="utf-8",
    )
    return repo, post


def test_build_preview_stages_homepage_sri_csp_reader_view_without_mutating_repo(
    tmp_path: Path,
) -> None:
    repo, post = _seed_mini_repo(tmp_path)
    before_index = (repo / "_posts" / "index.md").read_text(encoding="utf-8")
    out_dir = tmp_path / "preview-out"

    pub = pv.build_preview(post, root=repo, out_dir=out_dir, runner=_fake_ssg_runner)
    assert not (repo / "public").exists()
    assert (repo / "_posts" / "index.md").read_text(encoding="utf-8") == before_index

    article_html = (pub / "2026-12-24-pqc-treasury" / "index.html").read_text(encoding="utf-8")
    expected_sri = "sha256-" + base64.b64encode(hashlib.sha256(b"body{margin:0}").digest()).decode(
        "ascii"
    )
    expected_ld = "sha256-" + base64.b64encode(
        hashlib.sha256(b'{"@type":"BlogPosting"}').digest()
    ).decode("ascii")

    assert expected_sri in article_html
    assert f"'{expected_ld}'" in article_html
    assert '<section class="post-lead" aria-label="Article summary">' in article_html
    assert (pub / "main.js").is_file()
    assert (pub / "theme-init.js").is_file()
    assert (pub / "fonts" / "fonts.css").is_file()
    assert (pub / "_csp" / "hero-portrait-192.webp").is_file()
    assert (pub / "favicon.ico").is_file()

    home_html = (pub / "index.html").read_text(encoding="utf-8")
    assert "PQC Treasury Architecture" in home_html


def test_cli_main_handles_missing_file_failed_runner_and_serve_hook(tmp_path: Path) -> None:
    repo, post = _seed_mini_repo(tmp_path)
    assert pv.main(["missing.md", "--root", str(repo)]) == 1
    assert (
        pv.main(
            [str(post), "--root", str(repo), "--out", str(tmp_path / "p1")],
            runner=lambda _cmd: 2,
        )
        == 2
    )

    served: list[tuple[Path, int]] = []
    rc = pv.main(
        [
            str(post),
            "--root",
            str(repo),
            "--out",
            str(tmp_path / "p2"),
            "--serve",
            "--port",
            "8095",
        ],
        runner=_fake_ssg_runner,
        serve_fn=lambda d, p: served.append((d, p)),
    )
    assert rc == 0
    assert len(served) == 1
    assert served[0][1] == 8095


def test_default_runner_existing_outdir_and_missing_sri_asset(
    tmp_path: Path, monkeypatch: object
) -> None:
    repo, post = _seed_mini_repo(tmp_path)
    out_dir = tmp_path / "pre-existing"
    out_dir.mkdir()
    (out_dir / "stale.txt").write_text("old", encoding="utf-8")

    class _Proc:
        returncode = 0

    def _fake_subproc_run(cmd: list[str], check: bool = False) -> _Proc:
        _ = check
        _fake_ssg_runner(cmd)
        o_arg = Path(next(a.split("=", 1)[1] for a in cmd if a.startswith("-o=")))
        # Add an SRI link whose target file does not exist on disk
        idx = o_arg / "index.html"
        idx.write_text(
            idx.read_text(encoding="utf-8").replace(
                "</head>",
                '<link rel="stylesheet" href="/_csp/missing.css" integrity="sha256-0000"></head>',
            ),
            encoding="utf-8",
        )
        return _Proc()

    monkeypatch.setattr(pv.subprocess, "run", _fake_subproc_run)  # type: ignore[attr-defined]
    pub = pv.build_preview(post, root=repo, out_dir=out_dir)
    assert not (pub / "stale.txt").exists()
    assert 'href="/_csp/missing.css" integrity="sha256-0000"' in (pub / "index.html").read_text(
        encoding="utf-8"
    )
