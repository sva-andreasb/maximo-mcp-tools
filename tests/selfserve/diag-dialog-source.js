// Diagnose: Welche Antwort liefert die Dialog-XML (PRESENTATIONXML) an Self Serve? Nur lesend.
const { chromium } = require('playwright');
const fs = require('fs');
const url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
const offer = process.env.OFFER || 'CXSWANTRAG', marker = process.env.MARKER || 'CXSWAntrag05';
if (!url || !user || !pass) { console.error('SELFSERVE_URL, MAXIMO_SS_USER, MAXIMO_SS_PASSWORD setzen.'); process.exit(2); }
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const hits = [];
  page.on('response', async r => {
    try {
      if (!/\/maximo\//.test(r.url()) || /\.(js|css|png|svg|woff2?|gif|jpg)(\?|$)/.test(r.url())) return;
      const t = await r.text();
      if (t.includes(marker)) { hits.push({ m: r.request().method(), s: r.status(), u: r.url().slice(0, 220), len: t.length, head: t.slice(0, 160).replace(/\s+/g, ' ') });
        fs.writeFileSync('snapshots/selfserve/label-' + offer + '/dialog-source-' + hits.length + '.txt', t); }
    } catch (e) {}
  });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByPlaceholder(/username/i).fill(user);
  await page.getByPlaceholder(/password/i).fill(pass);
  await page.getByRole('button', { name: /log in/i }).click();
  await page.waitForURL(/selfserve/, { timeout: 120000 });
  await page.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await page.waitForTimeout(3000);
  const search = page.getByPlaceholder('Search').last();
  await search.fill(offer); await search.press('Enter');
  await page.waitForURL(/_p=search/, { timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(4000);
  await page.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(8000);
  console.log(JSON.stringify(hits, null, 1));
  await browser.close();
})();
