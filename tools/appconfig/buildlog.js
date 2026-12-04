// Build-Log der letzten Veroeffentlichung einer MAF-App laden (ZIP).
// Aufruf: node tools/appconfig/buildlog.js <statedir> [APP]   (Session aus publish.js: <statedir>/ac-state.json)
// Ergebnis: <statedir>/log.zip, danach entpacken: unzip <statedir>/log.zip -d <statedir>/logs
const { chromium } = require('playwright');
const fs = require('fs');
const [S, APP = 'SELFSERVE'] = process.argv.slice(2);
const AC = 'https://appconfig.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com';
(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({ storageState: S + '/ac-state.json' });
  const p = await c.newPage();
  await p.goto(AC + '/', { waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(6000);
  const prof = await p.evaluate(async () => (await (await fetch('https://api.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com/profile?lean=1', { credentials: 'include' })).json()));
  const user = prof.user.id, ws = Object.keys(prof.user.workspaces)[0];
  const r = await p.evaluate(async u => {
    const res = await fetch(u);
    const buf = new Uint8Array(await res.arrayBuffer());
    let s = ''; for (let i = 0; i < buf.length; i += 8192) s += String.fromCharCode(...buf.subarray(i, i + 8192));
    return { status: res.status, len: buf.length, b64: btoa(s) };
  }, `${AC}/config/server/logs/${APP}/download?userId=${user}&workspaceId=${ws}`);
  console.log(r.status, r.len);
  fs.writeFileSync(S + '/log.zip', Buffer.from(r.b64, 'base64'));
  await b.close();
})();
