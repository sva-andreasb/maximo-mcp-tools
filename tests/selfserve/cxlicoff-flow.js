// Abnahme CXLICOFF in Self Serve: Ja je Zeile, Mehrfachauswahl + Mark as No, Save and refresh, optional Absenden.
// Aufruf: node tests/selfserve/cxlicoff-flow.js [--submit]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL; const doSubmit = process.argv.includes('--submit');
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxlicoff-flow');
fs.mkdirSync(out, { recursive: true });
const shot = async (p, n) => p.screenshot({ path: path.join(out, n + '.png'), fullPage: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const api = [];
  p.on('response', async r => { if (/CXLICOFFAPI|CDUIDRAFTCR|CDUISUBMIT|CDUIADDTOCART|script\/CDUI/i.test(r.url()) && r.request().method() === 'POST') { let t = ''; try { t = await r.text(); } catch (e) {} api.push(r.url().split('/script/')[1].split('?')[0] + ' ' + (r.request().postData() || '').slice(0, 200) + ' -> ' + t.slice(0, 200).replace(/\s+/g, ' ')); } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXLICOFF'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /LicOff/ }).last().click();
  await p.waitForTimeout(20000);
  if (process.argv.includes('--plain')) { await p.getByRole('button', { name: /^Submit$/ }).click(); await p.waitForTimeout(15000); await shot(p, '09-plain-submit'); console.log('API\n' + api.join('\n')); await b.close(); return; }
  await p.getByRole('tab', { name: /Marked as Yes/ }).click(); await p.waitForTimeout(6000);
  const row = n => p.locator('tr', { hasText: 'Lizenz ' + n + ' ' });
  await row('12').getByRole('button', { name: 'Ja' }).click(); await p.waitForTimeout(4000);
  for (const n of ['11', '10']) { await row(n).locator('input[type=checkbox]').check({ force: true }).catch(async () => row(n).locator('td').first().click()); }
  await p.waitForTimeout(1000); await shot(p, '01-markiert');
  await p.getByRole('button', { name: 'Mark as No' }).click(); await p.waitForTimeout(5000);
  await shot(p, '02-nach-mark-no');
  await p.getByRole('button', { name: 'Save and refresh' }).click(); await p.waitForTimeout(6000);
  await shot(p, '03-nach-save');
  await p.getByRole('tab', { name: /Marked as No/ }).click(); await p.waitForTimeout(6000);
  await shot(p, '04-reiter-no');
  console.log('NO-Reiter:', JSON.stringify(await p.locator('tr').allInnerTexts()).slice(0, 600));
  if (doSubmit) {
    await p.getByRole('button', { name: /^Submit$/ }).click(); await p.waitForTimeout(15000);
    await shot(p, '05-nach-submit');
    console.log('URL nach Submit:', p.url());
  }
  console.log('API\n' + api.join('\n'));
  await b.close();
})();
