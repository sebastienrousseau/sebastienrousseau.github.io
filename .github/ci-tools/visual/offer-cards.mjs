// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Check all three work cards, their links and hover/focus behavior at narrow and wide sizes.
import { existsSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const route = process.argv[3] || '/';
const chrome = process.env.CHROME_PATH || ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium'].find(existsSync);
if (!chrome) throw new Error('Chrome not found; set CHROME_PATH');
const browser = await puppeteer.launch({
  executablePath: chrome,
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const problems = [];
try {
  for (const scheme of ['light', 'dark']) {
    const page = await browser.newPage();
    await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
    for (const width of [320, 768, 1024, 1920, 3840]) {
      await page.setViewport({ width, height: 900 });
      await page.goto(new URL(route, base).href, { waitUntil: 'networkidle0' });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForSelector('.offer-card .offer-link');
      const cards = await page.$$('.offer-card');
      if (cards.length !== 3) throw new Error(`Expected three cards; got ${cards.length}`);
      const frames = await page.evaluate(() => {
        const cards = document.querySelector('.offer-cards').getBoundingClientRect();
        const terminal = document.querySelector('.offer-media').getBoundingClientRect();
        const heading = document.querySelector('.offer-headline').getBoundingClientRect();
        const section = document.querySelector('.feat.offer').getBoundingClientRect();
        const nav = document.querySelector('.ap-nav .wrap');
        const navRect = nav.getBoundingClientRect();
        const navStyle = getComputedStyle(nav);
        const navLeft = navRect.left + parseFloat(navStyle.paddingLeft);
        const navRight = navRect.right - parseFloat(navStyle.paddingRight);
        const lines = [...document.querySelectorAll('.artefact-code :is(.artefact-comment, .artefact-cmd, .artefact-ok)')];
        return { cards: { left: cards.left, right: cards.right },
          terminal: { left: terminal.left, right: terminal.right }, headingLeft: heading.left,
          navLeft, navRight, sectionLeft: section.left, sectionRight: section.right,
          viewportWidth: document.documentElement.clientWidth,
          blockLines: lines.filter((line) => getComputedStyle(line).display !== 'inline').length };
      });
      if (Math.abs(frames.cards.left - frames.terminal.left) > 1 ||
          Math.abs(frames.cards.right - frames.terminal.right) > 1 ||
          Math.abs(frames.cards.left - frames.headingLeft) > 1 ||
          Math.abs(frames.cards.left - frames.navLeft) > 2 ||
          Math.abs(frames.cards.right - frames.navRight) > 2 ||
          Math.abs(frames.sectionLeft) > 2 ||
          Math.abs(frames.sectionRight - frames.viewportWidth) > 2 || frames.blockLines) {
        problems.push(`${scheme} ${width}px: terminal frame or spacing ${JSON.stringify(frames)}`);
      }
      const rects = [];
      for (const [index, card] of cards.entries()) {
        await page.mouse.move(0, 0);
        const link = await card.$('.offer-link');
        if (!link) throw new Error(`Missing card ${index + 1} link`);
        await link.scrollIntoView();
        const before = await card.evaluate((el) => {
          const r = el.getBoundingClientRect();
          return { y: r.y + window.scrollY, width: r.width, height: r.height };
        });
        rects.push(before);
        await link.hover();
        await new Promise((resolve) => setTimeout(resolve, 220));
        const result = await card.evaluate((el) => {
          const link = el.querySelector('.offer-link');
          const arrow = link.querySelector('.link-arrow');
          const label = link.querySelector('.link-label');
          const r = el.getBoundingClientRect();
          const a = link.getBoundingClientRect();
          const contrast = (node) => {
            const canvas = document.createElement('canvas');
            canvas.width = canvas.height = 1;
            const ctx = canvas.getContext('2d');
            const layers = [];
            for (let parent = node; parent; parent = parent.parentElement) {
              layers.push(getComputedStyle(parent).backgroundColor);
            }
            ctx.fillStyle = '#fff';
            ctx.fillRect(0, 0, 1, 1);
            for (const color of layers.reverse()) {
              ctx.fillStyle = color;
              ctx.fillRect(0, 0, 1, 1);
            }
            const bg = [...ctx.getImageData(0, 0, 1, 1).data].slice(0, 3);
            ctx.fillStyle = getComputedStyle(node).color;
            ctx.fillRect(0, 0, 1, 1);
            const fg = [...ctx.getImageData(0, 0, 1, 1).data].slice(0, 3);
            const luminance = (rgb) => {
              const [red, green, blue] = rgb.map((value) => value / 255)
                .map((value) => value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4);
              return .2126 * red + .7152 * green + .0722 * blue;
            };
            const l1 = luminance(bg);
            const l2 = luminance(fg);
            return (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
          };
          return {
            rect: { x: r.x, y: r.y + window.scrollY, width: r.width, height: r.height },
            linkRect: { left: a.left, right: a.right, height: a.height },
            backgroundImage: getComputedStyle(link).backgroundImage,
            arrowDecoration: getComputedStyle(arrow).textDecorationLine,
            arrowMatrix: getComputedStyle(arrow).transform,
            direction: getComputedStyle(el).direction,
            labelDecoration: getComputedStyle(label).textDecorationLine,
            cardBackground: getComputedStyle(el).backgroundColor,
            sectionBackground: getComputedStyle(el.closest('.offer')).backgroundColor,
            textContrast: [contrast(el.querySelector('h3')), contrast(el.querySelector('p')), contrast(label)],
            arrowContrast: contrast(arrow),
            overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
          };
        });
        const epsilon = 1;
        if (result.overflow || result.linkRect.left < result.rect.x - epsilon ||
            result.linkRect.right > result.rect.x + result.rect.width + epsilon ||
            result.linkRect.height < 44 || result.backgroundImage !== 'none' ||
            result.arrowDecoration !== 'none' || !result.labelDecoration.includes('underline') ||
            result.cardBackground === result.sectionBackground ||
            result.textContrast.some((value) => value < 7) || result.arrowContrast < 3 ||
            (result.direction === 'rtl' && !result.arrowMatrix.startsWith('matrix(-1,')) ||
            Math.abs(result.rect.y - before.y) > epsilon || Math.abs(result.rect.height - before.height) > epsilon) {
          problems.push(`${scheme} ${width}px card ${index + 1}: ${JSON.stringify(result)}`);
        }
        await link.focus();
        const focus = await link.evaluate((el) => getComputedStyle(el).outlineStyle);
        if (focus === 'none') problems.push(`${scheme} ${width}px card ${index + 1}: no focus outline`);
      }
      if (width > 960 && rects.some((r) => Math.abs(r.y - rects[0].y) > 1 || Math.abs(r.height - rects[0].height) > 1)) {
        problems.push(`${scheme} ${width}px: cards are not aligned and equally tall`);
      }
      console.log(`${scheme} ${width}px: checked three work cards`);
    }
    await page.close();
  }
} finally {
  await browser.close();
}
if (problems.length) throw new Error(problems.join('\n'));
console.log('Work cards pass layout, AAA text contrast and hover/focus checks.');
