// Vista previa realista: tintas en multiplicación sobre el color del papel.
// uso: node render_preview.js obra.svg salida.png [colorPapel] [ancho]
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [f,out,bg='#fbf8f2',w='840']=process.argv.slice(2);const W=+w;
let svg=fs.readFileSync(f,'utf8').replace(/^<\?xml[^>]*>/,'');
const m=svg.match(/viewBox="([\d.\s-]+)"/);let H=Math.round(W*1.4142);
if(m){const v=m[1].trim().split(/\s+/).map(Number);H=Math.round(W*v[3]/v[2]);}
const h=bg.replace('#','');const lum=(parseInt(h.slice(0,2),16)*.3+parseInt(h.slice(2,4),16)*.59+parseInt(h.slice(4,6),16)*.11)/255;
svg=svg.replace(/<g /g,`<g style="mix-blend-mode:${lum<0.35?'screen':'multiply'}" `);
const b=await chromium.launch();const p=await b.newPage({viewport:{width:W,height:H}});
await p.setContent(`<style>body{margin:0;background:${bg}}svg{width:${W}px;height:${H}px;display:block}</style>${svg}`);
await p.screenshot({path:out});await b.close();})();
