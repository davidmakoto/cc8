// Renders mock.html states to PNG screenshots (1440x900 CSS px at 2x).
// Usage: node shoot.cjs [state ...]
const { chromium } = require('playwright');
const path = require('node:path');
const states = process.argv.slice(2).length ? process.argv.slice(2) :
  ['overview','expanded','component','drag','pending','picker','rebase','openloops','topic','triage','library'];
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  for (const s of states) {
    await page.goto('about:blank');
    await page.goto('file://' + path.join(__dirname, 'mock.html') + '#' + s);
    await page.evaluate(() => document.fonts.ready);
    const inter = await page.evaluate(() => document.fonts.check('600 13px Inter'));
    await page.waitForTimeout(120);
    await page.screenshot({ path: path.join(__dirname, 'shots', s + '.png') });
    console.log(s, inter ? 'Inter loaded' : 'Inter MISSING');
  }
  console.log(errors.length ? 'ERRORS:\n' + errors.join('\n') : 'no page errors');
  await browser.close();
})();
