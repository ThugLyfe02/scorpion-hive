import {DiscordSDK} from "@discord/embedded-app-sdk";
import scenario from "../../hive/community/scenarios.json";
import {initial,choose} from "./scenario.mjs";
const el=id=>document.getElementById(id);
let state=initial(scenario);
function render(){
 const node=scenario.nodes[state.node];
 el("scenario-title").textContent=scenario.title;
 el("stage").textContent=node.choices?"Decision "+String(state.revision+1).padStart(2,"0"):"DEBRIEF";
 el("story").textContent=node.text;
 el("risk").textContent=String(state.risk);
 el("fill").style.width=Math.min(100,state.risk*25)+"%";
 el("steps").replaceChildren(...Array.from({length:2},(_,i)=>{const span=document.createElement("span");if(i<state.revision)span.className="done";return span}));
 el("choices").replaceChildren();
 for(const [i,c] of (node.choices||[]).entries()){
  const b=document.createElement("button");b.type="button";b.textContent=c.label;
  const revision=state.revision;
  b.addEventListener("click",()=>{if(state.revision!==revision)return;state=choose(scenario,state,i);render();el("story").setAttribute("tabindex","-1");el("story").focus()});
  el("choices").append(b);
 }
}
el("restart").addEventListener("click",()=>{state=initial(scenario);render()});
render();
async function connect(){
 // Public application identifier, not a secret. No OAuth is requested in practice mode.
 const params=new URLSearchParams(location.search);
 if(!params.has("frame_id")||window.parent===window){
  el("connection").textContent="Standalone practice";
  el("details").textContent="Open this as a configured Discord Activity for SDK connectivity. This preview is not linked to a member account.";
  return;
 }
 let timer;
 try{
  const sdk=new DiscordSDK("1578104245343752202");
  await Promise.race([sdk.ready(),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("Timeout")),8000)})]);
  el("connection").textContent="Discord SDK connected";
  el("details").textContent="Embedded runtime ready. Practice remains local; no member identity or OAuth token collected.";
 }catch{
  el("connection").textContent="Offline practice";
  el("details").textContent="Discord handshake unavailable. You can still complete the scenario.";
 }finally{clearTimeout(timer)}
}
connect();
