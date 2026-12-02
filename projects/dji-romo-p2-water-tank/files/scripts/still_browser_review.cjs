/* Capture actual desktop and mobile viewport proofs of the local responsive page. */
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function capture() {
  const output = path.resolve(__dirname, '../stills');
  const browser = await chromium.launch({
    channel: 'msedge', headless: true, args: ['--allow-file-access-from-files']
  });
  const results = {};
  try {
    for (const [device, width, height] of [['Desktop', 1440, 900], ['Mobile', 390, 844]]) {
      const mobile = device === 'Mobile';
      const context = await browser.newContext({
        viewport: { width, height }, deviceScaleFactor: 1, isMobile: mobile, hasTouch: mobile,
        locale: 'zh-CN', colorScheme: 'light'
      });
      const page = await context.newPage();
      const runtimeErrors = [];
      page.on('pageerror', error => runtimeErrors.push(error.message));
      await page.goto(pathToFileURL(path.join(output, 'index.html')).href, { waitUntil: 'load' });
      const data = await page.evaluate(async () => {
        await document.fonts.ready;
        const hero = document.querySelector('.hero img');
        await hero.decode();
        const assets = [];
        for (const image of document.images) {
          image.loading = 'eager';
          await image.decode();
          assets.push(image.currentSrc.split('/').pop());
        }
        const rect = hero.getBoundingClientRect();
        const intro = document.querySelector('h1').getBoundingClientRect();
        return {viewport: [innerWidth, innerHeight], pageWidth: document.documentElement.scrollWidth,
          heroSource: hero.currentSrc.split('/').pop(), imageBounds: [rect.x, rect.y, rect.right, rect.bottom],
          headlineBounds: [intro.x, intro.y, intro.right, intro.bottom], decodedImages: assets,
          downloadFiles: [...document.querySelectorAll('a[href]')].map(link => link.getAttribute('href')).filter(url => !url.startsWith('#'))};
      });
      if (data.pageWidth !== width || data.imageBounds[2] > width || data.imageBounds[3] > height || runtimeErrors.length) {
        throw new Error(`Invalid ${device} viewport ${JSON.stringify({data, runtimeErrors})}`);
      }
      if (mobile !== data.heroSource.includes('portrait')) throw new Error(`Incorrect responsive source on ${device}`);
      for (const file of data.downloadFiles) if (!fs.existsSync(path.join(output, file))) throw new Error(`Missing ${file}`);
      await page.screenshot({ path: path.join(output, device + '-review.png') });
      results[device] = { ...data, runtimeErrors };
      await context.close();
    }
    fs.writeFileSync(path.join(output, 'viewport-quality.json'), JSON.stringify(results, null, 2));
  } finally {
    await browser.close();
  }
}

capture().catch(e => { console.error(e); process.exit(1); });
