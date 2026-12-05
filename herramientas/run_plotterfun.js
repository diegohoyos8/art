// Automatiza plotterfun (servido en localhost:8765): carga imagen, elige algoritmo, guarda SVG.
// uso: node run_plotterfun.js imagen.png algoritmo.js out.svg [anchoLienzo] ["Param=valor;..."]
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [img,algo,out,w='600',params='']=process.argv.slice(2);
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1200}});
await p.goto('http://localhost:8765/main.htm');
await p.fill('#pcw', w);
const [fc]=await Promise.all([p.waitForEvent('filechooser'),p.click('text=Select image')]);
await fc.setFiles(img); await p.waitForTimeout(1500);
await p.selectOption('#algorithm', algo); await p.waitForTimeout(1500);
for (const kv of params.split(';').filter(Boolean)) {   // "Line Count=120;Amplitude=2"
  const [k,v]=kv.split('='); await p.evaluate(([k,v])=>{window.config[k]=isNaN(+v)?(v==='true'?true:v):+v},[k,v]); }
await p.click('text=Use image');
// espera a que termine: el contenido del path deja de crecer
let last=-1, stable=0;
for(let i=0;i<240 && stable<4;i++){await p.waitForTimeout(1000);
  const n=await p.evaluate(()=>document.querySelector('svg').innerHTML.length);
  stable = (n===last && n>100) ? stable+1 : 0; last=n;}
const svg=await p.evaluate(()=>new XMLSerializer().serializeToString(document.querySelector('svg')));
fs.writeFileSync(out,svg);console.log(algo,'->',out,svg.length,'bytes');await b.close();})();
