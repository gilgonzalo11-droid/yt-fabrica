"""Prepare a hash-checked local overlay of the F13-only browser/bridge protocol."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from datetime import datetime
import os
import socket
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / "backups/pre_f13_p33_20261125"
OUTPUT = ROOT / "work/f13_p33_flow_overlay"
INSTALLED_P33 = {
    "assets/content.js": "fbd3bc8285d4f5e049d7a7e37127118e978c8fd79ac6296f895cf892c78ccbca",
    "assets/ai-bridge.js": "cc0a1a336bb0d37cb60926ba09b1dda7df7f159b96f652b2b899b144a8e1e517",
    "servidor_ia_flow.py": "c0ad862942bf83aea789c44dcfb2353f98dd9d70d3f28b80202635b19b158b13",
}
PREVIOUS_RECOVERY = {
    "assets/content.js": "d8da03410bcbda63c876bfca655d25cdaa0f99b5f95c7bf3617fdcf73a4099c8",
    "assets/ai-bridge.js": "471cfb27670ee20d19188a785bb6f2f1c7f797f22e9f41c2629d869d204327b6",
    "servidor_ia_flow.py": "7eb3a4e4b189217fabc213202ff28333254a546eec4591fa7494b29994e1d5b9",
}
PREVIOUS_TRACED = {
    "assets/content.js": "e65b51e89827d72909365e49236b88a506d1135d9eaaf8e1de0ae3a5350bee03",
    "assets/ai-bridge.js": "b70f39f1ad98ff2027405b590d94b0c1a43d2ca195356cfa8b8bda1ae13a620e",
    "servidor_ia_flow.py": "94cb765f09f31c4b3d7e1748b91f8ddb0d17da5eb2795a9aa8a96300ea2215fc",
}
PREVIOUS_ADAPTIVE = {
    "assets/content.js": "418d78b99c10a7af38eda8a324ef7f1ba8e487ca8ae00a94de4d85563e037049",
    "assets/ai-bridge.js": "7a46122e38df3bb5134bd99cd305ae061f7f248394166e7cdbec06f0634cba33",
    "servidor_ia_flow.py": "eb0d53b336fa4e349bc199e4148e70ad6eedd024c5b955656c30e251c78214f1",
}
PREVIOUS_FAST = {
    "assets/content.js": "0b9d6444f14be9bfd0a484fb28e1b8070d10a4e6f8e4bb81a60fd6dd513f6867",
    "assets/ai-bridge.js": "8e4e89699def3aae6c0b4d23004e0f387f7c74e7d924a47c55c03ac1380e652b",
}
PREVIOUS_LIFECYCLE = {
    "assets/content.js": "2e6d7d50ffe12be5ac252e076ff7037f1b34965721d2b35f9004753c44f278e1",
    "assets/ai-bridge.js": "71a547445559205007e228bef6ba8c3b2bd25839be18927df250d3ad70d0c1d5",
    "assets/background.js": "6d77be57cf31dcce5c8c9e39c35854f307093042faf81d2a121a9ef462ded2e4",
}
PREVIOUS_BUILD3 = {
    "assets/content.js": "4c03376662c0dec64129c8775991c8216cf4388021207381fe48506f8d05f9fd",
    "assets/ai-bridge.js": "0e2a564c6293b9293ed2d440709b96d9004da3e59f3f4eb1957ac753495e233d",
    "assets/background.js": "f0f958521874892b4bffb7e3e469596cedbba91718dc4b251187321cf39aef43",
    "servidor_ia_flow.py": "9dff0c4a11b867628034024b1eab5b68adf33cbf9e69ac3b54c673de4bb9cb10",
}
PREVIOUS_BUILD4 = {
    "assets/content.js": "6dd4eb615ccaca65c6225fc1dd54eb18533ed38380b00c0e7113557798a4673b",
    "assets/ai-bridge.js": "2fd7ea9135b1255fe347ec857c258ec156ec649aaa7a794d8729270acd6438fb",
    "assets/background.js": "9bacefff96d40a76961f81a224daea7f360a87f03efdaf563b784b1e474d9f95",
    "servidor_ia_flow.py": "5e859f19d09a3881c280ee1dcc4d28249f22f5fc3bd2236a50d090aee6401079",
}
PREVIOUS_AGENT_PRE = {
    "assets/content.js": "3b72b32171a7409a33fe592117c84ceda7dee004d75973d868c5cae7e98ce651",
    "assets/ai-bridge.js": "40bcafef210a42d4cfc19629286eb83693dc4ac2918280e35513ff366fdf4868",
    "assets/background.js": "687640f239b051f56fa72416444d01e63b0ee0462b2ff9c0796a95bfa2d295b7",
    "assets/sidepanel-D3ip4gqQ.js": "148687af3f22a3c358427e807b9d4ce51a7c16bd44f3d879ecdb69a525290a46",
}
PREVIOUS_WORKING_20261127 = {
    "assets/content.js": "930f07e7d3b57f70acc266f0e4528e484656be3374d3f42279c7859a2a70293f",
    "assets/ai-bridge.js": "2e4110b0a4f720faf60ace775f47887fa25847d599322abe2c0090569dc212bf",
    "assets/background.js": "687640f239b051f56fa72416444d01e63b0ee0462b2ff9c0796a95bfa2d295b7",
    "assets/sidepanel-D3ip4gqQ.js": "4992b8db1a2400bb55115ba315e8da4e328248f996f1bad29218196ad0274651",
    "servidor_ia_flow.py": "ecbbfb8cf3816a5c5904b4c31da6609a32e3d07103d744fbad801f6f1ba7f80d",
}
PREVIOUS_P0_INTERIM = {
    "assets/content.js": "20f0c4e8bdac9c0c9cf3b5dd0b1995cc06990143fe6df5d1d29aaef91c0b7398",
    "assets/ai-bridge.js": "450f2a5a197023e548233d8a6ad8e6f6351b8f7779f23acb296708fe05092ab7",
    "assets/background.js": "3e9d975b15ff465509524aefe825a3a30800614760870d09a4d34d90efa48467",
    "assets/sidepanel-D3ip4gqQ.js": "4992b8db1a2400bb55115ba315e8da4e328248f996f1bad29218196ad0274651",
    "servidor_ia_flow.py": "aaa226e22855aebb651c7c015f9d06d4f5e97be46b47f7754c917519401e1f38",
}
PREVIOUS_P0_INSTALLED = {
    "assets/content.js": "1fdd6bec3c132d17f5edd431e2a29518797970001e5e170f6fd18842686af73e",
    "assets/ai-bridge.js": "450f2a5a197023e548233d8a6ad8e6f6351b8f7779f23acb296708fe05092ab7",
    "assets/background.js": "3e9d975b15ff465509524aefe825a3a30800614760870d09a4d34d90efa48467",
    "assets/sidepanel-D3ip4gqQ.js": "4992b8db1a2400bb55115ba315e8da4e328248f996f1bad29218196ad0274651",
    "servidor_ia_flow.py": "aaa226e22855aebb651c7c015f9d06d4f5e97be46b47f7754c917519401e1f38",
}
PREVIOUS_PHASE0_INSTALLED = {
    "servidor_ia_flow.py": "B14B063A32362BC12A48A71585E9961503AD04EAB8C7D6D4A70317845D23524C".lower(),
    "manifest.json": "016c32601d188a1fa051cdb2bf09a0b8680bffa26c900c0b85b0ce3d94227b96",
}
PREVIOUS_PHASE1_BLOCK_A_INSTALLED = {
    "service-worker-loader.js": "c4eeb25097084ebfff0ba419c2272dafc45ef38940a394a70a9c386962fd39f3",
    "assets/f13-download-authority.js": "1578026ca556922e07e4b047cc8d922d4e6f50cfe869afcfbeb7321e6e665c43",
    "assets/background.js": "c3eece06cdf4427559b25d600fdd41a0d73fd82b96142eb1dd070e0acfe47212",
    "assets/ai-bridge.js": "1c62c7123baa55c5e055d7253ddd545b2abb421ede2243b9de3fc94035b8d573",
}
BACKGROUND_BASE_HASH = "5264a0052e91c17ca31b560075a095c51dbe93b5e12a35b0f60b54e63c682aa8"
SIDEPANEL_BASE_HASH = "148687af3f22a3c358427e807b9d4ce51a7c16bd44f3d879ecdb69a525290a46"


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Cambió la extensión. Revisá este punto de integración: {old[:75]!r}")
    return source.replace(old, new, 1)


def patch_content(source):
    source = replace_once(source, 'async function it(){return new Promise(e=>{chrome.runtime.sendMessage({type:"GET_REMOTE_CONFIG"},t=>{e(t??null)})})}', r'''let contextRetired = false;
function contextAlive(){
  try{if(!chrome.runtime?.id) contextRetired = true;}catch{contextRetired = true;}
  return !contextRetired;
}
function contextError(operation,error){
  if(/Extension context invalidated/i.test(String(error))){
    if(!contextRetired) console.warn("[Flow] Se retiró el content script de este documento.", operation, error);
    contextRetired = true;
  }else console.warn("[Flow] " + operation, error);
}
function safeSend(msg, op="sendMessage"){
  if(!contextAlive()) return Promise.resolve(null);
  try{
    const res = chrome.runtime.sendMessage(msg);
    return Promise.resolve(res).catch(error=>{contextError(op,error);return null});
  }catch(error){contextError(op,error);return Promise.resolve(null)}
}
try{
  window.addEventListener("unhandledrejection", ev=>{
    if(/Extension context invalidated/i.test(String(ev?.reason||""))){
      contextError("unhandledrejection", ev.reason);
      ev.preventDefault();
    }
  });
}catch{}
function f13IsPlaceholder(txt){
  const a = String(txt||"").trim();
  return !a || a === "What do you want to create?" || /^¿?qu[eé] quieres crear\??$/i.test(a);
}
async function it(){
  return (await safeSend({type:"GET_REMOTE_CONFIG"},"GET_REMOTE_CONFIG")) ?? null;
}''')
    source = replace_once(source, 'function je(e,...t){const n=t.map(o=>typeof o=="string"?o:o instanceof Error?o.message:JSON.stringify(o)).join(" ");try{chrome.runtime.sendMessage({type:"ACTION_LOG",data:{level:e,message:n,timestamp:Date.now()}}).catch(()=>{})}catch{}}',
                          'function je(e,...t){const n=t.map(o=>typeof o=="string"?o:o instanceof Error?o.message:JSON.stringify(o)).join(" ");safeSend({type:"ACTION_LOG",data:{level:e,message:n,timestamp:Date.now()}},"ACTION_LOG")}')
    source = replace_once(source, 'function Z(e,t,n,o={}){try{chrome.runtime.sendMessage({type:"VIDEO_GENERATION_PROGRESS",data:{promptIndex:e,prompt:t,percentage:0,status:n,...o}}).catch(()=>{})}catch{}}',
                          'function Z(e,t,n,o={}){safeSend({type:"VIDEO_GENERATION_PROGRESS",data:{promptIndex:e,prompt:t,percentage:0,status:n,...o}},"VIDEO_GENERATION_PROGRESS")}')
    source = replace_once(source, 'function F(e){var t;try{chrome.runtime.sendMessage(',
                          'function F(e){var t;if(!contextAlive())return;try{safeSend(')
    source = replace_once(source, 'const n=await chrome.runtime.sendMessage({type:"TYPE_TEXT",text:t});',
                          'const n=await safeSend({type:"TYPE_TEXT",text:t},"TYPE_TEXT");')
    source = replace_once(source, 'const I=await chrome.runtime.sendMessage({type:"GET_DOWNLOAD_STATUS"}).catch(()=>({expected:0,completed:0}));',
                          'if(!contextAlive())break;const I=(await safeSend({type:"GET_DOWNLOAD_STATUS"},"GET_DOWNLOAD_STATUS"))||{expected:0,completed:0};')
    source = replace_once(source, 'setInterval(()=>{if(he)try{chrome.runtime.sendMessage({type:"AUTOMATION_HEARTBEAT"}).catch(()=>{})}catch{}},5e3)',
                          'setInterval(()=>{if(he&&contextAlive())safeSend({type:"AUTOMATION_HEARTBEAT"},"AUTOMATION_HEARTBEAT")},5e3)')
    source = replace_once(source, 'const markPostUploadBaseline=(bs,tiles,refCardsMap)=>{if(st.isVideo)return;const arr=Array.isArray(tiles)?tiles:[];for(const tl of arr){',
                          'const markPostUploadBaseline=(bs,tiles,refCardsMap)=>{if(st.isVideo)return;const arr=Array.isArray(tiles)?tiles:[];for(const tl of arr){if(typeof f13TileToken==="function"&&f13TileToken(tl))continue;if(tl&&tl.querySelector&&tl.querySelector("flow-pending-tile"))continue;')
    source = replace_once(source, 'if(g()){if(b())V();__refCache.add(__refKey);__veoSaveProjRef(s,{uploaded:!0,directAttach:!0});',
                          '''if(g()){if(b())V();__refCache.add(__refKey);
const __chAfter=O("flow-prompt-box img.chip-image, flow-image-ingredient-chip img, flow-ingredient-chip img").filter(Y);
const __chLast=__chAfter[__chAfter.length-1];
const __chSrc=__chLast?String(__chLast.currentSrc||__chLast.src||"").split("?")[0]:"";
const __chMeta=__chSrc?{uploaded:!0,directAttach:!0,src:__chSrc}:{uploaded:!0,directAttach:!0};
__veoSaveProjRef(s,__chMeta);if(__chSrc)__refCards.set(__refKey,__chMeta);''')
    source = replace_once(source, 'function nt(){try{chrome.storage.local.remove(["runCheckpoint","pendingRecovery"])}catch{}}',
                          '''async function nt(group){
  if(group?.managedByBridge||!contextAlive())return;
  try{await chrome.storage.local.remove(["runCheckpoint","pendingRecovery"])}
  catch(error){contextError("limpieza de la recuperación local",error)}
}''')
    source = replace_once(source, 'K()&&chrome.storage.local.remove(["pendingRecovery","runCheckpoint"]).catch(()=>{});', '')
    source = replace_once(source, 'if(Q.length===0){await l(500);continue}', 'if(!contextAlive())return;if(Q.length===0){await l(500);continue}')
    source = replace_once(source, 'const todo=ge.filter(item=>', 'if(!contextAlive())return;const todo=ge.filter(item=>')
    source = replace_once(source, '__runGeWatcher(item)}', '__runGeWatcher(item).catch(error=>contextError("watcher de descarga",error))}')
    source = replace_once(source, 'chrome.runtime.sendMessage({type:"SET_FOLDER_NAME",folderName:S,prefix:v,autoChangeFileName:t.autoChangeFileName!==!1}),',
                          'await safeSend({type:"SET_FOLDER_NAME",folderName:S,prefix:v,autoChangeFileName:t.autoChangeFileName!==!1},"SET_FOLDER_NAME"),')
    source = replace_once(source, 'case"AUTO_FILL_FLOW":return vt(e,n),!0;',
                          'case"AUTO_FILL_FLOW":return vt(e,n).catch(error=>{contextError("AUTO_FILL_FLOW",error);if(contextAlive())n({success:false,error:String(error)})}),!0;')
    source = replace_once(source, 'async function vt(e,t){try{', '''async function vt(e,t){
const __f13Strict=e.payloads.some(x=>/^f13id-[a-f0-9]{20}$/.test(String(x.folderName||"")));
if(__f13Strict && (Q.length||ge.length)){
  t({success:false,notSubmitted:true,error:"La pestaña Flow ya está procesando otro grupo."});
  return;
}
try{''')
    source = replace_once(source, 'if(e.replaceExisting||e.managedByBridge){__purgeAllQueues();await l(150)}',
                          'if(!__f13Strict&&(e.replaceExisting||e.managedByBridge)){__purgeAllQueues();await l(150)}')
    source = replace_once(source, 'if(!e.isCancelling&&e.payloads[0]&&!String(e.payloads[0].mode||"").includes("ToVideo")){try{const __svSet=',
                          'if(!e.isCancelling&&e.payloads[0]&&!/^f13id-/.test(e.payloads[0].folderName||"")&&!String(e.payloads[0].mode||"").includes("ToVideo")){try{const __svSet=')
    start = source.index("async function vn(")
    end = source.index("async function __runGeWatcher(", start)
    source = source[:start] + source[start:end].replace("nt()", "nt(e)") + source[end:]
    source = replace_once(source, '}).catch(()=>{}),window.onerror=()=>{}})();',
                          '}).catch(error=>contextError("SET_ZOOM",error))})();')
    source = replace_once(source, 'const g=await fn(e,t,n,o);if(t())',
                          'e._f13ConfigError="";const g=await fn(e,t,n,o);if(t())')
    source = replace_once(source, 'let d=await Ne(c,e.prompt);',
                          'const __t5Start=Date.now();let d=await Ne(c,e.prompt);if(strictF13)f("F13 timing " + JSON.stringify({scene:e.promptIndex,t5_type_ms:Date.now()-__t5Start}));')
    source = replace_once(source, 'let N=!1;if(q())for(', r'''const strictSubmit = /^f13id-[a-f0-9]{20}$/.test(e.folderName||"");
let N=!1;
if(strictSubmit){
  const token = String(e.prompt||"").match(/^\[(F13REQ[A-F0-9]{20}N[0-9]{3}X)\]/)?.[1];
  const editor = E(r.promptTextarea);
  if(!token || !(editor?.value || editor?.textContent || "").includes(token) || !y.isConnected || y.disabled ||
     y.getAttribute('aria-disabled') === 'true')return false;
  const t6Start = Date.now();
  const baseTiles = ft(), basePend = Xe();
  const watched = {click:false, editorReplaced:false};
  let submitMethod = "dom";
  function noteClick(event){if(y.contains(event.target))watched.click=true}
  function check(){
    if(e._f13Confirmed)return true;
    const current = E(r.promptTextarea);
    const contents = (current?.value || current?.textContent || "").trim();
    if(contents && !f13IsPlaceholder(contents) && !contents.includes(token))watched.editorReplaced = true;
    if(ie().some(tile=>f13TileToken(tile)===token) ||
       Xe()>basePend || ft()>baseTiles ||
       (watched.click && current && f13IsPlaceholder(contents) && !watched.editorReplaced)) {
      e._f13Confirmed = true;
      return true;
    }
    return false;
  }
  const observation = new MutationObserver(()=>{check()});
  function close(){observation.disconnect();document.removeEventListener("click",noteClick,true)}
  document.addEventListener("click",noteClick,true);
  observation.observe(document.body,{childList:true,subtree:true,characterData:true});
  try{
    // Stage 1: V0 fast direct DOM click (zero debugger overhead when tab is focused)
    if(q()){
      watched.click = true;
      for(let k=0;k<12&&!e._f13Confirmed;k++){
        await l(50);
        if(check())break;
        if(f13QuotaVisible()){e._f13SubmitError="Cuota agotada en Google Flow";break;}
      }
    }
    // Stage 2: Trusted CDP click (+ Enter fallback in background.js) ONLY if exact token is STILL untouched in editor
    if(!e._f13Confirmed && !f13QuotaVisible()){
      const curEd = E(r.promptTextarea);
      const stillHasToken = Boolean((curEd?.value || curEd?.textContent || "").includes(token));
      if(stillHasToken && Xe()===basePend && ft()===baseTiles && !ie().some(tile=>f13TileToken(tile)===token)){
        submitMethod = "cdp";
        const result = await xt(token);
        if(result?.strategy)submitMethod = result.strategy;
        if(result?.confirmed){
          e._f13Confirmed = true;
        }else if(result?.dispatched === false && !check()){
          e._f13Clicked = false;
          e._f13SubmitError = result.error || "Acción de envío CDP no ejecutada";
          f("F13 envío sin ejecutar · escena " + e.promptIndex + " · " + e._f13SubmitError);
          return false;
        }else{
          for(let k=0;k<16&&!e._f13Confirmed;k++){
            await l(100);
            if(check())break;
          }
        }
      }
    }
    check();
    const t6Ms = Date.now() - t6Start;
    f("F13 timing " + JSON.stringify({scene:e.promptIndex,t6_submit_ms:t6Ms,submit_method:submitMethod,confirmed:Boolean(e._f13Confirmed)}));
    if(e._f13Confirmed){
      e._f13Clicked = true;
      e._f13SubmittedAt = Date.now();
      f("F13 envío confirmado por la interfaz (" + submitMethod + ", " + t6Ms + "ms) · escena " + e.promptIndex);
      return true;
    }
    const finalEd = E(r.promptTextarea);
    const stillUntouched = Boolean((finalEd?.value || finalEd?.textContent || "").includes(token))
      && Xe()===basePend && ft()===baseTiles && !ie().some(tile=>f13TileToken(tile)===token);
    if(stillUntouched){
      e._f13Clicked = false;
      e._f13SubmitError = "Prompt sin enviar en el editor tras clic DOM y CDP";
      f("F13 fallo confirmado antes del envío · escena " + e.promptIndex);
      return false;
    }
    e._f13Clicked = true;
    f("F13 envío incierto (" + t6Ms + "ms) · escena " + e.promptIndex);
    return true;
  }finally{close()}
}
if(q())for(''')
    source = replace_once(source, 'async function xt(){try{return await chrome.runtime.sendMessage({type:"CLICK_SUBMIT_BUTTON"})??{success:!1}}catch{return{success:!1}}}',
                          'async function xt(token){if(!contextAlive())return{success:!1,dispatched:!1,error:"Extension context invalidated"};return(await safeSend({type:"CLICK_SUBMIT_BUTTON",f13RequestId:token},"CLICK_SUBMIT_BUTTON"))??{success:!1,dispatched:!1,error:"Sin respuesta del service worker"}}')
    source = replace_once(source, 'r[2].error="Failed to fill prompt",{success:!1,steps:r,error:"Failed to fill prompt"',
                          'r[2].error=e._f13SubmitError||"Failed to fill prompt",{success:!1,steps:r,error:r[2].error')
    source = replace_once(source, 'if((e.burstMode||e.fastBatch)&&e.mode!=="agent"){await l(25);',
                          '''if((e.burstMode||e.fastBatch)&&e.mode!=="agent"){
if(/^f13id-[a-f0-9]{20}$/.test(e.folderName||"")){
  const __f13Tok=String(e.prompt||"").match(/^\\[(F13REQ[A-F0-9]{20}N[0-9]{3}X)\\]/)?.[1];
  if(!__f13Tok)return{success:!1,steps:r,tileIds:[],noRetry:!0,error:"F13 request ID missing"};
  r[3].status="completed",f(`⚡ F13 escena ${e.promptIndex} en ráfaga rápida (f13:${__f13Tok})`),Z(e.promptIndex,e.prompt,"generating");
  return{success:!0,steps:r,tileIds:["f13:"+__f13Tok]};
}
await l(25);''')
    source = replace_once(source, 'const v=await __uiSubmitLock.runExclusive(()=>bn(d,()=>!!e.isCancelling,t,()=>!!e.isPaused));', '''const v=await __uiSubmitLock.runExclusive(async()=>{
  const strict = /^f13id-[a-f0-9]{20}$/.test(d.folderName||'');
  if(strict) f("F13 intento " + (g+1) + "/3 · escena " + d.promptIndex);
  if(strict && f13QuotaVisible())return {success:false,notSubmitted:true,noRetry:true,error:"Cuota agotada en Google Flow"};
  const result = await bn(d,()=>!contextAlive()||!!e.isCancelling,t,()=>!!e.isPaused);
  if(!strict)return result;
  return {...result, submitted:Boolean(d._f13Confirmed),
    notSubmitted:!result.success&&!d._f13Clicked&&!result.cancelled&&!e.isCancelling};
});
if(v.notSubmitted && !v.noRetry && g<2 && contextAlive() &&
   !/credit|crédito|quota|cuota|limit|captcha|policy|unusual|sesión/i.test(v.error||'')){
  const delay=[5,15][g];
  e.retryCountByIndex[s]=g+1;
  (e.f13RetryAt??={})[s]=Date.now()+delay*1000;
  e.pendingIndexes.push(s);
  e.currentPromptIndex=void 0;
  f("F13 recuperación en " + delay + " s · escena " + d.promptIndex + " · " + v.error);
  F(e);
  continue;
}''')
    source = replace_once(source, 'if(yn(e,n))return e.pendingIndexes.splice(t,1),n',
                          'if((e.f13RetryAt?.[n]||0)<=Date.now()&&yn(e,n))return e.pendingIndexes.splice(t,1),n')
    source = replace_once(source, 'steps:v.steps,error:v.error,cancelled:', 'steps:v.steps,error:v.error,submitted:v.submitted,notSubmitted:v.notSubmitted,cancelled:')
    source = replace_once(source, 'promptIndex:n.promptIndex,success:n.success,downloadComplete:n.downloadComplete,error:n.error,',
                          'promptIndex:n.promptIndex,success:n.success,downloadComplete:n.downloadComplete,error:n.error,submitted:n.submitted,notSubmitted:n.notSubmitted,')
    source = replace_once(source, 'async function pt(e,t){const n=await J(e.modelSelectButton,3e3);', '''async function pt(e,t,strict=false){
const family = 'button[aria-label="Seleccionar familia de modelos"], button[aria-label="Select model family"]';
const selector = O(family).some(Y) ? family : e.modelSelectButton;
const n=await J(selector,3e3);''')
    source = replace_once(source, 'await H(e.modelSelectButton,"Open model menu")', 'await H(selector,"Open model menu")')
    source = replace_once(source, 'f(`✅ Model: "${o}" already selected`);return}',
                          'f(`✅ Model: "${o}" already selected`);return true}')
    source = replace_once(source, 'oe()),await l(300)}async function Qt',
                          r'oe()),await l(300);return !!S||/nano\s*banana/i.test(d(E(selector)||n)||m||"")}async function Qt')
    source = replace_once(source, 'const __cfgKey=', 'const strictF13=/^f13id-[a-f0-9]{20}$/.test(e.folderName||"");e._f13RefUploaded=false;const __t3Start=Date.now();const __cfgKey=')
    source = replace_once(source, 'if(e.images&&e.images.length>0){let c=!1;if(K()&&!u',
                          '''const __t4Start=Date.now();
if(strictF13&&!u&&ct()>0){
  const src=img=>(img.currentSrc||img.src||"").split("?")[0];
  const saved=__veoLoadProjRefs();
  const expected=(e.images||[]).map(image=>saved[lt(image.name||"")]?.src);
  const attached=O("flow-prompt-box img.chip-image, flow-image-ingredient-chip img, flow-ingredient-chip img").filter(Y);
  if(expected.length && expected.length===attached.length && expected.every(url=>url&&attached.some(img=>src(img)===url))){
    f("F13 timing " + JSON.stringify({scene:e.promptIndex,t4_refs_ms:Date.now()-__t4Start,reused_chips:expected.length}));
    return true;
  }
  if(!expected.length && window.__veoClearStaleChips)await window.__veoClearStaleChips();
}
if(e.images&&e.images.length>0){let c=!1;if(K()&&!u''')
    source = replace_once(source, 'window.__veoCfgKey=__cfgKey}if(await i())return!1;const __t4Start=Date.now();',
                          'window.__veoCfgKey=__cfgKey;if(strictF13){const __t3Ms=Date.now()-__t3Start;f("F13 configuración de Nano Banana lista ("+__t3Ms+"ms) · escena "+e.promptIndex);f("F13 timing "+JSON.stringify({scene:e.promptIndex,t3_config_ms:__t3Ms}));}}if(await i())return!1;const __t4Start=Date.now();')
    source = replace_once(
        source,
        'if(f("Opening image configuration panel..."),!await J(r.configButton,3e3))return p("⚠️ Settings trigger not found — skipping settings panel, using current page settings"),!0;if(!await mt(r,r.selectImageMode))return X("❌ Settings panel did not open — stopping this prompt so it isn\'t generated with the wrong settings"),me=!0,await _e(r),!1;',
        r'''const __cb=E(r.configButton);if(__cb&&!Y(__cb)){try{__cb.scrollIntoView({block:"center"})}catch{}}if(f("Opening image configuration panel..."),!await J(r.configButton,4500))return p("⚠️ Settings trigger not found — skipping settings panel, using current page settings"),!0;if(!await mt(r,r.selectImageMode)){const __cbTxt=((E(r.configButton)?.textContent||"")+" "+(E(r.configButton)?.getAttribute("aria-label")||"")).toLowerCase();const __edVis=Boolean(E(r.promptTextarea)&&Y(E(r.promptTextarea)));if(__edVis&&!/video|v[ií]deo/i.test(__cbTxt)&&(/imagen|image|nano\s*banana|16:9/i.test(__cbTxt)||!ue())){p("⚠️ Settings panel overlay not recognized — continuing with active page image settings ("+__cbTxt.slice(0,60)+")");await _e(r)}else{return X("❌ Settings panel did not open — stopping this prompt so it isn't generated with the wrong settings"),me=!0,await _e(r),!1}}''',
    )
    source = replace_once(source, 'await pt(r,e.model),e.thinkingLevel&&',
                          'await pt(r,e.model,!1);e.thinkingLevel&&')
    source = replace_once(source, 'await de(r.selectImageMode,"Select image mode"),await gt(r,e.aspectRatio)',
                          'await de(r.selectImageMode,"Select image mode");await gt(r,e.aspectRatio)')
    source = replace_once(source, 'm?f(`✅ Reference image ${d+1} added`):',
                          '''m?(f(`✅ Reference image ${d+1} added`),strictF13&&(()=>{e._f13RefUploaded=true;const __ch=O("flow-prompt-box img.chip-image, flow-image-ingredient-chip img, flow-ingredient-chip img").filter(Y);const __im=__ch[d]||__ch[__ch.length-1];const __u=__im?String(__im.currentSrc||__im.src||"").split("?")[0]:"";if(__u&&e.images[d]?.name)__veoSaveProjRef(lt(e.images[d].name),{uploaded:!0,src:__u});})()):''')
    source = replace_once(source, 'Ue=0}return!0}catch(u){return X("configureImage:",u),!1}',
                          'Ue=0;if(strictF13)f("F13 timing "+JSON.stringify({scene:e.promptIndex,t4_refs_ms:Date.now()-__t4Start,reused_chips:0}));}return!0}catch(u){if(/^f13id-/.test(e.folderName||""))e._f13ConfigError=u.message;return X("configureImage:",u),!1}')
    source = replace_once(source, 'if(k.length===0){if(m++,f(`⏳ Attempt ${$+1} — tiles not in DOM yet (${m}/20)...`),m>=20)return p("Tiles missing from DOM for 20 consecutive attempts — triggering retry"),{success:!1,resourceElements:[],tileIdsError:e};await l(1500);continue}',
                          '''if(k.length===0){const __isF13Wait=e.some(id=>String(id).startsWith("f13:"));const __maxMiss=__isF13Wait?120:20;if(__isF13Wait&&(!contextAlive()||f13QuotaVisible()))return{success:!1,resourceElements:[],tileIdsError:e};if(__isF13Wait&&m>0&&m%10===0){try{const __gt=document.querySelector("flow-grid-tile-container");if(__gt)__gt.scrollIntoView({block:"nearest"})}catch{}}if(m++,f(`⏳ Attempt ${$+1} — tiles not in DOM yet (${m}/${__maxMiss})...`),m>=__maxMiss)return p(`Tiles missing from DOM for ${__maxMiss} consecutive attempts — triggering retry`),{success:!1,resourceElements:[],tileIdsError:e};await l(1500);continue}''')
    start = source.index("async function mn(")
    end = source.index("async function ", start + len("async function mn("))
    submit = source[start:end].replace('ne(i)', '(strictF13?f13QuotaVisible():ne(i))')
    submit = replace_once(submit, 'var s,u;const r=t.selectors,',
                          'var s,u;const strictF13=/^f13id-/.test(e.folderName||"");const r=t.selectors,')
    for delay in ("e.fastBatch?15:200", "e.fastBatch?15:500", "e.fastBatch?10:300"):
        submit = replace_once(submit, f"await l({delay})", f"(!strictF13&&await l({delay}))")
    source = source[:start] + submit + source[end:]
    source = replace_once(source, 'function Se(e){', '''function f13QuotaVisible(){
  const warning = document.querySelector('button[aria-label="Insufficient credits warning"], flow-prompt-warning-button');
  const text = document.body.innerText || "";
  return Boolean((warning && Y(warning)) || /out of (google flow )?credits|not enough credits|créditos insuficientes|sin créditos|cuota agotada/i.test(text));
}
function f13TileToken(tile){
  if(!tile || !tile.querySelectorAll) return '';
  const fields = [tile.textContent];
  for (const node of [tile, ...tile.querySelectorAll('[data-prompt], [aria-label], [title]')]) {
    fields.push(node.getAttribute('data-prompt'), node.getAttribute('aria-label'), node.getAttribute('title'));
  }
  const ids = new Set(fields.join(' ').match(/F13REQ[A-F0-9]{20}N[0-9]{3}X/g) || []);
  return ids.size === 1 ? ids.values().next().value : '';
}
function f13BoundTile(token){
  const matches = ie().filter(tile => {
    if (f13TileToken(tile) !== token) return false;
    const cls = __veoGalleryGuard.classifyTile(tile, {skipDupCheck: true});
    if (!cls.isGenerated && (cls.reason === 'reference_upload_metadata' || /^reference_pixel_clone/.test(cls.reason))) return false;
    return true;
  });
  return matches.length === 1 ? matches[0] : null;
}
function Se(e){if(e.startsWith('f13:'))return f13BoundTile(e.slice(4));''')
    source = replace_once(source, 'async function pn(e,t,n){', '''async function pn(e,t,n){
if(/^f13id-[a-f0-9]{20}$/.test(e.folderName||'')){
  const token = String(e.prompt||'').match(/^\\[(F13REQ[A-F0-9]{20}N[0-9]{3}X)\\]/)?.[1];
  return token ? {success:true,tileIds:['f13:'+token]} : {success:false,tileIds:[],noRetry:true,error:'F13 request ID missing'};
}''')
    source = replace_once(source, 'concurrentPrompts:__autoBurst?Math.max(Math.min(24,o.length),Number(e.concurrentPrompts||24)):Math.max(1,Number(e.concurrentPrompts||24))',
                          'concurrentPrompts:__f13Strict?Math.max(1,Math.min(24,Number(e.concurrentPrompts||o.length||24))):(__autoBurst?Math.max(Math.min(24,o.length),Number(e.concurrentPrompts||24)):Math.max(1,Number(e.concurrentPrompts||24)))')
    source = replace_once(source, 'let __ca=null;if(o.length>1',
                          'let __ca=null;if(!__f13Strict&&o.length>1')
    source = replace_once(source, 'try{const r=await chrome.runtime.sendMessage({type:"SAVE_IMAGE_TO_BRIDGE",folder,sceneNumber:promptIndex,filename,url,dataUrl,mediaId:__mid,naturalWidth:__nw,naturalHeight:__nh});',
        '''const __strict=/^f13id-[a-f0-9]{20}$/.test(folder);let __req="",__asset=__mid,__t7Ms=null;const __t8Start=Date.now();
if(__strict&&imgEl){const tile=imgEl.closest("flow-grid-tile-container, div.tile-row.virtual-item-container");
if(tile){const expected="F13REQ"+folder.slice(6).toUpperCase()+"N"+String(promptIndex).padStart(3,"0")+"X";
if(f13TileToken(tile)===expected){
  __req=expected;
  const watcher=ge.find(group=>group.items.some(item=>item.config.folderName===folder && item.promptIndex===promptIndex));
  if(watcher){
    watcher.providerDone=true;
    const itm=watcher.items.find(item=>item.config.folderName===folder && item.promptIndex===promptIndex);
    if(itm?.config?._f13SubmittedAt)__t7Ms=Date.now()-itm.config._f13SubmittedAt;
  }
  f("F13 resultado disponible · escena "+promptIndex);
}
__asset=__asset||tile.getAttribute("data-media-id")||tile.getAttribute("data-tile-id")||"";}}
try{const r=await safeSend({type:"SAVE_IMAGE_TO_BRIDGE",folder,sceneNumber:promptIndex,filename,url,dataUrl,mediaId:__asset,requestId:__req,naturalWidth:__nw,naturalHeight:__nh},"SAVE_IMAGE_TO_BRIDGE");if(__strict&&r?.ok){f("F13 timing "+JSON.stringify({scene:promptIndex,t7_generate_ms:__t7Ms,t8_download_ms:Date.now()-__t8Start}));}''')
    source = replace_once(source, 'catch{}const __dlRes=await chrome.runtime.sendMessage({type:"DOWNLOAD_VIDEO",url,filename,folder,autoChangeFileName})',
                          'catch{}if(__strict)return{success:!1,rejected:!0,error:"Unverified F13 capture"};const __dlRes=await safeSend({type:"DOWNLOAD_VIDEO",url,filename,folder,autoChangeFileName},"DOWNLOAD_VIDEO")')
    source = replace_once(source, 'case"CHECK_FLOW_PAGE":', '''case "F13_RECONCILE": {
  (async () => {
    const folder = String(e.folder || '');
    const scenes = Array.isArray(e.sceneNumbers) ? e.sceneNumbers.slice(0, 24) : [];
    if (!K() || !/^f13id-[a-f0-9]{20}$/.test(folder)) return n({ok:false});
    const found = [], pending = [], missing = [];
    for (const number of scenes) {
      if (!Number.isInteger(number) || number < 1 || number > 999) continue;
      const token = 'F13REQ' + folder.slice(6).toUpperCase() + 'N' + String(number).padStart(3, '0') + 'X';
      const tile = f13BoundTile(token);
      if (!tile) { missing.push(number); continue; }
      const image = tile.querySelector('img[data-media-id]') || tile.querySelector('img');
      if (image?.complete && image.naturalWidth >= 128) {
        found.push(number);
        await __veoDirectSave(image.currentSrc || image.src, image, token + '.png', folder, number, false);
      } else {
        pending.push(number);
      }
    }
    const config = await it();
    const selectors = config?.selectors || {};
    const controls = {};
    for (const name of ['configButton','promptTextarea','submitButton']) {
      const el = selectors[name] && E(selectors[name]);
      controls[name] = el ? (el.getAttribute('aria-label') || el.tagName).slice(0,80) : null;
    }
    const agEl=ue();const agentOpen=Boolean(agEl&&Y(agEl));const agentButtons=agEl?Array.from(agEl.querySelectorAll("button")).filter(Y).slice(0,12).map(__btnMeta):[];const promptButtons=Array.from(document.querySelectorAll("flow-prompt-box button, flow-creative-agent-prompt-box button")).filter(Y).slice(0,12).map(__btnMeta);n({ok:true, build:'f13-scene-4', lifecycle:1, quickBurst:true, tiles:ie().length, found, pending, missing, controls, agentOpen, agentButtons, promptButtons, quotaBlocked:f13QuotaVisible()});
  })().catch(error=>{contextError("F13_RECONCILE",error);if(contextAlive())n({ok:false,error:String(error)})});
  return true;
}
case"CHECK_FLOW_PAGE":''')
    source = replace_once(source, 'case"CHECK_FLOW_PAGE":return n({isFlowPage:K()}),!0;',
                          'case"CHECK_FLOW_PAGE":return n({isFlowPage:K(),f13SceneBuild:4,lifecycle:1,quickBurst:true}),!0;')
    source = replace_once(source, 'async function __runGeWatcher(t){var e;try{const n=await it();',
                          'async function __runGeWatcher(t){var e;try{const n=Q.find(g=>g.id===t.id)?.f13Config||await it();')
    source = replace_once(source, 'const __bs={groupId:e.id,baseline:',
                          'if(e.payloads.some(row=>/^f13id-/.test(row.folderName||"")))e.f13Config=t;const __bs={groupId:e.id,baseline:')
    source = replace_once(source, 'if(a&&(i.extractedFrame!==void 0||i.nextPromptEditImage!==void 0||i.tileIds!==void 0))',
                          'if(a&&!/^f13id-/.test(o.config.folderName||"")&&(i.extractedFrame!==void 0||i.nextPromptEditImage!==void 0||i.tileIds!==void 0))')
    source = replace_once(source, 'if(n.filter(g=>g.id===e.id).length>=e.concurrentPrompts)',
                          'if(n.filter(g=>g.id===e.id&&!g.providerDone).length>=e.concurrentPrompts)')
    source = replace_once(source, 'u.outputsDownloaded=i.downloadedCount??0,u.unusualActivityLost',
                          'u.outputsDownloaded=i.downloadedCount??0,u.submitted=u.submitted||(/^f13id-/.test(o.config.folderName||"")&&u.outputsDownloaded>0),u.unusualActivityLost')
    source = replace_once(source, 'g||p("⚠️ Image configuration failed — continuing with current page settings");__veoGalleryGuard.markPostUploadBaseline(window.__veoBurst,ie(),window.__veoRefCards);zt()',
                          'if(g&&/^f13id-/.test(e.folderName||""))f("F13 Nano Banana confirmado, referencias adjuntas " + (e.images||[]).length);g||p("⚠️ Image configuration failed — continuing with current page settings");if(!/^f13id-/.test(e.folderName||"")||e._f13RefUploaded){__veoGalleryGuard.markPostUploadBaseline(window.__veoBurst,ie(),window.__veoRefCards)}zt()')
    # Spanish/English flow.google.com Agent panel dismissal, settings overlay resilience & honest completion status.
    source = replace_once(
        source,
        r'''function ue(){return document.querySelector("flow-agent-panel")}function Me(){const e=document.querySelector("button.agent-mode-chip");if(e)return e;const b=Array.from(document.querySelectorAll("button")).find(t=>{if(t.offsetParent===null)return!1;const tx=(t.textContent||"").trim().toLowerCase(),ar=(t.getAttribute("aria-label")||"").trim().toLowerCase();return tx==="agent"||tx==="agente"||tx==="modo agente"||/^(agent|agente|modo agente)\b/i.test(ar)})||null;return b||(document.querySelector("flow-creative-agent-prompt-box")?{virtualAgent:!0,click(){},getAttribute:()=>"true",classList:{contains:()=>!0}}:null)}function Ke(e){if(!e)return!1;if(e.virtualAgent)return!!document.querySelector("flow-creative-agent-prompt-box");return e.getAttribute("aria-pressed")==="true"||e.classList.contains("agent-mode-chip-checked")||e.classList.contains("active")||e.getAttribute("aria-checked")==="true"}function Re(){const e=document.querySelector('flow-stop-icon-button button, flow-creative-agent-prompt-box button[aria-label="Stop"], flow-creative-agent-prompt-box button[aria-label="Detener"], flow-creative-agent-prompt-box button[aria-label="Parar"]');return e&&Y(e)?e:null}async function qe(){for(let e=0;e<3;e++){const t=ue();if(!t)return!0;const n=t.querySelector('button.header-action[aria-label="Close"], button.header-action[aria-label="Cerrar"]')||t.querySelector('button.header-action[aria-label="Back"], button.header-action[aria-label="Atrás"], button.header-action[aria-label="Atras"]');if(!n)break;n.click();for(let o=0;o<8;o++)if(await l(200),!ue())return!0}return!ue()}''',
        r'''function ue(){return document.querySelector("flow-agent-panel")}function __clickReal(el){if(!el)return!1;try{el.scrollIntoView({block:"nearest",inline:"nearest"})}catch{}for(const ev of["pointerdown","mousedown","pointerup","mouseup","click"])try{el.dispatchEvent(new MouseEvent(ev,{bubbles:!0,cancelable:!0,composed:!0,view:window,detail:1}))}catch{}try{el.click()}catch{}return!0}function __btnMeta(el){const ic=Array.from(el.querySelectorAll("mat-icon, i, google-symbols, [class*='icon'], [class*='symbol']")).map(x=>(x.textContent||"").trim()).filter(Boolean).join(",");return{aria:(el.getAttribute("aria-label")||"").trim(),title:(el.getAttribute("title")||"").trim(),cls:(el.className||"").toString().slice(0,60),txt:(el.textContent||"").replace(/\s+/g," ").trim().slice(0,45),ic:ic.slice(0,40)}}function Me(){const e=document.querySelector("button.agent-mode-chip");if(e&&Y(e))return e;const b=Array.from(document.querySelectorAll("button")).find(t=>{if(!Y(t)||t.closest("flow-grid-tile-container, .tiles-container"))return!1;const tx=(t.textContent||"").replace(/\s+/g," ").trim().toLowerCase(),ar=(t.getAttribute("aria-label")||"").trim().toLowerCase();return tx==="agent"||tx==="agente"||tx==="modo agente"||/^\s*(agent|agente|modo agente)\b/i.test(ar)||/^\s*(agent|agente)\b/i.test(tx)})||null;return b}function Ke(e){if(!e)return!1;return e.getAttribute("aria-pressed")==="true"||e.classList.contains("agent-mode-chip-checked")||e.classList.contains("active")||e.getAttribute("aria-checked")==="true"||e.getAttribute("data-active")==="true"}function Re(){const e=document.querySelector('flow-stop-icon-button button, flow-creative-agent-prompt-box button[aria-label="Stop"], flow-creative-agent-prompt-box button[aria-label="Detener"], flow-creative-agent-prompt-box button[aria-label="Parar"]');return e&&Y(e)?e:null}async function qe(){for(let e=0;e<3;e++){const t=ue();if(!t||!Y(t))return!0;const btns=Array.from(t.querySelectorAll("button")).filter(b=>Y(b)&&!b.disabled);const icOf=b=>Array.from(b.querySelectorAll("mat-icon, i, google-symbols, span")).map(x=>(x.textContent||"").trim().toLowerCase());const closeIcons=new Set(["close","close_fullscreen","collapse_content","right_panel_close","left_panel_close","dock_to_right","dock_to_left","chevron_right","chevron_left","keyboard_arrow_right","keyboard_arrow_left","keyboard_arrow_down","minimize","arrow_back","west"]);let n=t.querySelector('button.header-action[aria-label="Close"], button.header-action[aria-label="Cerrar"], button[aria-label="Close"], button[aria-label="Cerrar"]')||btns.find(b=>/cerrar|close|contraer|collapse|minimizar|minimize|ocultar|hide|salir|exit|dismiss/i.test((b.getAttribute("aria-label")||"")+" "+(b.getAttribute("title")||"")))||btns.find(b=>icOf(b).some(ic=>closeIcons.has(ic)))||btns.find(b=>/^(cerrar|close|salir|volver|atr[aá]s|back)$/i.test((b.textContent||"").trim()))||t.querySelector('button.header-action[aria-label="Back"], button.header-action[aria-label="Atrás"], button.header-action[aria-label="Atras"]');if(!n){const chip=Me();if(chip&&Ke(chip)){__clickReal(chip);for(let o=0;o<10;o++)if(await l(200),!ue()||!Y(ue()))return!0}const topClose=Array.from(document.querySelectorAll("button")).find(b=>Y(b)&&!b.closest("flow-grid-tile-container")&&(/cerrar\s*(sesi[oó]n|panel|agente)|close\s*(session|panel|agent)|salir\s*del?\s*(modo\s*)?agente|exit\s*agent/i.test((b.getAttribute("aria-label")||"")+" "+(b.textContent||""))));if(topClose)n=topClose}if(!n){p("DOM diag agent-panel buttons: "+JSON.stringify(btns.slice(0,12).map(__btnMeta)));oe();await l(300);if(!ue()||!Y(ue()))return!0;break}__clickReal(n);for(let o=0;o<10;o++)if(await l(200),!ue()||!Y(ue()))return!0}const rem=ue();if(rem&&Y(rem)){const btns=Array.from(rem.querySelectorAll("button")).filter(Y).slice(0,12).map(__btnMeta);p("DOM diag agent-panel still open: "+JSON.stringify(btns))}return!ue()||!Y(ue())}''',
    )
    source = replace_once(
        source,
        r'''async function Ft(e){try{ue()&&(f("🤖 Flow's Agent panel is open — closing it"),await qe()||p("⚠️ Agent panel did not close"),await l(400));let t=Me();if(!t)return p("⚠️ Agent chip not found — skipping Agent toggle"),!e;if(Ke(t)===e)f(`🤖 Agent mode already ${e?"active":"inactive"} — no change needed`);else{f(e?"🤖 Activating Agent mode...":"🤖 Deactivating Agent mode...");for(let o=0;o<2;o++){t.click();let r=!1;for(let i=0;i<10;i++){await l(200);const a=Me();if(a&&Ke(a)===e){r=!0;break}}if(r||(t=Me(),!t))break}const n=Me();if(!n||Ke(n)!==e)return p(`⚠️ Agent mode could not be switched ${e?"on":"off"}`),!1;f(`✅ Agent mode ${e?"on":"off"}`)}if(e){''',
        r'''async function Ft(e){try{if(!e&&ue()&&Y(ue())){f("🤖 Flow's Agent panel is open — closing it");await qe()||p("⚠️ Agent panel did not close");await l(400)}let t=Me();if(!t){if(!e&&document.querySelector("flow-creative-agent-prompt-box")){const exitBtn=Array.from(document.querySelectorAll("button")).find(b=>Y(b)&&!b.closest("flow-grid-tile-container")&&/crear imagen|create image|imagen|image|generar|salir|cerrar|close/i.test((b.getAttribute("aria-label")||"")+" "+(b.textContent||""))&&Boolean(b.closest("flow-creative-agent-prompt-box, flow-agent-panel, nav, [role='tablist']")));if(exitBtn){f("🤖 Leaving Agent prompt box via "+((exitBtn.getAttribute("aria-label")||exitBtn.textContent||"").trim().slice(0,40)));__clickReal(exitBtn);await l(600)}}return f("ℹ️ Agent chip not present — continuing in standard Flow UI"),!e}if(Ke(t)===e)f(`🤖 Agent mode already ${e?"active":"inactive"} — no change needed`);else{f(e?"🤖 Activating Agent mode...":"🤖 Deactivating Agent mode...");for(let o=0;o<2;o++){__clickReal(t);let r=!1;for(let i=0;i<10;i++){await l(200);const a=Me();if(!a||Ke(a)===e){r=!0;break}}if(r||(t=Me(),!t))break}const n=Me();if(n&&Ke(n)!==e)return p(`⚠️ Agent mode could not be switched ${e?"on":"off"}`),!1;f(`✅ Agent mode ${e?"on":"off"}`)}if(e){''',
    )
    source = replace_once(
        source,
        r'''let me=!1;async function mt(e,t){const n=()=>!!E('.cdk-overlay-pane button[role="radio"]:contains("Image"), .cdk-overlay-pane button[role="radio"]:contains("Video")');if(n())return f("Settings panel already open"),!0;document.querySelector('.cdk-overlay-pane, [role="menu"]')&&(await L(),await l(200));for(let o=1;o<=2;o++)if(n()||(await H(e.configButton,o===1?"Open settings panel":"Open settings panel (retry)"),await l(400),await J(t,3e3)))return!0;return!1}async function _e(e){if(await L(),E('.cdk-overlay-pane button[role="radio"]:contains("Image"), .cdk-overlay-pane button[role="radio"]:contains("Video")')){const n=E(e.configButton);n&&(n.click(),await l(300),await L())}}''',
        r'''let me=!1;async function mt(e,t){const panelSel='.cdk-overlay-pane button[role="radio"]:contains("Image"), .cdk-overlay-pane button[role="radio"]:contains("Imagen"), .cdk-overlay-pane button[role="radio"]:contains("Video"), .cdk-overlay-pane button[role="radio"]:contains("Vídeo"), .cdk-overlay-pane button[role="tab"]:contains("Imagen"), .cdk-overlay-pane button[role="tab"]:contains("Image"), .cdk-overlay-pane button:contains("16:9"), .cdk-overlay-pane button:contains("Nano Banana")';const n=()=>!!E(panelSel);if(n())return f("Settings panel already open"),!0;document.querySelector('.cdk-overlay-pane, [role="menu"]')&&(await L(),await l(200));for(let o=1;o<=2;o++){if(n())return!0;await H(e.configButton,o===1?"Open settings panel":"Open settings panel (retry)");await l(450);if(n()||await J(t,2500)||await J(panelSel,1200))return!0}const ov=Array.from(document.querySelectorAll('.cdk-overlay-pane button, [role="menu"] button, [role="dialog"] button')).filter(Y).slice(0,12).map(__btnMeta);const cb=E(e.configButton);p("DOM diag settings panel failed | configBtn="+JSON.stringify(cb?__btnMeta(cb):null)+" | overlay="+JSON.stringify(ov)+" | agentOpen="+Boolean(ue()&&Y(ue())));return!1}async function _e(e){if(await L(),E('.cdk-overlay-pane button[role="radio"]:contains("Image"), .cdk-overlay-pane button[role="radio"]:contains("Imagen"), .cdk-overlay-pane button[role="radio"]:contains("Video"), .cdk-overlay-pane button[role="radio"]:contains("Vídeo")')){const n=E(e.configButton);n&&(n.click(),await l(300),await L())}}''',
    )
    source = replace_once(
        source,
        r'''async function un(){const e=Array.from(document.querySelectorAll("[data-slate-placeholder='true']")).find(n=>{var o;return((o=n.textContent)==null?void 0:o.trim())==="What do you want to create?"});if(!e||!Y(e))return;const t=Array.from(document.querySelectorAll("button")).find(n=>{var i,a;const o=n.querySelector("i.google-symbols"),r=n.querySelector("span");return((i=o==null?void 0:o.textContent)==null?void 0:i.trim())==="close"&&((a=r==null?void 0:r.textContent)==null?void 0:a.trim())==="Close"});t&&Y(t)&&(f("🔲 New Agent panel detected — closing to restore generation UI..."),t.click(),await l(2e3),f("✅ Agent panel closed — generation UI ready"))}''',
        r'''async function un(){const hasSlate=Array.from(document.querySelectorAll("[data-slate-placeholder='true']")).some(n=>Y(n)&&/what do you want to create|qu[eé] quieres crear/i.test((n.textContent||"").trim()));const hasAgentSession=Boolean(ue()&&Y(ue()))||Array.from(document.querySelectorAll("h1, h2, h3, span, div, input")).some(n=>Y(n)&&/^(sesi[oó]n sin t[ií]tulo|untitled session)$/i.test((n.textContent||n.value||"").trim()));if(!hasSlate&&!hasAgentSession)return;const t=Array.from(document.querySelectorAll("button")).find(n=>{if(!Y(n)||n.closest("flow-grid-tile-container, .tiles-container"))return!1;const ic=Array.from(n.querySelectorAll("i.google-symbols, google-symbols, mat-icon, i")).map(x=>(x.textContent||"").trim().toLowerCase());const sp=Array.from(n.querySelectorAll("span")).map(x=>(x.textContent||"").trim().toLowerCase());const ar=(n.getAttribute("aria-label")||"").trim().toLowerCase();return(ic.includes("close")&&(sp.includes("close")||sp.includes("cerrar")||/cerrar|close/i.test(ar)))||/^(cerrar|close)\b/i.test(ar)&&Boolean(n.closest("flow-agent-panel, [class*='agent'], [class*='session'], header"))});if(t&&Y(t)){f("🔲 Agent/session panel detected — closing to restore generation UI...");__clickReal(t);await l(1500);f("✅ Agent panel close clicked")}else if(ue()&&Y(ue())){await qe()}}''',
    )
    source = replace_once(
        source,
        'function F(e){var t;if(!contextAlive())return;try{safeSend({type:"PROMPT_GROUP_STATUS",data:{id:e.id,status:e.status,',
        'function F(e){var t;if(!contextAlive())return;try{safeSend({type:"PROMPT_GROUP_STATUS",data:{id:e.id,status:e.status,error:e.error||"",',
    )
    source = replace_once(
        source,
        'catch(i){p("⚠️ Scene step failed (the run itself is finished):",String(i))}e.status="completed";const o=e.results.every(i=>i.success),r=e.results;const qi=Q.indexOf(e);if(qi!==-1)Q.splice(qi,1);F(e),nt(e),e.sendResponse({success:o,results:r})',
        'catch(i){p("⚠️ Scene step failed (the run itself is finished):",String(i))}const __dlTot=e.results.reduce((a,b)=>a+Number(b.outputsDownloaded??0),0),__okCnt=e.results.filter(i=>i.success).length,__isNoDl=Boolean(e.payloads[0]&&(e.payloads[0].autoDownloadResourceQuality==="no-download"||e.payloads[0].mode==="createCharacter"));const __failedAll=e.totalCount>0&&(__okCnt===0||(!__isNoDl&&__dlTot===0));e.status=__failedAll?"error":"completed";if(__failedAll){e.error=e.results.find(i=>i&&i.error)?.error||("Ninguna imagen se descargó (0/"+e.totalCount+")")}const o=e.results.every(i=>i.success)&&(__isNoDl||__dlTot>0),r=e.results;const qi=Q.indexOf(e);if(qi!==-1)Q.splice(qi,1);F(e),nt(e),e.sendResponse({success:o,results:r,error:e.error})',
    )
    source = replace_once(
        source,
        'if((!W||!W.success)&&!W?.rejected&&!N){await l(450);const freshSrc=(q[k]&&q[k].src)||P;W=await __veoDirectSave(freshSrc,q[k],I,j,__scN,V)}if((!W||!W.success)&&!W?.rejected&&!N){W=await chrome.runtime.sendMessage({type:"DOWNLOAD_VIDEO",url:P,filename:I,folder:j,autoChangeFileName:V}).then(w=>w??{success:!1,error:"No response"}).catch(w=>({success:!1,error:w.message}))}if(W&&W.rejected){p(`🛡️ Saltando descarga rechazada en escena ${__scN}: ${W.error}`);continue}if(!W||!W.success)throw new Error((W&&W.error)??"Download failed");',
        'const __f13RefreshImg=()=>{try{const cur=q[k];if(cur&&cur.isConnected&&(cur.currentSrc||cur.src))return cur;const tl=cur&&cur.closest?cur.closest("flow-grid-tile-container, div.tile-row.virtual-item-container"):null;const ni=tl&&(tl.querySelector("img[data-media-id]")||tl.querySelector("img"));if(ni&&(ni.currentSrc||ni.src))return ni;const mid=cur&&cur.getAttribute?cur.getAttribute("data-media-id"):"";if(mid){const found=document.querySelector(`img[data-media-id="${mid}"]`);if(found&&(found.currentSrc||found.src))return found}}catch{}return q[k]};if((!W||!W.success)&&!W?.rejected&&!N){for(const __dlWait of [10000,15000,20000,25000,30000]){if(n())break;await l(__dlWait);const __elR=__f13RefreshImg();const freshSrc=(__elR&&(__elR.currentSrc||__elR.src))||P;W=await __veoDirectSave(freshSrc,__elR,I,j,__scN,V);if(W&&(W.success||W.rejected))break}}if((!W||!W.success)&&!W?.rejected&&!N){const __elR=__f13RefreshImg();const freshSrc=(__elR&&(__elR.currentSrc||__elR.src))||P;W=await safeSend({type:"DOWNLOAD_VIDEO",url:freshSrc,filename:I,folder:j,autoChangeFileName:V},"DOWNLOAD_VIDEO").then(w=>w??{success:!1,error:"No response"}).catch(w=>({success:!1,error:w.message}))}if(W&&W.rejected){p(`🛡️ Saltando descarga rechazada en escena ${__scN}: ${W.error}`);continue}if(!W||!W.success){const __ir=W&&W.interruptReason?` (${W.interruptReason})`:"";throw new Error(((W&&W.error)||"Download failed")+__ir);}',
    )
    source = replace_once(
        source,
        'newCands=xe().filter(el=>!(bs&&bs.claimed.has(el)))',
        'newCands=xe().filter(el=>!(bs&&bs.claimed.has(el))&&(!__veoGalleryGuard||!/^reference_/.test(String(__veoGalleryGuard.classifyTile(el,{skipDupCheck:!0})?.reason||""))))',
    )
    source = replace_once(
        source,
        'unclaimed=all.filter(a=>!bs.baseline.has(a)&&!bs.claimed.has(a))',
        'unclaimed=all.filter(a=>!bs.baseline.has(a)&&!bs.claimed.has(a)&&(!__veoGalleryGuard||!/^reference_/.test(String(__veoGalleryGuard.classifyTile(a,{skipDupCheck:!0})?.reason||""))))',
    )
    return source


def patch_background(source):
    # Block A: Delegate DOWNLOAD_VIDEO lifecycle and resume tracking to Single Download Authority (__F13_DOWNLOAD_AUTHORITY).
    source = replace_once(
        source,
        'case"DOWNLOAD_VIDEO":{try{chrome.downloads.setUiOptions&&chrome.downloads.setUiOptions({enabled:!1},()=>void chrome.runtime.lastError)}catch{}const{url:i,filename:n,folder:s,autoChangeFileName:e}=o;if(e!==!1){const t=G(s??""),f=t?`${t}/${n}`:n;N.set(i,f),chrome.downloads.download({url:i,filename:f,conflictAction:"overwrite",saveAs:!1},d=>{const b=chrome.runtime.lastError;r(!b&&d!==void 0?{success:!0,downloadId:d}:{success:!1,error:(b==null?void 0:b.message)??"Download failed"})})}else{const t=G(s??"");t&&(F.set(i,t),R()),chrome.downloads.download({url:i,conflictAction:"overwrite",saveAs:!1},f=>{const d=chrome.runtime.lastError;r(!d&&f!==void 0?{success:!0,downloadId:f}:{success:!1,error:(d==null?void 0:d.message)??"Download failed"})})}return!0}',
        '''case"DOWNLOAD_VIDEO":{try{chrome.downloads.setUiOptions&&chrome.downloads.setUiOptions({enabled:!1},()=>void chrome.runtime.lastError)}catch{}const{url:i,filename:n,folder:s,autoChangeFileName:e,sceneId:scId,sceneNumber:scNum,requestId:reqId,expediente:expId,attempt:attNo}=o;const __trackDl=(dlId)=>{if(dlId===void 0)return r({success:!1,error:"Download start failed",regenerateImage:!1});const auth=globalThis.__F13_DOWNLOAD_AUTHORITY;if(!auth)return r({success:!1,error:"Download authority unavailable",regenerateImage:!1});auth.registerAndTrackDownload({downloadId:dlId,url:i,filename:n,folder:s,sceneId:scId??scNum,requestId:reqId,expediente:expId,attempt:attNo}).then(res=>r(res)).catch(err=>r({success:!1,downloadId:dlId,error:String(err),regenerateImage:!1}))};if(e!==!1){const t=G(s??""),f=t?`${t}/${n}`:n;N.set(i,f),chrome.downloads.download({url:i,filename:f,conflictAction:"overwrite",saveAs:!1},d=>{const b=chrome.runtime.lastError;if(b||d===void 0)return r({success:!1,error:(b==null?void 0:b.message)??"Download failed",regenerateImage:!1});__trackDl(d)})}else{const t=G(s??"");t&&(F.set(i,t),R()),chrome.downloads.download({url:i,conflictAction:"overwrite",saveAs:!1},f=>{const d=chrome.runtime.lastError;if(d||f===void 0)return r({success:!1,error:(d==null?void 0:d.message)??"Download failed",regenerateImage:!1});__trackDl(f)})}return!0}''',
    )
    # Support both Spanish (es-419) and English flow.google.com selectors.
    source = replace_once(
        source,
        """configButton:'button.settings-trigger-button, button[aria-label="Settings trigger"]',configButtonActived:'button.settings-trigger-button, button[aria-label="Settings trigger"]',selectVideoMode:'.cdk-overlay-pane button[role="radio"]:contains("Video"), button[role="radio"]:has(mat-icon:contains("videocam"))',selectImageMode:'.cdk-overlay-pane button[role="radio"]:contains("Image"), button[role="radio"]:has(mat-icon:contains("image"))',""",
        """configButton:'button.settings-trigger-button, button[aria-label="Settings trigger"], button[aria-label="Botón de configuración"], button[aria-label*="configuración" i]',configButtonActived:'button.settings-trigger-button, button[aria-label="Settings trigger"], button[aria-label="Botón de configuración"], button[aria-label*="configuración" i]',selectVideoMode:'.cdk-overlay-pane button[role="radio"]:contains("Video"), .cdk-overlay-pane button[role="radio"]:contains("Vídeo"), button[role="radio"]:has(mat-icon:contains("videocam")), button[role="radio"]:has(google-symbols:contains("videocam"))',selectImageMode:'.cdk-overlay-pane button[role="radio"]:contains("Image"), .cdk-overlay-pane button[role="radio"]:contains("Imagen"), button[role="radio"]:has(mat-icon:contains("image")), button[role="radio"]:has(google-symbols:contains("image"))',""",
    )
    source = replace_once(
        source,
        """modelSelectButton:'button[aria-label="Select model family"]',""",
        """modelSelectButton:'button[aria-label="Select model family"], button[aria-label="Seleccionar familia de modelos"]',""",
    )
    source = replace_once(
        source,
        """submitButton:'button.generate-icon-button[type="submit"], button[aria-label="Start generation"],""",
        """submitButton:'button.generate-icon-button[type="submit"], button[aria-label="Start generation"], button[aria-label="Iniciar generación"],""",
    )
    # Restore V0 CLICK_SUBMIT_BUTTON CDP path with post-click verification & safe Enter fallback for F13.
    start = source.index('case"CLICK_SUBMIT_BUTTON":')
    end = source.index('case"', start + len('case"CLICK_SUBMIT_BUTTON":'))
    original = source[start:end]
    block = replace_once(original, 'if(i===void 0){r({success:!1});break}',
                         '''const strict = /^F13REQ[A-F0-9]{20}N[0-9]{3}X$/.test(o.f13RequestId||"");
if(i===void 0){r(strict?{success:false,dispatched:false,error:"No Flow tab"}:{success:!1});break}
let dispatched = false;''')
    block = replace_once(block, 'world:"MAIN",func:()=>{const n=',
                         '''world:"MAIN",args:[strict?o.f13RequestId:""],func:token=>{
if(token){
  const editor = Array.from(document.querySelectorAll('[contenteditable="true"], textarea'))
    .find(el=>(el.value||el.textContent||"").includes(token));
  const button = document.querySelector('button[aria-label="Iniciar generación"], button[aria-label="Start generation"], button.generate-icon-button[type="submit"]');
  if(!editor||!button||button.disabled||button.getAttribute("aria-disabled")==="true")return null;
  try{button.scrollIntoView({block:"nearest",inline:"nearest"})}catch{}
  const box=button.getBoundingClientRect(), cx=Math.round(box.left+box.width/2), cy=Math.round(box.top+box.height/2);
  if(box.width<=0||box.height<=0)return null;
  const hit=document.elementFromPoint(cx,cy);
  return (!hit||button.contains(hit)||hit.contains(button))?{cx,cy}:null;
}
const n=''')
    block = replace_once(block, 'r({success:!1,error:"Button not found"})',
                         'r({success:!1,dispatched:strict?false:void 0,error:strict?"Botón de generación deshabilitado u oculto, o prompt fuera del editor":"Button not found"})')
    block = replace_once(block, 'await y("Input.dispatchMouseEvent",{type:"mousePressed",x:e,y:t,button:"left",clickCount:1,modifiers:0}),',
                         '''(dispatched=true),await y("Input.dispatchMouseEvent",{type:"mousePressed",x:e,y:t,button:"left",clickCount:1,modifiers:0}),''')
    block = replace_once(block, 'await y("Input.dispatchMouseEvent",{type:"mouseReleased",x:e,y:t,button:"left",clickCount:1,modifiers:0}),await y("Input.dispatchMouseEvent",{type:"mouseMoved",x:f,y:d,button:"none",modifiers:0})',
                         '''await y("Input.dispatchMouseEvent",{type:"mouseReleased",x:e,y:t,button:"left",clickCount:1,modifiers:0});
if(strict){
  const tokLit = JSON.stringify(o.f13RequestId);
  const checkExpr = `(()=>{const tok=${tokLit};const ed=document.querySelector('div.ProseMirror[contenteditable="true"]')||document.querySelector('[contenteditable="true"]')||document.querySelector('textarea');const inEd=Boolean(ed&&((ed.value||ed.textContent||'').includes(tok)));const hasTile=Array.from(document.querySelectorAll('flow-grid-tile-container, div.tile-row.virtual-item-container')).some(t=>(t.textContent||'').includes(tok));if(inEd&&!hasTile){ed.focus();return 1;}return 0;})()`;
  await new Promise(z=>setTimeout(z,220));
  const ev1 = await y("Runtime.evaluate",{expression:checkExpr,returnByValue:!0});
  let strategy = "cdp", stillInEditor = Boolean(ev1?.result?.value===1);
  if(stillInEditor){
    strategy = "cdp+enter";
    for(const ty of["keyDown","keyUp"])await y("Input.dispatchKeyEvent",{type:ty,key:"Enter",code:"Enter",windowsVirtualKeyCode:13,nativeVirtualKeyCode:13,text:ty==="keyDown"?"\\r":void 0});
    await new Promise(z=>setTimeout(z,220));
    const ev2 = await y("Runtime.evaluate",{expression:checkExpr,returnByValue:!0});
    stillInEditor = Boolean(ev2?.result?.value===1);
  }
  await chrome.debugger.detach({tabId:i});
  return r({success:true,dispatched:true,confirmed:!stillInEditor,stillInEditor,strategy});
}
await y("Input.dispatchMouseEvent",{type:"mouseMoved",x:f,y:d,button:"none",modifiers:0})''')
    block = replace_once(block, 'catch{}chrome.scripting.executeScript(',
                         'catch{}if(strict)return r({success:false,dispatched,error:String(y)});chrome.scripting.executeScript(')
    block = replace_once(block, '.catch(n=>r({success:!1,error:n.message}))',
                         '.catch(n=>r({success:!1,dispatched:strict?dispatched:void 0,error:n.message}))')
    source = source[:start] + block + source[end:]
    start = source.index('case"TYPE_TEXT":')
    block = source[start:]
    block = replace_once(block, 'if(!t)return{success:!1,reason:"no-textbox"};const f=',
                         r'if(!t)return{success:!1,reason:"no-textbox"};const strict=/^\[F13REQ[A-F0-9]{20}N[0-9]{3}X\]/.test(s);const f=')
    block = replace_once(block, '''let b=document.querySelector('button[aria-label="Start generation"]')''',
                         '''if(strict)return document.querySelector('button[aria-label="Iniciar generación"], button[aria-label="Start generation"], button.generate-icon-button[type="submit"]');
let b=document.querySelector('button[aria-label="Start generation"]')''')
    block = replace_once(block, 't.focus(),await e(30);const b=',
                         r'''const norm=v=>String(v??"").replace(/\s+/g," ").trim();
const matches=()=>norm(t.value??t.textContent)===norm(s);
const isEmpty=()=>{const a=(t.value??t.textContent??"").trim();return a===""||a==="What do you want to create?"||/^¿?qu[eé] quieres crear\??$/i.test(a)};
const clearStrict=async()=>{
  try{const sel=window.getSelection();if(sel){const rg=document.createRange();rg.selectNodeContents(t);sel.removeAllRanges();sel.addRange(rg)}}catch{}
  try{t.dispatchEvent(new InputEvent("beforeinput",{bubbles:true,cancelable:true,composed:true,inputType:"deleteContentBackward"}))}catch{}
  try{document.execCommand("delete",false,void 0)}catch{}
  try{t.dispatchEvent(new InputEvent("input",{bubbles:true,composed:true,inputType:"deleteContentBackward"}))}catch{}
};
const waitReady=async()=>{for(let k=0;k<10;k++){if(matches()&&d()==="false")return true;await e(25);}return matches()&&d()==="false"};
t.focus();if(!strict)await e(30);
if(strict){
  if(!matches()){
    if(!isEmpty()){await clearStrict();for(let k=0;k<4&&!isEmpty();k++)await e(25);}
    const selectAll=()=>{const sel=window.getSelection();if(!sel)return false;const rg=document.createRange();rg.selectNodeContents(t);sel.removeAllRanges();sel.addRange(rg);return true};
    selectAll();
    try{const cd=new DataTransfer();cd.setData("text/plain",s);t.dispatchEvent(new ClipboardEvent("paste",{bubbles:true,cancelable:true,composed:true,clipboardData:cd}));}catch{}
    if(await waitReady())return{success:true,strategy:"paste",submitDisabled:"false"};
    if(!matches()){
      selectAll();
      try{const cd=new DataTransfer();cd.setData("text/plain",s);t.dispatchEvent(new InputEvent("beforeinput",{bubbles:true,cancelable:true,composed:true,inputType:"insertFromPaste",dataTransfer:cd}));}catch{}
      if(await waitReady())return{success:true,strategy:"beforeinput-paste",submitDisabled:"false"};
    }
    if(!matches()){
      selectAll();
      try{t.dispatchEvent(new InputEvent("beforeinput",{bubbles:true,cancelable:true,composed:true,inputType:"insertText",data:s}));}catch{}
      if(!matches()){selectAll();try{document.execCommand("insertText",false,s);}catch{}}
      try{t.dispatchEvent(new InputEvent("input",{bubbles:true,composed:true,inputType:"insertText",data:s}));}catch{}
      if(await waitReady())return{success:true,strategy:"execCommand-bulk",submitDisabled:"false"};
    }
  }
  const ok = await waitReady();
  return {success:ok,textMatched:matches(),strategy:ok?"ready":"none-worked",submitDisabled:d()};
}
const b=''')
    return source[:start] + block


def patch_bridge(source):
    source = replace_once(source, 'const FLOW_URL = "https://labs.google/fx/tools/flow";', 'const FLOW_URL = "https://flow.google.com/";')
    source = replace_once(
        source,
        'const msg = `Lote incompleto: se capturaron ${validated}/${total} imágenes reales generadas (${rejCount} referencia(s)/duplicado(s) excluidas). Sin reintentos automáticos.`;',
        'const msg = `Lote incompleto: ${validated}/${total} imágenes válidas descargadas` + (rejCount ? ` (${rejCount} ref/duplicado excluidas)` : "");',
    )
    source = replace_once(source, '        bridgeVersion: "opencode-v3",', '        bridgeVersion: "opencode-v3",\n        f13IdentityProtocol: 1,\n        f13RecoveryProtocol: 1,\n        f13SceneBuild: 4,')
    source = replace_once(source, '    const filename = String(msg.filename || "");',
                          '    const filename = String(msg.filename || "");\n    const strict = /^f13id-[a-f0-9]{20}$/.test(folder);')
    source = replace_once(source, 'body: JSON.stringify({ folder, sceneNumber, filename, dataUrl, imageUrl: url }),',
                          'body: JSON.stringify({ folder, sceneNumber, filename, dataUrl, imageUrl: strict ? "" : url, requestId: msg.requestId, mediaId }),')
    source = replace_once(source, '        if (j && j.ok) return { ok: true, saved: j.saved, copied: j.copied };',
                          '        if (j && j.ok) return { ok: true, saved: j.saved, copied: j.copied };\n        if (strict) return {ok:false,rejected:true,fallbackDownload:false,error:j.error};')
    source = replace_once(source, '    return { ok: false, fallbackDownload: true };',
                          '    return { ok: false, rejected: strict, fallbackDownload: !strict };')
    source = replace_once(source, '          maxRetries: 2,', '          maxRetries: /^f13id-[a-f0-9]{20}$/.test(folder) ? 0 : 2,')
    source = replace_once(source, '  activeFolder = folder;\n  const batchIdx', '''  activeFolder = folder;
  __syncDownloadAuthorityBatch({ ...o, folder });
  const strict = /^f13id-[a-f0-9]{20}$/.test(folder);
  const t1Received = Date.now();
  if (strict) globalThis.__f13OrderStartMs = t1Received;
  let handedToPage = false;
  const batchIdx''')
    source = replace_once(source, '    await cancelAllFlowInTabs();', '    if (!strict) await cancelAllFlowInTabs();')
    source = replace_once(source, 'async function pingFlowContentScript(tabId) {', 'async function pingFlowContentScript(tabId, strict=false) {')
    source = replace_once(source, 'resolve(Boolean(res && res.isFlowPage));',
                          'resolve(Boolean(res && res.isFlowPage && (!strict || (res.f13SceneBuild === 4 && res.lifecycle === 1 && res.quickBurst === true))));')
    source = replace_once(source, 'async function ensureFlowTab(forceNewProject = false) {', '''function f13ProjectUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && ['labs.google', 'flow.google.com'].includes(url.hostname)
      && url.pathname.includes('/project/') ? url.origin + url.pathname : '';
  } catch {
    return '';
  }
}

async function ensureFlowTab(forceNewProject = false, isolated = false, projectUrl = '') {''')
    start = source.index("async function ensureFlowTab(")
    end = source.index("async function ensureProjectReadyInPage(", start)
    source = source[:start] + source[start:end].replace("pingFlowContentScript(tab.id)", "pingFlowContentScript(tab.id, isolated)") + source[end:]
    source = replace_once(source, '  return tab;\n}\n\nasync function ensureProjectReadyInPage',
                          '''  return tab;
}

async function ensureManagedFlowDocument(tab) {
  if (tab.status === "loading") tab = await waitForTabComplete(tab.id, 30000);
  if (await pingFlowContentScript(tab.id, true)) return tab;
  console.info("[Flow] Renovando el documento para cargar el content script vigente.", tab.id);
  await chrome.tabs.reload(tab.id);
  const reloaded = await waitForTabComplete(tab.id, 30000);
  if (!(await pingFlowContentScript(reloaded.id, true))) {
    throw new Error("El content script F13 no respondió después de renovar el documento Flow.");
  }
  return reloaded;
}

async function ensureProjectReadyInPage''')
    anchor = '  for (let i = 0; i < 6; i++) {\n    if (await pingFlowContentScript(tab.id, isolated))'
    source = replace_once(source, anchor, '  if (isolated) return ensureManagedFlowDocument(tab);\n\n' + anchor)
    source = replace_once(source, '''  let tab =
    tabs.find((t) => t.active && isFlowUrl(t.url)) ||
    tabs.find((t) => isFlowUrl(t.url)) ||
    null;''', '''  let tab = isolated
    ? tabs.find(t => projectUrl && f13ProjectUrl(t.url) === projectUrl)
    : (
        (projectUrl && tabs.find(t => f13ProjectUrl(t.url) === projectUrl)) ||
        tabs.find(t => t.active && f13ProjectUrl(t.url)) ||
        tabs.find(t => f13ProjectUrl(t.url)) ||
        tabs.find(t => t.active && isFlowUrl(t.url)) ||
        tabs.find(t => isFlowUrl(t.url))
      );
  const entryUrl = projectUrl || FLOW_URL;''')
    source = replace_once(source, '        url: FLOW_URL,\n        focused: false,', '        url: entryUrl,\n        focused: Boolean(isolated),')
    source = replace_once(source, 'chrome.tabs.create({ url: FLOW_URL, active: false })', 'chrome.tabs.create({ url: entryUrl, active: Boolean(isolated) })')
    source = replace_once(source, '    await ensureWindowNotMinimized(tab.windowId);',
                          '    await ensureWindowNotMinimized(tab.windowId);\n    if (tab.windowId != null) { try { await chrome.windows.update(tab.windowId, { focused: true }); } catch {} }')
    source = replace_once(source, '    const tab = await ensureFlowTab(Boolean(o.newProjectPerBatch));', '''    const projectKey = strict ? String(o.project_path || '') : '';
    const saved = projectKey ? (await chrome.storage.local.get('f13ProjectTabs')).f13ProjectTabs || {} : {};
    const projectUrl = f13ProjectUrl(saved[projectKey]);
    const t2Start = Date.now();
    const tab = await ensureFlowTab(!strict && Boolean(o.newProjectPerBatch), strict, projectUrl);''')
    source = replace_once(source, '    await ensureProjectReadyInPage(tab.id, 25000);', '''    const ready = await ensureProjectReadyInPage(tab.id, 25000);
    if (!strict && !ready) {
      throw new Error("Google Flow no terminó de abrir un proyecto con editor listo.");
    }
    if (!strict) {
      for (let pi = 0; pi < 8; pi++) {
        if (await pingFlowContentScript(tab.id, false)) break;
        await sleep(500);
      }
    }
    if (strict) {
      const currentUrl = f13ProjectUrl((await chrome.tabs.get(tab.id)).url);
      if (!ready || !currentUrl || (projectUrl && currentUrl !== projectUrl)) {
        throw new Error("Proyecto Flow aún inaccesible antes del envío.");
      }
      if (projectKey && !projectUrl) {
        await chrome.storage.local.set({f13ProjectTabs: {...saved, [projectKey]: currentUrl}});
      }
      await chrome.storage.local.set({['f13Url:'+folder]:currentUrl});
      await f13Trace(folder, 'proyecto_chrome', currentUrl);
      await f13Trace(folder, 'timing', JSON.stringify({t1_received: t1Received, t2_tab_ready_ms: Date.now() - t2Start}));
    }''')
    source = replace_once(source, '''      await prepareImageInTab(tab.id, imgId, {
        base64: refObj.base64,
        name: rName,
      });''', '''      for (let attempt = 0; ; attempt++) {
        try {
          const result = await prepareImageInTab(tab.id, imgId, { base64: refObj.base64, name: rName }, strict);
          if (strict && !result?.success) throw new Error("La extensión no confirmó la referencia " + role);
          break;
        } catch (err) {
          if (!strict || attempt >= 2) throw err;
          const delay = [5,15][attempt];
          await reportProgress({state:"opening_flow",folder,detail:`F13 intento ${attempt+2}/3 en ${delay} s · carga de referencia · ${err.message}`});
          await sleep(delay * 1000);
        }
      }''')
    source = replace_once(source, '    const startRes = await new Promise', '''    if(strict){
      payloads[0]._forceConfig = true;
      await f13Trace(folder,"referencias_preparadas",String(Object.keys(refIdByRole).length));
    }
    handedToPage = true;
    const startRes = await new Promise''')
    source = replace_once(source, '    if (!startRes || !startRes.success) {',
                          '    if (!startRes || !startRes.success) {\n      if (strict && startRes?.notSubmitted === true) handedToPage = false;')
    source = replace_once(source, '          compoundMode: o.compoundMode !== false,', '          compoundMode: !strict && o.compoundMode !== false,')
    source = replace_once(source, 'async function prepareImageInTab(tabId, id, data) {', 'async function prepareImageInTab(tabId, id, data, strict=false) {')
    source = replace_once(source, '    await new Promise((resolve, reject) => {\n      chrome.tabs.sendMessage(\n        tabId,\n        { type: "PREPARE_IMAGE_CHUNK",',
                          '    const result = await new Promise((resolve, reject) => {\n      chrome.tabs.sendMessage(\n        tabId,\n        { type: "PREPARE_IMAGE_CHUNK",')
    source = replace_once(source, '  }\n  return { success: true };\n}\n\nfunction buildPayloads',
                          '    if (strict && result?.success !== true) return result;\n  }\n  return { success: true };\n}\n\nfunction buildPayloads')
    source = replace_once(source, '    try {\n      const resp = await fetch(`${API}/v1/automaton/save_image`, {', '''    const saveAttempts = strict ? 3 : 1;
    for (let attempt = 0; attempt < saveAttempts; attempt++) {
      if (attempt) {
        const delay = [5,15][attempt-1];
        await reportProgress({state:"running",folder,detail:`F13 intento ${attempt+1}/3 en ${delay} s · recepción de escena ${sceneNumber}`});
        await sleep(delay * 1000);
      }
      try {
      const resp = await fetch(`${API}/v1/automaton/save_image`, {''')
    source = replace_once(source, '    } catch {}\n    return { ok: false, rejected: strict, fallbackDownload: !strict };',
                          '      } catch {}\n    }\n    return { ok: false, rejected: strict, fallbackDownload: !strict };')
    source = replace_once(source, '    await reportProgress({ state: "error", folder, error: msg, detail: msg });',
                          '    await reportProgress({ state: "error", folder, error: msg, detail: msg, notSubmitted: strict && !handedToPage });')
    source = replace_once(source, '    if (res && res.command && !busy) {\n      runOrder(res.command);\n    }', '''    if (res && res.command && !busy) {
      if (res.command.reconcile) {
        const {folder, sceneNumbers} = res.command;
        await f13Trace(folder,'extension_recibio','reconciliación');
        const key = 'f13Url:'+folder;
        const bound = f13ProjectUrl((await chrome.storage.local.get(key))[key]);
        const tabs = bound ? [await ensureFlowTab(false,true,bound)] :
          (await chrome.tabs.query({url:["*://flow.google.com/*","*://labs.google/*"]})).filter(t=>f13ProjectUrl(t.url));
        for(const tab of tabs){
          try{
            const result = await chrome.tabs.sendMessage(tab.id,{type:'F13_RECONCILE',folder,sceneNumbers});
            await f13Trace(folder,'reconciliacion',JSON.stringify({url:f13ProjectUrl(tab.url),scenes:sceneNumbers,result}));
          }catch(err){await f13Trace(folder,'reconciliacion_error',String(err));}
        }
        if(!tabs.length) await f13Trace(folder,'reconciliacion','Sin pestañas de proyecto accesibles');
      } else {
        await f13Trace(res.command.folder,'extension_recibio','generación');
        runOrder(res.command);
      }
    }''')
    source = replace_once(source, 'async function reportProgress(fields) {', '''async function f13Trace(folder,event,detail) {
  if(!/^f13id-[a-f0-9]{20}$/.test(folder||''))return;
  try { await fetch(API+'/v1/automaton/f13-trace',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({folder,event,detail}),signal:AbortSignal.timeout(2000)}); }catch{}
}
async function reportProgress(fields) {''')
    source = replace_once(source, '    const lvl = String(msg.data.level || "info");', '''    const lvl = String(msg.data.level || "info");
    if(sender.tab?.id === activeTabId && txt.startsWith("F13 timing ")){
      f13Trace(activeFolder,'timing',txt.slice(11));
    }else if(sender.tab?.id === activeTabId && (/^F13 |submit button|textarea|settings panel|model picker|image failed|configureImage/i.test(txt)||lvl==='error')){
      f13Trace(activeFolder,'pagina_chrome',txt);
      if(/^f13id-/.test(activeFolder) && /^F13 (intento|recuperación)/i.test(txt)){
        reportProgress({state:"running",folder:activeFolder,detail:txt});
      }
    }''')
    source = replace_once(source, '          if (missingChecks >= 5) {\n            throw new Error("La pestaña de Flow se recargó o cerró el lote antes de terminar.");',
                          '''          if (missingChecks >= 5) {
            fetch(`${API}/v1/automaton/log`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ level: "error", message: `missingChecks=5 tabId=${activeTabId} folder=${folder}` }),
            }).catch(() => {});
            throw new Error("La pestaña de Flow se recargó o cerró el lote antes de terminar.");''')
    source = replace_once(source, '        const errMsg = g.outOfCredits ?', '''        const strict = /^f13id-[a-f0-9]{20}$/.test(activeFolder);
        const rows = Array.isArray(g.results) ? g.results : [];
        const beforeSubmit = strict ? rows.filter(row => row.notSubmitted === true).map(row => row.promptIndex) : [];
        const confirmedCount = strict
          ? rows.filter(row => row.submitted === true).length
          : rows.filter(row => row.submitted === true || row.success === true).length;
        const failedCount = strict
          ? beforeSubmit.length
          : rows.filter(row => row.success === false && !row.cancelled).length;
        const uncertainCount = strict ? rows.filter(row => !row.submitted && !row.notSubmitted && !row.downloadComplete).length : 0;
        const retryTotal = Object.values(g.retryCountByIndex || {}).reduce((acc, v) => acc + Number(v || 0), 0);
        const rowErr = (rows.find(row => row && row.error)?.error) || "";
        const errMsg = g.outOfCredits ?''')
    source = replace_once(source, 'const errMsg = g.outOfCredits ? "Sin créditos en Google Flow" : (g.error || evalRes.error || "");',
                          'const errMsg = g.outOfCredits ? "Sin créditos en Google Flow" : (g.error || (failedCount > 0 && evalRes.downloaded < total && rowErr ? `${rowErr} (${evalRes.downloaded}/${total} descargadas)` : evalRes.error) || "");')
    source = replace_once(source, '          state: errMsg && evalRes.state === "completed" ? "error" : evalRes.state,\n          sent: processed,', '          state: (g.status === "error" || (errMsg && evalRes.state === "completed")) ? "error" : evalRes.state,\n          sent: confirmedCount,\n          confirmed: confirmedCount,\n          retries: retryTotal,\n          uncertain: uncertainCount,\n          failed: failedCount,\n          notSubmittedScenes: beforeSubmit,')
    source = replace_once(source, '          error: errMsg,\n          detail: errMsg || evalRes.detail,', '''          error: strict && !g.outOfCredits && beforeSubmit.length ? rows.find(row=>row.notSubmitted)?.error || errMsg : errMsg,
          detail: strict && !g.outOfCredits && beforeSubmit.length ? "F13 · fallo confirmado antes del envío" : (errMsg || evalRes.detail),''')
    source = replace_once(source, '        if (g.status === "completed" || g.status === "cancelled" || g.status === "error") {',
                          '        if (g.status === "completed" || g.status === "cancelled" || g.status === "error") {\n          if (strict && globalThis.__f13OrderStartMs) { await f13Trace(activeFolder, "timing", JSON.stringify({t10_batch_total_ms: Date.now() - globalThis.__f13OrderStartMs, status: g.status, confirmed: confirmedCount, downloaded: evalRes.downloaded, retries: retryTotal, failed: beforeSubmit.length, uncertain: uncertainCount})); globalThis.__f13OrderStartMs = 0; }')
    source = replace_once(source, 'async function pollOnce() {\n  if (polling) return;',
                          'let bridgeBooting = true;\nasync function pollOnce() {\n  if (bridgeBooting || polling) return;')
    source = replace_once(source, '''      if (!tabAlive) {
        await clearBridgeRunState();
      }''', '''      if (!tabAlive) {
        if (/^f13id-[a-f0-9]{20}$/.test(st.activeFolder || "")) {
          await reportProgress({state:"error",folder:st.activeFolder,notSubmitted:false,
            error:"Se perdió el contexto del documento Flow. El resultado queda pendiente de reconciliación."});
        }
        await clearBridgeRunState();
      } else if (/^f13id-[a-f0-9]{20}$/.test(st.activeFolder || "")) {
        busy = true;
      }''')
    source = replace_once(source, '''chrome.runtime.onInstalled.addListener(() => {
  cancelAllFlowInTabs().finally(() => initBootAutoPull(true));
});
if (chrome.runtime.onStartup) {
  chrome.runtime.onStartup.addListener(() => {
    cancelAllFlowInTabs().finally(() => initBootAutoPull(true));
  });
}
initBootAutoPull(false);''', '''let bridgeBoot = Promise.resolve();
function startBridge(force, refreshDocuments) {
  bridgeBooting = true;
  const next = bridgeBoot.then(async () => {
    if (refreshDocuments) {
      const {f13ProjectTabs = {}} = await chrome.storage.local.get("f13ProjectTabs");
      const bound = new Set(Object.values(f13ProjectTabs).map(f13ProjectUrl).filter(Boolean));
      const tabs = await chrome.tabs.query({url:["*://flow.google.com/*","*://labs.google/*"]});
      for (const tab of tabs) {
        if (!bound.has(f13ProjectUrl(tab.url))) continue;
        try { await ensureManagedFlowDocument(tab); }
        catch (error) { console.warn("[Flow] No se pudo renovar el documento F13.", tab.id, error); }
      }
    }
    await initBootAutoPull(force);
  }).catch(error => console.error("[Flow] Falló el arranque del puente.", error)).finally(() => {
    if (bridgeBoot === next) {
      bridgeBooting = false;
      pollOnce();
    }
  });
  bridgeBoot = next;
}
chrome.runtime.onInstalled.addListener(() => startBridge(true, true));
if (chrome.runtime.onStartup) chrome.runtime.onStartup.addListener(() => startBridge(true, false));
startBridge(false, false);''')
    source = replace_once(
        source,
        '      if (interMad < 10.0) {\n        return reject(`duplicado_visual_en_lote (MAD=${interMad})`);\n      }',
        '      if (interMad < 4.5) {\n        return reject(`duplicado_visual_en_lote (MAD=${interMad})`);\n      }',
    )
    source = replace_once(
        source,
        '    const saveAttempts = strict ? 3 : 1;\n    for (let attempt = 0; attempt < saveAttempts; attempt++) {\n      if (attempt) {\n        const delay = [5,15][attempt-1];\n        await reportProgress({state:"running",folder,detail:`F13 intento ${attempt+1}/3 en ${delay} s · recepción de escena ${sceneNumber}`});\n        await sleep(delay * 1000);\n      }',
        '    const saveRetryDelaysMs = [10000, 15000, 20000, 25000, 30000];\n    const saveAttempts = saveRetryDelaysMs.length + 1;\n    for (let attempt = 0; attempt < saveAttempts; attempt++) {\n      if (attempt) {\n        const delayMs = saveRetryDelaysMs[attempt - 1];\n        if (strict) await reportProgress({state:"running",folder,detail:`F13 reintento ${attempt}/5 en ${Math.round(delayMs/1000)} s · recepción de escena ${sceneNumber}`});\n        await sleep(delayMs);\n      }',
    )
    source = replace_once(
        source,
        '''chrome.downloads.onChanged.addListener(async (delta) => {
  if (!delta || !delta.state || delta.state.current !== "complete") return;
  if (!activeFolder) await loadBridgeRunState();
  chrome.downloads.search({ id: delta.id }, (items) => {
    const item = items && items[0];
    if (!item || !item.filename) return;
    const normalized = item.filename.replace(/\\\\/g, "/");
    if (/(^|\\/)veo-automation-tmp\\//.test(normalized)) return;
    if (!/\\.(png|jpe?g|jfif|webp|mp4)$/i.test(normalized)) return;
    const matchFolder = activeFolder || (normalized.match(/\\/(reinicia_[^/]+)\\//) || [])[1] || "";
    if (!matchFolder) return;
    if (!normalized.includes(matchFolder) && item.byExtensionId !== chrome.runtime.id) return;
    const baseName = (normalized.split("/").pop() || "").toLowerCase();
    if (activeBatchGuard && !activeBatchGuard.isVideoBatch && activeBatchGuard.hasReferences) {
      if (activeBatchGuard.rejectedFilenames.has(baseName)) return;
      if (activeBatchGuard.acceptedScenes.size === 0) return;
    }
    reportProgress({
      downloadedFile: item.filename,
      folder: matchFolder,
    });
  });
});''',
        '''// Block A: Single Download Authority subscriber (all download lifecycle events are delegated to __F13_DOWNLOAD_AUTHORITY)
function __syncDownloadAuthorityBatch(orderOrCtx) {
  try {
    globalThis.__F13_DOWNLOAD_AUTHORITY?.setBatchContext?.({
      folder: String(orderOrCtx?.folder || activeFolder || ""),
      projectPath: String(orderOrCtx?.project_path || orderOrCtx?.projectPath || ""),
      expediente: String(orderOrCtx?.expediente || ""),
      attempt: Number(orderOrCtx?.attempt || 1),
      scenes: Array.isArray(orderOrCtx?.scenes) ? orderOrCtx.scenes : [],
    });
  } catch {}
}

if (globalThis.__F13_DOWNLOAD_AUTHORITY?.subscribe) {
  globalThis.__F13_DOWNLOAD_AUTHORITY.subscribe(async (ev) => {
    if (!ev || typeof ev !== "object") return;
    if (!activeFolder) await loadBridgeRunState();
    const normalized = String(ev.filename || "").replace(/\\\\/g, "/");
    if (ev.type === "interrupted" || ev.type === "failed") {
      fetch(`${API}/v1/automaton/log`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          level: ev.type === "failed" ? "error" : "warn",
          message: `Download ${ev.type} id=${ev.downloadId} scene=${ev.sceneId ?? ""} req=${ev.requestId || ""} reason=${ev.interruptReason || ""} canResume=${Boolean(ev.canResume)} retry=${ev.resumesUsed || 0}/${ev.maxResumes || 5} file=${normalized}`,
        }),
      }).catch(() => {});
      return;
    }
    if (ev.type !== "complete" || !ev.filename) return;
    if (/(^|\\/)veo-automation-tmp\\//.test(normalized)) return;
    if (!/\\.(png|jpe?g|jfif|webp|mp4)$/i.test(normalized)) return;
    const matchFolder = ev.folder || activeFolder || (normalized.match(/\\/(reinicia_[^/]+)\\//) || [])[1] || "";
    if (!matchFolder) return;
    const baseName = (normalized.split("/").pop() || "").toLowerCase();
    if (activeBatchGuard && !activeBatchGuard.isVideoBatch && activeBatchGuard.hasReferences) {
      if (activeBatchGuard.rejectedFilenames.has(baseName)) return;
      if (activeBatchGuard.acceptedScenes.size === 0) return;
    }
    reportProgress({
      downloadedFile: ev.filename,
      folder: matchFolder,
    });
  });
}''',
    )
    return source


def patch_server(source):
    source = replace_once(source, 'BRIDGE_LAST_SEEN = 0.0', 'BRIDGE_LAST_SEEN = 0.0\nF13_BRIDGE_LAST_SEEN = 0.0\nF13_RECOVERY_LAST_SEEN = 0.0\nF13_SCENE_BUILD_LAST_SEEN = 0.0')
    source = replace_once(source, '                "bridge_connected": bridge_alive,',
                          '                "bridge_connected": bridge_alive,\n                "f13_identity_protocol": int(time.time() - F13_BRIDGE_LAST_SEEN < 12.0),\n                "f13_recovery_protocol": int(time.time() - F13_RECOVERY_LAST_SEEN < 12.0),\n                "f13_scene_build": 4 if time.time() - F13_SCENE_BUILD_LAST_SEEN < 12.0 else 0,')
    source = replace_once(source, 'global ultima_orden, CANCELAR_CARPETA, CANCELAR_AT, BRIDGE_LAST_SEEN, STOPPED_BY_USER',
                          'global ultima_orden, CANCELAR_CARPETA, CANCELAR_AT, BRIDGE_LAST_SEEN, STOPPED_BY_USER\n        global F13_BRIDGE_LAST_SEEN, F13_RECOVERY_LAST_SEEN, F13_SCENE_BUILD_LAST_SEEN')
    source = replace_once(source, '                BRIDGE_LAST_SEEN = time.time()', '''                BRIDGE_LAST_SEEN = time.time()
                if data.get("f13IdentityProtocol") == 1:
                    F13_BRIDGE_LAST_SEEN = BRIDGE_LAST_SEEN
                if data.get("f13RecoveryProtocol") == 1:
                    F13_RECOVERY_LAST_SEEN = BRIDGE_LAST_SEEN
                if data.get("f13SceneBuild") == 4:
                    F13_SCENE_BUILD_LAST_SEEN = BRIDGE_LAST_SEEN''')
    source = replace_once(source, '    raw_pending = payload.get("pending_scenes") or []', '''    if carp_path and os.path.isfile(os.path.join(carp_path, "expediente.json")):
        return {"ok": True, "checked": True, "total": 0, "reason": "f13_requires_explicit_identity_dispatch"}
    raw_pending = payload.get("pending_scenes") or []''')
    source = replace_once(source, 'STOPPED_BY_USER = False\nDOWNLOADS_ROOT', 'STOPPED_BY_USER = False\nF13_RECONCILE = {}\nDOWNLOADS_ROOT')
    source = replace_once(source, '    orden = queued_orders[0]\n    with STATE_LOCK:', '''    orden = queued_orders[0]
    with STATE_LOCK:
        if re.fullmatch(r"f13id-[a-f0-9]{20}", folder):
            from f13_flow_identity import bridge_receipt, record_bridge_receipt
            previous = bridge_receipt(folder)
            if previous:
                return {"ok": True, "folder": folder, "receipt_state": previous["state"]}
            if cola_ordenes or estado_automaton.get("state") in ("opening_flow", "running", "queued"):
                record_bridge_receipt(folder, "not_submitted", "El puente Flow está ocupado.")
                return {"ok": False, "error": "El puente Flow está ocupado."}
            record_bridge_receipt(folder, "queued", scene_numbers=[row["escena_num"] for row in orden["scenes"]])''')
    source = replace_once(source,
        '                orden = cola_ordenes.pop(0) if (cola_ordenes and not cancel_target and client_state != "running") else None',
        '''                orden = None
                if cola_ordenes and not cancel_target and client_state != "running":
                    candidate = cola_ordenes[0]
                    strict = re.fullmatch(r"f13id-[a-f0-9]{20}", str(candidate.get("folder") or ""))
                    if not strict or (data.get("f13IdentityProtocol") == 1 and data.get("f13RecoveryProtocol") == 1 and data.get("f13SceneBuild") == 4):
                        if strict:
                            from f13_flow_identity import record_bridge_receipt
                            record_bridge_receipt(candidate["folder"], "handed_to_extension")
                        orden = cola_ordenes.pop(0)''')
    source = replace_once(source, '                if orden:\n                    total_items =', '''                reconciliation = None
                if not orden and client_state == "idle" and data.get("f13RecoveryProtocol") == 1 and F13_RECONCILE:
                    reconciliation = F13_RECONCILE.pop(next(iter(F13_RECONCILE)))
                if orden:
                    estado_automaton["phase_timings"] = {}
                    estado_automaton["confirmed"] = 0
                    estado_automaton["retries"] = 0
                    estado_automaton["uncertain"] = 0
                    estado_automaton["failed"] = 0
                    total_items =''')
    source = replace_once(source, 'self._json({"command": None, "cancelFolder": cancel_target, "autoPullChecked": auto_pull_checked})',
                          'self._json({"command": reconciliation, "cancelFolder": cancel_target, "autoPullChecked": auto_pull_checked})')
    source = replace_once(source, '        if self.path == "/v1/automaton/sync_system":', '''        if self.path == "/v1/automaton/reset_error":
            with STATE_LOCK:
                if cola_ordenes or estado_automaton.get("state") in ("opening_flow", "running", "queued"):
                    self._json({"ok": False, "cleared": False, "error": "El puente Flow tiene trabajo activo."}, 409)
                    return
                prev_state = str(estado_automaton.get("state") or "")
                prev_err = str(estado_automaton.get("error") or "")
                cleared = prev_state in ("error", "failed")
                if cleared:
                    estado_automaton.update({
                        "state": "idle",
                        "error": "",
                        "detail": "Estado de error recuperable limpiado para reconciliación/reintento seguro.",
                        "last_cleared_error": prev_err,
                        "updated_at": datetime.now().isoformat(timespec="seconds"),
                    })
            self._json({"ok": True, "cleared": cleared, "previous_state": prev_state, "previous_error": prev_err})
            return

        if self.path == "/v1/automaton/reconcile":
            folder = str(data.get("folder") or "")
            scenes = data.get("sceneNumbers")
            if (not re.fullmatch(r"f13id-[a-f0-9]{20}", folder) or not isinstance(scenes, list)
                    or not 1 <= len(scenes) <= 24 or not all(type(n) is int and 1 <= n <= 999 for n in scenes)):
                self._json({"ok": False}, 400)
                return
            with STATE_LOCK:
                if len(F13_RECONCILE) < 24 or folder in F13_RECONCILE:
                    F13_RECONCILE[folder] = {"reconcile": True, "folder": folder, "sceneNumbers": scenes}
            self._json({"ok": True})
            return

        if self.path == "/v1/automaton/sync_system":''')
    source = replace_once(source, '                    if rep_state == "idle" and not report_folder:', '''                    if isinstance(data, dict):
                        for src_k, dst_k in (("confirmed", "confirmed"), ("retries", "retries"), ("uncertain", "uncertain"), ("failed", "failed")):
                            if src_k in data and isinstance(data[src_k], (int, float)):
                                estado_automaton[dst_k] = int(data[src_k])
                        if isinstance(data.get("notSubmittedScenes"), list):
                            estado_automaton["not_submitted_scenes"] = list(data["notSubmittedScenes"])
                    if (rep_state in ("completed", "cancelled", "error")
                            and re.fullmatch(r"f13id-[a-f0-9]{20}", report_folder)):
                        from f13_flow_identity import bridge_receipt, record_bridge_receipt
                        previous = bridge_receipt(report_folder)
                        if previous.get("state") == "handed_to_extension":
                            status = "not_submitted" if rep_state == "error" and data.get("notSubmitted") is True else "awaiting_result"
                            expected = set(previous.get("scene_numbers") or [])
                            not_submitted = sorted({n for n in (data.get("notSubmittedScenes") or [])
                                                    if type(n) is int and n in expected})
                            record_bridge_receipt(report_folder, status, str(data.get("error") or ""),
                                                  not_submitted_scenes=not_submitted)
                    if rep_state == "idle" and not report_folder:''')
    source = replace_once(source, '            if prev_order_copy is not None:\n', '''            if prev_order_copy is not None and re.fullmatch(r"f13id-[a-f0-9]{20}", str(prev_order_copy.get("folder") or "")):
                self._json({"ok": False, "error": "El lote F13 debe reconciliarse por identidad."}, 409)
                return
            if prev_order_copy is not None:
''')
    source = replace_once(source, '            dl_path, proj_dest = _save_direct_image(',
        '''            if re.fullmatch(r"f13id-[a-f0-9]{20}", folder):
                from f13_flow_identity import stage_result
                if not data_url.startswith("data:image/") or len(data_url) > 23 * 1024 * 1024:
                    self._json({"ok": False, "error": "invalid_capture"})
                    return
                raw = _decode_image_bytes(data_url=data_url, image_url="")
                with STATE_LOCK:
                    result = stage_result(DOWNLOADS_ROOT, folder, sc_num, data.get("requestId"), data.get("mediaId"), raw)
                self._json(result)
                return
            dl_path, proj_dest = _save_direct_image(''')
    source = replace_once(source, '    if project_path and os.path.isdir(project_path):',
                          '    if project_path and os.path.isdir(project_path) and not safe_folder.startswith("f13c_"):')
    source = replace_once(source, '            if downloaded_file and target_project:',
                          '            if downloaded_file and target_project and not str(report_folder).startswith("f13id-"):')
    source = replace_once(source, '    ThreadingHTTPServer(("127.0.0.1", 5050), ServidorUniversalIA).serve_forever()', '''    from f13_flow_identity import BRIDGE_RECEIPTS, bridge_receipt, record_bridge_receipt
    with ThreadingHTTPServer(("127.0.0.1", 5050), ServidorUniversalIA) as server:
        for path in BRIDGE_RECEIPTS.glob("f13id-*.json"):
            if bridge_receipt(path.stem).get("state") == "queued":
                record_bridge_receipt(path.stem, "not_submitted", "El puente se reinició antes de entregar la orden a Chrome.")
        server.serve_forever()''')
    source = replace_once(source,'        if self.path == "/v1/automaton/reconcile":','''        if self.path == "/v1/automaton/f13-trace":
            from f13_flow_identity import trace
            event = data.get("event")
            if event in ("extension_recibio", "pagina_chrome", "proyecto_chrome", "referencias_preparadas", "reconciliacion", "reconciliacion_error", "timing"):
                trace(str(data.get("folder") or ""), event, data.get("detail", ""))
                if event == "timing":
                    try:
                        td = json.loads(str(data.get("detail") or "{}"))
                        if isinstance(td, dict):
                            with STATE_LOCK:
                                if not estado_automaton.get("folder") or estado_automaton.get("folder") == str(data.get("folder") or ""):
                                    estado_automaton.setdefault("phase_timings", {}).update(td)
                    except ValueError:
                        pass
            self._json({"ok": True})
            return

        if self.path == "/v1/automaton/reconcile":''')
    # Phase 0 security hardening (F13-SEC-001 & F13-SEC-003): keep synced with installed servidor_ia_flow.py
    source = replace_once(
        source,
        '''try:
    import reference_assets
except Exception:
    reference_assets = None''',
        '''try:
    import reference_assets
except Exception:
    reference_assets = None

try:
    import security_utils
except Exception:
    security_utils = None

_EXTENSION_SHARED_POST_PATHS = frozenset({
    "/bridge/poll",
    "/v1/automaton/report",
    "/v1/automaton/save_image",
    "/v1/automaton/log",
    "/v1/automaton/f13-trace",
    "/v1/automaton/stop",
    "/v1/automaton/sync_system",
    "/v1/automaton/run",
})
_MAX_JSON_BODY_BYTES = 4 * 1024 * 1024
_MAX_IMAGE_BODY_BYTES = 32 * 1024 * 1024
_MAX_DECODED_IMAGE_BYTES = 24 * 1024 * 1024


def _studio_auth_headers(extra=None):
    if security_utils is not None:
        return security_utils.studio_auth_headers(extra)
    hdrs = {}
    tok = os.environ.get("REINICIA_STUDIO_TOKEN", "").strip()
    if len(tok) < 32:
        tok_file = os.path.join(YT_FABRICA_DIR, "work", ".studio_local_token")
        if os.path.isfile(tok_file):
            try:
                tok = open(tok_file, encoding="utf-8").read().strip()
            except OSError:
                tok = ""
    if tok:
        hdrs["X-Studio-Token"] = tok
    if isinstance(extra, dict):
        hdrs.update(extra)
    return hdrs


def _verify_studio_token(candidate):
    if security_utils is not None:
        return security_utils.verify_studio_token(candidate)
    expected = _studio_auth_headers().get("X-Studio-Token", "")
    if not candidate or not expected:
        return False
    import hmac
    return hmac.compare_digest(str(candidate).strip(), expected)


def _is_allowed_extension_origin(origin):
    raw = str(origin or "").strip()
    if not raw.startswith("chrome-extension://"):
        return False
    ext_id = raw[len("chrome-extension://"):]
    if not re.fullmatch(r"[a-p]{32}", ext_id):
        return False
    # Chrome Default profile ID verified from the installed extension directory.
    return ext_id.lower() == "lnadnaegfljibehcgclljdefggflfpkn"


def _videos_root():
    return os.path.join(YT_FABRICA_DIR, "videos")


def _is_safe_subpath(base_dir, target_path, must_not_equal_base=True, allow_missing_leaf=True):
    if security_utils is not None:
        return security_utils.is_safe_subpath_no_reparse(
            base_dir,
            target_path,
            must_not_equal_base=must_not_equal_base,
            allow_missing_leaf=allow_missing_leaf,
        )
    try:
        base_real = os.path.realpath(base_dir)
        target_real = os.path.realpath(target_path)
        if os.path.normcase(os.path.commonpath([base_real, target_real])) != os.path.normcase(base_real):
            return False
        if must_not_equal_base and os.path.normcase(target_real) == os.path.normcase(base_real):
            return False
        return True
    except ValueError:
        return False


def _is_allowed_project_path(project_path):
    raw = str(project_path or "").strip()
    if not raw or not os.path.isdir(raw):
        return False
    vroot = _videos_root()
    if os.path.isdir(vroot) and _is_safe_subpath(vroot, raw, must_not_equal_base=True, allow_missing_leaf=False):
        return True
    staging_root = os.path.join(YT_FABRICA_DIR, "work", "seo_flow_staging")
    if os.path.isdir(staging_root) and _is_safe_subpath(staging_root, raw, must_not_equal_base=False, allow_missing_leaf=False):
        return True
    return False


def _sanitize_folder_segment(folder, default="opencode-generations"):
    raw = str(folder or default).strip()
    raw = re.sub(r'[\\\\/:*?"<>|\\x00-\\x1f]+', "_", raw).strip(" .")
    if not raw or raw in (".", "..") or ".." in raw:
        return default
    return raw[:120]''',
    )
    source = replace_once(
        source,
        '''    req = urllib.request.Request(
        OPENCODE_GENERATE_URL,
        data=json.dumps({"prompt": prompt}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )''',
        '''    req = urllib.request.Request(
        OPENCODE_GENERATE_URL,
        data=json.dumps({"prompt": prompt}).encode("utf-8"),
        headers=_studio_auth_headers({"Content-Type": "application/json"}),
        method="POST",
    )''',
    )
    source = replace_once(
        source,
        '''    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            payload = json.loads(resp.read().decode("utf-8"))''',
        '''    try:
        req = urllib.request.Request(url, headers=_studio_auth_headers(), method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            payload = json.loads(resp.read().decode("utf-8"))''',
    )
    source = replace_once(
        source,
        '''def _copy_downloaded_file_to_project(downloaded_file, project_path):
    if not downloaded_file or not project_path or not os.path.isdir(project_path):
        return ""
    src = os.path.normpath(str(downloaded_file))
    for _ in range(8):
        if os.path.isfile(src) and os.path.getsize(src) >= 128:
            break
        time.sleep(0.25)
    if not os.path.isfile(src) or os.path.getsize(src) < 128:
        return ""
    base = os.path.basename(src)
    match = re.match(r"^(\\d+)[_.]", base)
    if not match:
        return ""
    scene_num = int(match.group(1))
    media_dir = os.path.join(project_path, "media")
    os.makedirs(media_dir, exist_ok=True)
    dest = os.path.join(media_dir, f"escena_{scene_num:03d}.png")
    tmp_dest = f"{dest}.{threading.get_ident()}.tmp.png"
    try:
        if Image is not None:
            with Image.open(src) as im:
                im.convert("RGB").save(tmp_dest, format="PNG", optimize=True)
        else:
            shutil.copy2(src, tmp_dest)
        os.replace(tmp_dest, dest)
        return dest
    except Exception:
        if os.path.exists(tmp_dest):
            try:
                os.remove(tmp_dest)
            except OSError:
                pass
        return ""


def _decode_image_bytes(data_url="", image_url=""):
    raw = b""
    durl = str(data_url or "").strip()
    if durl:
        if "," in durl and durl.startswith("data:"):
            durl = durl.split(",", 1)[1]
        raw = base64.b64decode(durl)
    elif image_url:
        req = urllib.request.Request(str(image_url), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read()
    return raw


def _save_direct_image(folder, scene_number, filename="", data_url="", image_url="", project_path=""):
    raw = _decode_image_bytes(data_url=data_url, image_url=image_url)
    if not raw or len(raw) < 128:
        return "", ""
    safe_folder = re.sub(r'[\\\\/:*?"<>|]+', "_", str(folder or "opencode-generations")).strip() or "opencode-generations"
    dl_dir = os.path.join(DOWNLOADS_ROOT, safe_folder)
    os.makedirs(dl_dir, exist_ok=True)
    sc_num = int(scene_number or 1)
    safe_base = os.path.basename(str(filename or "")).strip()
    if not safe_base or not re.match(r"^\\d+[_.]", safe_base):
        safe_base = f"{sc_num:03d}_flow.png"
    elif not safe_base.lower().endswith(".png"):
        safe_base = os.path.splitext(safe_base)[0] + ".png"
    dl_path = os.path.join(dl_dir, safe_base)
    tmp_dl = f"{dl_path}.{threading.get_ident()}.tmp.png"
    proj_dest = ""
    try:
        if Image is not None:
            with Image.open(BytesIO(raw)) as im:
                im.convert("RGB").save(tmp_dl, format="PNG", optimize=True)
        else:
            with open(tmp_dl, "wb") as f:
                f.write(raw)
        os.replace(tmp_dl, dl_path)
    except Exception:
        if os.path.exists(tmp_dl):
            try:
                os.remove(tmp_dl)
            except OSError:
                pass
        return "", ""

    if project_path and os.path.isdir(project_path) and not safe_folder.startswith("f13c_"):
        media_dir = os.path.join(project_path, "media")
        os.makedirs(media_dir, exist_ok=True)
        dest = os.path.join(media_dir, f"escena_{sc_num:03d}.png")
        tmp_p = f"{dest}.{threading.get_ident()}.tmp.png"
        try:
            shutil.copy2(dl_path, tmp_p)
            os.replace(tmp_p, dest)
            proj_dest = dest
        except Exception:
            if os.path.exists(tmp_p):
                try:
                    os.remove(tmp_p)
                except OSError:
                    pass
    return dl_path, proj_dest


class ServidorUniversalIA(BaseHTTPRequestHandler):
    def _json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, x-api-key")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def log_message(self, format, *args):
        return

    def do_OPTIONS(self):
        self._json({"ok": True})

    def do_GET(self):
        if self.path in ["/v1/automaton/status", "/api/status"]:''',
        '''def _copy_downloaded_file_to_project(downloaded_file, project_path):
    if not downloaded_file or not _is_allowed_project_path(project_path):
        return ""
    src = os.path.normpath(str(downloaded_file))
    if not _is_safe_subpath(DOWNLOADS_ROOT, src, must_not_equal_base=True, allow_missing_leaf=False):
        return ""
    for _ in range(8):
        if os.path.isfile(src) and os.path.getsize(src) >= 128:
            break
        time.sleep(0.25)
    if not os.path.isfile(src) or os.path.getsize(src) < 128:
        return ""
    if not _is_safe_subpath(DOWNLOADS_ROOT, src, must_not_equal_base=True, allow_missing_leaf=False):
        return ""
    base = os.path.basename(src)
    match = re.match(r"^(\\d+)[_.]", base)
    if not match:
        return ""
    scene_num = int(match.group(1))
    media_dir = os.path.join(project_path, "media")
    if not _is_safe_subpath(project_path, media_dir, must_not_equal_base=True, allow_missing_leaf=True):
        return ""
    os.makedirs(media_dir, exist_ok=True)
    dest = os.path.join(media_dir, f"escena_{scene_num:03d}.png")
    if not _is_safe_subpath(media_dir, dest, must_not_equal_base=True, allow_missing_leaf=True):
        return ""
    tmp_dest = f"{dest}.{threading.get_ident()}.tmp.png"
    try:
        if Image is not None:
            with Image.open(src) as im:
                im.convert("RGB").save(tmp_dest, format="PNG", optimize=True)
        else:
            shutil.copy2(src, tmp_dest)
        os.replace(tmp_dest, dest)
        return dest
    except Exception:
        if os.path.exists(tmp_dest):
            try:
                os.remove(tmp_dest)
            except OSError:
                pass
        return ""


def _decode_image_bytes(data_url="", image_url=""):
    raw = b""
    durl = str(data_url or "").strip()
    if durl:
        if not durl.lower().startswith("data:image/") or "," not in durl:
            raise ValueError("INVALID_DATA_URL: solo se permiten data:image/* válidos.")
        if len(durl) > _MAX_IMAGE_BODY_BYTES:
            raise ValueError("INVALID_DATA_URL: payload de imagen excede el tamaño permitido.")
        b64_part = durl.split(",", 1)[1]
        raw = base64.b64decode(b64_part, validate=True)
        if len(raw) > _MAX_DECODED_IMAGE_BYTES:
            raise ValueError("INVALID_DATA_URL: imagen decodificada excede 24 MB.")
    elif image_url:
        if security_utils is None:
            raise ValueError("SSRF_GUARD_UNAVAILABLE: security_utils requerido para descargas remotas.")
        raw = security_utils.fetch_validated_image_bytes(
            str(image_url).strip(),
            max_bytes=_MAX_DECODED_IMAGE_BYTES,
            timeout=25,
            max_redirects=3,
        )
    return raw


def _save_direct_image(folder, scene_number, filename="", data_url="", image_url="", project_path=""):
    try:
        raw = _decode_image_bytes(data_url=data_url, image_url=image_url)
    except Exception:
        return "", ""
    if not raw or len(raw) < 128:
        return "", ""
    safe_folder = _sanitize_folder_segment(folder, default="opencode-generations")
    dl_dir = os.path.join(DOWNLOADS_ROOT, safe_folder)
    if not _is_safe_subpath(DOWNLOADS_ROOT, dl_dir, must_not_equal_base=True, allow_missing_leaf=True):
        return "", ""
    os.makedirs(dl_dir, exist_ok=True)
    sc_num = int(scene_number or 1)
    safe_base = os.path.basename(str(filename or "")).strip()
    safe_base = re.sub(r'[\\\\/:*?"<>|\\x00-\\x1f]+', "_", safe_base)
    if not safe_base or not re.match(r"^\\d+[_.]", safe_base):
        safe_base = f"{sc_num:03d}_flow.png"
    elif not safe_base.lower().endswith(".png"):
        safe_base = os.path.splitext(safe_base)[0] + ".png"
    dl_path = os.path.join(dl_dir, safe_base)
    if not _is_safe_subpath(dl_dir, dl_path, must_not_equal_base=True, allow_missing_leaf=True):
        return "", ""
    tmp_dl = f"{dl_path}.{threading.get_ident()}.tmp.png"
    proj_dest = ""
    try:
        if Image is not None:
            with Image.open(BytesIO(raw)) as im:
                im.convert("RGB").save(tmp_dl, format="PNG", optimize=True)
        else:
            with open(tmp_dl, "wb") as f:
                f.write(raw)
        os.replace(tmp_dl, dl_path)
    except Exception:
        if os.path.exists(tmp_dl):
            try:
                os.remove(tmp_dl)
            except OSError:
                pass
        return "", ""

    if project_path and not safe_folder.startswith("f13c_") and _is_allowed_project_path(project_path):
        media_dir = os.path.join(project_path, "media")
        if not _is_safe_subpath(project_path, media_dir, must_not_equal_base=True, allow_missing_leaf=True):
            return dl_path, ""
        os.makedirs(media_dir, exist_ok=True)
        dest = os.path.join(media_dir, f"escena_{sc_num:03d}.png")
        if not _is_safe_subpath(media_dir, dest, must_not_equal_base=True, allow_missing_leaf=True):
            return dl_path, ""
        tmp_p = f"{dest}.{threading.get_ident()}.tmp.png"
        try:
            shutil.copy2(dl_path, tmp_p)
            os.replace(tmp_p, dest)
            proj_dest = dest
        except Exception:
            if os.path.exists(tmp_p):
                try:
                    os.remove(tmp_p)
                except OSError:
                    pass
    return dl_path, proj_dest


class ServidorUniversalIA(BaseHTTPRequestHandler):
    def _expected_port(self):
        try:
            return int(self.server.server_port)
        except Exception:
            return 5050

    def _allowed_origin(self):
        origin = str(self.headers.get("Origin") or "").strip()
        if not origin:
            return ""
        port = self._expected_port()
        allowed = {
            f"http://127.0.0.1:{port}",
            f"http://localhost:{port}",
            "http://127.0.0.1:5050",
            "http://localhost:5050",
            "http://127.0.0.1:5055",
            "http://localhost:5055",
        }
        if origin in allowed or _is_allowed_extension_origin(origin):
            return origin
        return ""

    def _is_valid_host(self):
        host = str(self.headers.get("Host") or "").strip()
        port = self._expected_port()
        if security_utils is not None:
            return security_utils.is_valid_local_host(host, expected_port=port)
        return host.lower() in (f"127.0.0.1:{port}", f"localhost:{port}", "127.0.0.1", "localhost")

    def _validate_request_security(self, require_post_auth=False):
        if not self._is_valid_host():
            self._json({"ok": False, "error": "Host no permitido"}, 403)
            return False
        origin = str(self.headers.get("Origin") or "").strip()
        allowed_origin = self._allowed_origin()
        if origin and not allowed_origin:
            self._json({"ok": False, "error": "Origen no permitido"}, 403)
            return False
        sec_fetch_site = str(self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        is_ext_origin = _is_allowed_extension_origin(origin)
        if require_post_auth and sec_fetch_site == "cross-site" and not is_ext_origin:
            self._json({"ok": False, "error": "Petición cross-site bloqueada"}, 403)
            return False
        if require_post_auth:
            token = self.headers.get("X-Studio-Token")
            if _verify_studio_token(token):
                return True
            if is_ext_origin and self.path in _EXTENSION_SHARED_POST_PATHS:
                return True
            self._json({"ok": False, "error": "Token local requerido (X-Studio-Token)"}, 403)
            return False
        return True

    def _json(self, data, status=200):
        self.send_response(status)
        if status != 204:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Vary", "Origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        allowed_origin = self._allowed_origin()
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Studio-Token, x-api-key")
        self.end_headers()
        if status != 204:
            self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            raise ValueError("Content-Length inválido")
        if length <= 0:
            return {}
        limit = _MAX_IMAGE_BODY_BYTES if self.path == "/v1/automaton/save_image" else _MAX_JSON_BODY_BYTES
        if length > limit:
            raise OverflowError("Payload demasiado grande")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def log_message(self, format, *args):
        return

    def do_OPTIONS(self):
        if not self._validate_request_security(require_post_auth=False):
            return
        self._json({"ok": True}, 204)

    def do_GET(self):
        if not self._validate_request_security(require_post_auth=False):
            return
        if self.path in ["/v1/automaton/status", "/api/status"]:''',
    )
    source = replace_once(
        source,
        '''    def do_POST(self):
        global ultima_orden, CANCELAR_CARPETA, CANCELAR_AT, BRIDGE_LAST_SEEN, STOPPED_BY_USER
        global F13_BRIDGE_LAST_SEEN, F13_RECOVERY_LAST_SEEN, F13_SCENE_BUILD_LAST_SEEN
        data = self._body()''',
        '''    def do_POST(self):
        global ultima_orden, CANCELAR_CARPETA, CANCELAR_AT, BRIDGE_LAST_SEEN, STOPPED_BY_USER
        global F13_BRIDGE_LAST_SEEN, F13_RECOVERY_LAST_SEEN, F13_SCENE_BUILD_LAST_SEEN
        if not self._validate_request_security(require_post_auth=True):
            return
        try:
            data = self._body()
        except OverflowError:
            self._json({"ok": False, "error": "Payload demasiado grande"}, 413)
            return
        except Exception:
            self._json({"ok": False, "error": "JSON inválido"}, 400)
            return''',
    )
    source = replace_once(
        source,
        '''            project_path = str(data.get("project_path") or "").strip()
            folder = str(data.get("folder") or "ia-generations")''',
        '''            project_path = str(data.get("project_path") or "").strip()
            if project_path and not _is_allowed_project_path(project_path):
                self._json({"ok": False, "error": "project_path fuera de videos/ bloqueado"}, 403)
                return
            folder = _sanitize_folder_segment(data.get("folder") or "ia-generations", default="ia-generations")''',
    )
    source = replace_once(
        source,
        '''            dl_path, proj_dest = _save_direct_image(
                folder=folder,
                scene_number=sc_num,
                filename=filename,
                data_url=data_url,
                image_url=image_url,
                project_path=target_project,
            )
            if not dl_path:
                self._json({"ok": False, "error": "No se pudo decodificar ni guardar la imagen"}, 400)
                return''',
        '''            try:
                dl_path, proj_dest = _save_direct_image(
                    folder=folder,
                    scene_number=sc_num,
                    filename=filename,
                    data_url=data_url,
                    image_url=image_url,
                    project_path=target_project,
                )
            except ValueError as sec_err:
                self._json({"ok": False, "error": str(sec_err)}, 403)
                return
            if not dl_path:
                if image_url:
                    ok_url, url_reason = (
                        security_utils.validate_remote_image_url(image_url, resolve_dns=False)
                        if security_utils is not None
                        else (False, "security_utils no disponible")
                    )
                    if not ok_url:
                        self._json({"ok": False, "error": f"SSRF_URL_BLOCKED: {url_reason}"}, 403)
                        return
                self._json({"ok": False, "error": "No se pudo decodificar ni guardar la imagen"}, 400)
                return''',
    )
    return source


def patch_sidepanel(source):
    source = replace_once(
        source,
        'style:{borderBottom:"1px solid var(--card-header-border)"},children:[f.jsx("div",{className:"text-3xl mb-1.5",children:i?"💳":"🎉"}),f.jsx("div",{className:"text-[16px] font-bold text-white tracking-tight",children:i?r.completionOutOfCreditsTitle:r.completionTitle}),f.jsx("div",{className:"text-[12px] text-white/50 mt-0.5",children:i?r.completionOutOfCreditsSubtitle:r.completionSubtitle})]}),',
        'style:{borderBottom:"1px solid var(--card-header-border)"},children:[f.jsx("div",{className:"text-3xl mb-1.5",children:i?"💳":(!n&&t&&t.totalExpected>0&&t.totalDownloaded===0?"❌":(!n&&t&&t.totalExpected>0&&t.totalDownloaded<t.totalExpected?"⚠️":"🎉"))}),f.jsx("div",{className:"text-[16px] font-bold text-white tracking-tight",children:i?r.completionOutOfCreditsTitle:(!n&&t&&t.totalExpected>0&&t.totalDownloaded===0?`Automatización fallida (0/${t.totalExpected})`:(!n&&t&&t.totalExpected>0&&t.totalDownloaded<t.totalExpected?`Automatización incompleta (${t.totalDownloaded}/${t.totalExpected})`:r.completionTitle))}),f.jsx("div",{className:"text-[12px] text-white/50 mt-0.5",children:i?r.completionOutOfCreditsSubtitle:(!n&&t&&t.totalExpected>0&&t.totalDownloaded<t.totalExpected?(t.runError||"No se descargaron todas las imágenes solicitadas."):r.completionSubtitle)})]}),',
    )
    source = replace_once(
        source,
        'else if(c(!1),m(!1),h(!1),xe.status==="completed"&&!j.current&&xe.results.length>0&&!G.current){',
        'else if(c(!1),m(!1),h(!1),(xe.status==="completed"||xe.status==="error")&&!j.current&&xe.results.length>0&&!G.current){',
    )
    source = replace_once(
        source,
        'Z({totalExpected:We,totalDownloaded:Te,totalUnusualActivityLost:Oe,totalTerminalFailed:tt,promptCount:Pr,outputCountPerPrompt:En,isNoDownload:Ka,outOfCredits:Cn});',
        'Z({totalExpected:We,totalDownloaded:Te,totalUnusualActivityLost:Oe,totalTerminalFailed:tt,promptCount:Pr,outputCountPerPrompt:En,isNoDownload:Ka,outOfCredits:Cn,runError:xe.error||(xe.results.find(x=>x&&x.error)?.error)||""});',
    )
    return source


def install_existing():
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    target = Path(os.path.expandvars(config["flow_extension_dir"])).resolve(strict=True)
    if not (target / "manifest.json").is_file():
        raise RuntimeError("La ruta configurada no contiene una extensión Chrome instalada.")
    manifest = json.loads((OUTPUT / "manifest.json").read_text(encoding="utf-8"))
    originals = {}
    replacements = {}
    for relative, hashes in manifest.items():
        destination = (target / relative).resolve(strict=True)
        if not destination.is_relative_to(target):
            raise RuntimeError(f"Archivo fuera de la extensión instalada: {relative}")
        new = (OUTPUT / relative).read_bytes()
        current = destination.read_bytes()
        if sha256(new).hexdigest() != hashes["after"]:
            raise RuntimeError(f"El paquete preparado cambió: {relative}")
        if current == new:
            continue
        if sha256(current).hexdigest() not in (hashes["before"], INSTALLED_P33.get(relative),
                                             PREVIOUS_RECOVERY.get(relative), PREVIOUS_TRACED.get(relative),
                                             PREVIOUS_ADAPTIVE.get(relative), PREVIOUS_FAST.get(relative),
                                             PREVIOUS_LIFECYCLE.get(relative), PREVIOUS_BUILD3.get(relative),
                                             PREVIOUS_BUILD4.get(relative), PREVIOUS_AGENT_PRE.get(relative),
                                             PREVIOUS_WORKING_20261127.get(relative), PREVIOUS_P0_INTERIM.get(relative),
                                             PREVIOUS_P0_INSTALLED.get(relative), PREVIOUS_PHASE0_INSTALLED.get(relative),
                                             PREVIOUS_PHASE1_BLOCK_A_INSTALLED.get(relative)):
            raise RuntimeError(f"La versión instalada contiene otros cambios: {relative}")
        originals[relative] = current
        replacements[relative] = new
    if not replacements:
        print("La extensión configurada ya está actualizada.")
        return
    if replacements.keys() <= {"assets/content.js", "assets/ai-bridge.js", "assets/background.js", "assets/sidepanel-D3ip4gqQ.js"}:
        from urllib.request import urlopen
        with urlopen("http://127.0.0.1:5050/v1/automaton/status", timeout=2) as response:
            status = json.load(response)
        if status.get("queued") or status.get("automaton", {}).get("state") in ("running", "opening_flow", "queued"):
            raise RuntimeError("El puente Flow tiene una orden activa.")
    else:
        for port in (5050, 5055):
            with socket.socket() as probe:
                probe.settimeout(0.5)
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    raise RuntimeError(f"El servicio :{port} está activo. La instalación requiere que esté detenido.")
    backup = ROOT / "backups" / datetime.now().strftime("pre_f13_flow_install_%Y%m%d_%H%M%S_%f")
    for relative, current in originals.items():
        copy = backup / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(current)

    def replace_file(destination, current, replacement):
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".f13-install-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(replacement)
        try:
            if destination.read_bytes() != current:
                raise RuntimeError(f"El archivo cambió durante la instalación: {destination.name}")
            temp.replace(destination)
        finally:
            temp.unlink(missing_ok=True)

    updated = []
    try:
        for relative, content in replacements.items():
            replace_file(target / relative, originals[relative], content)
            updated.append(relative)
        if any((target / relative).read_bytes() != content for relative, content in replacements.items()):
            raise RuntimeError("La verificación posterior a la instalación falló.")
    except (OSError, RuntimeError):
        for relative in reversed(updated):
            destination = target / relative
            if destination.read_bytes() == replacements[relative]:
                replace_file(destination, replacements[relative], originals[relative])
        raise
    print(f"Extensión existente actualizada. Respaldo: {backup}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--downloaded-extension", type=Path, default=BACKUP / "files/flow_extension")
    cli.add_argument("--install-existing", action="store_true")
    args = cli.parse_args()
    baseline = json.loads((BACKUP / "manifest.json").read_text(encoding="utf-8"))
    files = {}
    for relative, patch in (("assets/content.js", patch_content), ("assets/ai-bridge.js", patch_bridge),
                            ("assets/background.js", patch_background),
                            ("assets/sidepanel-D3ip4gqQ.js", patch_sidepanel),
                            ("servidor_ia_flow.py", patch_server)):
        if relative in ("assets/background.js", "assets/sidepanel-D3ip4gqQ.js"):
            expected = BACKGROUND_BASE_HASH if relative == "assets/background.js" else SIDEPANEL_BASE_HASH
            config = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
            installed = Path(os.path.expandvars(config["flow_extension_dir"]))
            candidates = [args.downloaded_extension / relative, installed / relative,
                          *sorted((ROOT / "backups").glob(f"pre_f13_flow_install_*/{relative}"), reverse=True),
                          *sorted((ROOT / "backups").glob(f"pre_f13_flow_agent_fix_*/ext/{relative}"), reverse=True),
                          *sorted((ROOT / "backups").glob(f"pre_f13_flow_voice_recovery_*/ext/{relative}"), reverse=True)]
            raw = next((data for path in candidates if path.is_file()
                        and sha256(data := path.read_bytes()).hexdigest() == expected), b"")
        else:
            raw = (args.downloaded_extension / relative).read_bytes()
            expected = baseline[f"flow_extension/{relative}"]
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"La base no coincide: {relative}")
        original = raw.decode("utf-8")
        staged = patch(original.replace("\r\n", "\n"))
        if relative.endswith(".py") and "\r\n" in original:
            staged = staged.replace("\n", "\r\n")
        if relative.endswith(".py"):
            compile(staged, relative, "exec")
        dest = OUTPUT / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(staged.encode("utf-8"))
        files[relative] = {"before": expected, "after": sha256(dest.read_bytes()).hexdigest()}
    (OUTPUT / "manifest.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    print(f"{len(files)} archivos preparados en {OUTPUT}")
    if args.install_existing:
        install_existing()


if __name__ == "__main__":
    main()
