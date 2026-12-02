# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Offline tests for scripts/seo_and_audit/check_cert_expiry.py."""

from __future__ import annotations

import datetime as dt
import importlib.util
import ssl
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "check_cert_expiry", ROOT / "scripts" / "seo_and_audit" / "check_cert_expiry.py"
)
assert _SPEC is not None and _SPEC.loader is not None
cce = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cce)

NOW = dt.datetime(2026, 12, 2, 15, 48, tzinfo=dt.UTC)


def _cert(not_after: str):
    return lambda _host: {"notAfter": not_after}


def test_not_after_parses_openssl_format() -> None:
    assert cce.not_after({"notAfter": "Nov  7 23:45:30 2026 GMT"}) == dt.datetime(
        2026, 11, 7, 23, 45, 30, tzinfo=dt.UTC
    )


def test_expired_certificate_fails() -> None:
    # The certificate the apex served on 2026-12-02.
    problem = cce.check_host("sebastienrousseau.com", 21, NOW, _cert("Nov  7 23:45:30 2026 GMT"))
    assert problem is not None
    assert "-25 days left" in problem


def test_certificate_inside_the_window_fails() -> None:
    problem = cce.check_host("a.example", 21, NOW, _cert("Dec 20 00:00:00 2026 GMT"))
    assert problem is not None
    assert "17 days left" in problem


def test_certificate_outside_the_window_passes() -> None:
    assert cce.check_host("a.example", 21, NOW, _cert("Jan 24 10:07:44 2027 GMT")) is None


def test_handshake_failure_is_reported() -> None:
    def bad(_host: str) -> dict:
        raise ssl.SSLCertVerificationError("certificate has expired")

    problem = cce.check_host("a.example", 21, NOW, bad)
    assert problem is not None
    assert "TLS handshake failed" in problem


def test_main_exit_codes(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        cce, "fetch_cert", lambda host, **_: {"notAfter": "Jan 24 10:07:44 2027 GMT"}
    )
    monkeypatch.setattr(cce, "check_host", lambda h, m, n, fetch=cce.fetch_cert: None)
    assert cce.main(["a.example"]) == 0
    monkeypatch.setattr(cce, "check_host", lambda h, m, n, fetch=cce.fetch_cert: f"{h}: bad")
    assert cce.main(["a.example", "b.example"]) == 1
    out = capsys.readouterr().out
    assert out.count("::error::") == 2


def test_tls_context_refuses_tls_1_0_and_1_1() -> None:
    # CodeQL py/insecure-protocol: the default context still allowed TLS 1.0
    # and 1.1. The check must see the certificate a modern browser gets.
    ctx = cce.tls_context()
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.check_hostname
