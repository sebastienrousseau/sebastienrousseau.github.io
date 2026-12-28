# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Offline tests for scripts/seo_and_audit/check_live_content.py."""

from __future__ import annotations

import datetime as dt
import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "check_live_content", ROOT / "scripts" / "seo_and_audit" / "check_live_content.py"
)
assert _SPEC is not None and _SPEC.loader is not None
clc = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(clc)

TODAY = dt.date(2026, 11, 1)


def test_hub_current_passes_quoted_and_minified() -> None:
    assert clc.check_hub('<section id="mcp-faq"></section>') == []
    assert clc.check_hub("<section id=mcp-faq></section>") == []


def test_hub_stale_is_caught() -> None:
    stale = '<a href="https://github.com/x/blob/main/project-docs/sigstore.md">' + "<section>" * 21
    errors = clc.check_hub(stale)
    assert any("mcp-faq" in e for e in errors)
    assert any("project-docs" in e for e in errors)
    assert any("21 <section>" in e for e in errors)


def test_stylesheet_urls_same_origin_only() -> None:
    html = (
        '<link rel="stylesheet" href="/_csp/a.css">'
        "<link rel=stylesheet href=/_csp/b.css>"
        '<link rel="stylesheet" href="https://fonts.googleapis.com/x.css">'
        '<link rel="preload" href="/f.woff2">'
    )
    assert clc.stylesheet_urls(html) == ["/_csp/a.css", "/_csp/b.css"]


def test_design_system_detection() -> None:
    assert (
        clc.check_design_system("@layer legacy{} :root{--fs-display:0;--fs-prose:0;--measure:0}")
        == []
    )
    assert len(clc.check_design_system(".a{}")) == 4


def test_stamp_age() -> None:
    fresh = (
        '<span class="proof-updated">Updated <time datetime="2026-10-30">30 Oct 2026</time>.</span>'
    )
    stale = "<span class=proof-updated>Updated <time datetime=2026-09-15>15 Sep 2026</time></span>"
    assert clc.check_stamp(fresh, TODAY) == []
    assert "47 days old" in clc.check_stamp(stale, TODAY)[0]
    assert clc.check_stamp("<p>none</p>", TODAY)


def test_freshness() -> None:
    rss = "<rss><item><link>https://sebastienrousseau.com/2026-10-28-fca/</link></item></rss>"
    newest = clc.newest_feed_link(rss)
    assert newest == "/2026-10-28-fca"
    home = '<a href="/2026-10-28-fca/index.html">'
    assert clc.check_freshness(newest, home, home, ["/2026-10-28-fca"]) == []
    errs = clc.check_freshness(newest, home, '<a href="/2026-10-24-old/">', ["/2026-10-28-fca"])
    assert errs == ["/articles/: newest article /2026-10-28-fca not listed (stale page?)"]


def test_freshness_homepage_lists_what_the_generator_picks() -> None:
    # The homepage shows the three newest pillar articles, so an off-pillar
    # newest article (26 Nov 2026, celestial holography) is only on /articles/.
    newest = "/2026-11-26-research"
    articles = '<a href="/2026-11-26-research/">'
    home = '<a href="/2026-11-25-shor/"><a href="/2026-11-24-agents/">'
    picks = ["/2026-11-25-shor", "/2026-11-24-agents"]
    assert clc.check_freshness(newest, home, articles, picks) == []
    errs = clc.check_freshness(newest, '<a href="/2026-11-24-agents/">', articles, picks)
    assert errs == ["/: homepage article /2026-11-25-shor not listed (stale page?)"]
    assert clc.check_freshness(newest, home, articles, []) == ["/: no homepage articles expected"]


def test_homepage_paths_come_from_the_generator(monkeypatch) -> None:
    fm = {"title": "t"}
    rows = [("2026-11-25-shor", 2026, 11, 25, fm), ("2026-11-24-agents", 2026, 11, 24, fm)]
    gen = type("Gen", (), {"_collect_top_six": staticmethod(lambda: rows)})
    monkeypatch.setattr(clc, "_load_generator", lambda: gen)
    assert clc.homepage_paths() == ["/2026-11-25-shor", "/2026-11-24-agents"]


def test_load_generator_reads_the_real_module() -> None:
    assert callable(clc._load_generator()._collect_top_six)


def test_feed_language_flags_translations() -> None:
    english = "<item><link>https://sebastienrousseau.com/2026-10-28-fca</link></item>"
    assert clc.check_feed_language(english) == []
    mixed = (
        "<item><link>https://sebastienrousseau.com/ta/2026-10-28-x/index.html</link></item>"
        + english
        + "<item><link>https://sebastienrousseau.com/fr/2026-10-28-y/</link></item>"
    )
    assert clc.check_feed_language(mixed) == [
        "rss.xml: 2 non-English item(s), first /ta/2026-10-28-x/index.html"
    ]
    # An English article whose slug does not start with a date is English.
    whitepaper = "<item><link>https://sebastienrousseau.com/2026-banking-whitepaper</link></item>"
    assert clc.check_feed_language(whitepaper + english) == []
    regional = "<item><link>https://sebastienrousseau.com/pt-br/x/</link></item>"
    assert clc.check_feed_language(regional) == ["rss.xml: 1 non-English item(s), first /pt-br/x/"]
    # The channel <link> is not an item.
    channel = "<channel><link>https://sebastienrousseau.com</link>" + english
    assert clc.check_feed_language(channel) == []


def test_run_wires_every_check() -> None:
    pages = {
        "/": '<link rel="stylesheet" href="/_csp/s.css">'
        '<span class="proof-updated">Updated <time datetime="2026-10-30">x</time></span>'
        '<a href="/2026-10-28-fca/">',
        "/iso20022-mcp/": '<section id="mcp-faq"></section>',
        "/articles/": '<a href="/2026-10-28-fca/">',
        "/rss.xml": "<item><link>https://sebastienrousseau.com/2026-10-28-fca/</link></item>",
        "/_csp/s.css": "@layer legacy{} --fs-display --fs-prose --measure",
    }
    assert clc.run(fetch=pages.__getitem__, today=TODAY, home=["/2026-10-28-fca"]) == []


def test_main_exit_code_and_edges(monkeypatch) -> None:
    assert clc.newest_feed_link("<rss></rss>") is None
    assert clc.newest_feed_link("<rss><item><title>x</title></item></rss>") is None
    assert clc.check_freshness(None, "", "", ["/x"]) == ["rss.xml: no first item"]
    monkeypatch.setattr(clc, "run", lambda: [])
    assert clc.main([]) == 0
    monkeypatch.setattr(clc, "run", lambda: ["boom"])
    assert clc.main([]) == 1


def _mid_deploy_pages() -> dict[str, str]:
    """The live site before a merge that adds /2026-12-28-pq/ has deployed."""
    live = "".join(f'<a href="/2026-12-2{n}-old/">' for n in (4, 7))
    return {
        "/": '<link rel="stylesheet" href="/_csp/s.css">'
        f'<span class="proof-updated"><time datetime="{TODAY}">x</time></span>{live}',
        "/iso20022-mcp/": '<section id="mcp-faq"></section>',
        "/articles/": live,
        "/rss.xml": "<item><link>https://sebastienrousseau.com/2026-12-27-old/</link></item>",
        "/_csp/s.css": "@layer legacy{} --fs-display --fs-prose --measure",
    }


def test_run_waits_for_a_deploy_in_flight_but_not_for_a_stale_site() -> None:
    """Regression for #630: the 15:18 probe on 2026-12-28 ran mid-deploy."""
    pages = _mid_deploy_pages()
    picks = ["/2026-12-28-pq", "/2026-12-27-old", "/2026-12-24-old"]

    def errors(in_flight: bool) -> list[str]:
        return clc.run(pages.__getitem__, TODAY, picks, in_flight=lambda: in_flight)

    missing = "/: homepage article /2026-12-28-pq not listed (stale page?)"
    assert errors(in_flight=True) == []
    assert errors(in_flight=False) == [missing]
    # An article the live index already lists must be on the homepage regardless.
    pages["/articles/"] += '<a href="/2026-12-28-pq/">'
    assert errors(in_flight=True) == [missing]


def test_deploy_in_flight_reads_the_run_for_head(monkeypatch) -> None:
    calls: list[list[str]] = []

    def answer(reply: str):
        def run(cmd, **_kwargs):
            calls.append(cmd)
            out = "abc123\n" if cmd[0] == "git" else reply
            return subprocess.CompletedProcess(cmd, 0, stdout=out)

        return run

    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setattr(clc.subprocess, "run", answer('{"workflow_runs":[{"status":"queued"}]}'))
    assert clc.deploy_in_flight() is True
    assert calls[1][2].startswith("repos/o/r/actions/workflows/ci.yml/runs?")
    assert "head_sha=abc123" in calls[1][2]
    done = '{"workflow_runs":[{"status":"completed"}]}'
    # An unreadable answer keeps the check strict.
    for reply in (done, '{"workflow_runs":[]}', "not json", "{}"):
        monkeypatch.setattr(clc.subprocess, "run", answer(reply))
        assert clc.deploy_in_flight() is False

    def no_gh(cmd, **_kwargs):
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(clc.subprocess, "run", no_gh)
    assert clc.deploy_in_flight() is False
