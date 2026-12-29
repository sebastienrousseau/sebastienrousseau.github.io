// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * One project's documentation site, at sebastienrousseau.com/<project>/.
 *
 * Every project has its own Worker running this script over its own static
 * assets (scripts/build/project_sites.py packages them). It answers paths as
 * GitHub Pages did, so no published address changes: /page.html is served as
 * it is, /page finds page.html, /dir moves to /dir/, and a missing path gets
 * the project's own 404 page, else this site's.
 *
 * The project's route is more specific than lang-router's, which therefore
 * never sees these requests; the security headers are lang-router's own. One
 * directive differs: a page may also run the inline scripts its own build
 * holds, which the packaging lists by hash in /scripts.json (search, menus and
 * the Pumkin Raid game do not start without them).
 */
import { SECURITY_HEADERS, withSecurityHeaders } from './lang-router.js';

// Not exported: the runtime accepts only handlers from a Worker's main module.
const PRODUCTION_HOST = 'sebastienrousseau.com';
const BUILD_HEADER = 'X-Project-Build';

const POLICY = 'Content-Security-Policy';
/** Each build's list of scripts; a build never changes under its Worker. */
const lists = new WeakMap();

/** The script sources every page of this build needs, by file path. */
async function scripts(env, request) {
  if (!lists.has(env.ASSETS)) {
    const res = await env.ASSETS.fetch(new Request(new URL('/scripts.json', request.url)));
    // Without a readable list the strict policy stays, and is not remembered.
    const list = res.ok ? await res.json().catch(() => null) : null;
    if (!list) return {};
    lists.set(env.ASSETS, list);
  }
  return lists.get(env.ASSETS);
}

function decoded(path) {
  try {
    return decodeURIComponent(path);
  } catch {
    return path;
  }
}

/** The security policy of one file: the site's, plus that page's scripts. */
async function policy(env, request, path) {
  const sources = (await scripts(env, request))[decoded(path)];
  const strict = SECURITY_HEADERS[POLICY];
  return sources ? strict.replace(/script-src [^;]*/, (own) => `${own} ${sources.join(' ')}`) : strict;
}

/** The asset at `path`, or null when the project has none there. */
async function asset(env, request, path) {
  const res = await env.ASSETS.fetch(new Request(new URL(path, request.url), request));
  if (res.status === 404) return null;
  const headers = new Headers(res.headers);
  headers.set(POLICY, await policy(env, request, path));
  return new Response(res.body, { status: res.status, headers });
}

/** The page or file for a path, or the redirect to a directory's page. */
async function find(env, request, url) {
  const { pathname } = url;
  if (pathname.endsWith('/')) return asset(env, request, `${pathname}index.html`);
  const file = await asset(env, request, pathname) ?? await asset(env, request, `${pathname}.html`);
  if (file) return file;
  if (!await asset(env, request, `${pathname}/index.html`)) return null;
  return new Response(null, { status: 301, headers: { Location: `${pathname}/${url.search}` } });
}

async function notFound(env, request) {
  const plain = new Request(request.url, { method: request.method });
  const page = await asset(env, plain, `/${env.SITE}/404.html`) ?? await asset(env, plain, '/404.html');
  return new Response(page?.body ?? null, {
    status: 404,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      [POLICY]: page?.headers.get(POLICY) ?? SECURITY_HEADERS[POLICY],
    },
  });
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return withSecurityHeaders(new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } }), request);
    }
    const url = new URL(request.url);
    const found = await find(env, request, url) ?? await notFound(env, request);
    const res = withSecurityHeaders(found, request);
    const own = found.headers.get(POLICY);
    if (own) res.headers.set(POLICY, own);
    res.headers.set(BUILD_HEADER, env.BUILD);
    // The workers.dev preview is the same content at a second address.
    if (url.hostname !== PRODUCTION_HOST) res.headers.set('X-Robots-Tag', 'noindex');
    return res;
  },
};
