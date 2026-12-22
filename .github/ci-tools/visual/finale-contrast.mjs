// Check text contrast against the rendered photograph, including its overlay.
import puppeteer from 'puppeteer-core';

const base = process.argv[2] || 'http://127.0.0.1:8200';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome-stable',
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--force-prefers-reduced-motion'],
});
const failures = [];
try {
  for (const scheme of ['light', 'dark']) {
    for (const width of [320, 390, 768, 1440, 3840]) {
      const page = await browser.newPage();
      try {
        await page.setViewport({ width, height: 1000, deviceScaleFactor: 1 });
        await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
        await page.goto(base, { waitUntil: 'domcontentloaded' });
        await page.evaluate(async () => {
          const section = document.querySelector('.feat-finale');
          const img = section.querySelector('.feat-bg');
          img.loading = 'eager';
          section.scrollIntoView({ block: 'center', behavior: 'instant' });
          await img.decode();
          await document.fonts.ready;
        });
        const section = await page.$('.feat-finale');
        // Capture once to settle scroll before calculating the text rectangles.
        await section.screenshot({ encoding: 'base64' });
        const geometry = await page.evaluate(() => {
          const root = document.querySelector('.feat-finale');
          const box = root.getBoundingClientRect();
          const img = root.querySelector('.feat-bg');
          const items = ['.feat-eyebrow', '.feat-headline', '.feat-sub'].map(selector => {
            const element = root.querySelector(selector);
            const rect = element.getBoundingClientRect();
            return {
              selector,
              x: Math.max(0, Math.floor(rect.left - box.left)),
              y: Math.max(0, Math.floor(rect.top - box.top)),
              width: Math.min(Math.ceil(rect.width), Math.floor(box.width)),
              height: Math.min(Math.ceil(rect.height), Math.floor(box.height)),
              color: getComputedStyle(element).color,
            };
          });
          return {
            items,
            imageLoaded: img.complete && img.naturalWidth > 0,
            imageHasAlt: Boolean(img.getAttribute('alt')?.trim()),
            overflow: document.documentElement.scrollWidth > innerWidth,
          };
        });
        await page.evaluate(() => {
          document.querySelector('.feat-finale > .wrap').style.visibility = 'hidden';
        });
        const screenshot = await section.screenshot({ encoding: 'base64' });
        const ratios = await page.evaluate(async ({ screenshot, items }) => {
          const image = new Image();
          image.src = `data:image/png;base64,${screenshot}`;
          await image.decode();
          const canvas = document.createElement('canvas');
          canvas.width = image.naturalWidth;
          canvas.height = image.naturalHeight;
          const context = canvas.getContext('2d', { willReadFrequently: true });
          context.drawImage(image, 0, 0);
          const linear = value => {
            const c = value / 255;
            return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
          };
          const luminance = (r, g, b) => 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
          return items.map(item => {
            // Canvas converts rgb(), color(srgb ...) and other CSS colour
            // syntaxes to the same byte representation as the screenshot.
            const swatch = document.createElement('canvas').getContext('2d');
            swatch.fillStyle = item.color;
            swatch.fillRect(0, 0, 1, 1);
            const rgb = [...swatch.getImageData(0, 0, 1, 1).data].slice(0, 3);
            const foreground = luminance(...rgb);
            const pixels = context.getImageData(item.x, item.y, item.width, item.height).data;
            let min = Infinity;
            for (let i = 0; i < pixels.length; i += 4) {
              const background = luminance(pixels[i], pixels[i + 1], pixels[i + 2]);
              min = Math.min(min, (Math.max(foreground, background) + 0.05) / (Math.min(foreground, background) + 0.05));
            }
            return { selector: item.selector, ratio: min };
          });
        }, { screenshot, items: geometry.items });
        if (!geometry.imageLoaded || !geometry.imageHasAlt || geometry.overflow) {
          failures.push(`${scheme} ${width}px: image, alt text or horizontal overflow`);
        }
        for (const { selector, ratio } of ratios) {
          if (ratio < 7) failures.push(`${scheme} ${width}px ${selector}: ${ratio.toFixed(2)}:1`);
        }
        console.log(`${scheme} ${width}px: ${ratios.map(x => `${x.selector} ${x.ratio.toFixed(2)}:1`).join(', ')}`);
      } finally {
        await page.close();
      }
    }
  }
} finally {
  await browser.close();
}
if (failures.length) {
  console.error(failures.join('\n'));
  process.exitCode = 1;
}
