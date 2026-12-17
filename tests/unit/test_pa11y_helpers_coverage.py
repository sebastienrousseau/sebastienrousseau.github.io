# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""pa11y cache, shard runner and flake retry: subprocess paths, offline.

pa11y-ci, Chromium and pkill are never run; every process call is a fake,
and temporary files go under ``tmp_path``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "seo_and_audit"))

import pa11y_cache as pc
import pa11y_retry_flakes as rf
import pa11y_run_shard as rs

FP = {
    "pa11y_version": "3.1.0",
    "chromium_version": "130.0.0.1",
    "config_hash": "abc",
    "wcag_standard": "WCAG2AAA",
}


# --- pa11y_cache: version probes --------------------------------------------


def test_detect_pa11y_version_reads_output(monkeypatch) -> None:
    calls: list = []

    def fake(cmd, **kw):
        calls.append(cmd)
        return SimpleNamespace(stdout=" 3.1.0\n")

    monkeypatch.setattr(pc.subprocess, "run", fake)
    assert pc.detect_pa11y_version("my-pa11y") == "3.1.0"
    assert calls == [["my-pa11y", "--version"]]


def test_detect_pa11y_version_empty_output_is_unknown(monkeypatch) -> None:
    monkeypatch.setattr(pc.subprocess, "run", lambda cmd, **kw: SimpleNamespace(stdout=""))
    assert pc.detect_pa11y_version() == "unknown"


@pytest.mark.parametrize(
    "exc", [FileNotFoundError("pa11y-ci"), subprocess.CalledProcessError(1, "pa11y-ci")]
)
def test_detect_pa11y_version_failure_is_unknown(monkeypatch, exc) -> None:
    def fake(cmd, **kw):
        raise exc

    monkeypatch.setattr(pc.subprocess, "run", fake)
    assert pc.detect_pa11y_version() == "unknown"


def _fake_binaries(monkeypatch, present: set[str]) -> None:
    real = pc.Path

    class _P(type(real())):
        def is_file(self) -> bool:
            return str(self) in present

    monkeypatch.setattr(pc, "Path", _P)


def test_detect_chromium_version_tries_candidates_in_order(monkeypatch) -> None:
    _fake_binaries(
        monkeypatch, {"/usr/bin/chromium-browser", "/usr/bin/chromium", "/usr/bin/google-chrome"}
    )
    outputs = {
        "/usr/bin/chromium-browser": subprocess.TimeoutExpired("x", 10),
        "/usr/bin/chromium": "Chromium (no version here)",
        "/usr/bin/google-chrome": "Google Chrome 131.0.6778.85 ",
    }
    tried: list = []

    def fake(cmd, **kw):
        tried.append(cmd[0])
        out = outputs[cmd[0]]
        if isinstance(out, Exception):
            raise out
        return SimpleNamespace(stdout=out)

    monkeypatch.setattr(pc.subprocess, "run", fake)
    assert pc.detect_chromium_version() == "131.0.6778.85"
    assert tried == list(outputs)


def test_detect_chromium_version_none_found_is_unknown(monkeypatch) -> None:
    _fake_binaries(monkeypatch, set())

    probed: list = []
    monkeypatch.setattr(pc.subprocess, "run", lambda cmd, **kw: probed.append(cmd))
    assert pc.detect_chromium_version() == "unknown"
    assert probed == []


# --- pa11y_cache: partition and post ----------------------------------------


def test_partition_skips_unreadable_index(tmp_path) -> None:
    public = tmp_path / "public"
    (public / "ok").mkdir(parents=True)
    (public / "ok" / "index.html").write_text("<main>ok</main>", encoding="utf-8")
    # A directory named index.html: read_text raises IsADirectoryError.
    (public / "weird" / "index.html").mkdir(parents=True)
    to_sweep, hits, skipped = pc.partition_pages(public, {"fingerprint": {}, "pages": {}}, FP)
    assert [p.relative_to(public).as_posix() for p, _ in to_sweep] == ["ok/index.html"]
    assert hits == []
    assert skipped == []


def test_cmd_post_reaffirms_hits_and_drops_stale(tmp_path, capsys) -> None:
    public = tmp_path / "public"
    for rel in ("hit", "swept"):
        (public / rel).mkdir(parents=True)
        (public / rel / "index.html").write_text(rel, encoding="utf-8")
    cache_path = tmp_path / "cache.json"
    pc.save_cache(
        cache_path,
        {
            "version": pc.CACHE_VERSION,
            "fingerprint": FP,
            "pages": {
                "gone/index.html": {"hash": "old", "status": "pass", "checked": "x"},
                "hit/index.html": {"hash": "h1", "status": "pass", "checked": "x"},
            },
        },
    )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "fingerprint": FP,
                "cache_hit_hashes": {"hit/index.html": "h1"},
                "to_sweep_hashes": {"swept/index.html": "h2"},
            }
        ),
        encoding="utf-8",
    )
    args = SimpleNamespace(
        public_dir=str(public),
        cache=str(cache_path),
        manifest=str(manifest),
        audited_reports="",
        base_url="http://127.0.0.1:8000",
    )
    assert pc.cmd_post(args) == 0
    pages = pc.load_cache(cache_path)["pages"]
    assert sorted(pages) == ["hit/index.html", "swept/index.html"]
    assert pages["hit/index.html"]["hash"] == "h1"
    assert pages["hit/index.html"]["checked"] != "x"  # re-affirmed
    assert pages["swept/index.html"]["hash"] == "h2"
    assert "-1 stale" in capsys.readouterr().out


# --- pa11y_retry_flakes -----------------------------------------------------


def test_retry_flakes_usage_on_wrong_argv(capsys) -> None:
    assert rf.main(["prog"]) == 2
    assert "usage:" in capsys.readouterr().err


def test_retry_flakes_missing_report(tmp_path) -> None:
    assert rf.main(["prog", str(tmp_path / "none.json")]) == 2


def test_load_report_decodes_first_object_of_trailing_output(tmp_path) -> None:
    p = tmp_path / "r.json"
    p.write_text('  {"results": {}}\nDone: 3 URLs\n', encoding="utf-8")
    assert rf._load_report(p) == {"results": {}}


def test_load_report_unparseable_is_none(tmp_path, capsys) -> None:
    p = tmp_path / "r.json"
    p.write_text("not json at all", encoding="utf-8")
    assert rf._load_report(p) is None
    assert "not parseable" in capsys.readouterr().err


def test_recovered_flakes_are_dropped_from_report_with_totals(monkeypatch, tmp_path) -> None:
    flake = [{"code": "?", "message": "Navigation timeout of 30000 ms exceeded"}]
    p = tmp_path / "r.json"
    p.write_text(
        json.dumps(
            {"total": 3, "passes": 1, "errors": 2, "results": {"a": flake, "b": flake, "c": []}}
        ),
        encoding="utf-8",
    )
    retried: list = []
    monkeypatch.setattr(rf, "_retry_urls", lambda urls: retried.append(urls) or 0)
    assert rf.main(["prog", str(p)]) == 0
    assert retried == [["a", "b"]]
    report = json.loads(p.read_text(encoding="utf-8"))
    assert report["results"] == {"c": []}
    assert (report["errors"], report["passes"]) == (0, 3)


def test_retry_urls_without_binary_fails(monkeypatch, capsys) -> None:
    monkeypatch.setattr(rf.shutil, "which", lambda name: None)
    assert rf._retry_urls(["http://x/"]) == 1
    assert "not on PATH" in capsys.readouterr().err


@pytest.mark.parametrize("code", [0, 2])
def test_retry_urls_runs_pa11y_on_temp_config(monkeypatch, tmp_path, code) -> None:
    monkeypatch.setattr(rf.shutil, "which", lambda name: "/bin/pa11y-ci")
    monkeypatch.setattr(rf.tempfile, "tempdir", str(tmp_path))
    seen: dict = {}

    def fake(cmd, check):
        seen["cmd"] = cmd
        seen["config"] = json.loads(Path(cmd[2]).read_text(encoding="utf-8"))
        return SimpleNamespace(returncode=code)

    monkeypatch.setattr(rf.subprocess, "run", fake)
    assert rf._retry_urls(["http://x/a", "http://x/b#dark"]) == code
    assert seen["cmd"][:2] == ["pa11y-ci", "-c"]
    cfg = seen["config"]
    assert cfg["defaults"]["wait"] == rf.RETRY_WAIT_MS
    assert cfg["urls"][0] == "http://x/a"
    assert cfg["urls"][1]["url"] == "http://x/b#dark"
    assert not Path(seen["cmd"][2]).exists()  # temp config removed
    assert list(tmp_path.iterdir()) == []


# --- pa11y_run_shard ---------------------------------------------------------


class _Proc:
    def __init__(self, returncode=0, stdout="", stderr="", hang=False) -> None:
        self.returncode = returncode
        self._out = (stdout, stderr)
        self._hang = hang
        self.pid = 4242
        self.killed = False
        self.waits: list = []

    def communicate(self, timeout=None):
        self.waits.append(timeout)
        if self._hang and timeout is not None:
            raise subprocess.TimeoutExpired("pa11y-ci", timeout)
        return self._out

    def kill(self) -> None:
        self.killed = True


def _popen(monkeypatch, proc: _Proc) -> list:
    calls: list = []

    def fake(cmd, **kw):
        calls.append((cmd, kw))
        return proc

    monkeypatch.setattr(rs.subprocess, "Popen", fake)
    return calls


def test_run_chunk_parses_report(monkeypatch, tmp_path) -> None:
    calls = _popen(monkeypatch, _Proc(2, json.dumps({"results": {"u": [1]}})))
    rc, report = rs._run_chunk(tmp_path / "c.json", 30)
    assert (rc, report) == (2, {"results": {"u": [1]}})
    cmd, kw = calls[0]
    assert cmd == ["pa11y-ci", "-c", str(tmp_path / "c.json"), "--reporter", "json"]
    assert kw["start_new_session"] is True


def test_run_chunk_empty_stdout_is_empty_report(monkeypatch, tmp_path) -> None:
    _popen(monkeypatch, _Proc(0, ""))
    assert rs._run_chunk(tmp_path / "c.json", 30) == (0, {})


def test_run_chunk_unparseable_output_never_passes(monkeypatch, tmp_path, capsys) -> None:
    _popen(monkeypatch, _Proc(0, "Segmentation fault", "boom"))
    assert rs._run_chunk(tmp_path / "c.json", 30) == (1, {})
    err = capsys.readouterr().err
    assert "Segmentation fault" in err and "boom" in err


def test_run_chunk_keeps_crash_code(monkeypatch, tmp_path) -> None:
    _popen(monkeypatch, _Proc(139, "garbage"))
    assert rs._run_chunk(tmp_path / "c.json", 30) == (139, {})


def test_run_chunk_timeout_kills_group(monkeypatch, tmp_path) -> None:
    proc = _Proc(hang=True)
    _popen(monkeypatch, proc)
    killed: list = []
    monkeypatch.setattr(rs, "_kill_group", lambda p: killed.append(p))
    assert rs._run_chunk(tmp_path / "c.json", 7) == (rs.WEDGED, {})
    assert killed == [proc]
    assert proc.waits == [7, None]


def test_kill_group_sends_sigkill_to_group(monkeypatch) -> None:
    sent: list = []
    monkeypatch.setattr(rs.os, "getpgid", lambda pid: pid + 1)
    monkeypatch.setattr(rs.os, "killpg", lambda pgid, sig: sent.append((pgid, sig)))
    proc = _Proc()
    rs._kill_group(proc)
    assert sent == [(4243, rs.signal.SIGKILL)]
    assert proc.killed is False


@pytest.mark.parametrize("exc", [ProcessLookupError, PermissionError])
def test_kill_group_falls_back_to_kill(monkeypatch, exc) -> None:
    def gone(pid):
        raise exc

    monkeypatch.setattr(rs.os, "getpgid", gone)
    proc = _Proc()
    rs._kill_group(proc)
    assert proc.killed is True


def test_kill_chrome_runs_pkill(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(rs.subprocess, "run", lambda cmd, **kw: calls.append((cmd, kw)))
    rs._kill_chrome()
    assert calls == [(["pkill", "-f", "chrome|chromium"], {"capture_output": True})]


def test_single_url_chunk_wedged_twice_is_unchecked(monkeypatch, tmp_path, capsys) -> None:
    kills: list = []
    monkeypatch.setattr(rs, "_kill_chrome", lambda: kills.append(1))
    monkeypatch.setattr(rs, "_run_chunk", lambda cfg, t: (rs.WEDGED, {}))
    results, unchecked, crashed = rs._attempt_chunk(tmp_path / "c.json", [{"url": "http://x/1"}], 5)
    assert (results, unchecked, crashed) == ({}, ["http://x/1"], False)
    assert len(kills) == 2
    assert "unchecked: http://x/1" in capsys.readouterr().out


def test_main_parses_arguments(monkeypatch, tmp_path) -> None:
    seen: list = []
    monkeypatch.setattr(rs, "run", lambda *a: seen.append(a) or 0)
    cfg, out = tmp_path / "c.json", tmp_path / "o.json"
    assert rs.main(["--config", str(cfg), "--out", str(out), "--chunk-size", "3"]) == 0
    assert seen == [(cfg, out, 3, 360, 3300)]
