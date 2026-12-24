// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/* Visual-regression harness for the CI `visual` job.
 *
 * Two subcommands:
 *
 *   node visual.mjs shoot   --base <url> --out <dir>
 *   node visual.mjs compare --baseline <dir> --current <dir> --diff <dir>
 *                           [--max-diff-ratio 0.01]
 *
 * `shoot` screenshots the six key pages at 1440px wide in the LIGHT
 * theme, forced deterministically at Chrome launch with
 * --blink-settings=preferredColorScheme=1 (Blink enum kLight=1), so
 * the host/system theme can never leak into the pixels. Animations,
 * transitions and carets are disabled by injected CSS before capture.
 *
 * `compare` runs pixelmatch between baseline/ and current/ PNGs and
 * fails (exit 1) when any page's changed-pixel ratio exceeds
 * --max-diff-ratio (default 1%). Diff heatmap PNGs are written to
 * --diff for upload as workflow artifacts.
 *
 * Baseline regeneration: run the build-audit workflow via
 * workflow_dispatch with refresh-baselines=true and download the
 * `visual-baselines-refresh` artifact; commit its PNGs to
 * .github/ci-tools/visual/baseline/. Baselines are renderer-specific
 * (font rasterisation differs across OSes), so runner-rendered
 * baselines are the source of truth for CI; locally-rendered ones are
 * only valid for local runs.
 */

import { mkdirSync, readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import puppeteer from 'puppeteer-core';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

// One entry per layout/surface family. Keys are the stable screenshot
// file names; values the public/-relative page paths.
const PAGES = {
  home: 'index.html',
  home_390: { path: 'index.html', width: 390 },
  article: '2026-10-28-why-the-fca-is-regulating-ai-without-an-ai-rulebook/index.html',
  hub: 'iso20022-mcp/index.html',
  docs: 'iso20022-mcp-docs/index.html',
  trust: 'trust/index.html',
  // /papers/ is a meta-refresh stub since the /research/ move; shoot
  // the real content page (the stub would redirect Puppeteer to the
  // PRODUCTION site and screenshot that instead of the local build).
  papers: 'research/index.html',
  speaking: 'speaking/index.html',
};

const VIEWPORT = { width: 1440, height: 900, deviceScaleFactor: 1 };

// Deterministic rendering: force light theme + reduced motion at the
// engine level, regardless of the host OS theme.
const CHROME_ARGS = [
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--blink-settings=preferredColorScheme=1',
  '--force-prefers-reduced-motion',
  '--hide-scrollbars',
  '--disable-lcd-text',
  '--font-render-hinting=none',
];

const FREEZE_CSS = `
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
    caret-color: transparent !important;
  }
`;

// Canonical v0.0.86 editorial slot fixtures so daily article publishing and
// Medium syndication counts never trigger false-positive height/pixel shifts
// against committed baselines while preserving 100% CSS/layout sensitivity.
const BASELINE_HOME_CARDS = [
  {
    eyebrow: 'Agentic Payments · Wholesale Payments · Agentic AI',
    title: 'Agentic Payments in Wholesale Finance: Delegated Decisions, Not Automated Execution',
    dateIso: '2026-12-09',
    dateText: 'December 9, 2026',
    tldr: 'An agentic payment is defined by delegated decision authority, not by automated execution alone.',
  },
  {
    eyebrow: 'MCP · Tool Poisoning · Agentic AI',
    title: 'Nobody Owns Agent Security: Inside a 9,720-Cell MCP Tool-Poisoning Measurement',
    dateIso: '2026-12-03',
    dateText: 'December 3, 2026',
    tldr: 'Dynatrace researchers ran 9,720 MCP tool-poisoning tests across 12 agent frameworks and 18 models. 22.9% succeeded, and no framework had a deliberate defence.',
  },
  {
    eyebrow: 'AI · Verifiable Inference · Verifiable AI',
    title: 'Spot-Checking Cloud AI: Faster Proofs of Inference, Weaker Guarantees',
    dateIso: '2026-12-02',
    dateText: 'December 2, 2026',
    tldr: "A sampling-based protocol commits to a model's inference trace and spot-checks a few random paths, trading some soundness for proving times in milliseconds.",
  },
  {
    eyebrow: 'Cybersecurity · Linux Kernel · Privilege Escalation',
    title: '948 Linux Privilege Escalations for $1.2M: What the AI Pipeline Cost',
    dateIso: '2026-12-01',
    dateText: 'December 1, 2026',
    tldr: "OpenAI's pipeline turned 2,308 Linux kernel findings into 948 privilege escalation exploits for $1.2 million. Triage, not discovery, was the bottleneck.",
  },
  {
    eyebrow: 'Treasury · Payments · FX',
    title: 'Treasury Is Going Corridor by Corridor, Not One Global Model',
    dateIso: '2026-11-30',
    dateText: 'November 30, 2026',
    tldr: 'DBS and EY surveyed 422 finance leaders in 11 markets and found treasury teams now judge liquidity, FX and banking needs corridor by corridor, not globally.',
  },
  {
    eyebrow: 'AI Governance · AI Cyber Risk · Exposure Management',
    title: 'From Vulnerability Lists to Exposure Management: UK Regulators on AI',
    dateIso: '2026-11-29',
    dateText: 'November 29, 2026',
    tldr: 'The PRA, FCA and Bank of England say AI cuts the cost, skills and time needed to exploit flaws, so firms need to move from vulnerability to exposure management.',
  },
];

const BASELINE_MEDIUM_COUNTS = {
  'Banking On AI': 'Build the Bank of Tomorrow. Intelligently. · 28 articles on Medium',
  'Banking On Quantum': 'Secure the Bank of Tomorrow. Quantum-Safe. · 29 articles on Medium',
  'Banking On Cloud Native': 'Scale the Bank of Tomorrow. Natively. · 5 articles on Medium',
};

const BASELINE_RELATED_CARDS = [
  {
    title: 'Modernisation Never Finishes, and the Exceptions Are What Pile Up',
    date: '2026-10-24',
  },
  {
    title: 'Physical AI and Workforce Governance: Trust, Liability, and the Redesign of Frontline Operations',
    date: '2026-10-13',
  },
  {
    title: 'Your DORA Exit Plan Was Priced, Not Planned. The Price Disappears in January.',
    date: '2026-08-04',
  },
];

async function normalizeDynamicEditorialSlots(page, name) {
  await page.evaluate(
    ({ shotName, homeCards, mediumCounts, relatedCards }) => {
      if (shotName === 'home' || shotName === 'home_390') {
        const cards = document.querySelectorAll('.newsroom-grid.feat-latest-grid .newsroom-card');
        cards.forEach((card, idx) => {
          const spec = homeCards[idx];
          if (!spec) return;
          const eb = card.querySelector('.newsroom-eyebrow');
          const link = card.querySelector('h3 a');
          const tm = card.querySelector('.newsroom-meta time');
          const tldr = card.querySelector('.newsroom-tldr');
          if (eb) eb.textContent = spec.eyebrow;
          if (link) link.textContent = spec.title;
          if (tm) {
            tm.setAttribute('datetime', spec.dateIso);
            tm.textContent = spec.dateText;
          }
          if (tldr) {
            const lbl = tldr.querySelector('.newsroom-tldr-label');
            const labelHtml = lbl ? lbl.outerHTML : '<span class="newsroom-tldr-label">TL;DR</span>';
            tldr.innerHTML = `${labelHtml} `;
            tldr.append(document.createTextNode(spec.tldr));
          }
        });
        document.querySelectorAll('.newsroom-card').forEach((card) => {
          const heading = card.querySelector('h3 a');
          const meta = card.querySelector('.newsroom-meta');
          if (heading && meta && mediumCounts[heading.textContent.trim()]) {
            meta.textContent = mediumCounts[heading.textContent.trim()];
          }
        });
      } else if (shotName === 'article') {
        const rels = document.querySelectorAll('.related-grid .related-card');
        rels.forEach((card, idx) => {
          const spec = relatedCards[idx];
          if (!spec) return;
          const link = card.querySelector('.related-body h3 a:not(.heading-anchor)');
          const tm = card.querySelector('.related-body time');
          if (link) link.textContent = spec.title;
          if (tm) {
            tm.setAttribute('datetime', spec.date);
            tm.textContent = spec.date;
          }
        });
      } else if (shotName === 'trust') {
        document.querySelectorAll('tr').forEach((row) => {
          const th = row.querySelector('th');
          const strong = row.querySelector('td a[href="/data/metrics-sources.json"] strong');
          if (th && strong && /articles published/i.test(th.textContent || '')) {
            strong.textContent = '139';
          }
        });
      }
    },
    {
      shotName: name,
      homeCards: BASELINE_HOME_CARDS,
      mediumCounts: BASELINE_MEDIUM_COUNTS,
      relatedCards: BASELINE_RELATED_CARDS,
    },
  );
}

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const candidates = [
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium-browser',
    '/usr/bin/chromium',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ];
  for (const p of candidates) if (existsSync(p)) return p;
  throw new Error('No Chrome/Chromium found; set CHROME_PATH');
}

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 ? process.argv[i + 1] : fallback;
}

// Puppeteer protocol errors that mean "the page moved under us" rather
// than "the page is wrong": a client-side navigation, reload or history
// hop tears down the execution context mid-evaluate. These are transient
// and safe to retry from a clean navigation; they must NOT be confused
// with a real regression (a pixel diff or a wrong-theme assertion).
const TRANSIENT_ERROR =
  /Execution context was destroyed|Cannot find context|Target closed|Session closed|frame (?:was )?detached|Navigating frame|screenshot height/i;

async function newConfiguredPage(context, baseHost) {
  const page = await context.newPage();
  // The site ships a strict CSP (hash-pinned style-src) that would
  // reject the FREEZE_CSS injection. Bypassing CSP here only affects
  // this screenshot harness, never the shipped pages.
  await page.setBypassCSP(true);
  await page.setViewport(VIEWPORT);
  // The baselines are light-mode captures. Pin the OS preference rather
  // than inherit the runner's: since v1.2.1 a first visit is in "system"
  // mode (no data-theme attribute) and follows prefers-color-scheme.
  await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: 'light' }]);
  // Hermetic rendering: block every request that does not target the
  // local fixture server. Remote CDN images (cloudcdn.pro banners,
  // card art) load non-deterministically: measured 8.6% pixel churn
  // between two back-to-back local runs, and a CI runner's network
  // must never decide whether the gate passes. The trade-off is that
  // remote image CONTENT is not regression-tested; layout, chrome,
  // typography and every locally-served asset are.
  await page.setRequestInterception(true);
  page.on('request', (req) => {
    let host = '';
    try {
      host = new URL(req.url()).host;
    } catch {
      /* data:/about: URLs, allow */
    }
    if (host === '' || host === baseHost) req.continue();
    else req.abort('blockedbyclient');
  });
  return page;
}

// Chrome sizes a full-page capture from its own reading of the document
// height, and on the CI runner that reading is sometimes off: one commit
// gave /iso20022-mcp-docs/ at 13,440 and 13,641 px (the shorter one with
// the footer cut) and /research/ at 4,499 and 4,518 px. Wait for the
// height to settle, then check the PNG against it, so a short or padded
// capture is retried instead of failing the gate or becoming a baseline.
async function settledHeight(page) {
  let last = -1;
  let same = 0;
  for (let i = 0; i < 50 && same < 3; i++) {
    await new Promise((r) => setTimeout(r, 100));
    const h = await page.evaluate(() => document.documentElement.scrollHeight);
    same = h === last ? same + 1 : 0;
    last = h;
  }
  if (same < 3) throw new Error(`page height did not settle (last ${last} px)`);
  return last;
}

async function screenshotFullPage(page, path) {
  const expected = await settledHeight(page);
  const png = Buffer.from(await page.screenshot({ fullPage: true }));
  // A PNG's height is the big-endian uint32 at byte 20, inside IHDR.
  const height = png.readUInt32BE(20);
  if (height !== expected) {
    throw new Error(`screenshot height ${height} px, page height ${expected} px`);
  }
  writeFileSync(path, png);
}

async function capturePage(page, name, url, out) {
  await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
  await page.addStyleTag({ content: FREEZE_CSS });
  await normalizeDynamicEditorialSlots(page, name);
  // Self-hosted woff2 fonts must be rasterised before capture, or
  // a FOUT frame becomes a phantom whole-page diff.
  await page.evaluate(() => document.fonts.ready);
  // Walk the page so lazy-loaded images decode before capture.
  await page.evaluate(async () => {
    await new Promise((resolve) => {
      let y = 0;
      const step = () => {
        y += 900;
        window.scrollTo(0, y);
        if (y >= document.body.scrollHeight) {
          window.scrollTo(0, 0);
          resolve();
        } else {
          setTimeout(step, 60);
        }
      };
      step();
    });
  });
  await new Promise((r) => setTimeout(r, 400));
  // What renders, not which attribute is set: an explicit data-theme="light",
  // or system mode (no attribute) under a light preference. Anything that
  // would render dark fails the capture rather than poisoning a baseline.
  const theme = await page.evaluate(() => {
    const set = document.documentElement.getAttribute('data-theme');
    if (set) return set;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'system-dark' : 'system-light';
  });
  if (theme !== 'light' && theme !== 'system-light') {
    throw new Error(`${url}: expected a light render, got ${theme}`);
  }
  await screenshotFullPage(page, join(out, `${name}.png`));
  console.log(`shot ${name} <- ${url} (theme=${theme})`);
  // The layout numbers behind the shot, so a height change on the runner
  // can be told apart from a capture problem without a local repro.
  const m = await page.evaluate(() => {
    const foot = document.querySelector('body > footer, footer');
    const r = (el) => (el ? Math.round(el.getBoundingClientRect().bottom + window.scrollY) : -1);
    const loaded = [...document.fonts].filter((f) => f.status === 'loaded').length;
    return `doc=${document.documentElement.scrollHeight} body=${r(document.body)} footer=${r(foot)} vh=${window.innerHeight} html="${document.documentElement.className}" fonts=${loaded}/${document.fonts.size}`;
  });
  console.log(`  metrics ${name}: ${m}`);
}

async function shoot() {
  const base = arg('base', 'http://127.0.0.1:8000').replace(/\/$/, '');
  const out = arg('out', 'shots');
  mkdirSync(out, { recursive: true });
  const baseHost = new URL(base).host;
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    args: CHROME_ARGS,
  });
  try {
    for (const [name, spec] of Object.entries(PAGES)) {
      const rel = typeof spec === 'string' ? spec : spec.path;
      const width = typeof spec === 'object' && spec.width ? spec.width : VIEWPORT.width;
      const url = `${base}/${rel}`;
      // A transient teardown of the execution context is not a
      // regression: retry the page from a fresh tab. A real failure
      // (wrong theme, a genuinely broken page) is not TRANSIENT_ERROR
      // and rethrows on the first attempt, so the gate still fails fast.
      const MAX_ATTEMPTS = 3;
      for (let attempt = 1; ; attempt++) {
        // Each page gets its own browser context, so it renders as a first
        // visit: no cached webfonts and no stored `wf` flag from the page
        // before. Shared state let a later page take a webfont or its
        // fallback depending on how fast the font was ready
        // (font-display: optional), and the same commit rendered at
        // different heights from run to run.
        const context = await browser.createBrowserContext();
        const page = await newConfiguredPage(context, baseHost);
        if (width !== VIEWPORT.width) {
          await page.setViewport({ ...VIEWPORT, width });
        }
        try {
          await capturePage(page, name, url, out);
          break;
        } catch (err) {
          const msg = String(err && err.message);
          if (!TRANSIENT_ERROR.test(msg) || attempt >= MAX_ATTEMPTS) throw err;
          console.log(
            `retry ${name} (attempt ${attempt}/${MAX_ATTEMPTS - 1} after: ${msg.split('\n')[0]})`,
          );
        } finally {
          await context.close().catch(() => {});
        }
      }
    }
  } finally {
    await browser.close();
  }
}

function compare() {
  const baselineDir = arg('baseline', 'baseline');
  const currentDir = arg('current', 'shots');
  const diffDir = arg('diff', 'diffs');
  const maxRatio = parseFloat(arg('max-diff-ratio', '0.01'));
  mkdirSync(diffDir, { recursive: true });

  const names = readdirSync(baselineDir).filter((f) => f.endsWith('.png'));
  if (names.length === 0) throw new Error(`no baseline PNGs in ${baselineDir}`);
  let failures = 0;
  for (const file of names) {
    const currentPath = join(currentDir, file);
    if (!existsSync(currentPath)) {
      console.log(`FAIL ${file}: missing current screenshot`);
      failures += 1;
      continue;
    }
    const a = PNG.sync.read(readFileSync(join(baselineDir, file)));
    const b = PNG.sync.read(readFileSync(currentPath));
    if (a.width !== b.width || a.height !== b.height) {
      console.log(
        `FAIL ${file}: size ${a.width}x${a.height} -> ${b.width}x${b.height} (layout shift)`);
      failures += 1;
      continue;
    }
    const diff = new PNG({ width: a.width, height: a.height });
    const changed = pixelmatch(a.data, b.data, diff.data, a.width, a.height, {
      threshold: 0.1,
    });
    const ratio = changed / (a.width * a.height);
    const pct = (ratio * 100).toFixed(3);
    if (ratio > maxRatio) {
      writeFileSync(join(diffDir, file), PNG.sync.write(diff));
      console.log(`FAIL ${file}: ${pct}% pixels differ (limit ${maxRatio * 100}%)`);
      failures += 1;
    } else {
      console.log(`ok   ${file}: ${pct}% pixels differ`);
    }
  }
  if (failures > 0) {
    console.log(`${failures} page(s) exceeded the visual-diff threshold; diffs in ${diffDir}/`);
    process.exit(1);
  }
}

const cmd = process.argv[2];
if (cmd === 'shoot') {
  await shoot();
} else if (cmd === 'compare') {
  compare();
} else {
  console.error('usage: node visual.mjs shoot|compare [--flags]');
  process.exit(2);
}
