// Check the rendered, indexable corpus without modifying article content.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import puppeteer from 'puppeteer-core';

const root = process.argv[2] || 'public';
const xml = readFileSync(join(root, 'sitemap.xml'), 'utf8');
const paths = [...new Set([...xml.matchAll(/<loc>\s*([^<]+)\s*<\/loc>/g)]
  .map(match => new URL(match[1].trim()).pathname))];
if (!paths.length) throw new Error('Sitemap contains no pages');
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const page = await browser.newPage();
await page.goto('about:blank');
const failures = [];
const titles = new Map();
const descriptions = new Map();
try {
  for (const path of paths) {
    let html;
    try {
      html = readFileSync(join(root, decodeURIComponent(path), 'index.html'), 'utf8');
    } catch {
      failures.push(`${path}: page is missing`);
      continue;
    }
    const result = await page.evaluate(markup => {
      const doc = new DOMParser().parseFromString(markup, 'text/html');
      const main = doc.querySelector('main');
      return {
        title: doc.title.trim(),
        description: (doc.querySelector('meta[name="description"]')?.content || '').trim(),
        headingCount: doc.querySelectorAll('h1').length,
        mainCount: doc.querySelectorAll('main').length,
        headingLevels: [...main?.querySelectorAll('h2,h3,h4,h5,h6') || []]
          .filter(heading => !heading.closest('nav,footer,aside,[hidden]'))
          .map(heading => Number(heading.tagName[1])),
        missingAlt: [...main?.querySelectorAll('img') || []].filter(img => !img.hasAttribute('alt')).length,
      };
    }, html);
    if (!result.title || !result.description || result.headingCount !== 1 || result.mainCount !== 1 || result.missingAlt) {
      failures.push(`${path}: ${JSON.stringify(result)}`);
    }
    let previous = 1;
    for (const level of result.headingLevels) {
      if (level > previous + 1) failures.push(`${path}: heading jumps from h${previous} to h${level}`);
      previous = level;
    }
    for (const [map, label, value] of [
      [titles, 'title', result.title], [descriptions, 'description', result.description],
    ]) {
      if (value && map.has(value)) failures.push(`${path}: duplicate ${label} with ${map.get(value)}`);
      else if (value) map.set(value, path);
    }
  }
} finally {
  await browser.close();
}
if (failures.length) {
  console.error(failures.join('\n'));
  process.exitCode = 1;
} else {
  console.log(`Reader structure: ${paths.length} sitemap pages passed basic semantic and metadata checks.`);
}
