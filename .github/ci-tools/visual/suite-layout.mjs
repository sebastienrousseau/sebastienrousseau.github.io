// Protect the suite feature, its translated actions and shared page alignment.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
const errors = [];
try {
  for (const scheme of ['light', 'dark']) {
    for (const path of ['/suite/', '/fr/suite/', '/ar/huzma/']) {
      for (const width of [320, 390, 768, 1440, 3840]) {
        const page = await browser.newPage();
        try {
          await page.setViewport({ width, height: 1000, deviceScaleFactor: 1 });
          await page.emulateMediaFeatures([
            { name: 'prefers-color-scheme', value: scheme },
            { name: 'prefers-reduced-motion', value: 'reduce' },
          ]);
          const response = await page.goto(`${base}${path}`, { waitUntil: 'networkidle2' });
          if (!response.ok()) throw new Error(`HTTP ${response.status()}`);
          await page.waitForFunction(
            () => getComputedStyle(document.documentElement).getPropertyValue('--space-6').trim() !== '',
            { timeout: 15000 },
          );
          const result = await page.evaluate(async () => {
            const hub = document.querySelector('.suite-hub');
            const book = hub?.querySelector('.book.book-no-cover');
            const actions = book?.querySelector('.book-actions');
            const last = hub?.querySelector('.newsroom-grid-tight:last-child .newsroom-card');
            const nav = document.querySelector('.ap-nav > .wrap');
            if (!hub || !book || !actions || !last || !nav) return { error: 'missing suite layout' };
            const rect = element => {
              const r = element.getBoundingClientRect();
              return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height };
            };
            const navBox = rect(nav);
            const navStyle = getComputedStyle(nav);
            const hubBox = rect(hub);
            const bookBox = rect(book);
            const lastBox = rect(last);
            const actionBox = rect(actions);
            const buttons = [...actions.querySelectorAll('a')].map(a => ({
              ...rect(a), clipped: a.scrollWidth > a.clientWidth + 1,
            }));
            const imageStyle = getComputedStyle(book, '::after');
            const match = imageStyle.backgroundImage.match(/url\(["']?([^"')]+)["']?\)/);
            let imageLoaded = false;
            if (match) {
              const image = new Image();
              image.src = match[1];
              imageLoaded = await image.decode().then(() => image.naturalWidth > 0, () => false);
            }
            const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
            const rgba = colour => {
              canvas.clearRect(0, 0, 1, 1);
              canvas.fillStyle = colour;
              canvas.fillRect(0, 0, 1, 1);
              return [...canvas.getImageData(0, 0, 1, 1).data];
            };
            const luminance = colour => {
              const rgb = rgba(colour).slice(0, 3).map(value => {
                const c = value / 255;
                return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
              });
              return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
            };
            const contrastFailures = [];
            for (const text of hub.querySelectorAll(
              '.book-title a, .book-meta, .book-excerpt, .newsroom-card-body h3, .newsroom-card-body .newsroom-excerpt, .newsroom-card-body .newsroom-excerpt a',
            )) {
              const surface = text.closest('.book, .newsroom-card');
              const foreground = luminance(getComputedStyle(text).color);
              const background = luminance(getComputedStyle(surface).backgroundColor);
              const ratio = (Math.max(foreground, background) + 0.05) / (Math.min(foreground, background) + 0.05);
              if (ratio < 7) contrastFailures.push(`${text.textContent.trim().slice(0, 30)}: ${ratio.toFixed(2)}:1`);
            }
            return {
              overflow: document.documentElement.scrollWidth > innerWidth,
              navLeft: navBox.left + parseFloat(navStyle.paddingLeft),
              navRight: navBox.right - parseFloat(navStyle.paddingRight),
              hubBox, bookBox, lastBox, actionBox, buttons,
              imageVisible: imageStyle.display !== 'none' && imageStyle.content !== 'none' && imageLoaded,
              bodySizes: [...hub.querySelectorAll('.newsroom-card-body .newsroom-excerpt, .book-excerpt')]
                .map(e => parseFloat(getComputedStyle(e).fontSize)),
              clippedText: [...hub.querySelectorAll('.newsroom-excerpt, .book-excerpt, .book-meta, .newsroom-card-body h3')]
                .filter(e => e.scrollWidth > e.clientWidth + 1).length,
              contrastFailures,
            };
          });
          if (result.error) throw new Error(result.error);
          const near = (a, b) => Math.abs(a - b) <= 1.5;
          if (result.overflow || result.clippedText || result.contrastFailures.length || !result.imageVisible || !result.buttons.length ||
              !near(result.navLeft, result.hubBox.left) || !near(result.navRight, result.hubBox.right) ||
              !near(result.bookBox.left, result.hubBox.left) || !near(result.bookBox.right, result.hubBox.right) ||
              !near(result.lastBox.left, result.hubBox.left) || !near(result.lastBox.right, result.hubBox.right) ||
              result.bodySizes.some(size => size < 16) ||
              result.buttons.some(button => button.height < 44 || button.clipped ||
                button.left < result.actionBox.left - 1 || button.right > result.actionBox.right + 1)) {
            throw new Error(JSON.stringify(result));
          }
          for (let i = 0; i < result.buttons.length; i++) {
            for (let j = i + 1; j < result.buttons.length; j++) {
              const a = result.buttons[i], b = result.buttons[j];
              if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
                  Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) {
                throw new Error('suite actions overlap');
              }
            }
          }
          console.log(`${scheme} ${path} ${width}px: suite layout passes`);
        } catch (error) {
          errors.push(`${scheme} ${path} ${width}px: ${error.message}`);
        } finally {
          await page.close();
        }
      }
    }
  }
} finally {
  await browser.close();
}
if (errors.length) {
  console.error(errors.join('\n'));
  process.exitCode = 1;
}
