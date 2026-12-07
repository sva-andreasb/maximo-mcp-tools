// Diagnose CXLICOFF in Self Serve: Angebot oeffnen, Screenshots, Draft-Antworten mitschneiden. Schickt nichts ab.
// Aufruf: node tests/selfserve/diag-cxlicoff.js
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL;
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxlicoff');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const rec = []; const errs = [];
  p.on('console', m => { if (m.type() === 'error' || /^cx ui/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  p.on('response', async r => { if (/oslc\/(os|script)\/|CDUI/i.test(r.url()) && r.request().method() !== 'GET' || /CDUI/.test(r.url())) { let body = ''; try { body = await r.text(); } catch (e) {} rec.push({ url: r.url().slice(0, 200), method: r.request().method(), req: (r.request().postData() || '').slice(0, 3000), status: r.status(), body: body.slice(0, 20000) }); } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXLICOFF'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /LicOff/ }).last().click();
  await p.waitForTimeout(25000);
  await p.screenshot({ path: path.join(out, '01-geoeffnet.png'), fullPage: true });
  const tabs = await p.locator('[role="tab"]').allInnerTexts(); console.log('TABS', JSON.stringify(tabs));
  for (let i = 0; i < tabs.length; i++) {
    await p.locator('[role="tab"]').nth(i).click().catch(() => {}); await p.waitForTimeout(4000);
    await p.screenshot({ path: path.join(out, '02-tab' + i + '.png'), fullPage: true });
  }
  console.log('TEXT', (await p.locator('main, body').first().innerText()).slice(0, 3000));
  console.log('ERRS', JSON.stringify(errs.slice(0, 10)));
  fs.writeFileSync(path.join(out, 'rec.json'), JSON.stringify(rec, null, 1));
  console.log('REC', rec.map(r => r.method + ' ' + r.status + ' ' + r.url).join('\n'));
  await b.close();
})();
