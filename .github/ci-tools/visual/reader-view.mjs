// Reader View contract: Firefox's Reader View (Mozilla Readability, pinned
// in package.json) must find each page's real content. For every page:
//  1. the page is "probably readerable" (interactive tools excepted);
//  2. Reader View shows the page's H1 (the text it keeps: aria-hidden parts
//     such as a rotating word list are dropped), in the extracted text or as
//     the article title, which Readability lifts from a heading that repeats
//     the page title. On the profile pages the extraction opens with it;
//  3. the extraction keeps most of the text in #main (ratio >= MIN_RATIO).
// Search engines and assistive tools read the same structure, so a page
// that fails here is also a page whose headline or sections get lost.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import puppeteer from 'puppeteer-core';

const require = createRequire(import.meta.url);
const libDir = require.resolve('@mozilla/readability/package.json').replace(/package\.json$/, '');
// CSP blocks injected <script> tags, so the library is evaluated directly.
const lib = ['Readability.js', 'Readability-readerable.js'].map((file) => readFileSync(libDir + file, 'utf8')).join(';\n');

const base = process.argv[2] || 'http://127.0.0.1:8200';
const MIN_RATIO = 0.75;
// Forms, not prose: Reader View cannot run them, and does not offer to.
const TOOLS = new Set(['/contact/', '/search/']);
const PROFILE = new Set(['/', '/fr/', '/ja/']);
const paths = [
  '/', '/fr/', '/ja/',
  '/about/', '/contact/', '/articles/', '/research/', '/projects/', '/speaking/',
  '/case-studies/', '/categories/culture/', '/tags/arts-culture/', '/topics/', '/privacy/', '/search/',
  '/2026-05-22-uk-acid-jazz-renewal-artists-concerts-albums-2026/',
  '/ja/2026-05-22-eikoku-acid-jazz-no-sasshin-2026/',
];

function extract() {
  const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const h1 = document.querySelector('h1')?.cloneNode(true);
  for (const hidden of h1?.querySelectorAll('[aria-hidden="true"]') || []) hidden.remove();
  const heading = norm(h1?.textContent).toLowerCase();
  const tldr = norm(document.querySelector('.post-lead-tldr')?.textContent).toLowerCase();
  const bio = norm(document.querySelector('.author-card-bio')?.textContent).toLowerCase();
  const readerable = window.__isReaderable(document);
  const article = new window.__Readability(document.cloneNode(true)).parse();
  const text = norm(article?.textContent).toLowerCase();
  const mainText = norm(document.querySelector('main')?.innerText);
  const title = norm(article?.title).toLowerCase();
  return { heading, tldr, bio, readerable, text, title, ratio: mainText ? text.length / mainText.length : 0 };
}

function problems(path, r) {
  const out = [];
  if (!TOOLS.has(path) && !r.readerable) out.push('not readerable');
  if (TOOLS.has(path)) return out;
  const shown = r.text.includes(r.heading) || r.title.includes(r.heading) || r.heading.includes(r.title);
  if (!r.heading) out.push('no H1');
  else if (!shown) out.push(`H1 "${r.heading}" is neither extracted nor the title ("${r.title}")`);
  else if (PROFILE.has(path) && r.text.indexOf(r.heading) > 200) out.push('extraction does not open with the H1');
  if (r.tldr && !r.text.includes(r.tldr)) out.push('post-lead TL;DR missing from Reader View extraction (#618)');
  if (r.bio && !r.text.includes(r.bio)) out.push('author-card bio missing from Reader View extraction (#618)');
  if (r.ratio < MIN_RATIO) out.push(`keeps ${Math.round(r.ratio * 100)}% of main (min ${MIN_RATIO * 100}%)`);
  return out;
}

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const errors = [];
try {
  for (const path of paths) {
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    try {
      await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
      const response = await page.goto(`${base}${path}`, { waitUntil: 'load' });
      if (!response.ok()) throw new Error(`HTTP ${response.status()}`);
      await page.evaluate(`${lib};window.__Readability=Readability;window.__isReaderable=isProbablyReaderable;`);
      for (const problem of problems(path, await page.evaluate(extract))) errors.push(`${path}: ${problem}`);
    } catch (error) {
      errors.push(`${path}: ${error.message}`);
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
}
if (errors.length) {
  console.error(errors.join('\n'));
  process.exitCode = 1;
} else {
  console.log(`reader-view: ${paths.length} pages keep their H1 and content in Reader View`);
}
