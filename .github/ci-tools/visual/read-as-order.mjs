// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Exercise the real audience selector with a fixed element between sections.
// Selecting an audience must reorder sections without moving unrelated content.
import { readFileSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

const scriptPath = process.argv[2] || '_layouts/main.js';
const source = readFileSync(scriptPath, 'utf8');
const anchor = source.indexOf('var root = document.querySelector(".read-as");');
const start = source.lastIndexOf('(function () {', anchor);
const end = source.indexOf('})();', anchor) + '})();'.length;
if (anchor < 0 || start < 0 || end < anchor) throw new Error('Audience selector script not found');

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
try {
  const page = await browser.newPage();
  await page.setContent(`<section class="read-as" hidden>
    <button class="read-as-btn" data-read="">Everyone</button>
    <button class="read-as-btn" data-read="boards">Boards</button>
    <button class="read-as-btn" data-read="engineers">Engineers</button>
    <span data-read-status></span></section>
    <main class="iso20022-mcp-page">
      <section id="first" data-audience="boards">First</section>
      <div id="fixed">Fixed content</div>
      <section id="second" data-audience="engineers">Second</section>
      <section id="third" data-audience="boards engineers">Third</section>
    </main>`);
  await page.evaluate(() => { window.emitTrack = () => {}; });
  await page.evaluate(source.slice(start, end));
  const expected = {
    '': ['first', 'fixed', 'second', 'third'],
    engineers: ['second', 'fixed', 'third', 'first'],
    boards: ['first', 'fixed', 'third', 'second'],
  };
  for (const lens of ['', 'engineers', 'boards', '']) {
    await page.click(`.read-as-btn[data-read="${lens}"]`);
    const actual = await page.$$eval('.iso20022-mcp-page > *', (nodes) => nodes.map((node) => node.id));
    if (JSON.stringify(actual) !== JSON.stringify(expected[lens])) {
      throw new Error(`${lens || 'everyone'}: expected ${expected[lens]}, got ${actual}`);
    }
  }
  console.log('Audience selector preserves fixed content and restores the authored order.');
} finally {
  await browser.close();
}
