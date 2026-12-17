# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""fix_escaped_ssg_html: the inline-HTML5 repair around <pre>/<code> zones,
an escaped enrich marker inside a code sample, and the main() walk."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import fix_escaped_ssg_html as esc


def test_inline_html5_repaired_outside_code_zones_only() -> None:
    body = (
        "<p>On &lt;time datetime=&quot;2026-01-01&quot;&gt;1 Jan&lt;/time&gt; "
        "use &lt;code&gt;x&lt;/code&gt;.</p>"
        "<pre>&lt;time&gt;kept&lt;/time&gt;</pre>"
        "<p>&lt;details&gt;&lt;summary&gt;More&lt;/summary&gt;&lt;/details&gt;</p>"
    )
    out = esc._unescape_inline_html5(body)
    assert '<time datetime="2026-01-01">1 Jan</time>' in out
    assert "<code>x</code>" in out
    # The escaped sample inside <pre> is content and stays escaped.
    assert "<pre>&lt;time&gt;kept&lt;/time&gt;</pre>" in out
    assert "<details><summary>More</summary></details>" in out


def test_marker_inside_code_zone_is_left_escaped() -> None:
    sample = "<code>&lt;div lang=&quot;en&quot;&gt;quoted&lt;/div&gt;</code>"
    live = "&lt;div lang=&quot;fr&quot;&gt;Bonjour&lt;/div&gt;"
    out = esc._repair_body(sample + "<p>x</p>" + live)
    assert sample in out
    assert out.endswith('<div lang="fr">Bonjour</div>')


def test_main_without_public_is_a_noop(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(esc, "PUBLIC", tmp_path / "missing")
    assert esc.main() == 0
    assert "public/ missing" in capsys.readouterr().out


def test_main_repairs_only_broken_pages(tmp_path: Path, monkeypatch, capsys) -> None:
    broken = tmp_path / "a" / "index.html"
    broken.parent.mkdir()
    broken.write_text(
        '<html><head><title>T</title>&lt;meta name="author" content="A"&gt;</head>'
        "<body><p>ok</p></body></html>",
        encoding="utf-8",
    )
    clean_text = "<html><head><title>T</title></head><body><p>ok</p></body></html>"
    clean = tmp_path / "b.html"
    clean.write_text(clean_text, encoding="utf-8")
    monkeypatch.setattr(esc, "PUBLIC", tmp_path)

    assert esc.main() == 0
    assert "repaired 1 page(s)" in capsys.readouterr().out
    assert '<meta name="author" content="A">' in broken.read_text(encoding="utf-8")
    assert clean.read_text(encoding="utf-8") == clean_text
