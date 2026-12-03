// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Locale values from the request, the localised path of a page, and the
// Worker's structured log line. Kept out of lang-router.js, which sits at
// the 500-line ceiling.

// A locale code: two or three letters, optionally a script or region
// subtag (fil, pt-br, zh-hant).
const LANG_RE = /^[a-z]{2,3}(-[a-z]{2,4})?$/;

/**
 * The one gate for a request-derived locale value (cookie, ?lang, path):
 * 'en', an active locale, or null. Nothing else reaches a Location or
 * Set-Cookie header (plan WP-S3.7; the 2026-10-06 cookie 500 came from a
 * value that bypassed one of the earlier per-path checks).
 */
export function sanitiseLang(raw, activeLangs) {
  if (typeof raw !== 'string') return null;
  const lang = raw.toLowerCase();
  if (!LANG_RE.test(lang)) return null;
  if (lang === 'en' || activeLangs.has(lang)) return lang;
  return null;
}

/**
 * The path of the `lang` page for the English `pathname`, or null when the
 * locale has no such page. `slugs` maps the English first segment to the
 * locale's (worker-assets/slugs/<lang>.json); only the first segment is
 * localised. With no map (asset missing) the English path is kept under
 * the locale prefix, as the router did before.
 */
export function localisedPath(lang, pathname, slugs) {
  if (pathname === '/' || pathname === '/index.html') return `/${lang}/`;
  if (slugs.size === 0) return `/${lang}${pathname}`;
  const m = /^\/([^/]+)(.*)$/.exec(pathname);
  if (!m || !slugs.has(m[1])) return null;
  return `/${lang}/${slugs.get(m[1])}${m[2]}`;
}

/**
 * One JSON line for Workers Logs (plan WP-S7.1). Never the IP address or
 * the user agent; `ray` is Cloudflare's request id, to find the request in
 * the dashboard.
 */
export function logEvent(request, fields) {
  const ray = request.headers.get('cf-ray');
  console.log(JSON.stringify({ ...fields, ray }));
}

/** The event name for a response worth a log line, else null. */
export function eventFor(status) {
  if (status >= 500) return 'server_error';
  if (status >= 400) return 'client_error';
  if ([301, 302, 307, 308].includes(status)) return 'redirect';
  return null;
}

/** The active locale a redirect sends to (Location's first segment), or null. */
export function eventLang(location, activeLangs) {
  if (!location) return null;
  const first = new URL(location, 'https://x').pathname.split('/')[1];
  return activeLangs.has(first) ? first : null;
}
