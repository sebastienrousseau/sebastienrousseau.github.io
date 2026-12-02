# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""No form sends an e-mail address in a URL.

Until 2026-12-02 the newsletter form (home page and the theme footer on
every page) used ``method="get"`` to ``/contact/``, so the reader's address
landed in the URL, browser history and request logs, and nobody was
subscribed until a second form was sent. A form with an e-mail field must
POST.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
_FORM_RE = re.compile(r"<form\b([^>]*)>(.*?)</form>", re.S | re.I)
_GET_RE = re.compile(r"""\bmethod\s*=\s*["']?get\b""", re.I)
_EMAIL_RE = re.compile(r"""<input\b[^>]*\btype\s*=\s*["']?email\b""", re.I)


def email_forms_sent_by_get(text: str) -> int:
    """How many forms in ``text`` carry an e-mail input and submit by GET.

    A form without a ``method`` submits by GET too.
    """
    count = 0
    for attrs, body in _FORM_RE.findall(text):
        if not _EMAIL_RE.search(body):
            continue
        if _GET_RE.search(attrs) or "method" not in attrs.lower():
            count += 1
    return count


def _sources() -> list[Path]:
    return sorted((ROOT / "_layouts").glob("*.html")) + sorted((ROOT / "_posts").rglob("*.md"))


def test_detector_catches_the_old_newsletter_form() -> None:
    old = (
        '<form class="ap-newsletter" action="/contact/" method="get">'
        '<input type="email" name="email" /></form>'
    )
    assert email_forms_sent_by_get(old) == 1
    assert email_forms_sent_by_get(old.replace('method="get"', "")) == 1
    assert email_forms_sent_by_get(old.replace('method="get"', 'method="post"')) == 0
    search = '<form action="/search/" method="get"><input type="search" name="q" /></form>'
    assert email_forms_sent_by_get(search) == 0


def test_no_source_sends_an_email_by_get() -> None:
    offenders = [
        str(p.relative_to(ROOT))
        for p in _sources()
        if email_forms_sent_by_get(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not offenders, f"forms with an e-mail field must POST: {offenders}"
