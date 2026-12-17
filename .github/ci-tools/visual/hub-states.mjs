// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Measure the actual button colors over their ancestor surfaces and check
// keyboard focus in both system color schemes.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const targets = [
  '.spk-hero .spk-btn-primary',
  '.spk-hero .spk-btn-ghost',
  '.read-as-btn[aria-pressed="true"]',
  '.read-as-btn[aria-pressed="false"]',
];
try {
  for (const scheme of ['light', 'dark']) {
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    await page.setViewport({ width: 1440, height: 900 });
    await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
    await page.goto(`${base}/iso20022-mcp/`, { waitUntil: 'networkidle0' });
    await page.evaluate(() => {
      const button = document.createElement('button');
      button.className = 'spk-btn spk-btn-primary test-disabled-control';
      button.disabled = true;
      button.textContent = 'Unavailable';
      document.querySelector('.iso20022-mcp-page .spk-hero').appendChild(button);
    });
    for (const selector of [...targets, '.test-disabled-control']) {
      const element = await page.$(selector);
      if (!element) throw new Error(`Missing ${selector}`);
      for (const state of selector === '.test-disabled-control' ? ['default'] : ['default', 'hover', 'focus']) {
        await page.mouse.move(0, 0);
        await element.evaluate((el) => el.blur());
        if (state === 'hover') await element.hover();
        if (state === 'focus') await element.focus();
        await new Promise((resolve) => setTimeout(resolve, 220));
        const result = await element.evaluate((el) => {
          const canvas = document.createElement('canvas');
          canvas.width = canvas.height = 1;
          const context = canvas.getContext('2d');
          const layers = [];
          for (let node = el; node; node = node.parentElement) layers.push(getComputedStyle(node).backgroundColor);
          context.fillStyle = '#fff';
          context.fillRect(0, 0, 1, 1);
          for (const color of layers.reverse()) {
            context.fillStyle = color;
            context.fillRect(0, 0, 1, 1);
          }
          const background = [...context.getImageData(0, 0, 1, 1).data].slice(0, 3);
          context.fillStyle = getComputedStyle(el).color;
          context.fillRect(0, 0, 1, 1);
          const foreground = [...context.getImageData(0, 0, 1, 1).data].slice(0, 3);
          const luminance = (rgb) => {
            const [r, g, b] = rgb.map((v) => v / 255).map((v) => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
            return .2126 * r + .7152 * g + .0722 * b;
          };
          const a = luminance(background);
          const b = luminance(foreground);
          return {
            contrast: (Math.max(a, b) + .05) / (Math.min(a, b) + .05),
            outline: getComputedStyle(el).outlineStyle,
            cursor: getComputedStyle(el).cursor,
          };
        });
        if (result.contrast < 4.5 || (state === 'focus' && result.outline === 'none') ||
            (selector === '.test-disabled-control' && result.cursor !== 'not-allowed')) {
          throw new Error(`${scheme} ${selector} ${state}: ${JSON.stringify(result)}`);
        }
      }
    }
    await context.close();
  }
  console.log('Hub button text meets 4.5:1 and keyboard focus is visible in both themes.');
} finally {
  await browser.close();
}
