// Prototyp (nur im Browser, keine Systemaenderung): Angebotsfelder in zwei Spalten per CSS.
// Aufruf: node tests/selfserve/proto-two-columns.js [ANGEBOT=CXSWANTRAG]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL; const offer = process.argv[2] || 'CXSWANTRAG';
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'proto-zwei-spalten');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill(offer); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await p.waitForTimeout(25000);
  const info = await p.evaluate(() => {
    const items = [...document.querySelectorAll('[id^="q9p4w["]')];
    const par = items[0] && items[0].parentElement;
    return { n: items.length, parent: par ? par.tagName + '#' + par.id + '.' + par.className : '', gp: par && par.parentElement ? par.parentElement.className : '',
      first: items.slice(0, 3).map(e => e.parentElement === par) };
  });
  console.log(JSON.stringify(info));
  await p.screenshot({ path: path.join(out, offer + '-vorher.png'), fullPage: true });
  const css = fs.readFileSync(path.join(__dirname, '..', '..', 'apps', 'SELFSERVE', 'custom', 'two-columns.css'), 'utf8');
  await p.addStyleTag({ content: css });
  await p.evaluate(() => document.querySelectorAll('[id^="q9p4w["]').forEach(e => {
    const vis = [...e.querySelectorAll('input,textarea,[role=button],p,label,img,table')].some(x => x.getClientRects().length > 0);
    e.classList.toggle('cx-empty', !vis);
  }));
  await p.waitForTimeout(2000);
  await p.screenshot({ path: path.join(out, offer + '-zwei-spalten.png'), fullPage: true });
  await p.setViewportSize({ width: 390, height: 844 }); await p.waitForTimeout(2000);
  await p.screenshot({ path: path.join(out, offer + '-handy.png'), fullPage: true });
  fs.writeFileSync(path.join(out, 'dom.json'), JSON.stringify(info));
  await b.close();
})();
