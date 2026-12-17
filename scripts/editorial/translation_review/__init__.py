# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Compare each translated post with its English source (ADR-0015, D-review).

A translation is indexed only once it passes this review. The checks are
mechanical and cost nothing to run: structure, links, numbers, protected
terms, leftover English, length and the front matter that search engines
read. What they cannot judge, fluency and register, is left to the
per-page reviewer, who starts from this report.
"""
