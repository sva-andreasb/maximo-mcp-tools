// Zustand darf nicht von einem Angebot ins naechste wandern: erst CXLICOFF, dann CXJUMP und CXFEA in derselben Sitzung.
// Aufruf: node tests/selfserve/offer-switch.js   (als claudeai, legt Entwurfs-SRs an)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL;
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'offer-switch');
fs.mkdirSync(out, { recursive: true });
let failed = 0;
const check = (n, ok, i) => { console.log((ok ? 'OK    ' : 'FEHLER') + ' ' + n + (i ? ' | ' + i : '')); if (!ok) failed++; };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 1100 } });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const open = async (q, re) => {
    const s = p.getByPlaceholder('Search').last(); await s.fill(q); await s.press('Enter');
    await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
    await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: re }).last().click();
    await p.waitForTimeout(22000);
  };
  const loVisible = async () => p.getByRole('button', { name: 'Save and refresh' }).isVisible().catch(() => false);
  await open('CXLICOFF', /LicOff/);
  check('CXLICOFF zeigt Tabelle', await loVisible());
  await p.getByRole('link', { name: /Self Serve|Self-Service/ }).first().click().catch(() => {}); await p.waitForTimeout(6000);
  await open('CXJUMP', /Jump to Application/);
  await p.screenshot({ path: path.join(out, '01-cxjump.png'), fullPage: true });
  check('CXJUMP ohne CXLICOFF-Tabelle', !(await loVisible()));
  check('CXJUMP hat Anhaenge', await p.getByText(/Add Attachment|Anhang hinzuf/).count() > 0);
  await p.getByRole('link', { name: /Self Serve|Self-Service/ }).first().click().catch(() => {}); await p.waitForTimeout(6000);
  await open('CXFEA', /Refund and Expenses/);
  await p.screenshot({ path: path.join(out, '02-cxfea.png'), fullPage: true });
  check('CXFEA ohne CXLICOFF-Tabelle', !(await loVisible()));
  check('CXFEA mit Positionsliste', await p.getByRole('button', { name: /Position hinzuf/ }).count() > 0);
  await b.close(); process.exit(failed ? 1 : 0);
})();
