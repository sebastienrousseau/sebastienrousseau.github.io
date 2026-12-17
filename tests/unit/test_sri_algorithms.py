# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

import base64
import hashlib
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "sri_validation", Path(__file__).resolve().parents[1] / "validation/test_sri_integrity.py"
)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def token(algorithm, data):
    value = base64.b64encode(hashlib.new(algorithm, data).digest()).decode()
    return f"{algorithm}-{value}"


def test_accepts_any_matching_token_of_strongest_algorithm(tmp_path):
    (tmp_path / "a.js").write_bytes(b"hello")
    (tmp_path / "index.html").write_text(
        f'<script src="/a.js?rev=1" integrity="{token("sha384", b"bad")} '
        f'{token("sha384", b"hello")}"></script>'
    )
    assert module.find_sri_mismatches(tmp_path) == []


def test_rejects_stale_strongest_token_even_if_weaker_matches(tmp_path):
    (tmp_path / "a.css").write_bytes(b"hello")
    (tmp_path / "index.html").write_text(
        f'<link href="/a.css" integrity="{token("sha256", b"hello")} {token("sha512", b"stale")}">'
    )
    assert len(module.find_sri_mismatches(tmp_path)) == 1
