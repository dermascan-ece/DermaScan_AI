import { chromium } from '@playwright/test';
import fs from 'node:fs/promises';
import path from 'node:path';
const base=process.env.PLAYWRIGHT_BASE_URL??'http://127.0.0.1:8537';
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base))throw Error('Loopback only');
const output=path.resolve('../../reports/verification/advanced-background-native.json');
const browser=await chromium.launch({channel:'chrome',headless:false,args:['--window-size=1440,1000']});
const context=await browser.newContext({viewport:null,reducedMotion:'reduce'});
const page=await context.newPage();
await page.addInitScript(()=>{
  globalThis.__dermaDraws=0;
  const draw=WebGL2RenderingContext.prototype.drawElementsInstanced;
  WebGL2RenderingContext.prototype.drawElementsInstanced=function(...args){globalThis.__dermaDraws++;return draw.apply(this,args);};
});
const samples=[];let passed=false;
try{
  await page.goto(base+'/universe/?mode=synthetic');
  await page.getByRole('button',{name:'Explorer en 3D',exact:true}).click();
  await page.locator('.canvas canvas').waitFor();
  await page.getByRole('button',{name:'Rotation continue',exact:true}).click();
  const cdp=await context.newCDPSession(page);
  await cdp.send('Emulation.setFocusEmulationEnabled',{enabled:false});
  console.log('READY: use native Ctrl+T, wait, then Ctrl+Shift+Tab in this dedicated window.');
  let hiddenSample;
  for(let i=0;i<180;i++){
    const sample=await page.evaluate(()=>({visibility:document.visibilityState,draws:globalThis.__dermaDraws,time:performance.now()}));
    samples.push(sample);
    if(sample.visibility==='hidden')hiddenSample??=sample;
    if(hiddenSample&&sample.visibility==='visible'){
      const lastHidden=samples.filter(s=>s.visibility==='hidden').at(-1);
      passed=lastHidden.time-hiddenSample.time>=1500&&lastHidden.draws-hiddenSample.draws<=1&&sample.draws>lastHidden.draws;
      if(passed)break;
    }
    await new Promise(resolve=>setTimeout(resolve,500));
  }
}finally{
  await fs.writeFile(output,JSON.stringify({browser:browser.version(),headless:false,synthetic:true,trigger:'native Windows browser tab shortcut, no simulated visibility event',passed,samples},null,2));
  await browser.close();
}
if(!passed)process.exitCode=1;
