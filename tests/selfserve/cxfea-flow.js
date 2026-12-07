// Abnahme CXFEA in Self Serve: Positionen erfassen, Summe pruefen, Absenden ohne und mit Anhang/Begruendung.
// Aufruf: node tests/selfserve/cxfea-flow.js [--submit [--attach-first]]   (als claudeai, legt Entwurfs-SRs an)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const url = process.env.SELFSERVE_URL; const doSubmit = process.argv.includes('--submit'); const attachFirst = process.argv.includes('--attach-first');
const out = path.join(__dirname, '..', '..', 'snapshots', 'selfserve', new Date().toISOString().slice(0, 10), 'cxfea-flow');
fs.mkdirSync(out, { recursive: true });
const shot = async (p, n) => p.screenshot({ path: path.join(out, n + '.png'), fullPage: true });
let failed = 0;
const check = (name, ok, info) => { console.log((ok ? 'OK    ' : 'FEHLER') + ' ' + name + (info ? ' | ' + info : '')); if (!ok) failed++; };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 1100 } });
  const api = [];
  p.on('response', async r => {
    if (/script\/(CXFEAAPI|CDUIDRAFTCR|CDUICRSUBMIT|CDUIADDTOCART|CDUICRUPDATE)/i.test(r.url()) && r.request().method() === 'POST') {
      let t = ''; try { t = await r.text(); } catch (e) {}
      api.push(r.url().split('/script/')[1].split('?')[0] + ' ' + (r.request().postData() || '').slice(0, 220) + ' -> ' + t.slice(0, 260).replace(/\s+/g, ' '));
    }
  });
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER); await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 }); await p.waitForTimeout(8000);
  const s = p.getByPlaceholder('Search').last(); await s.fill('CXFEA'); await s.press('Enter');
  await p.waitForURL(/_p=search/, { timeout: 60000 }); await p.waitForTimeout(10000);
  await p.locator('[class*="tile"], [class*="card"], [role="listitem"], li').filter({ hasText: /Refund and Expenses/ }).last().click();
  await p.waitForTimeout(20000);
  await shot(p, '01-seite');
  check('Positionsliste sichtbar', await p.getByRole('button', { name: /Position hinzuf/ }).count() > 0);
  check('Feld "Sum" ausgeblendet', await p.getByText(/^Sum$/).count() === 0);
  const add = () => p.getByRole('button', { name: /Position hinzuf/ }).click().then(() => p.waitForTimeout(3500));
  const fill = async (label, idx, val) => { const f = p.getByLabel(label, { exact: true }).nth(idx); await f.fill(val); await f.press('Tab'); await p.waitForTimeout(3500); };
  await add(); await add();
  await fill('Beschreibung', 0, 'Bahnticket'); await fill('Anzahl', 0, '2'); await fill('Brutto-Preis EUR', 0, '12.5');
  await fill('Beschreibung', 1, 'Taxi'); await fill('Anzahl', 1, '1'); await fill('Brutto-Preis EUR', 1, '7.30');
  await shot(p, '02-zwei-zeilen');
  check('Gesamtbetrag 32.30', await p.getByText('Gesamtbetrag EUR (brutto): 32.30').count() > 0, await p.getByText(/Gesamtbetrag EUR/).last().innerText());
  await p.getByRole('button', { name: 'Löschen' }).nth(1).click(); await p.waitForTimeout(3500);
  check('Gesamtbetrag nach Loeschen 25.00', await p.getByText('Gesamtbetrag EUR (brutto): 25.00').count() > 0);
  await shot(p, '03-nach-loeschen');
  // Absenden ohne Anhang: muss mit der Meldung aus CXOFFFEA_SUBMIT scheitern
  await p.getByLabel('Rechnungsnummer').fill('RE-2026-1'); const dt = p.getByPlaceholder('M/D/YY').first(); await dt.click(); await p.waitForTimeout(1000);
  // Carbon/flatpickr: Tag im Kalender anklicken (Tippen wird nicht uebernommen)
  // Carbon-DatePicker uebernimmt getippte Werte nicht: ueber die flatpickr-Instanz setzen (loest onChange aus)
  await dt.evaluate(el => el._flatpickr.open()); await p.waitForTimeout(1000);
  await p.locator('.flatpickr-calendar.open .flatpickr-day[aria-label="December 1, 2026"]').click({ timeout: 5000 });
  await p.waitForTimeout(3000);
  await shot(p, '03b-datum'); check('Leistungsdatum korrekt angezeigt (1. Dezember 2026)', /^12\/0?1\/(20)?26$/.test(await dt.inputValue()), await dt.inputValue());
  await p.getByLabel(/Begründung/).fill('Dienstreise'); await p.waitForTimeout(2000);
  if (doSubmit) {
    const body = async () => (await p.locator('body').innerText()).replace(/\s+/g, ' ');
    const submit = async n => { await p.getByRole('button', { name: /^Submit$/ }).click(); await p.waitForTimeout(20000); await shot(p, n); return body(); };
    const upload = async () => { const f = path.join(out, 'beleg.txt'); fs.writeFileSync(f, 'Testbeleg CXFEA'); await p.locator('input[type=file]').first().setInputFiles(f); await p.waitForTimeout(8000); };
    if (!attachFirst) {
      // 1. ohne Anhang: CXOFFFEA_SUBMIT muss ablehnen. Danach ist die Entwurfs-SR weg (CDUICRSUBMIT rollt zurueck),
      //    ein zweiter Submit auf derselben Seite scheitert mit "no Service Request to be submitted".
      const t1 = await submit('04-submit-ohne-anhang');
      check('Submit ohne Anhang abgelehnt', /Rechnungsbelege.*anh/i.test(t1), t1.match(/Bitte h.ngen[^.]*\./i)?.[0]);
      check('Ablehnung ohne Serveraufruf (Entwurf bleibt)', !api.some(x => /^CDUICRSUBMIT/.test(x)));
      // Seit 2026-12-07 prueft der Browser vorher: danach Anhang anhaengen und erneut absenden, muss durchlaufen.
      await upload(); await p.waitForTimeout(2000);
      const t1b = await submit('04b-submit-nach-anhang');
      const err = t1b.match(/(CTGRC\d+E[^.]*\.|An error occurred[^.]*|Bitte [^.]*\.)/)?.[0];
      check('Zweites Absenden mit Anhang erfolgreich', !err && api.some(x => /^CDUICRSUBMIT.*rdfs:member/.test(x)), err || '');
    } else {
      // 2. Anhang VOR dem Submit hochladen: kommt er an der SR an, laeuft der Submit durch
      await upload(); await p.getByLabel(/Begründung/).fill('Dienstreise nach Berlin'); await p.waitForTimeout(3000);
      await shot(p, '05-mit-anhang');
      const t2 = await submit('06-nach-submit');
      const err = t2.match(/(CTGRC\d+E[^.]*\.|An error occurred[^.]*|Bitte [^.]*\.)/)?.[0];
      check('Submit mit Anhang vor dem Absenden erfolgreich', !err, err || p.url());
    }
  }
  console.log('API\n' + api.join('\n'));
  await b.close();
  process.exit(failed ? 1 : 0);
})();
