// Smoke-Test der 4 Angebote in Self Serve (Maximo 9.2).
// Aufruf: SELFSERVE_URL=... MAXIMO_SS_USER=... MAXIMO_SS_PASSWORD=... node tests/selfserve/selfserve-smoke.js
// Meldet sich über den MAS-Login an, sucht jedes Angebot über die Suche der Startseite
// (Typ "Offerings"), öffnet es und speichert Screenshot, sichtbaren Text und eine Liste der
// Eingabefelder/Buttons. Es wird nichts abgeschickt (kein "Add to Cart"/"Submit").
//
// Netzwerk: In der Cloud-Umgebung müssen diese Hosts freigegeben sein:
//   gtmdemo.manage.<domain>  (Manage/Self Serve)
//   gtmdemo.home.<domain>    (MAS Home, Redirect beim Login)
//   auth.<domain>            (OIDC-Login)
//   api.<domain>             (MAS-API: Profil, Masthead; ohne sie bleibt Self Serve beim Laden hängen)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OFFERS = (process.env.OFFERS || 'CXJUMP,CXLICOFF,CXSWANTRAG,CXFEA').split(',');
const url = process.env.SELFSERVE_URL;
const user = process.env.MAXIMO_SS_USER;
const pass = process.env.MAXIMO_SS_PASSWORD;
if (!url || !user || !pass) {
  console.error('SELFSERVE_URL, MAXIMO_SS_USER und MAXIMO_SS_PASSWORD setzen.');
  process.exit(2);
}
const outDir = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10));
fs.mkdirSync(outDir, { recursive: true });

// Nur den Inhaltsbereich speichern, nicht die lange Navigationsliste der Seitenleiste.
async function mainText(page) {
  const t = await page.innerText('body').catch(() => '');
  const i = t.indexOf('Application administration');
  return i >= 0 ? t.slice(i + 'Application administration'.length).trim() : t;
}

async function controls(page) {
  return page.evaluate(() => {
    const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.x > 60; };
    const out = [];
    document.querySelectorAll('input, textarea, select, button, [role="button"], [role="switch"], [role="checkbox"]').forEach(e => {
      if (!vis(e)) return;
      const label = e.getAttribute('aria-label') || e.getAttribute('placeholder') || e.getAttribute('label') ||
        (e.labels && e.labels[0] && e.labels[0].innerText) || e.innerText || '';
      out.push(`${e.tagName.toLowerCase()}${e.type ? '[' + e.type + ']' : ''} ${label.trim().replace(/\s+/g, ' ').slice(0, 80)}`);
    });
    return out;
  });
}

async function shot(page, name) {
  await page.screenshot({ path: path.join(outDir, name + '.png'), fullPage: true });
  fs.writeFileSync(path.join(outDir, name + '.txt'), await mainText(page));
}

async function waitSettled(page, ms = 4000) {
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(ms);
  // Ladeanzeige (Carbon-Spinner) abwarten, max. 60 s.
  await page.waitForFunction(() => ![...document.querySelectorAll('.cds--loading, .bx--loading, [class*="loading-overlay"]')]
    .some(e => e.getBoundingClientRect().width > 0), null, { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(1000);
}

async function login(page) {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  const userField = page.getByPlaceholder(/username/i);
  await userField.waitFor({ timeout: 60000 });
  await userField.fill(user);
  await page.getByPlaceholder(/password/i).fill(pass);
  await page.getByRole('button', { name: /log in/i }).click();
  await page.waitForURL(/selfserve/, { timeout: 120000 });
  await page.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await waitSettled(page);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const log = [];
  page.on('console', m => { if (m.type() === 'error') log.push('console: ' + m.text().slice(0, 300)); });
  page.on('response', r => { if (r.status() >= 400) log.push(r.status() + ' ' + r.url().slice(0, 300)); });
  page.on('requestfailed', r => log.push('failed: ' + r.url().slice(0, 300)));
  // Unbehandelte JS-Fehler der Seite (z. B. "Cannot read properties of undefined") samt Stacktrace.
  page.on('pageerror', e => log.push('pageerror: ' + e.message + '\n' + String(e.stack || '').split('\n').slice(0, 6).join('\n')));
  const summary = {};
  try {
    await login(page);
    await shot(page, '00-start');
    for (const offer of OFFERS) {
      const res = (summary[offer] = { gefunden: false });
      try {
        log.push('--- ' + offer);
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
        const search = page.getByPlaceholder('Search').last();
        await search.waitFor({ timeout: 90000 });
        await search.fill(offer);
        await search.press('Enter');
        await page.waitForURL(/_p=search/, { timeout: 60000 });
        await waitSettled(page);
        await shot(page, offer + '-01-suche');
        const txt = await mainText(page);
        const m = txt.match(/Offerings\((\d+)\)/);
        res.treffer = m ? Number(m[1]) : null;
        if (!res.treffer) continue;
        // Erster Treffer in der Ergebnisliste (Kachel/Link unterhalb der Reiter).
        const hit = page.locator('main').getByText(/.+/).filter({ hasNotText: /Offerings\(|Solutions\(|Current Updates\(|Search Results|These results|Self Serve/ });
        const tile = page.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last();
        const target = (await tile.isVisible().catch(() => false)) ? tile : hit.last();
        res.titel = (await target.innerText().catch(() => '')).trim().split('\n')[0];
        await target.click();
        await waitSettled(page, 8000);
        res.gefunden = true;
        res.url = page.url();
        await shot(page, offer + '-02-angebot');
        res.controls = await controls(page);
        fs.writeFileSync(path.join(outDir, offer + '-02-controls.txt'), res.controls.join('\n'));
        // Zusätzliche Reiter (aus dem Custom-Dialog übernommen) einzeln öffnen.
        const tabs = await page.getByRole('tab').allInnerTexts().catch(() => []);
        res.reiter = tabs.map(t => t.trim()).filter(Boolean);
        let n = 3;
        for (const t of res.reiter) {
          if (/^Offering Details$|^Reviews/.test(t)) continue;
          await page.getByRole('tab', { name: t }).click();
          await waitSettled(page, 3000);
          await shot(page, offer + '-0' + n++ + '-reiter-' + t.replace(/[^A-Za-z0-9]+/g, '_').slice(0, 30));
        }
      } catch (e) {
        res.fehler = e.message.split('\n')[0];
        log.push('FEHLER ' + offer + ': ' + res.fehler);
        await shot(page, offer + '-fehler').catch(() => {});
      }
    }
  } catch (e) {
    log.push('FEHLER: ' + e.message);
    await shot(page, 'fehler').catch(() => {});
  }
  fs.writeFileSync(path.join(outDir, 'log.txt'), log.join('\n'));
  fs.writeFileSync(path.join(outDir, 'summary.json'), JSON.stringify(summary, null, 2));
  console.log(JSON.stringify(summary, null, 2));
  console.log('Ergebnis in', outDir);
  await browser.close();
})();
