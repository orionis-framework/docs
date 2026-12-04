// Render the literal localized diagrams with the documentation's installed Mermaid.
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.argv[2]);
(async () => {
 const cases = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
 const browser = await chromium.launch({headless:true});
 try {
  const page = await browser.newPage();
  await page.goto('about:blank');
  await page.addScriptTag({path:path.resolve('node_modules/mermaid/dist/mermaid.min.js')});
  await page.evaluate(()=>mermaid.initialize({startOnLoad:false, securityLevel:'strict'}));
  const observations=[];
  for (const [i,code] of cases.entries()) {
   const result=await page.evaluate(async ({code,i})=>{
    const {diagramType} = await mermaid.parse(code);
    const {svg}=await mermaid.render('audit'+i,code);
    const doc=new DOMParser().parseFromString(svg,'image/svg+xml');
    if (doc.querySelector('parsererror') || !doc.querySelector('svg')) throw Error('Invalid SVG');
    return {type:diagramType,paths:doc.querySelectorAll('path,line,polyline').length};
   },{i,code});
   if (!result.paths) throw Error('Empty diagram '+i);
   observations.push(result);
  }
  fs.writeFileSync(process.argv[4],JSON.stringify(observations));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

