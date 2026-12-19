import { chromium } from '@playwright/test';
import fs from 'node:fs/promises';
const browser=await chromium.launch({channel:'chrome'});
const page=await browser.newPage({viewport:{width:1440,height:1000},reducedMotion:'reduce'});
await page.addInitScript(()=>{
  globalThis.__points=[];
  const arc=CanvasRenderingContext2D.prototype.arc;
  CanvasRenderingContext2D.prototype.arc=function(...args){globalThis.__points.push(args.slice(0,2));if(globalThis.__points.length>10000)globalThis.__points.splice(0,5000);return arc.apply(this,args);};
});
try{
 await page.goto('http://127.0.0.1:8537/universe/?mode=synthetic');
 await page.locator('canvas.graph-2d').waitFor();
 await page.waitForTimeout(1000);
 console.log(await page.evaluate(()=>({canvas:{w:document.querySelector('canvas.graph-2d').width,h:document.querySelector('canvas.graph-2d').height,client:document.querySelector('canvas.graph-2d').clientWidth},points:globalThis.__points.slice(-96).reduce((a,p)=>({minX:Math.min(a.minX,p[0]),maxX:Math.max(a.maxX,p[0]),minY:Math.min(a.minY,p[1]),maxY:Math.max(a.maxY,p[1])}),{minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity})})));
 await page.screenshot({path:'../../reports/verification/advanced-2-dark.png',fullPage:true});
 await page.getByRole('button',{name:'Présenter la démo synthétique',exact:true}).click();
 await page.waitForTimeout(500);
 const result=await page.evaluate(()=>({fullscreen:!!document.fullscreenElement,message:document.querySelector('.presentation-bar')?.textContent}));
 console.log(result);
 await fs.writeFile('../../reports/verification/advanced-presentation.json',JSON.stringify(result,null,2));
}finally{await browser.close();}
