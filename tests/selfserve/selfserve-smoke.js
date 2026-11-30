// Smoke-Test der 4 Angebote in Self Serve (Maximo 9.2).
// Aufruf: SELFSERVE_URL=... MAXIMO_SS_USER=... MAXIMO_SS_PASSWORD=... node tests/selfserve/selfserve-smoke.js
// Öffnet Self Serve, meldet sich an (MAS-Login), sucht jedes Angebot und speichert Screenshots
// sowie den sichtbaren Text. Selektoren sind bewusst tolerant, da die Self-Serve-Oberfläche
// erst beim ersten Lauf vermessen wird.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OFFERS = ['CXJUMP', 'CXLICOFF', 'CXSWANTRAG', 'CXFEA'];
const url = process.env.SELFSERVE_URL;
const user = process.env.MAXIMO_SS_USER;
const pass = process.env.MAXIMO_SS_PASSWORD;
if (!url || !user || !pass) {
  console.error('SELFSERVE_URL, MAXIMO_SS_USER und MAXIMO_SS_PASSWORD setzen.');
  process.exit(2);
}
const outDir = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10));
fs.mkdirSync(outDir, { recursive: true });

async function shot(page, name) {
  await page.screenshot({ path: path.join(outDir, name + '.png'), fullPage: true });
  fs.writeFileSync(path.join(outDir, name + '.txt'), await page.innerText('body').catch(() => ''));
}

async function login(page) {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  // MAS-Login: erst Benutzername, dann Passwort (zweistufig) oder beides zugleich.
  const userField = page.locator('input[name="username"], input#username, input[type="email"]').first();
  await userField.waitFor({ timeout: 60000 });
  await userField.fill(user);
  const pwField = page.locator('input[type="password"]').first();
  if (!(await pwField.isVisible().catch(() => false))) {
    await page.locator('button[type="submit"], button:has-text("Weiter"), button:has-text("Continue")').first().click();
  }
  await pwField.waitFor({ timeout: 60000 });
  await pwField.fill(pass);
  await page.locator('button[type="submit"], button:has-text("Anmelden"), button:has-text("Log in")').first().click();
  await page.waitForLoadState('networkidle', { timeout: 120000 }).catch(() => {});
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const log = [];
  page.on('console', m => { if (m.type() === 'error') log.push('console: ' + m.text()); });
  page.on('response', r => { if (r.status() >= 400) log.push(r.status() + ' ' + r.url()); });
  try {
    await login(page);
    await shot(page, '00-start');
    for (const offer of OFFERS) {
      const search = page.locator('input[type="search"], input[placeholder*="uch"], input[placeholder*="earch"]').first();
      if (await search.isVisible().catch(() => false)) {
        await search.fill(offer);
        await search.press('Enter');
        await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
      }
      await shot(page, offer + '-01-suche');
      const hit = page.getByText(new RegExp(offer, 'i')).first();
      if (await hit.isVisible().catch(() => false)) {
        await hit.click();
        await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
      }
      await shot(page, offer + '-02-angebot');
      await page.goBack().catch(() => {});
    }
  } catch (e) {
    log.push('FEHLER: ' + e.message);
    await shot(page, 'fehler').catch(() => {});
  }
  fs.writeFileSync(path.join(outDir, 'log.txt'), log.join('\n'));
  console.log('Ergebnis in', outDir);
  await browser.close();
})();
