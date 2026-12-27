# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The post-deploy probe must not trip the site's own rate limit.

`main` went red twice on 2026-12-27 (workers runs 52154045339 and
52166456037) with nothing but HTTP 429: the probe asked for about 125 pages
in 17 seconds, was refused after about 40, waited 20 seconds and asked for
all of them again. These tests drive the probe against a limiter on a fake
clock, and pin that a page which stays refused still fails.
"""

from __future__ import annotations

import io
import sys
import urllib.error
from email.message import Message
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "seo_and_audit"))

import verify_deploy as vd

BASE = "https://example.com"
LATENCY = 0.13
WINDOW = 10.0


class _Resp(io.BytesIO):
    status = 200
    headers = Message()


class Limiter:
    """`limit` requests per 10 seconds, then every request refused for 10."""

    def __init__(self, limit: int, retry_after: str | None = "10") -> None:
        self.limit = limit
        self.retry_after = retry_after
        self.now = 0.0
        self.blocked_until = 0.0
        self.served: list[float] = []
        self.refused = 0

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def urlopen(self, req, timeout):
        self.now += LATENCY
        self.served = [t for t in self.served if t > self.now - WINDOW]
        if self.now >= self.blocked_until and len(self.served) >= self.limit:
            self.blocked_until = self.now + WINDOW
        if self.now < self.blocked_until:
            self.refused += 1
            headers = Message()
            if self.retry_after is not None:
                headers["Retry-After"] = self.retry_after
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", headers, None)
        self.served.append(self.now)
        return _Resp(b"ok")


def _probe(monkeypatch, limiter: Limiter, pages: int = 125) -> list[str]:
    monkeypatch.setattr(vd.urllib.request, "urlopen", limiter.urlopen)
    monkeypatch.setattr(vd.time, "sleep", limiter.sleep)
    return vd.check_paths(BASE, {f"{BASE}/{n}" for n in range(pages)})


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    if hasattr(vd, "_patience"):
        monkeypatch.setattr(vd._patience, "left", vd.RATE_LIMIT_BUDGET)


def test_the_observed_limit_is_not_tripped(monkeypatch):
    """About 40 requests got through in CI; the pace stays under that."""
    limiter = Limiter(limit=40)
    assert _probe(monkeypatch, limiter) == []
    assert limiter.refused == 0


@pytest.mark.parametrize("retry_after", ["10", None, "Sun, 27 Dec 2026 20:49:32 GMT", "0"])
def test_a_refused_page_is_asked_for_again(monkeypatch, retry_after):
    """A stricter limit slows the probe down; it does not fail the deploy."""
    limiter = Limiter(limit=20, retry_after=retry_after)
    assert _probe(monkeypatch, limiter) == []
    assert limiter.refused > 0


def test_a_page_that_stays_refused_still_fails(monkeypatch):
    """Patience is bounded: the job must end, and must end red."""
    limiter = Limiter(limit=0)
    problems = _probe(monkeypatch, limiter, pages=5)
    assert problems == [f"{BASE}/{n} -> HTTP 429" for n in range(5)]
    assert limiter.now <= vd.RATE_LIMIT_BUDGET + 5


def test_a_long_retry_after_is_capped(monkeypatch):
    """One header must not hold the job for an hour."""
    limiter = Limiter(limit=0, retry_after="3600")
    assert _probe(monkeypatch, limiter, pages=1) == [f"{BASE}/0 -> HTTP 429"]
    assert limiter.now <= vd.RATE_LIMIT_BUDGET + 5


def test_a_missing_page_is_not_waited_for(monkeypatch):
    """Only a refusal is retried here; a 404 is an answer."""
    calls = []

    def not_found(req, timeout):
        calls.append(req.full_url)
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", Message(), None)

    monkeypatch.setattr(vd.urllib.request, "urlopen", not_found)
    assert vd.check_paths(BASE, {f"{BASE}/gone"}) == [f"{BASE}/gone -> HTTP 404"]
    assert len(calls) == 1
