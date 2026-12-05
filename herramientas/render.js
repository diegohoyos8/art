// Renderiza un SVG a PNG (vista previa). uso: node render.js in.svg out.png [fondo] [ancho]
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [f,out,bg='#ffffff',w='600']=process.argv.slice(2);const W=+w,H=Math.round(W*1.4142);
const b=await chromium.launch();const p=await b.newPage({viewport:{width:W,height:H}});
let svg=fs.readFileSync(f,'utf8').replace(/^<\?xml[^>]*>/,'');
await p.setContent(`<style>body{margin:0;background:${bg};display:flex;align-items:center;justify-content:center;height:${H}px}svg{max-width:${W}px;max-height:${H}px;width:${W}px;height:${H}px}</style>${svg}`);
await p.screenshot({path:out});await b.close();})();
