// Diagnose CXFEA: schreibt die Antworten von CDUIDRAFTCR/CDUICRUPDATE mit und prueft die Felder auf der Seite. Schickt nichts ab.
// Aufruf: node tests/selfserve/diag-cxfea.js
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL;
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxfea-diag');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 1100 } });
  const rec = [];
  p.on('response', async r => { if (/script\/CDUI(DRAFTCR|CRUPDATE)/.test(r.url())) { let body = ''; try { body = await r.text(); } catch (e) {} rec.push({ url: r.url().slice(0, 120), req: r.request().postData(), status: r.status(), body }); } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXFEA'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /Refund/ }).last().click();
  await p.waitForTimeout(25000);
  await p.screenshot({ path: path.join(out, '01-seite.png'), fullPage: true });
  fs.writeFileSync(path.join(out, 'rec.json'), JSON.stringify(rec, null, 1));
  console.log('Aufrufe:', rec.length);
  for (const r of rec) console.log(r.url, r.status, '\nREQ', (r.req || '').slice(0, 1500), '\nRES', r.body.slice(0, 2500), '\n');
  await b.close();
})();
