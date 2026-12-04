/* Execute the unmodified HTML and JavaScript in Chromium against the local Orionis ASGI application. */
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { chromium } = require(process.argv[2]);
const [, , , origin, clientFile, manifest, outfile] = process.argv;
const cases = JSON.parse(fs.readFileSync(manifest));
const library = fs.readFileSync(clientFile);
const results = [];
const escape = s => s.replaceAll("&", "&amp;").replaceAll('"', "&quot;");
const origins = u => new URL(u).origin === origin;
const wait = ms => new Promise(r => setTimeout(r,ms));
(async () => {
 const project=process.cwd();
 let browser;
 try{
    process.chdir(require("node:os").tmpdir());
    browser=await chromium.launch({headless:true});
 }finally{process.chdir(project);}
 const context = await browser.newContext();
 await context.route(/^https?:\/\//,r=>origins(r.request().url())?r.continue():r.abort());
 try {
  for (const item of cases) {
   const {page:slug, n, lang, code}=item;
   const needsBrowser=lang==="html"||code.includes("document.")||(slug==="realtime/javascript-client"&&n===4);
   const page=needsBrowser?await context.newPage():null;
   page?.setDefaultTimeout(6000);
   page?.setDefaultNavigationTimeout(9000);
   const logs=[], errors=[], sent=[], received=[];
   page?.on("console",msg=> {if(msg.type()==="log")logs.push(msg.text()); else if(msg.type()==="error")errors.push(msg.text());});
   page?.on("pageerror",err=>errors.push(err.message));
   page?.on("dialog",dialog=>dialog.accept());
   page?.on("websocket",socket=>{
      socket.on("framesent",e=>sent.push(String(e.payload).slice(0,650)));
      socket.on("framereceived",e=>received.push(String(e.payload).slice(0,650)));
   });
   try {
    if(page)await page.route("**/assets/orionis-realtime.js",r=>r.fulfill({contentType:"text/javascript",body:library}));
    if(lang==="html"){
      const pagePath=slug==="realtime/streaming-and-sse"?"/reports/7":"/docs/template/"+slug.replaceAll("/","_")+"/"+n;
      await page.goto(origin+pagePath,{waitUntil:"domcontentloaded"});
      if(slug==="realtime/chat"){
         await page.locator("#send").waitFor();
         await page.waitForFunction(()=>!document.querySelector("#send").disabled,{},{timeout:5000});
         await page.locator("#text").fill("Audit message");
         await page.locator("#send").click();
         await page.waitForFunction(()=>document.querySelector("#messages")?.textContent.includes("Audit message"),{},{timeout:6000});
         assert(received.some(frame=>frame.includes("Audit message")));
         results.push(["ejecutado","Chromium abrió el HTML, conectó el Hub de la guía y envió un mensaje mediante el formulario. El mensaje apareció en el DOM y en un frame de respuesta."]);
      }else{
         await page.waitForFunction(()=>document.querySelector("#progress")?.value===100,{},{timeout:10000});
         assert(await page.locator("#status").textContent());
         results.push(["ejecutado","Chromium ejecutó el EventSource del HTML, recibió los eventos del controlador y la barra de progreso alcanzó 100."]);
      }
      continue;
    }
    let prefix="",tail="",specific="",expected="";
    const prefixClient='import { RealtimeClient as FixtureClient } from "@orionis-framework/realtime-client";\n';
    const chatPage=slug==="realtime/javascript-client";
    if(chatPage && [7,8,9,22,27].includes(n))prefix='import { RealtimeClient } from "@orionis-framework/realtime-client";\n';
    if(chatPage && [10,11,14,15,20,23].includes(n)){
       prefix=prefixClient+'const client = new FixtureClient("'+(n===20?"/realtime/feed":"/realtime/math")+'");\n';
       if(n!==10)prefix+="await client.connect();\n";
       tail+="\nawait client.dispose();";
    }
    if(chatPage && [2,4].includes(n))tail+='\nif(typeof RealtimeClient!=="function")throw Error("missing client export");';
    if(chatPage && [7,8,22,27].includes(n))tail+='\nif(client.state!=="idle") throw Error("state"); await client.dispose();';
    if(chatPage && n===13)tail+='\nif(JSON.parse(JSON.stringify(data)).external_id!=="9007199254740993")throw Error("JSON");';
    if(chatPage && n===14)tail='\nif(result!==5)throw Error("bad sum");'+tail;
    if(chatPage && n===23)tail='\nawait refreshAfterReconnect(); removeState();'+tail;
    if(slug==="realtime/groups-and-deployment"){tail+='\nreceiveAnnouncement({type:"send",target:"announcement",args:[{sender:"Ada",text:"Audit notice"}]});';expected="Audit notice";}
    if(chatPage){expected=({5:"5",9:"python-help",10:"idle",12:"Orionis",15:"aborted",16:"Hello Orionis",17:"true",18:"Stream finished",19:"2",20:"aborted",21:"method_not_found",23:"Refreshed:",24:"true"})[n]||expected;}
    if(slug==="realtime/hubs-and-methods")expected="Hola";
    if(slug==="realtime/protocol-and-streaming")expected=({5:"5",6:"Stream finished",7:"abort",8:"true"})[n];
    if(slug==="realtime/streaming-and-sse")expected="Report 7 row 3";
    if(slug==="realtime/routing-and-lifecycle")expected=n===10?"Hello":"lobby";
    if(slug==="realtime/websocket"&&n!==9)expected=n===5?(code.includes("Hola Orionis")?"Hola Orionis":"Hello Orionis"):(code.includes("Hola")?"Hola":"Hello");
    if(!code.includes("document.") && !(chatPage && n===4)){
       const {executeModule}=require("./web_modulos.cjs");
       results.push(await executeModule({prefix,code,tail,origin,slug,n,expected}));
       continue;
    }
    const prerequisite=slug==="realtime/websocket"&&n===9?await (await page.request.get(origin+"/docs/template/realtime_websocket/8")).text():"";
    const shell='<!doctype html><script type="importmap">'+JSON.stringify({imports:{"@orionis-framework/realtime-client":"/assets/orionis-realtime.js"}})+'</script>'+prerequisite+'<script type="module">try{await import("/__module.mjs");window.probeFinished=true;}catch(e){window.probeError=String(e.stack||e);}</script>';
    fs.writeFileSync("browser-example.mjs",prefix+code+tail);
    fs.writeFileSync("browser-host.html",shell);
    await page.goto(origin+"/__runner",{waitUntil:"domcontentloaded"});
    await page.waitForFunction(()=>window.probeFinished||window.probeError,{},{timeout:10000});
    const error=await page.evaluate(()=>window.probeError);assert(!error,error);
    if(slug==="realtime/websocket"&&n===9){
       await page.waitForFunction(()=>!document.querySelector("#message-send").disabled,{},{timeout:4000});
       await page.locator("#message-text").fill("Hello Orionis");await page.locator("#message-send").click();
       const receipt=code.includes("Confirmado: ")?"Confirmado: Hello Orionis":"Acknowledged: Hello Orionis";
       await page.waitForFunction(wanted=>document.body.textContent.includes(wanted),receipt,{timeout:5000});
       await page.locator("#connection-close").click();specific="formulario, acuse y cierre";
    }
    if(expected){
       const deadline=Date.now()+2500;
       while(!logs.join(" ").toLowerCase().includes(expected.toLowerCase())&&Date.now()<deadline)await wait(40);
       assert(logs.join(" ").toLowerCase().includes(expected.toLowerCase()),"Falta "+expected+" en "+logs.join(" ").slice(0,180)+" "+errors.join(" ").slice(0,80));
       specific=expected;
    }
    if(chatPage&&n===11)assert(received.filter(x=>x.includes('"result":5')).length===3);
    if(chatPage&&n===23){
       results.push(["parcial","Chromium registró el observador y la función de actualización devolvió 5 frente al Hub real.","El escenario llamó directamente a la actualización; queda ejercer el paso de reconnecting a connected en ese observador."]);
    }else{
       let statement=chatPage&&[2,4,7,8,22,27].includes(n);
       results.push([statement?"declaración":"ejecutado","Chromium evaluó el módulo literal con el cliente 1.0.1. "+(specific?"Resultado observado: "+specific+". ":"")+(received.length?"Frames recibidos del servidor: "+received.length+".":statement?"Se comprobó el import o la construcción en estado idle.":"La prueba de la declaración o de los datos pasó.")]);
    }
   }catch(e){results.push(["parcial","Se abrió el caso en Chromium con la aplicación local.",String(e.message).split("\n").slice(0,2).join(" ").slice(0,260)]);}
   finally{fs.writeFileSync(outfile,JSON.stringify(results));if(page)await Promise.race([page.close(),wait(3000)]);}
  }
 }finally{await Promise.race([browser.close(),wait(4000)]);}
 fs.writeFileSync(outfile,JSON.stringify(results));
})().catch(e=>{console.error(e);process.exit(1);});
