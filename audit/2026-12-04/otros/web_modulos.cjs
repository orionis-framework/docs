/* Run standalone ES modules in a Node process with real WebSocket connections. */
const fs=require("node:fs");
const path=require("node:path");
const {promisify}=require("node:util");
const exec=promisify(require("node:child_process").execFile);

async function executeModule({prefix,code,tail,origin,slug,n,expected}){
 const outfile=path.resolve("checked-module.mjs");
 const log=JSON.stringify;
 const reconnect=slug==="realtime/javascript-client" && n===23;
 const preamble=`
 import {format} from "node:util";
 globalThis.location=new URL(${log(origin)});
 globalThis.window=globalThis;
 globalThis.confirm=()=>true;
 const fixtureFetch=globalThis.fetch;
 globalThis.fetch=(url,options)=>fixtureFetch(new URL(url,location.href),options);
 const fixtureSocket=globalThis.WebSocket;
 const targets=[], frames=[], sockets=[], messages=[];
 ${reconnect?`const net=await import("node:net");const frontend=[];const proxy=net.createServer(socket=>{frontend.push(socket);const remote=net.connect(Number(location.port),"127.0.0.1");remote.on("error",()=>socket.destroy());socket.on("error",()=>remote.destroy());socket.on("close",()=>remote.destroy());socket.pipe(remote).pipe(socket);});await new Promise(r=>proxy.listen(0,"127.0.0.1",r));`:""}
 globalThis.WebSocket=class extends fixtureSocket{
   constructor(url,protocols){
     const destination=new URL(url,location.href);
     ${reconnect?'destination.port=String(proxy.address().port);':''}
     if(destination.hostname!=="127.0.0.1")throw Error("unexpected remote socket");
     super(destination,protocols);
     targets.push(destination.pathname);sockets.push(this);
     this.addEventListener("message",event=>frames.push(String(event.data)));
   }
 };
 console.log=(...args)=>messages.push(format(...args));
 const waitFor=async fn=>{
   for(let i=0;i<190;i++){if(fn())return;await new Promise(r=>setTimeout(r,35));}
   throw Error("sin respuesta: "+JSON.stringify({messages,targets,frames:frames.slice(0,3)}));
 };
 `;
 if(slug==="realtime/javascript-client" && n===9){expected="";tail+='\nif(!targets.includes("/realtime/chat/lobby")||!targets.includes("/realtime/chat/python-help"))throw Error("No se cambió de sala");';}
 if(slug==="realtime/javascript-client" && n===23){
   tail='\nfrontend[0].destroy();await waitFor(()=>messages.join(" ").includes("Refreshed: 5"));removeState();await client.dispose();proxy.close();';
 }
 if(slug==="realtime/javascript-client" && n===11)tail+='\nif(frames.filter(s=>JSON.parse(s).result===5).length!==3)throw Error("Se esperaban tres sumas");';
 const post=expected?'\nawait waitFor(()=>messages.join(" ").toLowerCase().includes('+log(expected.toLowerCase())+'));':'';
 const serialize='\nprocess.stdout.write(JSON.stringify({messages,targets,count:frames.length}));process.exit(0);';
 fs.writeFileSync(outfile,[preamble,prefix,code,tail,post,serialize].join("\n"));
 const {stdout}=await exec(process.execPath,[outfile],{timeout:24000,windowsHide:true,encoding:"utf8"});
 const result=JSON.parse(stdout);
 const declaration=slug==="realtime/javascript-client"&&[2,4,7,8,22,27].includes(n);
 let detail=expected?"Salida comprobada: "+expected+". ":"";
 if(result.count)detail+="Frames recibidos: "+result.count+". ";
 if(result.targets.length)detail+="Ruta: "+[...new Set(result.targets)].join(", ")+".";
 if(!detail)detail=declaration?"El import o la construcción en estado idle pasó.":"Los datos y las aserciones del fragmento coincidieron.";
 return [declaration?"declaración":"ejecutado","Node 22 evaluó el módulo literal del cliente 1.0.1. "+detail.trim()];
}
module.exports={executeModule};
