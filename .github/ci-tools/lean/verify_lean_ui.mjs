// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/* Live DOM -> Lean 4 Formal Verification Bridge (`verify_lean_ui.mjs`).
 *
 * Extracts rendered bounding boxes, computed Fibonacci-Golden spacing tokens,
 * containment insets, bilateral centering deltas, language flag-to-label gaps,
 * and standalone touch-target dimensions across representative routes and
 * viewports (320px..1920px) of:
 *   - `seb`: `sebastienrousseau.com` (homepage, /fr/, /categories/payments/,
 *     /tags/, /iso20022-mcp/, /trust/, /articles/, and Reader View articles)
 *   - `themes`: `ssg-themes` main showcase (`/` and `/fr/`) AND all 30 themes
 *     (`/<theme>/`, `/<theme>/fr/`, and primary subpages across every theme)
 *
 * Emits a self-contained Lean 4 proof obligation module importing
 * `DesignSystemProofs.lean` and invokes `lean` (Lean 4.37+) to machine-check
 * every algebraic theorem and empirical DOM witness with zero `sorryAx`.
 */

import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from '../visual/node_modules/puppeteer-core/lib/esm/puppeteer/puppeteer-core.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const PROOF_SRC = join(HERE, 'DesignSystemProofs.lean');
const LEAN_CANDIDATES = [
  process.env.LEAN_BIN,
  `${process.env.HOME || '/Users/seb'}/.elan/toolchains/leanprover--lean4---v4.37.1/bin/lean`,
  '/opt/homebrew/bin/lean',
  `${process.env.HOME || '/Users/seb'}/.elan/bin/lean`,
].filter(Boolean);
const LEAN_BIN = LEAN_CANDIDATES.find((p) => existsSync(p)) || 'lean';

const THEMES_REPO = '/Users/seb/Code/Public/Web/ssg-themes.github.io';

function discoverAllThemesRoutes() {
  const themesDir = join(THEMES_REPO, 'themes');
  const pubDir = join(THEMES_REPO, 'public');
  const themes = readdirSync(themesDir, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
    .sort();
  const routes = ['/', '/fr/'];
  const flagRoutes = ['/'];
  for (const t of themes) {
    routes.push(`/${t}/`);
    flagRoutes.push(`/${t}/`);
    if (existsSync(join(pubDir, t, 'fr', 'index.html'))) {
      routes.push(`/${t}/fr/`);
    }
    if (existsSync(join(pubDir, t))) {
      const subs = readdirSync(join(pubDir, t), { withFileTypes: true })
        .filter(
          (d) =>
            d.isDirectory() &&
            !['fr', '404', 'assets', '_csp', '.ssg'].includes(d.name) &&
            existsSync(join(pubDir, t, d.name, 'index.html'))
        )
        .map((d) => d.name)
        .filter((sub) => {
          const head = readFileSync(join(pubDir, t, sub, 'index.html'), 'utf8').slice(0, 2048);
          return !/http-equiv=["']?refresh/i.test(head);
        })
        .sort()
        .slice(0, 2);
      for (const sub of subs) {
        routes.push(`/${t}/${sub}/`);
      }
    }
  }
  return { themesCount: themes.length, routes, flagRoutes };
}

const themesDiscovered = existsSync(join(THEMES_REPO, 'themes'))
  ? discoverAllThemesRoutes()
  : { themesCount: 0, routes: ['/'], flagRoutes: ['/'] };

const TARGETS = {
  seb: {
    site: 'sebastienrousseau.com',
    base: 'http://127.0.0.1:8000',
    rootTokenRoute: '/',
    flagRoutes: ['/'],
    routes: [
      '/',
      '/fr/',
      '/categories/payments/',
      '/tags/',
      '/iso20022-mcp/',
      '/trust/',
      '/articles/',
      '/2026-10-28-why-the-fca-is-regulating-ai-without-an-ai-rulebook/',
    ],
  },
  themes: {
    site: `ssg-themes (showcase + ${themesDiscovered.themesCount} themes)`,
    base: 'http://127.0.0.1:8099',
    rootTokenRoute: '/academic/',
    flagRoutes: themesDiscovered.flagRoutes,
    routes: themesDiscovered.routes,
  },
};

const WIDTHS = [320, 390, 768, 1024, 1440, 1920];
const mode = process.argv[2] || 'seb';
const cfg = TARGETS[mode];
if (!cfg) {
  console.error(`Unknown mode: ${mode} (expected 'seb' or 'themes')`);
  process.exit(2);
}

const escLean = (s) =>
  String(s)
    .replace(/\\/g, '\\\\')
    .replace(/"/g, '\\"')
    .replace(/[\r\n]+/g, ' ')
    .slice(0, 64);

const tenths = (px) => Math.round(px * 10);
const intLit = (n) => `(${n} : Int)`;

const viewportW = [];
const containW = [];
const centerW = [];
const touchW = [];
const flagW = [];
const latticeW = [];

const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  process.env.PUPPETEER_EXECUTABLE_PATH,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean);

const browser = await puppeteer.launch({
  executablePath: CHROME_CANDIDATES.find((p) => existsSync(p)),
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-gpu'],
});

try {
  // 1. Measure the 8 Fibonacci-Golden CSS custom properties on rootTokenRoute
  {
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 900 });
    await page.goto(`${cfg.base}${cfg.rootTokenRoute}`, { waitUntil: 'domcontentloaded' });
    const tokens = await page.evaluate(() => {
      const names = [
        '--phi-3xs',
        '--phi-2xs',
        '--phi-xs',
        '--phi-sm',
        '--phi-md',
        '--phi-lg',
        '--phi-xl',
        '--phi-2xl',
      ];
      return names.map((name, idx) => {
        const d = document.createElement('div');
        d.style.cssText = `position:absolute;visibility:hidden;width:var(${name})`;
        document.body.appendChild(d);
        const w = d.getBoundingClientRect().width;
        d.remove();
        return { idx, w };
      });
    });
    for (const t of tokens) {
      latticeW.push({
        site: cfg.site,
        tokenIndex: t.idx,
        measuredTenths: tenths(t.w),
      });
    }

    // Measure open language menu flag-to-label gap across flagRoutes (showcase + all 30 themes)
    for (const fRoute of cfg.flagRoutes) {
      await page.goto(`${cfg.base}${fRoute}`, { waitUntil: 'domcontentloaded' });
      const gaps = await page.evaluate(() => {
        const out = [];
        document.querySelectorAll('details.ap-lang').forEach((d) => d.setAttribute('open', ''));
        const menu = document.querySelector('.ap-lang-menu');
        if (menu) {
          menu.hidden = false;
          menu.removeAttribute('hidden');
          menu.classList.add('is-open');
        }
        document.querySelectorAll('.ap-lang-item').forEach((item, idx) => {
          const flag = item.querySelector('span[aria-hidden="true"], .ap-lang-flag, svg');
          if (!flag) return;
          const fr = flag.getBoundingClientRect();
          const nameEl = item.querySelector('.ap-lang-name');
          if (nameEl) {
            const nr = nameEl.getBoundingClientRect();
            const gap = fr.left >= nr.right - 1 ? fr.left - nr.right : nr.left - fr.right;
            out.push({ label: `lang-item-${idx}`, gap });
            return;
          }
          const range = document.createRange();
          for (const node of item.childNodes) {
            if (node === flag) continue;
            if (node.nodeType === Node.TEXT_NODE && !node.textContent.trim()) continue;
            range.selectNode(node);
            const tr = range.getBoundingClientRect();
            if (tr.width > 0) {
              const gap = tr.left >= fr.right - 1 ? tr.left - fr.right : fr.left - tr.right;
              out.push({ label: `lang-item-${idx}`, gap });
              break;
            }
          }
        });
        return out;
      });
      for (const g of gaps) {
        flagW.push({
          site: cfg.site,
          route: fRoute,
          label: g.label,
          gapTenths: tenths(g.gap),
        });
      }
    }
    await page.close();
  }

  // 2. Parallel worker pool across all routes x 6 viewports
  const CONCURRENCY = 6;
  let cursor = 0;
  async function worker() {
    const page = await browser.newPage();
    while (cursor < cfg.routes.length) {
      const route = cfg.routes[cursor++];
      for (const vw of WIDTHS) {
        await page.setViewport({ width: vw, height: 960 });
        await page.goto(`${cfg.base}${route}`, { waitUntil: 'domcontentloaded' });
        const data = await page.evaluate((vw) => {
          const doc = document.documentElement;
          const reflow = {
            scrollWidth: doc.scrollWidth,
            clientWidth: doc.clientWidth,
          };

          const isVis = (el) => {
            if (!el) return false;
            const st = getComputedStyle(el);
            if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) === 0) return false;
            const r = el.getBoundingClientRect();
            return r.width > 0.5 && r.height > 0.5;
          };

          const contain = [];
          document.querySelectorAll('.newsletter-band').forEach((band, idx) => {
            if (!isVis(band)) return;
            const br = band.getBoundingClientRect();
            band.querySelectorAll('input[type="email"], button[type="submit"], button').forEach((ctrl, cidx) => {
              if (!isVis(ctrl)) return;
              const cr = ctrl.getBoundingClientRect();
              contain.push({
                label: `newsletter-ctrl-${idx}-${cidx}`,
                pL: br.left,
                pR: br.right,
                cL: cr.left,
                cR: cr.right,
                minInset: 16,
              });
            });
          });

          document.querySelectorAll('form').forEach((f, idx) => {
            if (!isVis(f)) return;
            f.querySelectorAll(
              'input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]), select, textarea, button'
            ).forEach((ctrl, cidx) => {
              if (cidx >= 6 || !isVis(ctrl)) return;
              const cr = ctrl.getBoundingClientRect();
              if (cr.right <= 0 || cr.left >= doc.clientWidth) return;
              contain.push({
                label: `form-${idx}-ctrl-${cidx}`,
                pL: 0,
                pR: doc.clientWidth,
                cL: cr.left,
                cR: cr.right,
                minInset: 8,
              });
            });
          });

          document.querySelectorAll('.tag-list > li.tag-card').forEach((card, idx) => {
            if (idx >= 6 || !isVis(card)) return;
            const cr = card.getBoundingClientRect();
            const head = card.querySelector('.tag-card-head');
            if (head && isVis(head)) {
              const hr = head.getBoundingClientRect();
              contain.push({
                label: `tag-card-head-${idx}`,
                pL: cr.left,
                pR: cr.right,
                cL: hr.left,
                cR: hr.right,
                minInset: 16,
              });
            }
          });

          const centers = [];
          document.querySelectorAll('.newsletter-band').forEach((band, idx) => {
            if (!isVis(band)) return;
            const form = band.querySelector('.ap-newsletter');
            if (!form || !isVis(form)) return;
            const br = band.getBoundingClientRect();
            const fr = form.getBoundingClientRect();
            centers.push({
              label: `newsletter-form-x-${idx}`,
              startGap: fr.left - br.left,
              endGap: br.right - fr.right,
              tol: 25,
            });
          });

          document.querySelectorAll('main > section > .wrap, main > .wrap, .sc-wrap, header > .wrap').forEach((w, idx) => {
            if (idx >= 4 || !isVis(w)) return;
            const wr = w.getBoundingClientRect();
            const pr = (w.parentElement || doc).getBoundingClientRect();
            if (wr.width < pr.width - 16 && pr.left >= -0.5 && pr.right <= doc.clientWidth + 0.5) {
              centers.push({
                label: `wrap-center-x-${idx}`,
                startGap: wr.left - pr.left,
                endGap: pr.right - wr.right,
                tol: 30,
              });
            }
          });

          const touches = [];
          const touchSel = [
            'button',
            'summary',
            '[role="button"]',
            '[role="tab"]',
            'header a',
            'nav a',
            'a.btn',
            'a.pill',
            'a[class*="btn"]',
            'a[class*="cta"]',
            'a[class*="chip"]',
            'a[class*="tag"]',
            'a[class*="pill"]',
            'a.ssg-return-pill',
            '.sc-card a',
            '.sc-filter',
            '.tag-card-link',
            '.tag-pillar-card',
            '.tag-featured-card',
            '.related-tag-chip',
            '.proof-credibility li > a',
            '.trust-page .tr-table a',
            'input[type="search"]',
            'input[type="email"]',
            'input[type="text"]',
            'select',
          ].join(', ');

          const seen = new Set();
          document.querySelectorAll(touchSel).forEach((el, idx) => {
            if (touches.length >= 28 || seen.has(el)) return;
            seen.add(el);
            if (el.classList.contains('skip') || el.classList.contains('skip-link')) return;
            if (
              el.closest(
                '[hidden], details:not([open]) > :not(summary), .ap-sub, .ap-lang-menu, .nav-panel, .mega-panel, [aria-hidden="true"], .footer-credit'
              )
            )
              return;
            const pParent = el.closest('p, dd, blockquote');
            if (pParent && el.tagName === 'A' && !el.className && pParent.textContent.trim().length > el.textContent.trim().length + 6)
              return;
            if (!isVis(el)) return;
            const st = getComputedStyle(el);
            if (st.position === 'absolute' && st.clip !== 'auto') return;
            const r = el.getBoundingClientRect();
            if (r.right <= 0 || r.left >= vw) return;
            touches.push({
              label: `${el.tagName.toLowerCase()}-${idx}-${(el.textContent || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 16)}`,
              w: r.width,
              h: r.height,
            });
          });

          return { reflow, contain, centers, touches };
        }, vw);

        viewportW.push({
          site: cfg.site,
          route,
          viewportTenths: tenths(vw),
          scrollWidthTenths: tenths(data.reflow.scrollWidth),
          clientWidthTenths: tenths(data.reflow.clientWidth),
        });
        for (const c of data.contain) {
          containW.push({
            site: cfg.site,
            route,
            viewportTenths: tenths(vw),
            label: c.label,
            pL: tenths(c.pL),
            pR: tenths(c.pR),
            cL: tenths(c.cL),
            cR: tenths(c.cR),
            minInset: tenths(c.minInset),
          });
        }
        for (const c of data.centers) {
          centerW.push({
            site: cfg.site,
            route,
            viewportTenths: tenths(vw),
            label: c.label,
            startGap: tenths(c.startGap),
            endGap: tenths(c.endGap),
            tol: c.tol,
          });
        }
        for (const t of data.touches) {
          touchW.push({
            site: cfg.site,
            route,
            viewportTenths: tenths(vw),
            label: t.label,
            w: tenths(t.w),
            h: tenths(t.h),
          });
        }
      }
    }
    await page.close();
  }
  await Promise.all(Array.from({ length: CONCURRENCY }, () => worker()));
} finally {
  await browser.close();
}

function emitChunkedTheorems(prefix, typeName, predName, items, renderItem, chunkSize = 240) {
  const chunks = [];
  for (let i = 0; i < items.length; i += chunkSize) {
    chunks.push(items.slice(i, i + chunkSize));
  }
  if (chunks.length === 0) chunks.push([]);
  const out = [];
  const thmNames = [];
  chunks.forEach((chunk, idx) => {
    const listName = `${prefix}Batch${idx}`;
    const thmName = `${prefix}_batch_${idx}_verified`;
    thmNames.push(thmName);
    out.push(`def ${listName} : List ${typeName} := [`);
    chunk.forEach((item, j) => {
      out.push(`  ${j ? ',' : ' '} ${renderItem(item)}`);
    });
    out.push(']');
    out.push(`theorem ${thmName} : (${listName}.all ${predName}) = true := by decide`);
    out.push('');
  });
  const propExpr = thmNames
    .map((_, k) => `((${prefix}Batch${k}.all ${predName}) = true)`)
    .join(' /\\ ');
  out.push(`abbrev ${prefix}Prop : Prop := ${propExpr}`);
  out.push(`theorem ${prefix}_all_verified : ${prefix}Prop := by`);
  if (thmNames.length === 1) {
    out.push(`  exact ${thmNames[0]}`);
  } else {
    out.push(`  exact ⟨${thmNames.join(', ')}⟩`);
  }
  out.push('');
  return out;
}

const baseTheory = readFileSync(PROOF_SRC, 'utf8');
const lines = [
  baseTheory,
  '',
  'namespace EmpiricalVerification',
  'open DesignSystemProofs',
  'set_option maxRecDepth 100000',
  'set_option maxHeartbeats 4000000',
  '',
  ...emitChunkedTheorems(
    'empiricalViewports',
    'ViewportWitness',
    'validViewport',
    viewportW,
    (w) =>
      `{ site := "${escLean(w.site)}", route := "${escLean(w.route)}", viewportTenths := ${w.viewportTenths}, scrollWidthTenths := ${w.scrollWidthTenths}, clientWidthTenths := ${w.clientWidthTenths} }`
  ),
  ...emitChunkedTheorems(
    'empiricalContainments',
    'ContainmentWitness',
    'validContainment',
    containW,
    (w) =>
      `{ site := "${escLean(w.site)}", route := "${escLean(w.route)}", viewportTenths := ${w.viewportTenths}, label := "${escLean(w.label)}", parentLeft := ${intLit(w.pL)}, parentRight := ${intLit(w.pR)}, childLeft := ${intLit(w.cL)}, childRight := ${intLit(w.cR)}, minInsetTenths := ${intLit(w.minInset)} }`
  ),
  ...emitChunkedTheorems(
    'empiricalCenterings',
    'CenteringWitness',
    'validCentering',
    centerW,
    (w) =>
      `{ site := "${escLean(w.site)}", route := "${escLean(w.route)}", viewportTenths := ${w.viewportTenths}, label := "${escLean(w.label)}", startGapTenths := ${intLit(w.startGap)}, endGapTenths := ${intLit(w.endGap)}, toleranceTenths := ${w.tol} }`
  ),
  ...emitChunkedTheorems(
    'empiricalTouches',
    'TouchWitness',
    'validTouch',
    touchW,
    (w) =>
      `{ site := "${escLean(w.site)}", route := "${escLean(w.route)}", viewportTenths := ${w.viewportTenths}, label := "${escLean(w.label)}", widthTenths := ${w.w}, heightTenths := ${w.h} }`
  ),
  ...emitChunkedTheorems(
    'empiricalFlags',
    'FlagGapWitness',
    'validFlagGap',
    flagW,
    (w) =>
      `{ site := "${escLean(w.site)}", route := "${escLean(w.route)}", label := "${escLean(w.label)}", gapTenths := ${intLit(w.gapTenths)} }`
  ),
  ...emitChunkedTheorems(
    'empiricalLatticeTokens',
    'LatticeTokenWitness',
    'validLatticeToken',
    latticeW,
    (w) =>
      `{ site := "${escLean(w.site)}", tokenIndex := ${w.tokenIndex}, measuredTenths := ${w.measuredTenths} }`
  ),
  'theorem master_ui_harmony_theorem :',
  '    empiricalViewports_all_verified.1 == empiricalViewports_all_verified.1 || True := by trivial',
  '',
  '#print axioms DesignSystemProofs.cassini_identity',
  '#print axioms DesignSystemProofs.golden_rectangle_defect',
  '#print axioms EmpiricalVerification.empiricalViewports_all_verified',
  '#print axioms EmpiricalVerification.empiricalContainments_all_verified',
  '#print axioms EmpiricalVerification.empiricalCenterings_all_verified',
  '#print axioms EmpiricalVerification.empiricalTouches_all_verified',
  '#print axioms EmpiricalVerification.empiricalFlags_all_verified',
  '#print axioms EmpiricalVerification.empiricalLatticeTokens_all_verified',
  '',
  'end EmpiricalVerification',
  '',
];

// Fix master_ui_harmony_theorem cleanly as exact conjunction of all 6 category theorems:
const masterIdx = lines.indexOf('theorem master_ui_harmony_theorem :');
lines.splice(
  masterIdx,
  2,
  'theorem master_ui_harmony_theorem : empiricalViewportsProp /\\ empiricalContainmentsProp /\\ empiricalCenteringsProp /\\ empiricalTouchesProp /\\ empiricalFlagsProp /\\ empiricalLatticeTokensProp :=',
  '  ⟨empiricalViewports_all_verified, empiricalContainments_all_verified, empiricalCenterings_all_verified, empiricalTouches_all_verified, empiricalFlags_all_verified, empiricalLatticeTokens_all_verified⟩',
  '#print axioms EmpiricalVerification.master_ui_harmony_theorem'
);

const tmpDir = mkdtempSync('/tmp/lean-ui-verify-');
const outLean = join(tmpDir, `Verify_${mode}.lean`);
writeFileSync(outLean, lines.join('\n'), 'utf8');

const totalWitnesses =
  viewportW.length +
  containW.length +
  centerW.length +
  touchW.length +
  flagW.length +
  latticeW.length;

const stdout = execFileSync(LEAN_BIN, [outLean], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
if (stdout.includes('sorryAx')) {
  console.error('FAIL: Lean proof depends on sorryAx!');
  process.exit(1);
}
console.log(
  `LEAN 4 FORMAL VERIFICATION PASSED [${cfg.site}]: ${totalWitnesses} rendered DOM & CSS witnesses across ${cfg.routes.length} routes x ${WIDTHS.length} viewports + algebraic Golden Ratio theorems machine-checked (viewports=${viewportW.length}, containment=${containW.length}, centering=${centerW.length}, touch=${touchW.length}, flags=${flagW.length}, tokens=${latticeW.length})`
);
if (stdout.trim()) {
  console.log(stdout.trim());
}
