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
 * holds, which the packaging lists by hash in /build.json (search, menus and
 * the Pumkin Raid game do not start without them). A file over Cloudflare's
 * size limit is stored compressed and passed on as it is.
 */
import { SECURITY_HEADERS, withSecurityHeaders } from './lang-router.js';

// Not exported: the runtime accepts only handlers from a Worker's main module.
const PRODUCTION_HOST = 'sebastienrousseau.com';
const BUILD_HEADER = 'X-Project-Build';

const POLICY = 'Content-Security-Policy';
/** Each build's /build.json; a build never changes under its Worker. */
const builds = new WeakMap();

/** By file path: the script sources a page needs, and the types of packed files. */
async function facts(env, request) {
  if (!builds.has(env.ASSETS)) {
    const res = await env.ASSETS.fetch(new Request(new URL('/build.json', request.url)));
    // Without a readable list the strict policy stays, and is not remembered.
    const build = res.ok ? await res.json().catch(() => null) : null;
    if (!build) return { scripts: {}, packed: {} };
    builds.set(env.ASSETS, build);
  }
  return builds.get(env.ASSETS);
}

function decoded(path) {
  try {
    return decodeURIComponent(path);
  } catch {
    return path;
  }
}

/** A path as Cloudflare spells it; it redirects any other spelling, as `%21` for `!`. */
function spelled(path) {
  return path.split('/').map((part) => encodeURIComponent(decoded(part))).join('/');
}

/** The security policy of one file: the site's, plus that page's scripts. */
async function policy(env, request, path) {
  const sources = (await facts(env, request)).scripts[decoded(path)];
  const strict = SECURITY_HEADERS[POLICY];
  return sources ? strict.replace(/script-src [^;]*/, (own) => `${own} ${sources.join(' ')}`) : strict;
}

/** The asset at `path`, or null when the project has none there. */
async function asset(env, request, path) {
  const res = await env.ASSETS.fetch(new Request(new URL(spelled(path), request.url), request));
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

/** A packed file, still compressed: unpacking it here would cost too much CPU. */
async function packedFile(env, request, url, type) {
  const plain = new Request(new URL(spelled(`/packed${url.pathname}.gz`), url), { method: request.method });
  const file = await env.ASSETS.fetch(plain);
  const { headers } = withSecurityHeaders(new Response(null), request);
  headers.set('Content-Type', type);
  headers.set('Content-Encoding', 'gzip');
  return new Response(file.body, { status: file.status, headers, encodeBody: 'manual' });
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

/** A page or file with its headers, or the not-found page. */
async function page(env, request, url) {
  const found = await find(env, request, url) ?? await notFound(env, request);
  const res = withSecurityHeaders(found, request);
  const own = found.headers.get(POLICY);
  if (own) res.headers.set(POLICY, own);
  return res;
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return withSecurityHeaders(new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } }), request);
    }
    const url = new URL(request.url);
    const type = (await facts(env, request)).packed[decoded(url.pathname)];
    const res = type ? await packedFile(env, request, url, type) : await page(env, request, url);
    res.headers.set(BUILD_HEADER, env.BUILD);
    // The workers.dev preview is the same content at a second address.
    if (url.hostname !== PRODUCTION_HOST) res.headers.set('X-Robots-Tag', 'noindex');
    return res;
  },
};
