// Import einer Anwendungsdefinition in Application Designer (Playwright). VORHER exportieren und sichern!
// Aufruf: node import.js <statedir> <datei.xml>
const { chromium } = require('playwright');
const [S,file]=process.argv.slice(2);
const B='https://gtmdemo.manage.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com';
(async()=>{
 const b=await chromium.launch(); const ctx=await b.newContext({viewport:{width:1440,height:900},storageState:S+'/state.json'}); const p=await ctx.newPage();
 await p.goto(B+'/maximo/ui/?event=loadapp&value=designer',{waitUntil:'domcontentloaded',timeout:90000});
 let f; for(let i=0;i<20;i++){ await p.waitForTimeout(2000); f=p.frames().find(x=>x.url().includes('type=embedded')); if(f && await f.getByText('Import Application Defin').count()) break; }
 await f.getByText('Import Application Defin').first().click(); await p.waitForTimeout(5000);
 await p.screenshot({path:S+'/imp1.png'});
 // Datei direkt ins file-Input setzen (robuster als Klick auf "Choose File"); Rueckfall: Klick + filechooser.
 let done=false;
 for(const fr of p.frames()){ const inp=fr.locator('input[type=file]'); if(await inp.count()){ await inp.first().setInputFiles(file); done=true; break; } }
 if(!done){ const fcP=p.waitForEvent('filechooser',{timeout:30000}); await p.mouse.click(535,447); const fc=await fcP; await fc.setFiles(file); }
 await p.waitForTimeout(2000);
 await p.screenshot({path:S+'/imp2.png'});
 await p.mouse.click(855,541); await p.waitForTimeout(20000);
 await p.screenshot({path:S+'/imp3.png'});
 console.log((await f.innerText('body')).slice(0,800));
 await b.close();
})();
