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
 * never sees these requests; the security headers are lang-router's own.
 */
import { withSecurityHeaders } from './lang-router.js';

// Not exported: the runtime accepts only handlers from a Worker's main module.
const PRODUCTION_HOST = 'sebastienrousseau.com';
const BUILD_HEADER = 'X-Project-Build';

/** The asset at `path`, or null when the project has none there. */
async function asset(env, request, path) {
  const res = await env.ASSETS.fetch(new Request(new URL(path, request.url), request));
  return res.status === 404 ? null : res;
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
    headers: { 'Content-Type': 'text/html; charset=utf-8' },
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
    res.headers.set(BUILD_HEADER, env.BUILD);
    // The workers.dev preview is the same content at a second address.
    if (url.hostname !== PRODUCTION_HOST) res.headers.set('X-Robots-Tag', 'noindex');
    return res;
  },
};
