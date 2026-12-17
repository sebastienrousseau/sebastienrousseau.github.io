// Verify the rendered topic hub uses distinct, available, accessible images.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});
try {
  for (const scheme of ['light', 'dark']) {
    for (const width of [390, 1440]) {
      const page = await browser.newPage();
      try {
        await page.setViewport({ width, height: 1000, deviceScaleFactor: 1 });
        await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
        await page.goto(`${base}/topics/`, { waitUntil: 'domcontentloaded' });
        const result = await page.evaluate(async () => {
          const cards = [...document.querySelectorAll('.topic-pillar .newsroom-card')];
          const images = cards.map(card => card.querySelector('.newsroom-card-media img'));
          for (const image of images) {
            if (image) image.loading = 'eager';
          }
          await Promise.all(images.filter(Boolean).map(image => image.decode().catch(() => {})));
          const sources = images.filter(Boolean).map(image =>
            new URL(image.currentSrc).pathname.replace(/-(320|640|1200|1920)(?=\.webp$)/, '')
          );
          return {
            cards: cards.length,
            sources: sources.length,
            distinct: new Set(sources).size,
            broken: images.filter(image => !image || !image.complete || !image.naturalWidth).length,
            inaccessible: cards.filter(card => {
              const link = card.querySelector('.newsroom-card-media');
              const image = link?.querySelector('img');
              // The heading link names the card; the duplicate picture link
              // stays out of the accessibility tree and the tab order.
              const heading = card.querySelector('h3 a');
              return link?.getAttribute('aria-hidden') !== 'true' || link?.getAttribute('tabindex') !== '-1' ||
                image?.getAttribute('alt') !== '' || !heading?.textContent.trim();
            }).length,
            overflow: document.documentElement.scrollWidth > innerWidth,
          };
        });
        if (!result.cards || result.sources !== result.cards || result.distinct !== result.cards ||
            result.broken || result.inaccessible || result.overflow) {
          throw new Error(`${scheme} ${width}px: ${JSON.stringify(result)}`);
        }
        console.log(`${scheme} ${width}px: ${result.cards} distinct topic images loaded`);
      } finally {
        await page.close();
      }
    }
  }
} finally {
  await browser.close();
}
