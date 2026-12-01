// Test: Software-Lookup mit Bildern in CXSWANTRAG (Self Serve). Schickt nichts ab.
// Aufruf: node tests/selfserve/cxswantrag-lookup.js [auswahl=Notepad]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
const pick = process.argv[2] || 'Notepad';
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxswantrag-lookup');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const log = [];
  p.on('pageerror', e => log.push('pageerror: ' + e.message));
  p.on('response', r => { if (/CXSWLOOKUPIMG|CDUICRUPDATE|CDUICRLOAD/.test(r.url())) log.push(r.status() + ' ' + r.url().slice(0, 160)); });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(user); await p.getByPlaceholder(/password/i).fill(pass);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const search = p.getByPlaceholder('Search').last(); await search.waitFor({ timeout: 90000 });
  await search.fill('CXSWANTRAG'); await search.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await p.waitForTimeout(25000);
  await p.screenshot({ path: path.join(out, '01-angebot.png'), fullPage: true });
  // Lupe neben dem Feld "Softwarekatalog IT"
  const field = p.locator('input[placeholder="Softwarekatalog IT"]').first();
  log.push('feld gefunden: ' + await field.count());
  const btn = field.locator('xpath=ancestor::*[.//button][1]').locator('button').first();
  await btn.click(); await p.waitForTimeout(8000);
  await p.screenshot({ path: path.join(out, '02-lookup.png') });
  log.push('dialog: ' + (await p.locator('text=Software auswählen').count()));
  log.push('bilder im dialog: ' + await p.locator('[id*="cxswim1"] img, img[src^="data:image"]').count());
  await p.getByText(new RegExp(pick, 'i')).first().click().catch(e => log.push('auswahl: ' + e.message.split('\n')[0]));
  await p.waitForTimeout(8000);
  log.push('feldwert: ' + await field.inputValue().catch(() => '?'));
  await p.screenshot({ path: path.join(out, '03-ausgewaehlt.png'), fullPage: true });
  fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n'));
  console.log(log.join('\n')); await b.close();
})();
