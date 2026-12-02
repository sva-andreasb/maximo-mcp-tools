// Diagnose: CDUICRUPDATE-Anfrage/Antwort beim Aendern von "Lokale Installation" (CXSWANTRAG). Schickt nichts ab.
// Aufruf: node tests/selfserve/diag-cxswantrag-update.js [Wert=Ja]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL; const val = process.argv[2] || 'Ja';
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxswantrag-update');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const rec = [];
  p.on('response', async r => { if (/CDUICRUPDATE|CDUIDRAFTCR/.test(r.url())) { let body = ''; try { body = await r.text(); } catch (e) {} rec.push({ url: r.url().slice(0, 120), req: r.request().postData(), status: r.status(), body }); } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXSWANTRAG'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await p.waitForTimeout(25000);
  await p.screenshot({ path: path.join(out, '01-vorher.png'), fullPage: true });
  const vis = async () => (await p.locator('text=Lokale Installation auf folgendem System').isVisible().catch(() => false));
  console.log('Systemfeld sichtbar vorher:', await vis());
  // Dropdown "Lokale Installation" oeffnen und Wert waehlen
  // Dropdown "Lokale Installation": Carbon-Dropdown, das auf das Label folgt
  const dd = p.locator('xpath=//p[normalize-space(.)="Lokale Installation"]/ancestor::div[contains(@class,"mx--dropdown-wrapper")][1]//div[@role="button" and @aria-haspopup]').first();
  console.log('dropdown gefunden:', await dd.count());
  await dd.click().catch(e => console.log('dd', e.message.split('\n')[0]));
  await p.waitForTimeout(1500);
  if (!(await p.locator('li.mx--menu-item').count())) { await dd.press('Enter').catch(()=>{}); await p.waitForTimeout(1000); }
  if (!(await p.locator('li.mx--menu-item').count())) { await dd.press('ArrowDown').catch(()=>{}); await p.waitForTimeout(1000); }
  console.log('optionen:', JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('*')].filter(e => e.children.length===0 && /^(Yes|No)$/.test(e.textContent.trim())).map(e => e.tagName + '.' + String(e.className).slice(0,60) + '|' + e.parentElement.tagName + '.' + String(e.parentElement.className).slice(0,60) + '|' + e.textContent.trim() + '|' + JSON.stringify(e.getBoundingClientRect())))));
  await p.screenshot({ path: path.join(out, '01b-offen.png') });
  await p.locator('li.mx--menu-item', { hasText: new RegExp('^' + val + '$') }).first().click().catch(e => console.log('opt', e.message.split('\n')[0]));
  await p.waitForTimeout(10000);
  await p.screenshot({ path: path.join(out, '02-nachher-' + val + '.png'), fullPage: true });
  console.log('Systemfeld sichtbar nach ' + val + ':', await vis());
  console.log('Pflicht-Stern:', await p.locator('xpath=//*[normalize-space(.)="Lokale Installation auf folgendem System"]/ancestor::*[1]').first().evaluate(e => e.parentElement.innerText.slice(0, 80)).catch(() => '?'));
  if (process.argv[3]) {
    const v2 = process.argv[3];
    const dd2 = p.locator('xpath=//p[normalize-space(.)="Lokale Installation"]/ancestor::div[contains(@class,"mx--dropdown-wrapper")][1]//div[@role="button" and @aria-haspopup]').first();
    await dd2.click(); await p.waitForTimeout(1500);
    await p.locator('li.mx--menu-item', { hasText: new RegExp('^' + v2 + '$') }).first().click();
    await p.waitForTimeout(10000);
    console.log('Systemfeld sichtbar nach ' + v2 + ':', await vis());
    await p.screenshot({ path: path.join(out, '03-nachher-' + v2 + '.png'), fullPage: true });
  }
  fs.writeFileSync(path.join(out, 'rec-' + val + '.json'), JSON.stringify(rec, null, 1));

  await b.close();
})();
