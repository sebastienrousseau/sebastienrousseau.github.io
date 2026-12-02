#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Fail when a certificate the public is served expires soon, or has.

On 2026-12-02 the apex served GitHub Pages' certificate, which had expired
on 2026-11-07: its renewal failed while Cloudflare terminated TLS, and no
check looked at the certificate readers actually receive. This one does,
for each host it is given, with full chain and hostname verification.

Usage:
    check_cert_expiry.py                      # sebastienrousseau.com, www
    check_cert_expiry.py --min-days 21 example.com

Exit 0 when every host serves a valid certificate with more than
``--min-days`` left, 1 otherwise. Each host gets one line of output.
"""

from __future__ import annotations

import argparse
import datetime as dt
import socket
import ssl
import sys
from collections.abc import Callable

HOSTS = ("sebastienrousseau.com", "www.sebastienrousseau.com")
MIN_DAYS = 21
_FORMAT = "%b %d %H:%M:%S %Y %Z"


def not_after(cert: dict) -> dt.datetime:
    """The certificate's expiry as an aware UTC datetime."""
    return dt.datetime.strptime(cert["notAfter"], _FORMAT).replace(tzinfo=dt.UTC)


def tls_context() -> ssl.SSLContext:
    """Browser-equivalent verification: full chain, hostname, TLS 1.2 or later."""
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def fetch_cert(host: str, port: int = 443, timeout: float = 10.0) -> dict:
    """The verified peer certificate ``host`` serves; raises on any TLS error."""
    ctx = tls_context()
    with (
        socket.create_connection((host, port), timeout=timeout) as sock,
        ctx.wrap_socket(sock, server_hostname=host) as tls,
    ):
        cert = tls.getpeercert()
    if not cert:
        raise ssl.SSLError(f"{host} returned no certificate")
    return cert


def check_host(
    host: str,
    min_days: int,
    now: dt.datetime,
    fetch: Callable[[str], dict] = fetch_cert,
) -> str | None:
    """None when ``host`` is fine, else a one-line problem."""
    try:
        cert = fetch(host)
    except (OSError, ssl.SSLError) as exc:
        return f"{host}: TLS handshake failed: {exc}"
    left = not_after(cert) - now
    if left.days < min_days:
        return f"{host}: certificate expires {cert['notAfter']} ({left.days} days left, minimum {min_days})"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("hosts", nargs="*", default=list(HOSTS))
    parser.add_argument("--min-days", type=int, default=MIN_DAYS)
    args = parser.parse_args(argv)
    now = dt.datetime.now(dt.UTC)
    failed = 0
    for host in args.hosts:
        problem = check_host(host, args.min_days, now)
        if problem:
            print(f"::error::{problem}")
            failed += 1
        else:
            print(f"{host}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
