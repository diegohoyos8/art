// Ejecuta un sketch p5.js con el renderer SVG en Chromium y guarda el SVG. uso: node run_p5.js sketch.js out.svg
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const [sk,out]=process.argv.slice(2);
const b=await chromium.launch();const p=await b.newPage();
const lib=f=>fs.readFileSync(path.join(__dirname,'node_modules',f),'utf8');
await p.setContent('<html><body></body></html>');
await p.addScriptTag({content:lib('p5/lib/p5.min.js')});
await p.addScriptTag({content:lib('p5.js-svg/dist/p5.svg.js')});
await p.addScriptTag({content:fs.readFileSync(sk,'utf8')+'\nnew p5();'});
await p.waitForSelector('svg',{timeout:20000});await p.waitForTimeout(1500);
const svg=await p.evaluate(()=>document.querySelector('svg').outerHTML);
fs.writeFileSync(out,svg);console.log('SVG',out,svg.length,'bytes');await b.close();})();
