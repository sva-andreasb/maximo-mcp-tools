// Dateien einer MAF-App in "Application configuration" speichern und veroeffentlichen (Playwright, Session von claudeai).
// Aufruf: node tools/appconfig/publish.js <statedir> <APP> <verzeichnis-mit-dateien> [--nopublish]
// Gespeichert werden app.xml und AppCustomizations.js aus dem Verzeichnis (wenn vorhanden). Vorher Original sichern!
// Login: <statedir>/ac-state.json (Session fuer appconfig.<domain>), sonst Login mit MAXIMO_SS_USER/MAXIMO_SS_PASSWORD.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [S, APP, DIR, flag] = process.argv.slice(2);
const AC = 'https://appconfig.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com';
(async () => {
  const b = await chromium.launch();
  const st = path.join(S, 'ac-state.json');
  const c = await b.newContext(fs.existsSync(st) ? { storageState: st } : {});
  const p = await c.newPage();
  await p.goto(AC + '/', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.waitForTimeout(8000);
  if (await p.getByPlaceholder(/username/i).count()) {
    await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER);
    await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
    await p.getByRole('button', { name: /log in/i }).click();
    await p.waitForTimeout(20000);
  }
  const prof = await p.evaluate(async () => (await (await fetch('https://api.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com/profile?lean=1', { credentials: 'include' })).json()));
  const user = prof.user.id, ws = Object.keys(prof.user.workspaces)[0];
  const q = `userId=${user}&workspaceId=${ws}`;
  const cur = await p.evaluate(async u => (await (await fetch(u)).json()), `${AC}/config/server/application/${APP}?refresh=false&${q}`);
  const files = [];
  for (const f of cur.files) {
    const local = path.join(DIR, f.name);
    if (!fs.existsSync(local) || !/^(app\.xml|AppCustomizations\.js)$/.test(f.name)) continue;
    const content = fs.readFileSync(local, 'utf8');
    if (content === f.content) { console.log('unveraendert', f.name); continue; }
    files.push(Object.assign({}, f, { content }));
  }
  if (files.length) {
    const r = await p.evaluate(async ([u, body]) => { const r = await fetch(u, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body }); return r.status + ' ' + (await r.text()).slice(0, 500); },
      [`${AC}/config/server/application/${APP}?${q}`, JSON.stringify({ files })]);
    console.log('PUT', files.map(f => f.name).join(','), r);
    if (!/^20/.test(r)) { await b.close(); process.exit(1); }
  }
  if (flag !== '--nopublish') {
    const r = await p.evaluate(async u => { const r = await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' } }); return r.status + ' ' + (await r.text()).slice(0, 500); }, `${AC}/config/server/application/${APP}?${q}`);
    console.log('PUBLISH', r);
    for (let i = 0; i < 60; i++) {
      await p.waitForTimeout(20000);
      const s = await p.evaluate(async u => (await (await fetch(u)).text()), `${AC}/config/server/application/${APP}/status?${q}`);
      console.log(new Date().toISOString().slice(11, 19), s.slice(0, 300));
      if (!/running|pending|queued/.test(s)) break;
    }
  }
  await c.storageState({ path: st });
  await b.close();
})();
