// REST-Zugriff auf Maximo über die Browser-Session von claudeai (kein API-Key nötig).
// 1. Session einmalig per Playwright anlegen: node tools/maximo-rest.js login <statefile>
// 2. Aufrufe: node tools/maximo-rest.js <statefile> GET|POST|DELETE <pfad> [jsonbody-datei] [header-json]
//    z. B. node tools/maximo-rest.js state.json GET '/maximo/oslc/os/CDUIOFF?oslc.where=itemnum="CXJUMP"&oslc.select=*&lean=1'
// Schreibende Aufrufe holen automatisch das CSRF-Token (Header csrftoken).
// Hinweis: REST verbraucht keine Webclient-Session. Webclient-Aufrufe (/maximo/ui/...) per Playwright
// öffnen je Lauf eine neue UI-Session; zu viele führen zu "maximum number of sessions allowed".
const { chromium, request } = require('playwright');
const fs = require('fs');
const BASE = (process.env.SELFSERVE_URL || '').replace(/\/maximo\/.*$/, '');

async function login(stateFile) {
  const b = await chromium.launch();
  const ctx = await b.newContext();
  const p = await ctx.newPage();
  await p.goto(process.env.SELFSERVE_URL, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(process.env.MAXIMO_SS_USER);
  await p.getByPlaceholder(/password/i).fill(process.env.MAXIMO_SS_PASSWORD);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 });
  await ctx.storageState({ path: stateFile });
  await b.close();
}

(async () => {
  const [a1, a2, path, bodyFile, hdr] = process.argv.slice(2);
  if (a1 === 'login') return login(a2);
  const stateFile = a1, method = a2;
  const r = await request.newContext({ storageState: stateFile, baseURL: BASE,
    extraHTTPHeaders: Object.assign({ accept: 'application/json' }, hdr ? JSON.parse(hdr) : {}) });
  const opt = { method, headers: {} };
  if (method !== 'GET') {
    const c = await r.get('/maximo/oslc/login?csrf=1&lean=1');
    opt.headers.csrftoken = c.headers()['csrftoken'];
  }
  if (bodyFile) { opt.data = fs.readFileSync(bodyFile, 'utf8'); opt.headers['content-type'] = 'application/json'; }
  const res = await r.fetch(path, opt);
  process.stderr.write(res.status() + '\n');
  process.stdout.write(await res.text());
})();
