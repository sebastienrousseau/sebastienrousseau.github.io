// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Exercise the actual scrolling regions and field explanations with a keyboard.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 390, height: 900 });
  await page.goto(`${base}/iso20022-mcp/`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('iso20022-simulator[data-ready]');
  for (const kind of ['table', 'code']) {
    const before = await page.evaluate((name) => {
      const el = name === 'table'
        ? document.querySelector('.mcp-table-wrap')
        : document.querySelector('iso20022-simulator').shadowRoot.querySelector('pre.code');
      el.scrollIntoView();
      el.focus();
      return { position: el.scrollLeft, available: el.scrollWidth - el.clientWidth };
    }, kind);
    for (let i = 0; i < 4; i++) await page.keyboard.press('ArrowRight');
    await new Promise((resolve) => setTimeout(resolve, 250));
    const after = await page.evaluate((name) => {
      const el = name === 'table'
        ? document.querySelector('.mcp-table-wrap')
        : document.querySelector('iso20022-simulator').shadowRoot.querySelector('pre.code');
      return el.scrollLeft;
    }, kind);
    if (before.available < 1 || after <= before.position) {
      throw new Error(`${kind} does not scroll with the keyboard: ${JSON.stringify({ before, after })}`);
    }
  }
  const announcement = await page.evaluate(() => {
    const root = document.querySelector('iso20022-simulator').shadowRoot;
    root.querySelector('.mk').focus();
    return root.querySelector('[role="status"]').textContent;
  });
  if (!announcement.includes(' maps to ')) throw new Error(`Missing field explanation: ${announcement}`);
  console.log('Hub scrolling and field explanations work with keyboard focus.');
} finally {
  await browser.close();
}
