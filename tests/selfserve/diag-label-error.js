// Diagnose: JS-Fehler "reading 'label'" in Self Serve. Speichert die CDUIDRAFTCR-Antwort und den Bundle-Ausschnitt an der Fehlerstelle.
// Aufruf: set -a; source .env.selfserve; set +a; MAXIMO_SS_USER=claudeai MAXIMO_SS_PASSWORD="$MAXIMO_SS_CLAUDEAI_PASSWORD" OFFER=CXSWANTRAG node tests/selfserve/diag-label-error.js
// Es wird nichts abgeschickt.
const { chromium } = require('playwright');
const fs = require('fs');
const url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
const offer = process.env.OFFER || 'CXSWANTRAG';
if (!url || !user || !pass) { console.error('SELFSERVE_URL, MAXIMO_SS_USER, MAXIMO_SS_PASSWORD setzen.'); process.exit(2); }
const dir = 'snapshots/selfserve/label-' + offer;
fs.mkdirSync(dir, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.stack || e.message)));
  page.on('response', async r => {
    try {
      const u = r.url();
      if (/CDUIDRAFTCR/.test(u)) {
        fs.writeFileSync(dir + '/CDUIDRAFTCR-request.json', r.request().postData() || '');
        fs.writeFileSync(dir + '/CDUIDRAFTCR-response.json', await r.text());
      }
      if (/index-[^/]+\.js/.test(u) && /graphite\/selfserve/.test(u)) fs.writeFileSync(dir + '/bundle.js', await r.text());
    } catch (e) { /* Body nicht lesbar */ }
  });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByPlaceholder(/username/i).fill(user);
  await page.getByPlaceholder(/password/i).fill(pass);
  await page.getByRole('button', { name: /log in/i }).click();
  await page.waitForURL(/selfserve/, { timeout: 120000 });
  await page.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await page.waitForTimeout(3000);
  const search = page.getByPlaceholder('Search').last();
  await search.fill(offer);
  await search.press('Enter');
  await page.waitForURL(/_p=search/, { timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(4000);
  await page.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(10000);
  await page.screenshot({ path: dir + '/seite.png', fullPage: true });
  fs.writeFileSync(dir + '/seite.txt', await page.innerText('body').catch(() => ''));
  fs.writeFileSync(dir + '/errors.txt', errors.join('\n---\n'));
  console.log('Fehler:', errors.length, '| Dateien in', dir);
  await browser.close();
})();
