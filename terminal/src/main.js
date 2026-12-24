import {initStudio} from "./studio.js";
import {initPhantom} from "./phantom.js";
import {initChronos} from "./chronos.js";
import {initSwarm} from "./swarm.js";
import {initHQ} from "./hq.js";
import {initGravity} from "./gravity.js";
import {initRift} from "./rift.js";
import {initLinked} from "./linked.js";
import {DiscordSDK} from "@discord/embedded-app-sdk";
import scenario from "../../hive/community/scenarios.json";
import transfer from "../../hive/community/transfer.json";
import {newPractice,decide,resetScenario,answerTransfer,summary,receipt} from "./practice.mjs";
const el=id=>document.getElementById(id);
const make=(tag,text,klass)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(klass)n.className=klass;return n};
let session=newPractice(scenario);
let activeTopic=transfer[0].id;
const rift=initRift(),gravity=initGravity(),hq=initHQ(name=>panel(name)),swarm=initSwarm(),chronos=initChronos(),phantom=initPhantom(),studio=initStudio(map=>{panel("rift");rift.launchCustom(map)});
const visited=()=>new Set([scenario.start,...session.trail.map(x=>x.to)]);
function panel(name,focus=true){
 for(const n of ["scenario","transfer","passport","linked","rift","gravity","hq","swarm","chronos","phantom","studio"]){el("panel-"+n).hidden=n!==name}
 for(const b of document.querySelectorAll("[data-panel]"))b.setAttribute("aria-pressed",String(b.dataset.panel===name));
 if(name==="rift")rift.enter();else rift.leave();
 if(name==="gravity")gravity.enter();else gravity.leave();
 if(name==="hq")hq.enter();else hq.leave();
 if(name==="swarm")swarm.enter();else swarm.leave();
 if(name==="chronos")chronos.enter();else chronos.leave();
 if(name==="phantom")phantom.enter();else phantom.leave();
 if(name==="studio")studio.enter();else studio.leave();
 render();
 if(focus&&name!=="hq")el("workspace").focus();
}
function action(label,handler,klass){
 const b=make("button",label,klass);b.type="button";b.addEventListener("click",handler);return b;
}
function renderScenario(){
 const s=session.scenario,node=scenario.nodes[s.node],done=!node.choices;
 el("scenario-title").textContent=scenario.title;
 el("stage").textContent=done?"DEBRIEF":"Decision "+String(s.revision+1).padStart(2,"0");
 el("story").textContent=node.text;
 el("risk").textContent=String(s.risk);
 el("fill").style.width=Math.min(100,s.risk*25)+"%";
 el("steps").replaceChildren(...Array.from({length:2},(_,i)=>make("span",undefined,i<s.revision?"done":"")));
 el("choices").replaceChildren();
 for(const [i,c] of (node.choices||[]).entries()){
  const expected=session.scenario;
  el("choices").append(action(String(i+1).padStart(2,"0")+" / "+c.label,()=>{
   if(session.scenario!==expected)return;
   session=decide(scenario,session,i);render();
   el("story").setAttribute("tabindex","-1");el("story").focus();
  }));
 }
 el("scenario-end").hidden=!done;
 el("trail").replaceChildren(...(session.trail.length?session.trail.map(t=>make("li",t.label+(t.risk?" · +"+t.risk+" markers":" · 0 markers"))):[make("li","No decisions recorded.")]));
 const v=visited();
 el("map").replaceChildren(...Object.keys(scenario.nodes).map(id=>{
   const item=make("span",id.replaceAll("-"," ").toUpperCase(),id===s.node?"current":v.has(id)?"visited":"");
   if(id===s.node)item.setAttribute("aria-current","step");return item;
 }));
}
function renderTransfer(){
 const q=transfer.find(x=>x.id===activeTopic);
 el("topic-list").replaceChildren(...transfer.map(t=>{
  const b=action(t.topic+(Object.hasOwn(session.answers,t.id)?" ✓":""),()=>{activeTopic=t.id;renderTransfer();el("transfer-question").focus()},"topic");
  b.setAttribute("aria-pressed",String(t.id===q.id));return b;
 }));
 const area=el("transfer-question");area.setAttribute("tabindex","-1");
 area.replaceChildren(make("span",q.topic.toUpperCase(),"eyebrow"),make("h3",q.prompt));
 if(Object.hasOwn(session.answers,q.id)){
  area.append(make("p",session.answers[q.id]?"Correct · principle applied":"Learning opportunity","verdict"),make("p",q.explanation));
  const next=transfer.find(t=>!Object.hasOwn(session.answers,t.id));
  if(next)area.append(action("Next problem ↗",()=>{activeTopic=next.id;renderTransfer();area.focus()},"primary"));
  else area.append(action("View passport ↗",()=>panel("passport"),"primary"));
 }else{
  for(const [n,c] of q.choices.entries())area.append(action(c,()=>{session=answerTransfer(transfer,session,q.id,n);render();area.focus()}));
 }
 const s=summary(session);el("transfer-score").textContent=s.transferCorrect+"/"+transfer.length;
}
function renderPassport(){
 const s=summary(session);
 const fields=[["Completed timelines",s.runs],["Distinct endings",s.uniqueEndings],["Lowest risk markers",s.bestRisk??"—"],["Transfer correct",s.transferCorrect+"/"+s.transferCompleted]];
 el("passport-metrics").replaceChildren(...fields.map(([name,value])=>{const d=make("div",undefined,"metric");d.append(make("small",name),make("strong",String(value)));return d}));
 el("passport-note").textContent=s.runs||s.transferCompleted?"This record reflects the decisions made in this browser session. It is unsigned and cannot grant Discord achievements.":"Start with Black Swan or Polymath to create your first practice record.";
}
function render(){renderScenario();renderTransfer();renderPassport()}
for(const b of document.querySelectorAll("[data-panel]"))b.addEventListener("click",()=>panel(b.dataset.panel));
el("launch").addEventListener("click",()=>panel("scenario"));
el("to-transfer").addEventListener("click",()=>panel("transfer"));
el("to-passport").addEventListener("click",()=>panel("passport"));
el("restart").addEventListener("click",()=>{session=resetScenario(scenario,session);renderScenario();el("story").setAttribute("tabindex","-1");el("story").focus()});
el("export").addEventListener("click",()=>{
 try{
  const url=URL.createObjectURL(new Blob([JSON.stringify(receipt(session),null,2)],{type:"application/json"}));
  const a=make("a");a.href=url;a.download="scorpion-practice.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  el("export-status").textContent="Export requested. Your browser controls whether the file is saved.";
 }catch{el("export-status").textContent="Export is unavailable in this browser."}
});
render();
async function connect(){
 const params=new URLSearchParams(location.search);
 if(!params.has("frame_id")||window.parent===window){
  el("connection").textContent="Standalone practice";
  el("details").textContent="Open as a configured Discord Activity to test SDK connectivity. This practice is not linked to a member account.";return;
 }
 let timer;
 try{
  const sdk=new DiscordSDK("1578104245343752202");
  await Promise.race([sdk.ready(),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("Timeout")),8000)})]);
  el("connection").textContent="Discord SDK connected";
  el("details").textContent="Embedded runtime ready. No member identity or OAuth token collected.";
 }catch{
  el("connection").textContent="Offline practice";el("details").textContent="Discord handshake unavailable. Practice still works.";
 }finally{clearTimeout(timer)}
}
initLinked(seed=>{panel('rift');rift.launchSeed(seed)},v=>{hq.equip(v);panel('hq')},map=>{panel('rift');rift.launchCustom(map)},()=>studio.draft());
connect();
