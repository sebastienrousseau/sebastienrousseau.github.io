# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""strip_em_dashes: each dash becomes the punctuation its role calls for.

The house style forbids the em dash, so this file writes it as ``E``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "editorial"))

import strip_em_dashes as sed

E = "\u2014"
# The entity forms, assembled so this file holds none of them.
NAMED, DECIMAL, HEX = ("&" + name + ";" for name in ("mdash", "#8212", "#x2014"))


def fix(text: str, lang: str = "", code: bool = False) -> str:
    return sed.replace_dashes(text.replace("~", E), lang, code)


# -- prose ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "want"),
    [
        (
            "The rule ~ in force since 2025 ~ covers banks.",
            "The rule, in force since 2025, covers banks.",
        ),
        (
            "The rule ~ which, in 2025, took effect ~ covers banks.",
            "The rule (which, in 2025, took effect) covers banks.",
        ),
        ("Nothing explains it ~ no manual action.", "Nothing explains it: no manual action."),
        ("Note: this is it ~ really.", "Note: this is it, really."),
        ("One aside ~ here ~ and another ~ there.", "One aside, here, and another: there."),
        ("A list ~ a, b ~, and more.", "A list (a, b), and more."),
        ("Ends with a dash ~", "Ends with a dash"),
        ("Before a mark ~, then on.", "Before a mark, then on."),
        ("Pair ~ aside ~. Done.", "Pair, aside. Done."),
        ("World Bank ~ (2018).", "World Bank (2018)."),
        ("Twice ~~ said.", "Twice: said."),
        (f"Entity {NAMED} form.", "Entity: form."),
    ],
)
def test_prose_dashes(text: str, want: str) -> None:
    assert fix(text) == want


def test_an_aside_stops_at_a_sentence_end_or_a_long_stretch() -> None:
    assert fix("A ~ b. C ~ d.") == "A: b. C: d."
    assert fix(f"A ~ {'x' * 201} ~ c") == f"A: {'x' * 201}: c"


def test_a_joining_word_takes_a_comma() -> None:
    assert fix("error recovery ~ which discards it.") == "error recovery, which discards it."
    assert fix("and more ~ plus buttons") == "and more, plus buttons"
    assert fix("Une chose ~ et une autre.", "fr") == "Une chose, et une autre."
    assert fix("Eine Sache ~ und mehr.", "de") == "Eine Sache, und mehr."
    assert fix("Una cosa ~ y otra.", "es") == "Una cosa, y otra."
    assert fix("It ends ~ 42 more.") == "It ends: 42 more."


def test_an_aside_runs_across_a_wrapped_line() -> None:
    text = "All six demos ~ the modal, the drawer, and all four\n  cards ~ did nothing."
    assert fix(text) == "All six demos (the modal, the drawer, and all four\n  cards) did nothing."


@pytest.mark.parametrize(
    ("gap", "second"),
    [
        ("\n\n", ":"),
        ("\n- item ", ":"),
        ("\n# Heading ", ":"),
        ("\n| cell ", ":"),
        ("\nkey: value ", ","),  # an unquoted YAML value takes a comma
        ('\n"quoted" ', ":"),
        ("\n1. item ", ":"),
    ],
)
def test_an_aside_stops_at_a_break(gap: str, second: str) -> None:
    assert fix(f"a ~ b{gap}c ~ d") == f"a: b{gap}c{second} d"


def test_a_fenced_block_keeps_asides_on_one_line_without_brackets() -> None:
    text = "```mermaid\nA ~ one, two ~ end\nB --> C[x ~ y]\nD[p ~ q]\n```\nAfter ~ a, b ~ c."
    want = "```mermaid\nA, one, two, end\nB --> C[x: y]\nD[p: q]\n```\nAfter (a, b) c."
    assert fix(text) == want


def test_in_code_only_a_comment_continues_an_aside() -> None:
    assert fix("# one ~ here\n# goes on ~ then.", code=True) == "# one, here\n# goes on, then."
    assert fix("# a ~ b\nx = 1  # c ~ d", code=True) == "# a: b\nx = 1  # c: d"
    assert fix("// a ~ b\n//\n// c ~ d", code=True) == "// a: b\n//\n// c: d"


def test_a_data_key_is_not_the_sentence_colon() -> None:
    assert fix('title: "A ~ B"') == 'title: "A: B"'
    assert fix('"a": "x ~ y", "b": "p ~ q"') == '"a": "x: y", "b": "p: q"'


def test_an_unquoted_yaml_value_gets_a_comma() -> None:
    assert fix("banner_alt: city ~ dusk") == "banner_alt: city, dusk"
    assert fix("title: x ~ y\ndesc: p ~ q") == "title: x, y\ndesc: p, q"


def test_french_spaces_its_colon() -> None:
    assert fix("Une chose ~ la preuve.", "fr") == "Une chose : la preuve."
    assert fix("Le délai ~ fixé ~ approche.", "fr") == "Le délai, fixé, approche."


def test_arabic_uses_its_own_comma() -> None:
    assert fix("خصم ~ نوسترو ~ فوري", "ar") == "خصم، نوسترو، فوري"


def test_chinese_and_japanese_use_full_width_marks() -> None:
    assert fix("基金~~一只代币", "zh-hans") == "基金：一只代币"
    assert fix("リズム~~39曲~~Spotify", "ja") == "リズム（39曲）Spotify"
    assert fix("CloudCDN ~ AI", "zh-hant") == "CloudCDN：AI"


def test_japanese_horizontal_bar_counts_as_a_dash() -> None:
    """Japanese writes the dash as U+2015, usually doubled; house style
    bans it as it bans U+2014."""
    bar = chr(0x2015)
    entities = "&" + "#8213; &" + "horbar;"
    assert sed.count(f"a{bar}b {bar}{bar} c {entities}") == 4
    assert sed.count_in(Path("x.json"), '"a\\u2015b"') == 1
    aside = f"領域{bar}{bar}預金、パイロット{bar}{bar}に焦点"
    assert sed.replace_dashes(aside, "ja") == "領域（預金、パイロット）に焦点"
    assert sed.replace_dashes(f"アップデート{bar}UK銀行", "ja") == "アップデート：UK銀行"


# -- dashes with a plain job --------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("pages 10~20", "pages 10\u201320"),
        ("| SEPA | ~ | yes |", "| SEPA | - | yes |"),
        ("<td>~</td>", "<td>-</td>"),
        ("Publications ~ Sebastien Rousseau", "Publications \u00b7 Sebastien Rousseau"),
        (
            'value="Signup ~ sebastienrousseau\\.com"',
            'value="Signup \u00b7 sebastienrousseau\\.com"',
        ),
        ("Sebastien Rousseau ~ Edition", "Sebastien Rousseau \u00b7 Edition"),
        ('titled "~ My Site"', 'titled "My Site"'),
        ('title: "Thing ~"', 'title: "Thing"'),
        ("foo ~</p>", "foo</p>"),
        ("<cite>~ from the brief</cite>", "<cite>from the brief</cite>"),
        ('the word "x" ~ then', 'the word "x", then'),
        ("no <link> ~ kept", "no <link>: kept"),
        ("(~ aside)", "(aside)"),
        ("first, ~ then", "first, then"),
    ],
)
def test_dashes_whose_neighbours_decide(text: str, want: str) -> None:
    assert fix(text) == want


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("~ Starts the text", "Starts the text"),
        ("> ~ Ada Lovelace", "> Ada Lovelace"),
        ("- ~ item", "- item"),
        ("## ~ Heading", "## Heading"),
        ("Lead.\n\n~ Author", "Lead.\n\nAuthor"),
        ("a bank\n  ~ without loss", "a bank,\n  without loss"),
        ("a bank\n  ~ in full", "a bank:\n  in full"),
        ("x ~\n// next", "x:\n// next"),
        (
            "        // filter attributes\n        // ~ a crafted value",
            "        // filter attributes:\n        // a crafted value",
        ),
        ("x ~\n  ~ y", "x:\n  y"),
    ],
)
def test_dashes_at_line_starts(text: str, want: str) -> None:
    assert fix(text) == want


def test_a_line_start_mark_moves_up_beside_a_brand() -> None:
    assert (
        fix("Publications\n  ~ Sebastien Rousseau") == "Publications \u00b7\n  Sebastien Rousseau"
    )


def test_cjk_line_start_keeps_its_indentation() -> None:
    assert fix("problem: >\n  是 PDF\n  ~~取代", "zh-hant") == "problem: >\n  是 PDF：\n  取代"


# -- source code --------------------------------------------------------------------


def test_code_keeps_dashes_that_code_matches_on() -> None:
    assert fix('setStatus(n + " ~ " + tmpl)', code=True) == f'setStatus(n + " {E} " + tmpl)'
    assert fix(".split(/[\\s,~\\[]+/)", code=True) == f".split(/[\\s,{E}\\[]+/)"
    assert fix('x = "a ~ b"', code=True) == 'x = "a: b"'
    assert (
        fix('re.compile(r"^Articles ~ (\\d{4})$")', code=True)
        == 're.compile(r"^Articles: (\\d{4})$")'
    )


def test_lang_and_code_come_from_the_path() -> None:
    assert sed.lang_of("_posts/fr/2026-01-01-x.md") == "fr"
    assert sed.lang_of("_data/i18n/zh-hans/strings.json") == "zh-hans"
    assert sed.lang_of("scripts/x.py") == ""
    assert sed.is_code("a/b.mjs") and not sed.is_code("a/b.md")


def test_count_includes_entities() -> None:
    assert sed.count(f"a {E} b {DECIMAL} c {HEX} d {E}{E}") == 4
    assert sed.count("none") == 0


# -- files ---------------------------------------------------------------------------


def test_structured_reads_json_yaml_and_front_matter() -> None:
    assert sed.structured(Path("a.json"), '{"a": 1}') == {"a": 1}
    assert sed.structured(Path("a.yml"), "a: 1\n") == [{"a": 1}]
    assert sed.structured(Path("a.md"), "---\ntitle: x\n---\nbody") == {"title": "x"}
    assert sed.structured(Path("a.md"), "no front matter") is None


def test_patches_rewrite_the_pattern_as_english() -> None:
    text = json.dumps(
        {"_comment": f"inline {E} portion", "patches": [[f"News {E} notes", f"Infos {E} notes"]]},
        indent=2,
        ensure_ascii=False,
    )
    out = json.loads(sed.fix_file(Path("_data/i18n/fr/chrome_patches.json"), text + "\n") or "")
    assert out == {"_comment": "inline: portion", "patches": [["News: notes", "Infos : notes"]]}


def test_a_json_escape_is_a_dash_in_data_only() -> None:
    escaped = json.dumps({"_comment": f"a {E} b", "n": [1, {"x": f"c {E} d"}]}, indent=2) + "\n"
    assert sed.count_in(Path("x.json"), escaped) == 2
    assert sed.count_in(Path("x.py"), escaped) == 0
    out = sed.fix_file(Path("x.json"), escaped)
    assert out == json.dumps({"_comment": "a: b", "n": [1, {"x": "c: d"}]}, indent=2) + "\n"
    compact = json.dumps({"k": f"a {E} b"})
    assert sed.fix_file(Path("x.json"), compact) == '{"k": "a: b"}'


def test_a_json_file_that_does_not_round_trip_is_left() -> None:
    text = '{"k":   "a \\u2014 b"}\n'
    assert sed.fix_file(Path("x.json"), text) is None


def test_a_file_a_colon_would_break_gets_commas() -> None:
    text = f"problem: >\n  first\nalt: a\n  b {E} c\n"
    out = sed.fix_file(Path("x.yml"), text)
    assert out == "problem: >\n  first\nalt: a\n  b, c\n"
    assert sed.structured(Path("x.yml"), out)


def test_a_file_that_never_parsed_is_rewritten_anyway() -> None:
    assert sed.fix_file(Path("x.json"), f"{{ broken {E} json") == "{ broken: json"


def test_a_file_no_rewrite_keeps_parsing_is_left(monkeypatch: pytest.MonkeyPatch) -> None:
    original = f"a: b {E} c\n"
    monkeypatch.setattr(sed, "_parses", lambda _p, t: t == original)
    assert sed.fix_file(Path("x.yml"), original) is None


def test_main_rewrites_checks_and_reports(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "sub").mkdir()
    page = tmp_path / "sub" / "page.md"
    page.write_text(f"A {E} b.\n", encoding="utf-8")
    (tmp_path / "clean.md").write_text("clean\n", encoding="utf-8")
    (tmp_path / "blob.bin").write_bytes(b"\xff\xfe\x00")
    assert sed.main(["--check", str(tmp_path)]) == 1
    assert "page.md: 1 em dash(es)" in capsys.readouterr().out
    assert sed.main([str(tmp_path)]) == 0
    assert page.read_text(encoding="utf-8") == "A: b.\n"
    assert sed.main(["--check", str(page)]) == 0
    assert "0 em dash(es) found" in capsys.readouterr().out


def test_main_fails_on_a_file_it_must_leave(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "x.yml"
    data.write_text(f"a: b {E} c\n", encoding="utf-8")
    monkeypatch.setattr(sed, "fix_file", lambda _p, _t: None)
    assert sed.main([str(data)]) == 1
    assert "left as is" in capsys.readouterr().out
    assert E in data.read_text(encoding="utf-8")
