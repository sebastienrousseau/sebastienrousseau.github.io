# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Moving a project site to its Worker must not publish the wrong build.

The build GitHub hands out may come from a pull request, may be older than
what is live, or may miss a page; each of those would reach the public site.
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import http.client
import http.server
import io
import json
import tarfile
import threading
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import project_sites as ps
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load(
    (ROOT / ".github/workflows/project-sites.yml").read_text(encoding="utf-8")
)
PAGE = b"<html><title>Demo</title>built</html>"
Pages = dict[str, tuple[int, dict[str, str], bytes]]


def _run(**changes: Any) -> dict[str, Any]:
    run = {
        "head_branch": "main",
        "event": "push",
        "conclusion": "success",
        "head_repository": {"id": 1},
        "repository": {"id": 1},
    }
    return {**run, **changes}


def _artifact(number: int, branch: str = "main", expired: bool = False) -> dict[str, Any]:
    source = {"id": number, "head_branch": branch, "head_sha": f"sha{number}"}
    return {"id": number * 10, "expired": expired, "workflow_run": source}


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retries wait for minutes in production, not here."""
    monkeypatch.setattr(ps.time, "sleep", lambda _seconds: None)


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Answer the GitHub API from a list of artifacts and their runs."""

    def install(artifacts: list[dict[str, Any]], runs: dict[int, dict[str, Any]]) -> None:
        def answer(path: str) -> bytes:
            if "/actions/artifacts" in path:
                return json.dumps({"artifacts": artifacts}).encode()
            if "/actions/runs/" in path:
                return json.dumps(runs[int(path.rsplit("/", 1)[1])]).encode()
            return b'{"default_branch": "main"}'

        monkeypatch.setattr(ps, "_gh", answer)

    return install


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Pages:
    """Answer web requests from a dictionary; anything else is a 404."""
    pages: Pages = {}
    monkeypatch.setattr(ps, "_fetch", lambda url: pages.get(url, (404, {}, b"")))
    return pages


def test_only_a_build_of_the_default_branch_is_used(github: Callable[..., None]) -> None:
    github(
        [_artifact(5, branch="dependabot/pip/x"), _artifact(4, expired=True), _artifact(3)],
        {3: _run()},
    )
    assert ps.find_build("demo") == {"site": "demo", "artifact": 30, "commit": "sha3"}


@pytest.mark.parametrize(
    "run",
    [
        _run(event="pull_request"),
        _run(head_repository={"id": 2}),
        _run(conclusion="failure"),
        _run(head_branch="other"),
    ],
    ids=["pull request", "fork named main", "failed run", "other branch"],
)
def test_an_untrusted_run_is_never_used(github: Callable[..., None], run: dict[str, Any]) -> None:
    github([_artifact(3)], {3: run})
    assert ps.find_build("demo") is None


@pytest.mark.parametrize("event", ["push", "release"])
def test_a_release_build_is_used(github: Callable[..., None], event: str) -> None:
    """Some projects publish their manual from a version tag, not from main."""
    github([_artifact(3, branch="v0.0.12")], {3: _run(head_branch="v0.0.12", event=event)})
    assert ps.find_build("demo") == {"site": "demo", "artifact": 30, "commit": "sha3"}


@pytest.mark.parametrize(
    "run",
    [
        _run(head_branch="v0.0.12", event="pull_request"),
        _run(head_branch="v0.0.12", event="workflow_dispatch"),
        _run(head_branch="v0.0.12", head_repository={"id": 2}),
        _run(head_branch="v0.0.12", conclusion="failure"),
        _run(head_branch="v0.0.12-rc1"),
        _run(head_branch="feat/v0.0.12"),
        _run(event="release"),
    ],
    ids=["pull request", "by hand", "fork", "failed", "candidate", "release branch", "main"],
)
def test_a_name_like_a_release_is_not_enough(
    github: Callable[..., None], run: dict[str, Any]
) -> None:
    github([_artifact(3, branch=run["head_branch"])], {3: run})
    assert ps.find_build("demo") is None


def test_plan_deploys_only_what_is_not_live(
    monkeypatch: pytest.MonkeyPatch, web: Pages, capsys: pytest.CaptureFixture[str]
) -> None:
    builds = {s: {"site": s, "artifact": 1, "commit": "new"} for s in ("fresh", "old", "same")}
    monkeypatch.setattr(ps, "find_build", builds.get)
    for site, commit in (("old", "before"), ("same", "new"), ("idle", "new")):
        web[f"{ps.BASE}/{site}/"] = (200, {ps.BUILD_HEADER: commit}, b"")
    todo = ps.plan(["fresh", "old", "same", "idle", "gone"])
    assert [(b["site"], b["first"]) for b in todo] == [("fresh", True), ("old", False)]
    assert [b["worker"] for b in todo] == ["fresh-docs", "old-docs"]
    log = capsys.readouterr().err
    assert "same: up to date" in log
    assert "idle: live, no newer build" in log
    assert "gone: NEEDS A DOCS RUN" in log


def test_worker_names_say_what_they_are_and_are_valid() -> None:
    """Cloudflare takes lowercase names only; the workflow uses the same one."""
    assert ps.worker_name("CS50x") == "cs50x-docs"
    preview = WORKFLOW["jobs"]["deploy"]["env"]["PREVIEW"]
    assert preview == "https://${{ matrix.build.worker }}.team-rousseau-account.workers.dev"


def _archive(files: dict[str, bytes]) -> bytes:
    tar_bytes, zip_bytes = io.BytesIO(), io.BytesIO()
    with tarfile.open(fileobj=tar_bytes, mode="w") as tar:
        for name, body in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    with zipfile.ZipFile(zip_bytes, "w") as outer:
        outer.writestr("artifact.tar", tar_bytes.getvalue())
    return zip_bytes.getvalue()


def test_collect_packages_the_build_and_its_two_configurations(
    monkeypatch: pytest.MonkeyPatch, web: Pages, tmp_path: Path
) -> None:
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive({"./index.html": PAGE}))
    web[f"{ps.BASE}/404/"] = (404, {}, b"<title>Not found</title>")
    dist = ps.collect("demo", 1, "abc", tmp_path)
    assert (dist / "demo/index.html").read_bytes() == PAGE
    assert b"Not found" in (dist / "404.html").read_bytes()
    preview = json.loads((tmp_path / "preview.json").read_text())
    production = json.loads((tmp_path / "production.json").read_text())
    routes = production.pop("routes")
    assert "routes" not in preview
    assert [r["pattern"] for r in routes] == [
        "sebastienrousseau.com/demo",
        "sebastienrousseau.com/demo/*",
    ]
    assert production == preview
    assert Path(preview["main"]).name == "project-site.js"
    assert preview["vars"] == {"SITE": "demo", "BUILD": "abc"}


def _source(script: bytes) -> str:
    return f"'sha256-{base64.b64encode(hashlib.sha256(script).digest()).decode()}'"


def test_collect_lists_the_scripts_each_page_may_run(
    monkeypatch: pytest.MonkeyPatch, web: Pages, tmp_path: Path
) -> None:
    """Search and menus stop working when a page's own script is left out."""
    files = {
        "index.html": b"<script>a &amp;&amp; '<b>'\r\nb</script><SCRIPT type=module>c</SCRIPT>",
        "guide/index.html": b"<script>c</script><script>c</script>",
        "data.html": b'<script type="application/json">{}</script><script src=x.js></script>'
        b"<script></script><p>text</p>",
    }
    web[f"{ps.BASE}/404/"] = (404, {}, b"<title>Not found</title>")
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive(files))
    listed = json.loads((ps.collect("demo", 1, "abc", tmp_path) / "build.json").read_text())
    assert listed["packed"] == {}
    assert listed["scripts"] == {
        "/demo/index.html": sorted([_source(b"a &amp;&amp; '<b>'\nb"), _source(b"c")]),
        "/demo/guide/index.html": [_source(b"c")],
    }


def test_a_file_over_the_limit_is_published_compressed(
    monkeypatch: pytest.MonkeyPatch, web: Pages, tmp_path: Path
) -> None:
    """Pumkin Raid's 45 MiB WebAssembly file made its whole deploy fail."""
    big = b"wasm" * 100
    monkeypatch.setattr(ps, "FILE_LIMIT", 300)
    web[f"{ps.BASE}/404/"] = (404, {}, b"<title>Not found</title>")
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive({"index.html": PAGE, "a/b.wasm": big}))
    dist = ps.collect("demo", 1, "abc", tmp_path)
    facts = json.loads((dist / "build.json").read_text())
    assert facts["packed"] == {"/demo/a/b.wasm": "application/wasm"}
    assert facts["scripts"] == {"/demo/index.html": ["'wasm-unsafe-eval'"]}
    assert not (dist / "demo/a/b.wasm").exists()
    assert gzip.decompress((dist / "packed/demo/a/b.wasm.gz").read_bytes()) == big
    web["https://x/demo/"] = (200, {}, PAGE)
    assert ps.check(dist, "demo", "https://x", True) == ["/demo/a/b.wasm answered 404"]
    web["https://x/demo/a/b.wasm"] = (200, {}, b"other")
    assert ps.check(dist, "demo", "https://x", True) == ["/demo/a/b.wasm has other content"]
    web["https://x/demo/a/b.wasm"] = (200, {}, big)
    assert ps.check(dist, "demo", "https://x", True) == []


def test_a_new_address_gets_time_to_reach_every_location(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The first 93 previews answered 404 here and there, so no site moved."""
    (tmp_path / "demo").mkdir()
    for name in ("index.html", "a.html", "gone.html"):
        (tmp_path / "demo" / name).write_bytes(PAGE)
    waits: list[float] = []
    asked: list[str] = []

    def fetch(url: str) -> tuple[int, dict[str, str], bytes]:
        asked.append(url.rsplit("/", 1)[1])
        missing = url.endswith("gone.html") or (url.endswith("a.html") and len(waits) < 2)
        return (404, {}, b"") if missing else (200, {}, PAGE)

    monkeypatch.setattr(ps, "_fetch", fetch)
    monkeypatch.setattr(ps.time, "sleep", waits.append)
    assert ps.check(tmp_path, "demo", "https://x", True) == ["/demo/gone.html answered 404"]
    assert waits == list(ps.RETRY_WAITS)
    assert asked.count("") == 1, "a file that matched is not asked for again"
    assert asked.count("a.html") == 3
    assert "3 files checked at https://x, 1 problem(s)" in capsys.readouterr().out


@pytest.mark.parametrize(
    "error", [TimeoutError("timed out"), http.client.IncompleteRead(b"")], ids=["timeout", "cut"]
)
def test_a_dropped_connection_is_tried_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, error: Exception
) -> None:
    """One slow answer among the 835 of nalufx failed its whole check."""
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo/index.html").write_bytes(PAGE)
    answers: list[Exception | tuple[int, dict[str, str], bytes]] = [error, (200, {}, PAGE)]

    def fetch(_url: str) -> tuple[int, dict[str, str], bytes]:
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(ps, "_fetch", fetch)
    assert ps.check(tmp_path, "demo", "https://x", True) == []
    answers[:] = [error]
    assert ps.check(tmp_path, "demo", "https://x", True)[0].startswith("/demo/ did not answer: ")


def test_a_file_too_large_even_compressed_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ps, "FILE_LIMIT", 5)
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo/x.bin").write_bytes(b"0123456789")
    with pytest.raises(ValueError, match=r"/demo/x\.bin is too large"):
        ps._pack(tmp_path, "demo")


def test_only_a_build_with_webassembly_may_run_it(tmp_path: Path) -> None:
    (tmp_path / "game").mkdir()
    (tmp_path / "game/index.html").write_text("<p>play</p>")
    assert ps._scripts(tmp_path, "game") == {}
    (tmp_path / "game/app.wasm").write_bytes(b"")
    assert ps._scripts(tmp_path, "game") == {"/game/index.html": ["'wasm-unsafe-eval'"]}


def test_collect_refuses_a_build_without_a_home_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive({"a.html": PAGE}))
    with pytest.raises(ValueError, match=r"no index\.html"):
        ps.collect("demo", 1, "abc", tmp_path)


def test_collect_refuses_a_file_outside_the_site(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive({"../../evil.html": PAGE}))
    with pytest.raises(tarfile.OutsideDestinationError):
        ps.collect("demo", 1, "abc", tmp_path)


@pytest.mark.usefixtures("web")
def test_collect_needs_the_not_found_page(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ps, "_gh", lambda _path: _archive({"index.html": PAGE}))
    with pytest.raises(ValueError, match="404/ answered 404 without its page"):
        ps.collect("demo", 1, "abc", tmp_path)


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    files = {"index.html": PAGE, "a b.html": PAGE, "guide/index.html": PAGE, "app.js": b"js"}
    for name, body in files.items():
        file = tmp_path / "dist/demo" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
    return tmp_path / "dist"


def test_check_compares_every_file(dist: Path, web: Pages) -> None:
    for path, body in (("", PAGE), ("a%20b.html", PAGE), ("guide/", PAGE), ("app.js", b"js")):
        web[f"{ps.BASE}/demo/{path}"] = (200, {}, body)
    assert ps.check(dist, "demo", ps.BASE, exact=True) == []

    # A page's markup may be rewritten at the edge; its title may not change.
    web[f"{ps.BASE}/demo/"] = (200, {}, PAGE + b"<!-- added -->")
    web[f"{ps.BASE}/demo/guide/"] = (200, {}, b"<title>Other</title>")
    web[f"{ps.BASE}/demo/app.js"] = (200, {}, b"changed")
    del web[f"{ps.BASE}/demo/a%20b.html"]
    assert ps.check(dist, "demo", ps.BASE, exact=False) == [
        "/demo/a%20b.html answered 404",
        "/demo/guide/ has another title",
    ]
    assert "/demo/app.js has other content" in ps.check(dist, "demo", ps.BASE, exact=True)


def test_main_runs_each_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sites = tmp_path / "sites.json"
    sites.write_text('{"sites": ["demo"]}', encoding="utf-8")
    monkeypatch.setattr(ps, "SITES", sites)
    monkeypatch.setattr(ps, "plan", lambda names: [{"site": n} for n in names])
    assert ps.main(["plan"]) == 0
    assert json.loads(capsys.readouterr().out) == [{"site": "demo"}]

    monkeypatch.setattr(ps, "collect", lambda *_args: tmp_path / "dist")
    target = ["--site", "demo", "--out", str(tmp_path)]
    assert ps.main(["collect", "--artifact", "1", "--commit", "abc", *target]) == 0
    for problems, code in (([], 0), (["/demo/ answered 404"], 1)):
        monkeypatch.setattr(ps, "check", lambda *_args, found=problems: found)
        assert ps.main(["check", *target]) == code


def test_the_github_command_line_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    class Done:
        stdout = b"{}"

    monkeypatch.setattr(ps.subprocess, "run", lambda cmd, **_kw: calls.append(cmd) or Done())
    assert ps._gh("repos/x") == b"{}"
    assert calls == [["gh", "api", "repos/x"]]


@pytest.fixture
def server() -> Iterator[tuple[str, list[str]]]:
    """A site that moves /moved and rate-limits the first request to /busy.

    Yields its address and the list of user agents that asked."""
    limited = iter([True, False])
    agents: list[str] = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            agents.append(self.headers["User-Agent"])
            status = 301 if self.path == "/moved" else 200
            if self.path == "/busy" and next(limited, False):
                status = 429
            self.send_response(status)
            self.send_header("Location", "/")
            self.send_header("X-Kind", "demo")
            self.end_headers()
            self.wfile.write(str(status).encode())

        def log_message(self, *_args: object) -> None:
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}", agents
    httpd.shutdown()
    httpd.server_close()


def test_fetch_reports_a_redirect_and_waits_out_a_rate_limit(
    server: tuple[str, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    base, agents = server
    waits: list[int] = []
    monkeypatch.setattr(ps.time, "sleep", waits.append)
    status, headers, body = ps._fetch(f"{base}/")
    assert (status, body, headers["x-kind"], agents) == (200, b"200", "demo", [ps._UA])
    assert ps._fetch(f"{base}/moved")[0] == 301
    assert waits == []
    assert ps._fetch(f"{base}/busy")[0] == 200
    assert waits == [10]


def test_the_list_names_each_project_once() -> None:
    sites = json.loads((ROOT / "workers/project-sites.json").read_text(encoding="utf-8"))["sites"]
    assert sites == sorted(set(sites))


def test_a_pull_request_never_deploys() -> None:
    """Pull requests package the sites; only main sees the Cloudflare token."""
    jobs = WORKFLOW["jobs"]
    assert jobs["deploy"]["if"].startswith("github.ref == 'refs/heads/main'")
    assert "secrets." not in json.dumps({k: v for k, v in jobs.items() if k != "deploy"})


def test_a_route_is_added_only_after_both_comparisons() -> None:
    steps = [s.get("name", "") for s in WORKFLOW["jobs"]["deploy"]["steps"]]
    order = [
        "Compare the build with the live GitHub Pages site",
        "Deploy without a route",
        "Compare the build with the preview",
        "Deploy with the project's routes",
        "Compare the build with the live site",
        "Give the address back to GitHub Pages",
    ]
    assert [s for s in steps if s in order] == order
