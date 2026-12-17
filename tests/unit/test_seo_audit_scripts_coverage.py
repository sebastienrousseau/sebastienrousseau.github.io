# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""scripts/seo_and_audit/: network wrappers and CLI entry points, offline.

Every HTTP, socket and git call is replaced with a fake; files are written
only under ``tmp_path``.
"""

from __future__ import annotations

import importlib.util
import json
import ssl
import sys
import urllib.request
from pathlib import Path

import audit_links as al
import build_rag_corpus as brc
import check_cert_expiry as cce
import check_live_content as clc
import check_stale_links as csl
import check_unique_titles as cut
import check_url_freeze as cuf
import fetch_metrics as fm
import pytest
import readability as rd
import verify_deploy as vd


class _Resp:
    def __init__(self, status: int = 200, body: bytes = b"") -> None:
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False


def _capture_urlopen(monkeypatch, module, resp: _Resp) -> list:
    seen: list = []

    def fake(req, timeout):
        seen.append((req, timeout))
        return resp

    monkeypatch.setattr(module.urllib.request, "urlopen", fake)
    return seen


# --- audit_links ------------------------------------------------------------


def test_audit_links_fetch_returns_status(monkeypatch) -> None:
    seen = _capture_urlopen(monkeypatch, al, _Resp(204))
    assert al._fetch("https://example.org/x", "HEAD") == ("https://example.org/x", 204)
    req, timeout = seen[0]
    assert isinstance(req, urllib.request.Request)
    assert req.get_method() == "HEAD"
    assert timeout == 8


def _site(tmp_path: Path) -> Path:
    public = tmp_path / "public"
    (public / "ok").mkdir(parents=True)
    (public / "ok" / "index.html").write_text("<p>ok</p>", encoding="utf-8")
    (public / "index.html").write_text(
        '<a href="/ok/">a</a><a href="/missing/">b</a><a href="https://example.org/">c</a>',
        encoding="utf-8",
    )
    return public


def test_audit_links_main_strict_fails_on_broken_internal(monkeypatch, tmp_path, capsys) -> None:
    public = _site(tmp_path)
    called: list = []
    monkeypatch.setattr(al, "_audit_external", lambda ext: called.append(ext) or [])
    monkeypatch.setattr(
        sys, "argv", ["audit_links.py", "--base-dir", str(public), "--strict-internal"]
    )
    assert al.main() == 1
    out = capsys.readouterr().out
    assert "[missing] /missing/" in out
    assert called == []  # external audit only on request


def test_audit_links_main_external_never_fails_build(monkeypatch, tmp_path) -> None:
    public = _site(tmp_path)
    called: list = []
    monkeypatch.setattr(al, "_audit_external", lambda ext: called.append(ext) or [])
    monkeypatch.setattr(
        sys, "argv", ["audit_links.py", "--base-dir", str(public), "--check-external"]
    )
    assert al.main() == 0
    assert called == [["https://example.org/"]]


# --- build_rag_corpus -------------------------------------------------------


def test_build_rag_corpus_without_yaml_has_empty_taxonomy(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)  # import yaml -> ImportError
    spec = importlib.util.spec_from_file_location("build_rag_corpus_noyaml", brc.__file__)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.yaml is None
    assert mod._load_taxonomy() == ({}, {})


def test_parse_tags_line_skips_empty_entries() -> None:
    assert brc._parse_tags_line('a, ,"",b', {}, {}) == (["a", "b"], [])


def test_post_record_without_title_is_skipped(tmp_path) -> None:
    post = tmp_path / "2026-01-02-untitled.md"
    post.write_text("---\nexcerpt: no title here\n---\nbody\n", encoding="utf-8")
    assert brc._post_record(post, {}, {}) is None


# --- check_cert_expiry ------------------------------------------------------


class _Ctx:
    def __init__(self, value) -> None:
        self.value = value
        self.closed = False

    def __enter__(self):
        return self.value

    def __exit__(self, *exc) -> bool:
        self.closed = True
        return False


def _patch_tls(monkeypatch, cert):
    calls: dict = {}

    class _Tls:
        def getpeercert(self):
            return cert

    class _Context:
        def wrap_socket(self, sock, server_hostname):
            calls["wrap"] = (sock, server_hostname)
            return _Ctx(_Tls())

    def create_connection(addr, timeout):
        calls["connect"] = (addr, timeout)
        return _Ctx("SOCK")

    monkeypatch.setattr(cce, "tls_context", lambda: _Context())
    monkeypatch.setattr(cce.socket, "create_connection", create_connection)
    return calls


def test_fetch_cert_returns_verified_peer_cert(monkeypatch) -> None:
    cert = {"notAfter": "Jan 01 00:00:00 2030 GMT"}
    calls = _patch_tls(monkeypatch, cert)
    assert cce.fetch_cert("example.org", port=8443, timeout=3.0) == cert
    assert calls["connect"] == (("example.org", 8443), 3.0)
    assert calls["wrap"] == ("SOCK", "example.org")


def test_fetch_cert_raises_when_no_certificate(monkeypatch) -> None:
    _patch_tls(monkeypatch, {})
    with pytest.raises(ssl.SSLError, match="returned no certificate"):
        cce.fetch_cert("example.org")


# --- check_live_content -----------------------------------------------------


def test_live_content_fetch_decodes_body(monkeypatch) -> None:
    seen = _capture_urlopen(monkeypatch, clc, _Resp(200, "café \xff".encode("latin-1")))
    text = clc._fetch("/rss.xml", timeout=5)
    assert text.startswith("caf")
    req, timeout = seen[0]
    assert req.full_url == clc.BASE + "/rss.xml"
    assert req.get_header("Cache-control") == "no-cache"
    assert timeout == 5


# --- check_stale_links ------------------------------------------------------


def _stale_setup(monkeypatch, tmp_path: Path, files: dict[str, str]) -> list[Path]:
    paths = []
    for name, text in files.items():
        p = tmp_path / name
        p.write_text(text, encoding="utf-8")
        paths.append(p)
    monkeypatch.setattr(csl, "ROOT", tmp_path)
    monkeypatch.setattr(csl, "load_map", lambda: {"/old/": "/new/"})
    monkeypatch.setattr(csl, "content_files", lambda: paths)
    return paths


def test_stale_links_reports_and_fails(monkeypatch, tmp_path, capsys) -> None:
    paths = _stale_setup(
        monkeypatch, tmp_path, {"a.md": "[x](/old/)\n", "clean.md": "[y](/fine/)\n"}
    )
    assert csl.main([]) == 1
    out = capsys.readouterr().out
    assert "a.md: /old/" in out
    assert "found 1 stale link(s) in 1 file(s)" in out
    assert paths[0].read_text(encoding="utf-8") == "[x](/old/)\n"  # untouched


def test_stale_links_report_is_capped_at_twenty_files(monkeypatch, tmp_path, capsys) -> None:
    _stale_setup(monkeypatch, tmp_path, {f"f{i:02}.md": "[x](/old)\n" for i in range(21)})
    assert csl.main([]) == 1
    out = capsys.readouterr().out
    assert "f19.md" in out
    assert "f20.md" not in out
    assert "found 21 stale link(s) in 21 file(s)" in out


def test_stale_links_fix_rewrites_and_passes(monkeypatch, tmp_path, capsys) -> None:
    paths = _stale_setup(monkeypatch, tmp_path, {"a.md": "[x](/old/index.html)\n"})
    assert csl.main(["--fix"]) == 0
    assert paths[0].read_text(encoding="utf-8") == "[x](/new/index.html)\n"
    assert "rewrote 1 stale link(s) in 1 file(s)" in capsys.readouterr().out


def test_stale_links_clean_tree_passes(monkeypatch, tmp_path) -> None:
    _stale_setup(monkeypatch, tmp_path, {"a.md": "nothing\n"})
    assert csl.main([]) == 0


# --- check_unique_titles / check_url_freeze ---------------------------------


def test_canonical_without_trailing_slash_is_still_self_canonical() -> None:
    html = '<link rel="canonical" href="https://sebastienrousseau.com/a">'
    assert cut._is_indexable_canonical(html, "/a/") is True
    assert cut._is_indexable_canonical(html, "/b/") is False


def test_moved_posts_ignores_non_markdown(monkeypatch) -> None:
    out = "D\t_posts/img.png\nD\t_posts/a.md\nR095\t_posts/b.md\t_posts/c.md\n"
    monkeypatch.setattr(cuf, "_git", lambda *a: out)
    assert cuf.moved_posts("origin/main") == [
        "deleted _posts/a.md",
        "renamed _posts/b.md -> _posts/c.md",
    ]


# --- fetch_metrics ----------------------------------------------------------


def test_articles_count_counts_dated_posts_only(monkeypatch, tmp_path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()
    for name in ("2026-01-01-a.md", "2025-02-03-b.md", "notes.md", "2026x01.md"):
        (posts / name).write_text("x", encoding="utf-8")
    monkeypatch.setattr(fm, "ROOT", tmp_path)
    assert fm._articles_count() == 2


def test_load_existing_ignores_corrupt_snapshot(monkeypatch, tmp_path) -> None:
    out = tmp_path / "metrics.json"
    out.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(fm, "OUT_PATH", out)
    assert fm._load_existing() == {}


# --- readability ------------------------------------------------------------


def test_readability_main_usage(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["readability.py"])
    assert rd.main() == 1
    assert "Usage:" in capsys.readouterr().out


def test_readability_main_missing_file(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["readability.py", str(tmp_path / "nope.md")])
    assert rd.main() == 1
    assert "is not a file" in capsys.readouterr().out


def test_readability_main_reports_and_fails_outside_target(monkeypatch, tmp_path, capsys) -> None:
    f = tmp_path / "post.md"
    f.write_text("The cat sat. The dog ran.\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["readability.py", str(f)])
    assert rd.main() == 1
    out = capsys.readouterr().out
    assert "File: post.md" in out
    assert "Sentences: 2" in out
    assert "Words: 6" in out
    assert "Status: FAILED" in out


def test_readability_main_passes_inside_target(monkeypatch, tmp_path, capsys) -> None:
    f = tmp_path / "post.md"
    f.write_text("x", encoding="utf-8")
    monkeypatch.setattr(rd, "analyze_text", lambda text: (65.0, 9.0, 1, 1, 1))
    monkeypatch.setattr(sys, "argv", ["readability.py", str(f)])
    assert rd.main() == 0
    assert "Status: PASSED" in capsys.readouterr().out


# --- verify_deploy ----------------------------------------------------------


def test_check_csp_reports_non_200_home(monkeypatch) -> None:
    monkeypatch.setattr(vd, "fetch", lambda url: (503, "", {}))
    assert vd.check_csp("https://example.org") == ["home page -> HTTP 503"]


def test_verify_deploy_failure_exception_becomes_problem(monkeypatch, capsys) -> None:
    monkeypatch.setattr(vd, "dataset_paths", set)
    monkeypatch.setattr(vd, "advertised_paths", lambda base: set())

    def boom(base, paths):
        raise vd.Failure("robots.txt -> HTTP 500")

    monkeypatch.setattr(vd, "check_paths", boom)
    assert vd.main(["--base", "https://example.org", "--retries", "1"]) == 1
    assert "::error::robots.txt -> HTTP 500" in capsys.readouterr().err


def test_build_rag_corpus_module_is_the_real_one() -> None:
    # Guard: the fresh no-yaml load above must not replace the shared module.
    assert sys.modules["build_rag_corpus"] is brc
    assert json.dumps(brc._parse_tags_line(None, {}, {})) == "[[], []]"


def test_silent_es_and_ed_endings_drop_a_syllable() -> None:
    assert rd.count_syllables("walked") == 1
    assert rd.count_syllables("makes") == 1
