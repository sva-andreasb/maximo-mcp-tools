// CXFEA: Tippen in die Positionsbeschreibung wie ein Mensch (Taste fuer Taste). Fokus muss im Feld bleiben,
// der Wert muss vollstaendig ankommen. Aufruf: node tests/selfserve/cxfea-typing.js (als claudeai, legt Entwurfs-SR an)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL;
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxfea-typing');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 1100 } });
  const api = [];
  p.on('response', async r => { if (/script\/CXFEAAPI/.test(r.url())) { let t = ''; try { t = await r.text(); } catch (e) {} api.push((r.request().postData() || '').slice(0, 160) + ' -> ' + t.slice(0, 120).replace(/\s+/g, ' ')); } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXFEA'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /Refund and Expenses/ }).last().click();
  await p.waitForTimeout(20000);
  if (!(await p.getByLabel('Beschreibung', { exact: true }).count())) { await p.getByRole('button', { name: /Position hinzuf/ }).click(); await p.waitForTimeout(4000); }
  const f = p.getByLabel('Beschreibung', { exact: true }).first();
  await f.click(); await f.fill('');
  const text = 'Hotel Muenchen zwei Naechte';
  const lost = [];
  for (const ch of text) {
    await p.keyboard.type(ch); await p.waitForTimeout(180);
    const a = await p.evaluate(() => { const e = document.activeElement; return e ? (e.tagName + '|' + (e.getAttribute('aria-label') || e.textContent || '').slice(0, 30)) : '-'; });
    if (!/^INPUT/.test(a)) lost.push(ch + ' -> ' + a);
  }
  await p.waitForTimeout(3000);
  console.log('Fokusverlust:', lost.length ? lost.slice(0, 5).join(' ; ') : 'keiner');
  const val = await f.inputValue(); console.log('Feldwert:', JSON.stringify(val), val === text ? 'OK' : 'FEHLER');
  await p.keyboard.press('Tab'); await p.waitForTimeout(800);
  await p.keyboard.type('3'); await p.waitForTimeout(3000);
  await p.screenshot({ path: path.join(out, '01-nach-tippen.png'), fullPage: true });
  console.log('API-Aufrufe set:', api.filter(x => /"set"/.test(x)).length); console.log(api.slice(-3).join('\n'));
  await b.close();
})();
