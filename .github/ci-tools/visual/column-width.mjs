// Column contract: the middle column's edges are the header's content edges
// (.ap-nav > .wrap), on every layout and width. Three checks:
//  0. every outermost column frame (.wrap and the self-padded wraps) has
//     the header's content edges;
//  1. no visible text in #main starts left of, or runs past, those edges
//     (full-bleed bands may paint wider, but their text stays in the frame);
//  2. no capped block stops short of either edge. Grid and flex items may
//     still divide the column; only a fixed max-width that leaves a block
//     short fails.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const paths = [
  '/2026-05-22-uk-acid-jazz-renewal-artists-concerts-albums-2026/',
  '/ar/2026-05-22-tajaddud-alacid-jazz-fi-almamlaka-almuttahida/',
  '/',
  '/fr/',
  '/about/',
  '/contact/',
  '/articles/',
  '/categories/culture/',
  '/tags/arts-culture/',
  '/research/',
  '/projects/',
  '/speaking/',
  '/search/',
  '/privacy/',
  '/case-studies/',
];

function audit() {
  const edges = (element) => {
    const r = element.getBoundingClientRect();
    const s = getComputedStyle(element);
    return [
      r.left + parseFloat(s.paddingLeft) + parseFloat(s.borderLeftWidth),
      r.right - parseFloat(s.paddingRight) - parseFloat(s.borderRightWidth),
    ];
  };
  const nav = document.querySelector('.ap-nav > .wrap');
  const main = document.querySelector('#main');
  if (!nav || !main) return ['missing .ap-nav > .wrap or #main'];
  const [left, right] = edges(nav);
  const bad = [];
  // On the profile page #main is itself the shell (one landmark, H1 first).
  const frameSelector = '#main.profile-home-shell, #main .wrap, #main .spk-wrap, #main .tr-wrap, #main .cs-stage-row, #main .spk-hero-grid, #main .profile-home-shell';
  for (const frame of document.querySelectorAll(frameSelector)) {
    if (frame.parentElement.closest(frameSelector) || frame.getBoundingClientRect().height === 0) continue;
    const [fl, fr] = edges(frame);
    if (Math.abs(fl - left) > 1.5 || Math.abs(fr - right) > 1.5) {
      const name = `${frame.tagName.toLowerCase()}${[...frame.classList].map((c) => `.${c}`).join('')}`;
      bad.push(`frame ${name} spans ${Math.round(fl)}-${Math.round(fr)}, header ${Math.round(left)}-${Math.round(right)}`);
    }
  }
  // Media and single form controls keep their intrinsic size. A form is a
  // block like any other and answers to the contract (the newsletter form
  // fills the column).
  const skip = /^(IMG|SVG|PICTURE|VIDEO|IFRAME|SCRIPT|STYLE|TEMPLATE|BUTTON|INPUT|SELECT|TEXTAREA)$/i;
  const queue = [main];
  while (queue.length) {
    const parent = queue.shift();
    const [pl, pr] = edges(parent);
    if (Math.abs(pl - left) > 1.5 || Math.abs(pr - right) > 1.5) continue;
    for (const child of parent.children) {
      const s = getComputedStyle(child);
      if (skip.test(child.tagName) || s.display === 'none' || s.display.startsWith('inline')) continue;
      if (/fixed|absolute|sticky/.test(s.position) || s.float !== 'none') continue;
      const r = child.getBoundingClientRect();
      if (r.height === 0) continue;
      const short = r.left - pl > 2 || pr - r.right > 2;
      // A cap only counts when it is narrower than the column it sits in.
      const capped = s.maxWidth !== 'none' && !s.maxWidth.endsWith('%') && parseFloat(s.maxWidth) < pr - pl - 2;
      if (short && capped) {
        const name = `${child.tagName.toLowerCase()}${[...child.classList].map((c) => `.${c}`).join('')}`;
        bad.push(`${name} spans ${Math.round(r.left)}-${Math.round(r.right)}, header ${Math.round(left)}-${Math.round(right)} (max-width ${s.maxWidth})`);
      } else if (!short) {
        queue.push(child);
      }
    }
  }
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  const offenders = new Set();
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const host = node.parentElement;
    if (!node.textContent.trim() || !host || offenders.has(host)) continue;
    if (host.closest('[hidden], [aria-hidden="true"], dialog:not([open]), details:not([open]) > :not(summary), .visually-hidden, .sr-only, .skip-link')) continue;
    // Clip to every scrolling or clipping ancestor: text in a horizontal
    // rail is only seen through the rail's own box.
    let clipLeft = -Infinity;
    let clipRight = Infinity;
    for (let a = host.parentElement; a && a !== main.parentElement; a = a.parentElement) {
      if (getComputedStyle(a).overflowX !== 'visible') {
        const ar = a.getBoundingClientRect();
        clipLeft = Math.max(clipLeft, ar.left);
        clipRight = Math.min(clipRight, ar.right);
      }
    }
    const range = document.createRange();
    range.selectNodeContents(node);
    for (const box of range.getClientRects()) {
      const r = { left: Math.max(box.left, clipLeft), right: Math.min(box.right, clipRight) };
      // Zero-size, clipped away, or parked off-screen (left: -9999px).
      if (box.width === 0 || box.height === 0 || r.right <= r.left || box.right < 0 || box.left > innerWidth) continue;
      if (r.left < left - 1.5 || r.right > right + 1.5) {
        offenders.add(host);
        const name = `${host.tagName.toLowerCase()}${[...host.classList].map((c) => `.${c}`).join('')}`;
        bad.push(`text in ${name} spans ${Math.round(r.left)}-${Math.round(r.right)}, header ${Math.round(left)}-${Math.round(right)}`);
        break;
      }
    }
  }
  return bad;
}

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const errors = [];
try {
  for (const path of paths) {
    for (const width of [390, 768, 1440, 1920, 2560]) {
      const context = await browser.createBrowserContext();
      const page = await context.newPage();
      try {
        await page.setViewport({ width, height: 900, deviceScaleFactor: 1 });
        const response = await page.goto(`${base}${path}`, { waitUntil: 'load' });
        if (!response.ok()) throw new Error(`HTTP ${response.status()}`);
        for (const problem of await page.evaluate(audit)) errors.push(`${path} ${width}px: ${problem}`);
      } catch (error) {
        errors.push(`${path} ${width}px: ${error.message}`);
      } finally {
        await context.close();
      }
    }
  }
} finally {
  await browser.close();
}
if (errors.length) {
  console.error(errors.join('\n'));
  process.exitCode = 1;
} else {
  console.log(`column-width: ${paths.length} pages x 5 widths match the header`);
}
