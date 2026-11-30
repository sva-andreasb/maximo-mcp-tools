// Diagnose: Welche Antwort enthaelt die Meldung CTGRC2508E (kein Standard-Standort)?
// Aufruf: set -a; source .env.selfserve; set +a; OFFER=CXSWANTRAG node tests/selfserve/diag-site-error.js
// Meldet sich an, oeffnet das Angebot direkt und gibt Antworten aus, die den Fehlertext oder JS-Fehler enthalten.
// Es wird nichts abgeschickt.
const { chromium } = require('playwright');
const url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
const offer = process.env.OFFER || 'CXSWANTRAG';
if (!url || !user || !pass) { console.error('SELFSERVE_URL, MAXIMO_SS_USER, MAXIMO_SS_PASSWORD setzen.'); process.exit(2); }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const hits = [];
  page.on('pageerror', e => hits.push('PAGEERROR ' + e.message + '\n' + String(e.stack || '').split('\n').slice(0, 5).join('\n')));
  page.on('response', async r => {
    try {
      if (!/\/maximo\//.test(r.url())) return;
      const t = await r.text();
      if (/CTGRC2508E|no default site/i.test(t)) hits.push(`MSG ${r.request().method()} ${r.status()} ${r.url().slice(0, 250)}\n   REQ ${String(r.request().postData() || '').slice(0, 500)}\n   ${t.replace(/\s+/g, ' ').slice(0, 300)}`);
    } catch (e) { /* Body nicht lesbar (Redirect/Stream) */ }
  });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByPlaceholder(/username/i).fill(user);
  await page.getByPlaceholder(/password/i).fill(pass);
  await page.getByRole('button', { name: /log in/i }).click();
  await page.waitForURL(/selfserve/, { timeout: 120000 });
  await page.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await page.waitForTimeout(3000);
  const who = await page.evaluate(async () => {
    const r = await fetch('/maximo/api/whoami', { headers: { accept: 'application/json' } });
    const j = await r.json();
    return { status: r.status, userName: j['spi:userName'], defaultSite: j.defaultSite, insertSite: j['spi:insertSite'], defaultOrg: j.defaultOrg };
  });
  console.log('whoami der Browser-Session:', JSON.stringify(who));
  // Diagnose-Script CXAIWHOAMI (nur lesend) in der Browser-Session: welche Standortwerte sieht der Server?
  const sv = await page.evaluate(async () => {
    const out = {};
    for (const p of ['/maximo/oslc/script/CXAIWHOAMI', '/maximo/api/script/CXAIWHOAMI']) {
      try { const r = await fetch(p, { headers: { accept: 'application/json' } }); out[p] = r.status + ' ' + (await r.text()).slice(0, 300); }
      catch (e) { out[p] = 'fetch-Fehler ' + e.message; }
    }
    return out;
  });
  console.log('CXAIWHOAMI in der Browser-Session:', JSON.stringify(sv));
  // Direktlinks (?_p=offering&value=...) landen auf der Startseite, daher wie der Smoke-Test ueber die Suche.
  const search = page.getByPlaceholder('Search').last();
  await search.fill(offer);
  await search.press('Enter');
  await page.waitForURL(/_p=search/, { timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(4000);
  const tile = page.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last();
  await tile.click();
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(10000);
  console.log('URL:', page.url().replace(/^.*index\.html/, ''));
  const txt = await page.innerText('body').catch(() => '');
  console.log('Meldung CTGRC2508E auf der Seite:', /CTGRC2508E/.test(txt));
  console.log('Reiter:', JSON.stringify(await page.getByRole('tab').allInnerTexts().catch(() => [])));
  await page.screenshot({ path: 'snapshots/selfserve/diag-' + offer + '.png', fullPage: true });
  console.log(hits.length ? hits.join('\n') : 'Keine Antwort mit CTGRC2508E und kein pageerror.');
  await browser.close();
})();
