// Export einer Anwendung aus Application Designer (Playwright, Session aus state.json).
// Aufruf: node export.js <statedir> <APP> <ziel.xml> <maxappsid>  (maxappsid per REST: MXAPIMAXAPP)
const { chromium } = require('playwright'); const fs=require('fs');
const [S,app,out,uid]=process.argv.slice(2);
const B='https://gtmdemo.manage.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com';
(async()=>{
 const b=await chromium.launch(); const ctx=await b.newContext({viewport:{width:1440,height:900},storageState:S+'/state.json'}); const p=await ctx.newPage();
 await p.goto(B+'/maximo/ui/?event=loadapp&value=designer&uniqueid='+uid,{waitUntil:'domcontentloaded',timeout:90000});
 let f; for(let i=0;i<20;i++){ await p.waitForTimeout(2000); f=p.frames().find(x=>x.url().includes('type=embedded')); if(f && await f.getByText('Export Application Defini').count()) break; }
 f=f||p.mainFrame();
 await p.waitForTimeout(4000);
 await p.screenshot({path:S+'/exp1.png'});
 const npP=ctx.waitForEvent('page',{timeout:60000});
 await f.getByText('Export Application Defini').first().click();
 const np=await npP; await np.waitForLoadState().catch(()=>{});
 console.log('export url', np.url());
 if(!np.url().includes(app.toLowerCase()+'.xml')) { console.log('FALSCHE APP'); process.exit(1); }
 const r=await ctx.request.get(np.url()); const body=await r.body(); fs.writeFileSync(out,body); console.log('status',r.status(),body.length);
 await b.close();
})();
