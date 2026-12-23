// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/* Rendered design-system gate (Task 3.8).
 *
 * Verifies representative routes and viewport widths from 320 to 3840px,
 * including breakpoint edges and a browser with visible scrollbars:
 *   1. Alignment: every visible h1/h2 (not centred, not inside cards/panels,
 *      article, footer, or .report-article) aligns within ±2 px of the nav
 *      content edge (.ap-nav .wrap left + padding-left) OR a centred
 *      --measure column.
 *   2. Type conformance: every visible h1,h2,h3,p,li,summary,label outside
 *      nav, footer, pre, code, svg, .mcp-term (plus known exceptions: inline
 *      code, hub terminal, homepage clock caption) has a computed font-size
 *      within ±0.6 px of one of the 14 --fs-* design-system tokens.
 *   3. Reflow (WCAG 1.4.10): document.documentElement.scrollWidth <= clientWidth.
 *   4. Article panels and body blocks match the header's content frame.
 *   5. Homepage controls stay inside their groups, do not overlap, and meet
 *      the touch-target minimum. Full-bleed bands fit the visible viewport,
 *      paper actions line up, and stacked intro rows retain their phi gap.
 */

import { existsSync } from 'node:fs';
import puppeteer from 'puppeteer-core';
import { sitemapPaths } from './sitemap-paths.mjs';

const PATHS = [
  '/',
  '/iso20022-mcp/',
  '/speaking/',
  '/trust/',
  '/case-studies/',
  '/research/',
  '/topics/',
  '/projects/',
  '/articles/',
  '/2026-10-28-why-the-fca-is-regulating-ai-without-an-ai-rulebook/',
  '/2026-12-09-agentic-payments-in-wholesale-finance-delegated-decisions-not-automated-execution/',
  '/about/',
  '/contact/',
  '/privacy/',
  '/iso20022-mcp-docs/',
  '/tags/',
  '/playlists/',
  '/labs/hsh-demo/',
  '/labs/pqc-key-sizes/',
];

const WIDTHS = [320, 390, 479, 480, 767, 768, 820, 959, 960, 1023, 1024, 1280, 1440, 1920, 2560, 3840];

const TOKENS = [
  '--fs-micro',
  '--fs-meta',
  '--fs-small',
  '--fs-ui',
  '--fs-body',
  '--fs-prose',
  '--fs-lead',
  '--fs-h4',
  '--fs-h3',
  '--fs-h2-prose',
  '--fs-h2',
  '--fs-h1',
  '--fs-display',
  '--fs-stat',
];

const CHROME_ARGS = [
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--blink-settings=preferredColorScheme=1',
  '--force-prefers-reduced-motion',
  '--disable-features=OverlayScrollbar',
  '--disable-lcd-text',
  '--font-render-hinting=none',
];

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

async function auditPageAtWidths(browser, base, baseHost, path, widths = WIDTHS, height = 900) {
  const failures = [];
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  await page.setBypassCSP(true);
  await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: 'light' }]);
  await page.setRequestInterception(true);
  page.on('request', (req) => {
    let host = '';
    try {
      host = new URL(req.url()).host;
    } catch {
      /* data:/about: URLs - allow */
    }
    if (host === '' || host === baseHost) req.continue();
    else req.abort('blockedbyclient');
  });

  try {
    let loaded = false;
    for (const width of widths) {
      await page.setViewport({ width, height, deviceScaleFactor: 1 });
      if (!loaded) {
        const response = await page.goto(`${base}${path}`, { waitUntil: 'networkidle0', timeout: 60000 });
        if (!response || !response.ok()) {
          failures.push({ path, width, kind: 'http', selector: 'document', detail: `HTTP ${response?.status() ?? 'no response'}` });
          break;
        }
        loaded = true;
      }
      await page.evaluate(() => document.fonts.ready);
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const res = await page.evaluate((tokenNames, allSpacing) => {
        const errs = [];
        const docEl = document.documentElement;
        const cw = docEl.clientWidth;
        const sw = docEl.scrollWidth;
        if (sw > cw) {
          errs.push({
            kind: 'reflow',
            selector: 'documentElement',
            detail: `scrollWidth ${sw} > clientWidth ${cw}`,
          });
        }

        const remPx = parseFloat(getComputedStyle(docEl).fontSize) || 16;
        const rootCs = getComputedStyle(docEl);

        function evalTerm(term) {
          const s = term.trim();
          if (s.endsWith('rem')) return parseFloat(s) * remPx;
          if (s.endsWith('vw')) return (parseFloat(s) * window.innerWidth) / 100;
          if (s.endsWith('px')) return parseFloat(s);
          return NaN;
        }

        function evalExpr(expr) {
          const s = expr.trim();
          // CSS math requires spaces around + and -; reject malformed e.g. "1.125rem+ 0.5vw"
          if (/[0-9a-z%][+-]|[+-][0-9a-z.]/i.test(s)) return NaN;
          const parts = s.split(/\s+\+\s+/);
          let sum = 0;
          for (const p of parts) {
            const v = evalTerm(p);
            if (!Number.isFinite(v)) return NaN;
            sum += v;
          }
          return sum;
        }

        function evalCssProp(name) {
          const raw = rootCs.getPropertyValue(name).trim();
          if (!raw) return NaN;
          if (raw.startsWith('clamp(') && raw.endsWith(')')) {
            const inner = raw.slice(6, -1);
            const segs = inner.split(',');
            if (segs.length !== 3) return NaN;
            const lo = evalExpr(segs[0]);
            const mid = evalExpr(segs[1]);
            const hi = evalExpr(segs[2]);
            if (!Number.isFinite(lo) || !Number.isFinite(mid) || !Number.isFinite(hi)) return NaN;
            return Math.min(hi, Math.max(lo, mid));
          }
          return evalExpr(raw);
        }

        const tokenPx = {};
        for (const t of tokenNames) {
          tokenPx[t] = evalCssProp(t);
        }
        const measureWidth = evalCssProp('--measure');
        const padX = evalCssProp('--pad-x');

        // Shared spacing tokens must resolve to the 4px grid at this viewport.
        for (const name of ['--pad-x', '--profile-unit', '--profile-gap']) {
          const owner = name === '--pad-x' ? document.documentElement : document.querySelector('.profile-home-shell');
          if (!owner || !getComputedStyle(owner).getPropertyValue(name).trim()) continue;
          const probe = document.createElement('div');
          probe.style.cssText = `position:absolute;visibility:hidden;width:var(${name})`;
          owner.appendChild(probe);
          const width = probe.getBoundingClientRect().width;
          probe.remove();
          if (width > 0 && Math.abs(width / 4 - Math.round(width / 4)) > 0.02) {
            errs.push({ kind: 'spacing-grid', selector: name, detail: `${width.toFixed(2)}px is not a multiple of 4px` });
          }
        }

        const tokenValues = Object.values(tokenPx).filter((v) => Number.isFinite(v) && v > 0);

        function isVisible(el) {
          if (el.closest('[hidden], template, .sr-only, .visually-hidden')) return false;
          const closedDetails = el.closest('details:not([open])');
          if (closedDetails) {
            const sum = closedDetails.querySelector(':scope > summary');
            if (!sum || !sum.contains(el)) return false;
          }
          let cur = el;
          while (cur && cur.nodeType === 1) {
            const cs = getComputedStyle(cur);
            if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) {
              return false;
            }
            if (cs.clip === 'rect(0px, 0px, 0px, 0px)' || cs.clipPath === 'inset(50%)') {
              return false;
            }
            cur = cur.parentElement;
          }
          const r = el.getBoundingClientRect();
          return r.width > 1 && r.height > 1;
        }

        function describeEl(el) {
          const tag = el.tagName.toLowerCase();
          const id = el.id ? `#${el.id}` : '';
          const cls =
            typeof el.className === 'string' && el.className.trim()
              ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.')
              : '';
          const parent = el.parentElement;
          const pCls =
            parent && typeof parent.className === 'string' && parent.className.trim()
              ? parent.tagName.toLowerCase() + '.' + parent.className.trim().split(/\s+/)[0] + ' > '
              : '';
          return `${pCls}${tag}${id}${cls}`;
        }

        // Keep visible controls within their groups, with no overlapping hit areas.
        for (const [groupSelector, itemSelector] of [
          ['.profile-intro-actions', ':scope > :is(a, button)'],
          ['.read-as-group', ':scope > button'],
          ['.feature-column', '.feature-action .pill'],
          ['.ap-newsletter-row', ':scope > :is(button, input:not([type="hidden"]))'],
        ]) {
          for (const group of document.querySelectorAll(groupSelector)) {
            if (!isVisible(group)) continue;
            const bounds = group.getBoundingClientRect();
            const controls = [...group.querySelectorAll(itemSelector)].filter(isVisible);
            for (const control of controls) {
              const rect = control.getBoundingClientRect();
              if (rect.left < bounds.left - 1 || rect.right > bounds.right + 1 || rect.top < bounds.top - 1 || rect.bottom > bounds.bottom + 1) {
                errs.push({ kind: 'control-containment', selector: describeEl(control), detail: `outside ${groupSelector}` });
              }
              if (rect.height < 44 - 1 || rect.width < 44 - 1) {
                errs.push({ kind: 'touch-target', selector: describeEl(control), detail: `${rect.width.toFixed(1)} × ${rect.height.toFixed(1)}px` });
              }
            }
            for (let i = 0; i < controls.length; i++) {
              for (let j = i + 1; j < controls.length; j++) {
                const a = controls[i].getBoundingClientRect();
                const b = controls[j].getBoundingClientRect();
                if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) {
                  errs.push({ kind: 'control-overlap', selector: describeEl(controls[i]), detail: `overlaps ${describeEl(controls[j])}` });
                }
              }
            }
          }
        }

        const shell = document.querySelector('.profile-home-shell');
        const intro = document.querySelector('.profile-home-shell .home-intro');
        const actions = document.querySelector('.profile-intro-actions');
        const sidebar = document.querySelector('.profile-home-sidebar');
        if (shell && intro && actions && sidebar && isVisible(actions) && isVisible(sidebar)) {
          const introRect = intro.getBoundingClientRect();
          const actionRect = actions.getBoundingClientRect();
          const sidebarRect = sidebar.getBoundingClientRect();
          if (sidebarRect.top >= introRect.bottom - 1) {
            const rowGap = parseFloat(getComputedStyle(shell).rowGap) || 0;
            const actualGap = sidebarRect.top - actionRect.bottom;
            if (rowGap < 16 || actualGap < rowGap - 1) {
              errs.push({ kind: 'intro-spacing', selector: describeEl(sidebar), detail: `gap=${actualGap.toFixed(1)}px, grid gap=${rowGap.toFixed(1)}px` });
            }
            const probe = document.createElement('div');
            probe.style.cssText = 'position:absolute;visibility:hidden;width:var(--profile-unit)';
            shell.appendChild(probe);
            const unit = probe.getBoundingClientRect().width;
            probe.remove();
            if (unit > 0 && (Math.abs(rowGap / 4 - Math.round(rowGap / 4)) > 0.02 || rowGap < unit)) {
              errs.push({ kind: 'intro-proportion', selector: describeEl(shell), detail: `gap=${rowGap.toFixed(1)}px, unit=${unit.toFixed(1)}px` });
            }
          }
        }
        // Bands and the video's painted media run edge to edge; the video
        // keeps its box, so its media is what must reach both edges. The
        // still and the video are checked apart: when only the still
        // widened, it showed around a column-wide video.
        for (const selector of ['.profile-home-story .read-as', '.profile-home-story .feat.offer', '.profile-home-story .feat-card-visual > img']) {
          const el = document.querySelector(selector);
          if (!el || !isVisible(el)) continue;
          const rect = el.getBoundingClientRect();
          if (Math.abs(rect.left) > 2.2 || Math.abs(rect.right - cw) > 2.2) {
            errs.push({ kind: 'full-bleed', selector, detail: `section=${rect.left.toFixed(1)}–${rect.right.toFixed(1)}px vs viewport=0–${cw}px` });
          }
        }
        // main.js adds the video only when motion is allowed, and this gate
        // forces reduced motion, so a probe built the way main.js builds it
        // is laid out for one measurement and removed.
        const videoFrame = document.querySelector('.profile-home-story .feat-card-visual[data-feature-video]');
        if (videoFrame && isVisible(videoFrame) && getComputedStyle(videoFrame.querySelector(':scope > img') || videoFrame).display !== 'none') {
          const probe = document.createElement('video');
          probe.className = 'feature-video is-playing';
          probe.style.display = 'block';
          videoFrame.insertBefore(probe, videoFrame.querySelector('.feat-card-overlay'));
          const rect = probe.getBoundingClientRect();
          const still = videoFrame.querySelector(':scope > img')?.getBoundingClientRect();
          probe.remove();
          if (Math.abs(rect.left) > 2.2 || Math.abs(rect.right - cw) > 2.2 || (still && Math.abs(rect.height - still.height) > 2.2)) {
            errs.push({ kind: 'full-bleed', selector: '.feat-card-visual > video.feature-video', detail: `video=${rect.left.toFixed(1)}–${rect.right.toFixed(1)}px h=${rect.height.toFixed(1)} vs viewport=0–${cw}px` });
          }
        }
        // The latest-stories rail scrolls inside the column: its box keeps
        // the header's edges at every width (column contract).
        const rail = document.querySelector('.profile-home-story .feat-latest-grid');
        const railNav = document.querySelector('.ap-nav .wrap');
        if (rail && railNav && isVisible(rail)) {
          const box = rail.getBoundingClientRect();
          const navBox = railNav.getBoundingClientRect();
          const navStyle = getComputedStyle(railNav);
          const start = navBox.left + parseFloat(navStyle.paddingLeft || '0');
          const end = navBox.right - parseFloat(navStyle.paddingRight || '0');
          if (Math.abs(box.left - start) > 2.2 || Math.abs(box.right - end) > 2.2) {
            errs.push({ kind: 'rail-column', selector: '.profile-home-story .feat-latest-grid', detail: `rail=${box.left.toFixed(1)}–${box.right.toFixed(1)}px vs header=${start.toFixed(1)}–${end.toFixed(1)}px` });
          }
        }
        // Check visible component spacing, excluding auto margins used for
        // alignment and visually hidden accessibility controls.
        function auditSpacing(container, kind) {
          if (!container) return;
          for (const component of container.querySelectorAll('*')) {
            if (!isVisible(component)) continue;
            const style = getComputedStyle(component);
            const typed = component.computedStyleMap?.();
            for (const property of ['margin-top', 'margin-bottom', 'margin-left', 'margin-right', 'padding-top', 'padding-bottom', 'padding-left', 'padding-right', 'row-gap', 'column-gap']) {
              if (typed?.get(property)?.toString() === 'auto') continue;
              const value = parseFloat(style.getPropertyValue(property));
              // A centred full-bleed band may need half-pixel negative margins
              // to reach both viewport edges. Verify its geometry instead.
              if (value < 0 && (property === 'margin-left' || property === 'margin-right') &&
                  component.matches('.pl-stage > :is(.pl-topper, .pl-hero, .pl-band, .pl-faq, .pl-everywhere), .profile-home-story :is(.read-as, .feat.offer)')) {
                const box = component.getBoundingClientRect();
                if (Math.abs(box.left) <= 2 && Math.abs(box.right - document.documentElement.clientWidth) <= 2) continue;
              }
              // The read-as band pads its text back onto the column edges by
              // the same derived amount; reading-controls-alignment checks
              // where that text lands.
              if ((property === 'padding-left' || property === 'padding-right') &&
                  component.matches('.profile-home-story .read-as')) {
                const box = component.getBoundingClientRect();
                if (Math.abs(box.left) <= 2 && Math.abs(box.right - document.documentElement.clientWidth) <= 2) continue;
              }
              if (Number.isFinite(value) && Math.abs(value) > .1 && Math.abs(value / 4 - Math.round(value / 4)) > .03) {
                errs.push({ kind, selector: describeEl(component), detail: `${property}=${value.toFixed(2)}px` });
              }
            }
          }
        }
        if (allSpacing) auditSpacing(document.querySelector('main'), 'page-spacing-grid');
        auditSpacing(document.querySelector('.profile-home-shell'), 'home-spacing-grid');
        auditSpacing(document.querySelector('.newsroom:has(> .topic-breadcrumb)'), 'topic-spacing-grid');
        const hub = document.querySelector('.iso20022-mcp-page');
        const hubSelector = hub?.querySelector('.read-as');
        const hubHero = hub?.querySelector('.spk-hero');
        if (hubSelector && hubHero && isVisible(hubSelector)) {
          auditSpacing(hub, 'hub-spacing-grid');
          const band = hubSelector.getBoundingClientRect();
          const hero = hubHero.getBoundingClientRect();
          const nav = document.querySelector('.ap-nav .wrap');
          const content = hubSelector.querySelector('.read-as-inner');
          // The breadcrumb trail, when the page has one, is the last thing
          // above the hero; the gap is measured from it, not from the menu.
          const crumbs = document.querySelector('nav.crumbs');
          const above = crumbs && isVisible(crumbs) ? crumbs : nav;
          const gap = above ? hero.top - above.getBoundingClientRect().bottom : 0;
          if (above && gap > 48) {
            errs.push({ kind: 'hub-hero-gap', selector: '.spk-hero', detail: `space below ${above === nav ? 'navigation' : 'breadcrumb'}=${gap.toFixed(1)}px` });
          }
          if (Math.abs(band.left) > 2 || Math.abs(band.right - cw) > 2 || Math.abs(band.top - hero.bottom) > 2) {
            errs.push({ kind: 'hub-selector-band', selector: '.iso20022-mcp-page .read-as', detail: `band=${band.left.toFixed(1)}–${band.right.toFixed(1)}, gap=${(band.top - hero.bottom).toFixed(1)}px` });
          }
          if (nav && content) {
            const nr = nav.getBoundingClientRect();
            const ns = getComputedStyle(nav);
            const cr = content.getBoundingClientRect();
            const left = nr.left + parseFloat(ns.paddingLeft);
            const right = nr.right - parseFloat(ns.paddingRight);
            if (Math.abs(cr.left - left) > 2 || Math.abs(cr.right - right) > 2) {
              errs.push({ kind: 'hub-selector-frame', selector: '.read-as-inner', detail: `controls=${cr.left.toFixed(1)}–${cr.right.toFixed(1)} vs header=${left.toFixed(1)}–${right.toFixed(1)}` });
            }
          }
          if (!hubSelector.nextElementSibling?.matches('section[data-audience]')) {
            errs.push({ kind: 'hub-first-content', selector: '.read-as', detail: 'first content after selector is not an audience section' });
          } else {
            const next = hubSelector.nextElementSibling.getBoundingClientRect();
            if (Math.abs(next.top - band.bottom) > 2) {
              errs.push({ kind: 'hub-content-gap', selector: 'section[data-audience]', detail: `space after audience band=${(next.top - band.bottom).toFixed(1)}px before section padding` });
            }
          }
          const terminal = hub.querySelector('.mcp-term-body code');
          const terminalBody = hub.querySelector('.mcp-term-body');
          const inlineStandard = hub.querySelector('.spk-hero .spk-lede .spk-mono');
          if (inlineStandard && parseFloat(getComputedStyle(inlineStandard).fontSize) < parseFloat(getComputedStyle(inlineStandard.parentElement).fontSize) * .95) {
            errs.push({ kind: 'hub-inline-type', selector: '.spk-hero .spk-lede .spk-mono', detail: 'inline standard name is smaller than its surrounding text' });
          }
          if (terminal && terminalBody && (parseFloat(getComputedStyle(terminal).fontSize) < 15.9 || terminalBody.scrollWidth > terminalBody.clientWidth + 1)) {
            errs.push({ kind: 'hub-terminal-readability', selector: '.mcp-term-body', detail: `font=${getComputedStyle(terminal).fontSize}, scroll=${terminalBody.scrollWidth}/${terminalBody.clientWidth}` });
          }
          for (const group of hub.querySelectorAll('.spk-paths, .mcp-flow, .mcp-clients, .mcp-prompts')) {
            if (!isVisible(group)) continue;
            const style = getComputedStyle(group);
            const gap = parseFloat(style.columnGap);
            for (const card of group.querySelectorAll(':scope > :is(.spk-path, .mcp-step, .mcp-client, .mcp-prompt)')) {
              if (!isVisible(card)) continue;
              const cs = getComputedStyle(card);
              const padding = parseFloat(cs.paddingTop);
              if (Math.abs(padding / 4 - Math.round(padding / 4)) > .02 || (Number.isFinite(gap) && gap + 1 < padding)) {
                errs.push({ kind: 'hub-card-spacing', selector: describeEl(card), detail: `padding=${padding}px, group gap=${gap}px` });
              }
              const inner = card.querySelector('.mcp-code');
              if (inner) {
                const outerRadius = parseFloat(cs.borderTopLeftRadius);
                const innerRadius = parseFloat(getComputedStyle(inner).borderTopLeftRadius);
                if (Math.abs(innerRadius - Math.max(0, outerRadius - padding)) > 1) {
                  errs.push({ kind: 'hub-concentric-radius', selector: describeEl(inner), detail: `outer=${outerRadius}px, padding=${padding}px, inner=${innerRadius}px` });
                }
              }
            }
          }
          const table = hub.querySelector('.mcp-table');
          if (table && getComputedStyle(table).display !== 'table') {
            errs.push({ kind: 'hub-table-scrolling', selector: '.mcp-table', detail: 'table must scroll in its focusable labelled region' });
          }
          const simulator = hub.querySelector('iso20022-simulator');
          if (simulator?.shadowRoot) {
            for (const code of simulator.shadowRoot.querySelectorAll('pre.code')) {
              if (code.tabIndex !== 0 || !code.getAttribute('aria-label')) {
                errs.push({ kind: 'hub-simulator-scrolling', selector: 'iso20022-simulator pre.code', detail: 'scrollable code needs a keyboard focus target and label' });
              }
            }
            for (const highlight of simulator.shadowRoot.querySelectorAll('.mk[aria-label]:not([role])')) {
              errs.push({ kind: 'hub-simulator-label', selector: `iso20022-simulator ${describeEl(highlight)}`, detail: 'plain span has an unsupported accessible name' });
            }
          }
        }
        const paperButtons = [...document.querySelectorAll('.feature-column .feature-action .pill')].filter(isVisible);
        if (paperButtons.length === 2 && window.innerWidth >= 768) {
          const [a, b] = paperButtons.map((button) => button.getBoundingClientRect());
          if (Math.abs(a.top - b.top) > 2 || Math.abs(a.bottom - b.bottom) > 2) {
            errs.push({ kind: 'paper-action-alignment', selector: '.feature-action .pill', detail: `actions=${a.top.toFixed(1)}–${a.bottom.toFixed(1)}px and ${b.top.toFixed(1)}–${b.bottom.toFixed(1)}px` });
          }
        }
        const videoHeading = document.querySelector('.feat-card-visual[data-feature-video] .feat-card-title');
        if (videoHeading && isVisible(videoHeading)) {
          const style = getComputedStyle(videoHeading);
          if (style.backgroundColor !== 'rgba(0, 0, 0, 0)' || style.backgroundImage !== 'none') {
            errs.push({ kind: 'video-heading-backdrop', selector: describeEl(videoHeading), detail: `background=${style.backgroundColor}, image=${style.backgroundImage}` });
          }
        }

        // 2. Alignment check
        const navWrap = document.querySelector('.ap-nav .wrap');
        if (navWrap) {
          const navRect = navWrap.getBoundingClientRect();
          const navCs = getComputedStyle(navWrap);
          const navEdge = navRect.left + parseFloat(navCs.paddingLeft || '0');
          const navEnd = navRect.right - parseFloat(navCs.paddingRight || '0');
          const readingControls = document.querySelector('.profile-home-story .read-as-inner');
          if (readingControls && isVisible(readingControls)) {
            const rect = readingControls.getBoundingClientRect();
            const style = getComputedStyle(readingControls);
            const start = rect.left + parseFloat(style.paddingLeft || '0');
            const end = rect.right - parseFloat(style.paddingRight || '0');
            if (Math.abs(start - navEdge) > 2.2 || Math.abs(end - navEnd) > 2.2) {
              errs.push({ kind: 'reading-controls-alignment', selector: describeEl(readingControls), detail: `controls=${start.toFixed(1)}–${end.toFixed(1)}px vs header=${navEdge.toFixed(1)}–${navEnd.toFixed(1)}px` });
            }
          }
          const frame = document.querySelector('main.content > .wrap')
            || document.querySelector('.profile-home-shell')
            || document.querySelector('.speaking-page .spk-wrap, .trust-page .tr-wrap, .cs-stage-row, .iso20022-mcp-page .spk-wrap')
            || document.querySelector('body > main');
          if (frame && isVisible(frame)) {
            const rect = frame.getBoundingClientRect();
            const style = getComputedStyle(frame);
            let start = rect.left + parseFloat(style.paddingLeft || '0');
            let end = rect.right - parseFloat(style.paddingRight || '0');
            // The home shell intentionally spans the screen for full-bleed
            // media. Its introductory columns form the actual content frame.
            if (frame.matches('.profile-home-shell')) {
              const columns = [...frame.querySelectorAll(':scope > .profile-home-sidebar, :scope .home-intro')]
                .filter(isVisible).map((el) => el.getBoundingClientRect());
              if (columns.length) {
                start = Math.min(...columns.map((column) => column.left));
                end = Math.max(...columns.map((column) => column.right));
              }
            }
            if (Math.abs(start - navEdge) > 2.2 || Math.abs(end - navEnd) > 2.2) {
              errs.push({
                kind: 'frame-alignment',
                selector: describeEl(frame),
                detail: `frame=${start.toFixed(1)}–${end.toFixed(1)}px vs header=${navEdge.toFixed(1)}–${navEnd.toFixed(1)}px`,
              });
            }
          }
          // A matching wrapper alone can hide narrow, misaligned article panels.
          const articlePanels = document.querySelectorAll(
            'main.content > .report-wrap > :is(.article-toc, .author-card, .article-sources, .article-sigstore, .cite-popover, .reuse, .post-pagination), .report-article > :is(.author-card, .article-sources, .article-sigstore, .cite-popover, .reuse, .post-pagination), main.content .post-lead',
          );
          for (const panel of articlePanels) {
            if (!isVisible(panel)) continue;
            const rect = panel.getBoundingClientRect();
            if (Math.abs(rect.left - navEdge) > 2.2 || Math.abs(rect.right - navEnd) > 2.2) {
              errs.push({
                kind: 'article-panel-alignment',
                selector: describeEl(panel),
                detail: `panel=${rect.left.toFixed(1)}–${rect.right.toFixed(1)}px vs header=${navEdge.toFixed(1)}–${navEnd.toFixed(1)}px`,
              });
            }
          }
          const bodyBlocks = document.querySelectorAll(
            'main.content > .report-wrap:has(> :is(.article-toc, .report-article, .post-lead)) > :is(p, h2, h3, h4, h5, h6, blockquote, ul, ol, hr, pre, figure, table), main.content > .report-wrap:has(> :is(.article-toc, .report-article, .post-lead)) > .report-article > :is(p, h2, h3, h4, h5, h6, blockquote, ul, ol, hr, pre, figure, table)',
          );
          for (const block of bodyBlocks) {
            if (!isVisible(block)) continue;
            const rect = block.getBoundingClientRect();
            // Column contract: every body block, prose included, spans the
            // header's content width (no narrower reading measure).
            if (Math.abs(rect.left - navEdge) > 2.2 || Math.abs(rect.right - navEnd) > 2.2) {
              errs.push({ kind: 'article-body-alignment', selector: describeEl(block), detail: `block=${rect.left.toFixed(1)}–${rect.right.toFixed(1)}px vs header=${navEdge.toFixed(1)}–${navEnd.toFixed(1)}px` });
            }
          }
          for (const rail of document.querySelectorAll('main.content > .report-wrap > :is(.share-rail--sticky, .action-rail--sticky)')) {
            if (isVisible(rail) && getComputedStyle(rail).position !== 'static') {
              errs.push({ kind: 'article-control-overlap', selector: describeEl(rail), detail: 'article controls must remain in the content flow' });
            }
          }
          // A centred --measure column inside a padded or unpadded container:
          const measureEdgeUnpadded = Math.max(padX, (cw - measureWidth) / 2);
          const measureEdgePadded = Math.max(padX, (cw - Math.min(cw - 2 * padX, measureWidth)) / 2);

          for (const h of document.querySelectorAll('h1, h2')) {
            if (!isVisible(h)) continue;
            const cs = getComputedStyle(h);
            if (cs.textAlign === 'center' || cs.textAlign === '-webkit-center') continue;
            if (
              h.closest(
                'article, [class*=card], footer, .report-article, .offer-panel, .docs-flow, .spk-media, .spk-book-aside, .contact-aside, .author-card, .article-toc, .reuse, .cite-panel, .mcp-advisory, .mcp-explorer, .pillar-cta-section, .tr-col, .story-grid, .narrative-section, .pl-hero-copy, .result',
              )
            ) {
              continue;
            }
            const rtl = cs.direction === 'rtl';
            const edge = rtl ? h.getBoundingClientRect().right : h.getBoundingClientRect().left;
            const dNav = Math.abs(edge - (rtl ? navEnd : navEdge));
            const dMeas1 = Math.abs(edge - (rtl ? cw - measureEdgeUnpadded : measureEdgeUnpadded));
            const dMeas2 = Math.abs(edge - (rtl ? cw - measureEdgePadded : measureEdgePadded));
            const introColumn = h.closest('.home-intro .feat-hero-copy');
            const dIntro = introColumn ? Math.abs(edge - (rtl ? introColumn.getBoundingClientRect().right : introColumn.getBoundingClientRect().left)) : Infinity;
            const storyColumn = h.closest('.cs-stage-body, .cs-body-main');
            const dStory = storyColumn ? Math.abs(edge - (rtl ? storyColumn.getBoundingClientRect().right : storyColumn.getBoundingClientRect().left)) : Infinity;
            if (Math.min(dNav, dMeas1, dMeas2, dIntro, dStory) > 2.2) {
              errs.push({
                kind: 'alignment',
                selector: describeEl(h),
                detail: `edge=${edge.toFixed(1)}px vs nav=${(rtl ? navEnd : navEdge).toFixed(1)}px / measure=${(rtl ? cw - measureEdgeUnpadded : measureEdgeUnpadded).toFixed(1)}px`,
              });
            }
          }
        }

        // 3. Type conformance check
        // Known exceptions:
        //   - inline code, pre, code, svg
        //   - hub terminal (.mcp-term) and interactive web-component shadow/light controls
        //   - homepage clock caption (.feat-clock-caption, .hero-clock-caption, figcaption inside .feat-hero-stage)
        const TYPE_EXCLUDE =
          '.ap-nav, nav, footer, pre, code, svg, .mcp-term, iso20022-simulator, index-scorecard, .feat-hero-stage figcaption, .feat-clock-caption';
        for (const el of document.querySelectorAll('h1, h2, h3, p, li, summary, label, button')) {
          if (!isVisible(el)) continue;
          if (el.closest(TYPE_EXCLUDE)) continue;
          // Skip elements that contain only inline code when the code sets its own em size,
          // or check the element's own computed font-size (which is unaffected by child <code>).
          const fs = parseFloat(getComputedStyle(el).fontSize);
          let matched = false;
          for (const tv of tokenValues) {
            if (Math.abs(fs - tv) <= 0.6) {
              matched = true;
              break;
            }
          }
          if (!matched) {
            errs.push({
              kind: 'type-scale',
              selector: describeEl(el),
              detail: `font-size=${fs.toFixed(2)}px not in tokens [${tokenValues.map((v) => v.toFixed(1)).join(', ')}]`,
            });
          }
        }

        return errs;
      }, TOKENS, process.argv.includes('--all-spacing'));

      for (const e of res) {
        failures.push({ path, width, ...e });
      }
    }
  } finally {
    await context.close().catch(() => {});
  }
  return failures;
}

async function main() {
  const base = arg('base', 'http://127.0.0.1:8080').replace(/\/$/, '');
  const baseHost = new URL(base).host;
  const widths = arg('widths', WIDTHS.join(',')).split(',').map(Number);
  if (widths.some((width) => !Number.isInteger(width) || width < 1)) {
    throw new Error('Widths must be positive integers');
  }
  const requestedPaths = arg('paths', '');
  let paths = requestedPaths ? requestedPaths.split(',') : PATHS;
  if (process.argv.includes('--all')) {
    const mappedPaths = await sitemapPaths(async (pathname) => {
      const response = await fetch(`${base}${pathname}`);
      if (!response.ok) throw new Error(`Cannot load sitemap ${pathname}: ${response.status}`);
      return response.text();
    });
    if (!mappedPaths.length) throw new Error('Sitemap contains no pages');
    paths = [...new Set([...PATHS, ...mappedPaths])];
  }
  const concurrency = Number(arg('concurrency', '1'));
  if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > 8) {
    throw new Error('Concurrency must be an integer between 1 and 8');
  }
  const height = Number(arg('height', '900'));
  if (!Number.isInteger(height) || height < 1) throw new Error('Height must be a positive integer');
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    args: CHROME_ARGS,
    ignoreDefaultArgs: ['--hide-scrollbars'],
  });

  const allFailures = [];
  try {
    let next = 0;
    await Promise.all(Array.from({ length: concurrency }, async () => {
      while (next < paths.length) {
        const path = paths[next++];
        const f = await auditPageAtWidths(browser, base, baseHost, path, widths, height);
        allFailures.push(...f);
        console.log(`${f.length === 0 ? 'ok  ' : 'FAIL'} ${path} (${f.length} issue${f.length === 1 ? '' : 's'})`);
      }
    }));
  } finally {
    await browser.close();
  }

  if (allFailures.length > 0) {
    console.error('\nDesign-system browser gate failures:');
    for (const f of allFailures) {
      console.error(`  [${f.kind}] ${f.path} @${f.width}px :: ${f.selector} -> ${f.detail}`);
    }
    process.exit(1);
  }
  console.log(`\nDesign-system gate passed: ${paths.length} pages x ${widths.length} widths.`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
