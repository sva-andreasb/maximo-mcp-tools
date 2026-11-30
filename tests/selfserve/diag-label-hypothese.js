// Experiment ohne Systemaenderung: Nur die CDUIOFF-Antwort (JSON mit presentationxml) wird im Browser veraendert.
// Hypothese: Self Serve nutzt das Array customTableSeciton als Objekt-Schluessel. Mehrere <section label=...> im ersten Reiter => undefined => "reading 'label'".
// MODE=orig       unveraendert (Kontrolle, Fehler erwartet)
// MODE=nolabel    alle label-Attribute von <section> im ersten <tab> entfernen
// MODE=onelabel   nur das erste Section-Label im ersten <tab> behalten
// MODE=file      presentationxml durch die Datei aus der Variable DIALOG_FILE ersetzen (Test eines neuen Dialogs ohne Systemaenderung)
// Aufruf: set -a; source .env.selfserve; set +a; MAXIMO_SS_USER=claudeai MAXIMO_SS_PASSWORD="$MAXIMO_SS_CLAUDEAI_PASSWORD" MODE=nolabel node tests/selfserve/diag-label-hypothese.js
const { chromium } = require('playwright');
const fs = require('fs');
const url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
const offer = process.env.OFFER || 'CXSWANTRAG', mode = process.env.MODE || 'orig';
if (!url || !user || !pass) { console.error('SELFSERVE_URL, MAXIMO_SS_USER, MAXIMO_SS_PASSWORD setzen.'); process.exit(2); }
const dir = 'snapshots/selfserve/label-' + offer;
fs.mkdirSync(dir, { recursive: true });

function patchXml(xml) {
  if (mode === 'orig') return xml;
  if (mode === 'file') return fs.readFileSync(process.env.DIALOG_FILE, 'utf-8');
  const a = xml.indexOf('<tab '), b = xml.indexOf('<tab ', a + 5);
  let n = 0;
  const first = xml.slice(a, b).replace(/(<section\b[^>]*?)\slabel="[^"]*"/g, (m, pre) => (mode === 'onelabel' && n++ === 0) ? m : pre);
  return xml.slice(0, a) + first + xml.slice(b);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = []; let patched = 0;
  page.on('pageerror', e => errors.push(String(e.message)));
  const bad = [], calls = [];
  page.on('response', async r => {
    try {
      if (!/\/maximo\//.test(r.url()) || /\.(js|css|png|svg|woff2?|gif|jpg)(\?|$)/.test(r.url())) return;
      const t = await r.text();
      if (/CDUIDRAFTCR/.test(r.url())) { fs.writeFileSync(`${dir}/req-${mode}.json`, r.request().postData() || ''); calls.push(`${r.status()} body=${(r.request().postData() || '').length}B -> ${t.replace(/\s+/g, ' ').slice(0, 90)}`); }
      if (/BMXAA\d+E/.test(t)) bad.push(`${r.request().method()} ${r.status()} ${r.url().slice(0, 200)}\n   REQ ${String(r.request().postData() || '').slice(0, 1500)}\n   RESP ${t.replace(/\s+/g, ' ').slice(0, 300)}`);
    } catch (e) { /* Body nicht lesbar */ }
  });
  await page.route(/\/maximo\/oslc\/os\/CDUIOFF\?/, async route => {
    const resp = await route.fetch();
    let j; try { j = await resp.json(); } catch (e) { return route.fulfill({ response: resp }); }
    for (const m of (j.member || [])) if (m.presentationxml && /CXSWAntrag05/.test(m.presentationxml)) {
      const n = patchXml(m.presentationxml); if (n !== m.presentationxml) patched++; m.presentationxml = n;
    }
    return route.fulfill({ response: resp, json: j });
  });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByPlaceholder(/username/i).fill(user);
  await page.getByPlaceholder(/password/i).fill(pass);
  await page.getByRole('button', { name: /log in/i }).click();
  await page.waitForURL(/selfserve/, { timeout: 120000 });
  await page.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await page.waitForTimeout(3000);
  const search = page.getByPlaceholder('Search').last();
  await search.fill(offer); await search.press('Enter');
  await page.waitForURL(/_p=search/, { timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(4000);
  await page.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /\w/ }).last().click();
  await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(10000);
  await page.screenshot({ path: `${dir}/hyp-${mode}.png`, fullPage: true });
  fs.writeFileSync(`${dir}/hyp-${mode}.txt`, await page.innerText('body').catch(() => ''));
  if (bad.length) console.log('FEHLERANTWORTEN:\n' + bad.join('\n'));
  console.log('CDUIDRAFTCR-Aufrufe:', JSON.stringify(calls));
  console.log('MODE', mode, '| gepatcht:', patched, '| pageerrors:', JSON.stringify(errors));
  await browser.close();
})();
