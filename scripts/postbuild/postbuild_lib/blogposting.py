# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Clean up an Article-family node's lead image.

A dated article's one article entity is the BlogPosting its layout writes
(plan F54). ``schemas.align_article_identity`` calls
:func:`drop_css_dimensions` on it so the ImageObject never carries a CSS
length where schema.org expects pixels.
"""

from __future__ import annotations

_DIMENSIONS = ("width", "height")


def drop_css_dimensions(node: dict) -> bool:
    """Remove image ``width``/``height`` values that are not pixel counts.

    ``banner_width: "100vw"`` front matter reached the layout's ImageObject
    as ``"width":"100vw","height":"100vh"``. Dropping a CSS unit is safe;
    guessing a pixel size is not. Returns True when anything was removed."""
    image = node.get("image")
    if not isinstance(image, dict):
        return False
    bad = [key for key in _DIMENSIONS if key in image and not str(image[key]).isdigit()]
    for key in bad:
        del image[key]
    return bool(bad)
