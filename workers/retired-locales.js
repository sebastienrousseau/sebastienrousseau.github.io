// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Retired locales (ADR-0015, amendment of 17 December 2026). These thirty
// translations were withdrawn: nothing is built for them, and every URL
// under their prefix answers 410 Gone so crawlers drop it for good rather
// than retrying a 404. The set must equal the registry's retired languages
// (scripts/lib/_lang_registry.py); tests/unit/test_worker_locale_sets.py
// holds the two together.
export const RETIRED_LANGS = new Set([
  'ar', 'bn', 'cs', 'el', 'fa', 'fil', 'ha', 'he', 'hi', 'hu', 'id', 'it',
  'ko', 'mr', 'ms', 'nl', 'pl', 'pt-br', 'ro', 'ru', 'sv', 'ta', 'te', 'th',
  'tr', 'uk', 'vi', 'yo', 'zh-hans', 'zh-hant',
]);

function localeGone() {
  return new Response('Gone\n', {
    status: 410,
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': 'public, max-age=86400',
      'X-Robots-Tag': 'noindex',
    },
  });
}

/** 410 Gone for any path under a retired locale's prefix, else null. */
export function tryRetiredLocale(url) {
  const first = url.pathname.split('/')[1];
  return first && RETIRED_LANGS.has(first.toLowerCase()) ? localeGone() : null;
}
