// Legt eine Playwright-Session fuer export.js/import.js an (storageState). Enthaelt Cookies: nicht einchecken!
// Aufruf: set -a; source .env.selfserve; set +a; MAXIMO_SS_USER=claudeai MAXIMO_SS_PASSWORD="$MAXIMO_SS_CLAUDEAI_PASSWORD" node tools/appdesigner/login.js <statedir>
const { chromium } = require('playwright');
const S = process.argv[2], url = process.env.SELFSERVE_URL, user = process.env.MAXIMO_SS_USER, pass = process.env.MAXIMO_SS_PASSWORD;
if (!S || !url || !user || !pass) { console.error('statedir, SELFSERVE_URL, MAXIMO_SS_USER, MAXIMO_SS_PASSWORD setzen.'); process.exit(2); }
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }); const p = await ctx.newPage();
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByPlaceholder(/username/i).fill(user);
  await p.getByPlaceholder(/password/i).fill(pass);
  await p.getByRole('button', { name: /log in/i }).click();
  await p.waitForURL(/selfserve/, { timeout: 120000 });
  await p.getByPlaceholder('Search').last().waitFor({ timeout: 120000 });
  await ctx.storageState({ path: S + '/state.json' });
  console.log('Session gespeichert in', S + '/state.json');
  await b.close();
})();
