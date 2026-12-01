// Diagnose: Layout CXSWANTRAG in Self Serve (weiße Boxen, Tabelle "Add Building", Reiter Lizenzen). Schickt nichts ab.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL;
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxswantrag-layout');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const net = [];
  p.on('response', async r => { if (/CDUIOFF|CDUIDRAFTCR|customtable|TLOAMLICINTDIST|PMSCAFFECTED|CDUICRLOAD|CDUICRFETCH/i.test(r.url())) net.push(r.status() + ' ' + r.request().method() + ' ' + r.url().slice(0, 250)); });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXSWANTRAG'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await p.waitForTimeout(25000);
  const info = await p.evaluate(() => {
    const res = [];
    const find = t => [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && e.textContent.trim().startsWith(t))[0];
    for (const t of ['Softwareauswahl', 'Add Building', 'Hinweis:']) {
      let e = find(t); const chain = [];
      for (let i = 0; e && i < 12; i++, e = e.parentElement) {
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        chain.push(`${e.tagName.toLowerCase()}#${e.id} .${(e.className && e.className.baseVal === undefined ? e.className : '').toString().slice(0, 80)} bg=${cs.backgroundColor} h=${Math.round(r.height)} minh=${cs.minHeight} dc=${e.getAttribute('data-component-type') || e.getAttribute('datacomponenttype') || ''}`);
      }
      res.push('== ' + t + '\n' + chain.join('\n'));
    }
    return res.join('\n');
  });
  fs.writeFileSync(path.join(out, 'dom.txt'), info);
  await p.screenshot({ path: path.join(out, '01.png'), fullPage: true });
  const tab = p.getByRole('tab', { name: /Lizenzen/ }); if (await tab.count()) { await tab.click(); await p.waitForTimeout(6000); await p.screenshot({ path: path.join(out, '02-lizenzen.png'), fullPage: true }); }
  fs.writeFileSync(path.join(out, 'net.txt'), net.join('\n'));
  console.log(info); console.log(net.join('\n')); await b.close();
})();
