import {metropolisExperience} from "./metropolis.js";
import {campusExperience} from "./campus.js";
import {avatarExperience} from "./avatar.js";
import {foundryExperience} from "./foundry.js";
import {liveWorld} from "./live-world.js";
import {arcadeExperience} from "./arcade.js";
import {odysseyExperiences} from "./odyssey.js";
import {worldExperiences} from "./world.js";
import {cinemaExperience} from "./cinema.js";
// All identity, answers and scores in linked mode are server-owned.
export function initLinked(launchWorld,applyAvatar,launchMap,studioDraft){
 const el=id=>document.getElementById(id);
 const content=el("member-content"),state=el("linked-state");
 let session=null, busy=false, liveRoom=null, lastRoom=null;
 const pollMs=15000;
 function stopLive(){liveRoom=null;lastRoom=null;shared?.stop();campus?.stop();}
 const make=(tag,text,klass)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(klass)n.className=klass;return n};
 function action(text,fn){const b=make("button",text);b.type="button";b.addEventListener("click",()=>run(fn));return b}
 function clear(){
  stopLive();session=null;el("pair-form").hidden=false;el("member-actions").hidden=true;
  content.replaceChildren();el("pair-code").value="";
 }
 async function api(name,body={}){
  const headers={"Content-Type":"application/json"};
  if(session)headers.Authorization="Bearer "+session;
  const response=await fetch("./api/"+name,{method:"POST",headers,body:JSON.stringify(body),cache:"no-store",credentials:"omit",redirect:"error",signal:AbortSignal.timeout(12000)});
  let data;try{data=await response.json()}catch{throw Error("Linked backend unavailable. Practice still works.")}
  if(!response.ok){if(response.status===401||response.status===403)clear();throw Error(data.error||"Request failed.")}
  return data;
 }
 async function run(fn,quiet=false){
  if(busy)return;
  busy=true;if(!quiet)state.textContent="Working…";
  try{await fn();if(!quiet)state.textContent=session?"Member session connected.":"Not linked. Practice remains available."}
  catch(e){state.textContent=e instanceof Error?e.message:"Request failed."}
  finally{busy=false}
 }
 function heading(text){content.replaceChildren(make("h3",text))}
 async function passport(){
  const data=await api("passport"),p=data.passport;heading("Official Research Passport");
  const grid=make("div",undefined,"metric-grid");
  for(const [label,value] of [["Division",p.division],["Rank",p.rank],["Educational XP",p.points],["Completed missions",p.completed]]){
   const box=make("div",undefined,"metric");box.append(make("small",label),make("strong",String(value)));grid.append(box);
  }
  content.append(grid,make("h3","Expedition seals"));
  for(const seal of p.expedition_seals||[])content.append(make("span",seal,"expedition-seal"));
  if(!(p.expedition_seals||[]).length)content.append(make("p","Complete a crew expedition to unlock a seal.","fine"));
  content.append(make("h3","Vault seals"));
  for(const seal of p.vault_seals||[])content.append(make("span",seal,"expedition-seal"));
  if(!(p.vault_seals||[]).length)content.append(make("p","Investigate a solo dossier to recover a seal.","fine"));
  content.append(make("h3","Timeline seals"));
  for(const seal of p.multiverse_seals||[])content.append(make("span",seal,"expedition-seal"));
  content.append(make("h3","Oracle seals"));
  for(const seal of p.oracle_seals||[])content.append(make("span",seal,"expedition-seal"));
  content.append(make("h3","Civilization record"));
  content.append(make("p","Tribunal hearings: "+(p.tribunal_completed||0)+" · Olympiads: "+(p.olympiad_completed||0)));
  for(const seal of p.city_contributions||[])content.append(make("span",seal,"expedition-seal"));
  if(p.genesis_convergence)content.append(make("span","Convergence Architect","expedition-seal"));
  for(const seal of p.arcade_seals||[])content.append(make("span",seal,"expedition-seal"));
  if(p.referral_award)content.append(make("span",p.referral_award,"expedition-seal"));
  if(p.odyssey_seal)content.append(make("span","Archive Voyager","expedition-seal"));
  if(p.relay_seal)content.append(make("span","Relay Architect","expedition-seal"));
  content.append(make("h3","Intelligence DNA"));
  for(const [topic,r] of Object.entries(data.dna))content.append(make("p",topic+" · Foundations "+r.initial_correct+"/"+r.initial_attempted+" · Transfer "+r.transfer_correct+"/"+r.transfer_attempted));
  if(!Object.keys(data.dna).length)content.append(make("p","No topic-level assessment evidence yet."));
  content.append(make("p","Small samples describe educational activity, not aptitude or trading ability.","fine"));
 }
 async function mission(){
  const {mission:m}=await api("mission");heading("Official mission");
  if(!m){content.append(make("p","Current scored catalog completed. Explore the community lab in Discord."));return}
  content.append(make("h3",m.title),make("p",m.prompt));
  m.choices.forEach((choice,n)=>content.append(action(choice,async()=>{
   const r=await api("answer",{mission:m.id,answer:n});
   heading("Mission debrief");content.append(make("p",r.correct?"Correct":"Learning opportunity","verdict"),make("p",r.explanation),make("p",r.new?String(r.points)+" XP recorded in Discord":"Already recorded."),action("Next official mission",mission),action("Refresh passport",passport));
  })));
 }
 async function showRoom(r){
  if(liveRoom&&liveRoom!==r.code)stopLive();
  if(r.closed||r.expired)stopLive();
  lastRoom=JSON.stringify(r);
  heading(r.title);content.append(make("p",r.role,"eyebrow"),make("p",r.clue),make("p",r.votes+"/"+r.participants+" decisions recorded"));
  if(r.closed){r.choices.forEach((choice,n)=>content.append(make("p",choice+" · "+r.tally[n]+" votes")));content.append(make("p",r.debrief))}
  else if(!r.voted&&!r.expired)r.choices.forEach((choice,n)=>content.append(action(choice,async()=>showRoom(await api("vote",{code:r.code,answer:n})))));
  else content.append(make("p",r.expired?"Voting deadline reached. Await operator debrief.":"Your decision is locked. Refresh to see shared progress."));
  content.append(action("Refresh shared room",async()=>showRoom(await api("room",{code:r.code}))),action("Open rooms",rooms));
  if(!r.closed&&!r.expired)content.append(action(liveRoom===r.code?"Disable room auto-refresh":"Enable room auto-refresh",async()=>{
   if(liveRoom===r.code)stopLive();else liveRoom=r.code;
   await showRoom(r);
  }));
 }
 async function rooms(){
  stopLive();
  const data=await api("rooms");heading("War Room");
  content.append(make("p","A cooperative fictional crisis. Each analyst receives a different clue; share voluntarily in Discord before deciding."));
  for(const r of data.rooms)content.append(action(r.title+" · "+r.code,async()=>showRoom(await api("join",{code:r.code}))));
  if(!data.rooms.length)content.append(make("p","No open rooms. Join an announced exercise or play Black Swan."));
  const form=make("form");const label=make("label","Room code (including closed debriefs)");const input=make("input");input.required=true;input.maxLength=24;input.setAttribute("aria-label","Room code");
  const button=make("button","Open your room");button.type="submit";label.append(input);form.append(label,button);
  form.addEventListener("submit",e=>{e.preventDefault();run(async()=>showRoom(await api("room",{code:input.value.trim()})))});content.append(form);
 }
 async function atlas(){
  const data=await api("atlas");heading("Genesis Atlas");
  for(const r of data.findings){
   const item=make("article",undefined,"lineage");item.append(make("small","QUALIFIED FINDING #"+r.id),make("p",r.claim),make("p","Evidence: "+r.evidence,"fine"),make("p",r.lesson?"↳ Active lesson #"+r.lesson.id+" · "+r.lesson.title:"No active lesson descendant yet","verdict"));content.append(item)
  }
  if(!data.findings.length)content.append(make("p","No consented, qualified findings yet."));
 }
 async function events(){
  const data=await api("events");heading("Founder's Table");
  for(const r of data.events){const item=make("article",undefined,"lineage");item.append(make("small",new Date(r.starts*1000).toLocaleString()),make("h3",r.title),make("p",r.agenda));content.append(item)}
  if(!data.events.length)content.append(make("p","No upcoming founder discussions have been published."));
 }
 async function transfer(){
  const {question:q}=await api("transfer");heading("Official knowledge transfer");
  if(!q){content.append(make("p","No new assessment unlocked. Complete foundational missions first."));return}
  content.append(make("span",q.topic,"eyebrow"),make("p",q.prompt));
  q.choices.forEach((choice,n)=>content.append(action(choice,async()=>{
   const r=await api("transfer-answer",{question:q.id,answer:n});
   heading("Transfer debrief");content.append(make("p",r.correct?"Correct":"Learning opportunity","verdict"),make("p",r.explanation),
    make("p","Server-recorded assessment · no additional XP.","fine"),action("Next transfer",transfer),action("Refresh passport",passport));
  })));
 }
 async function lab(){
  const {lessons}=await api("lessons");heading("Research lab");
  content.append(make("p","Human-reviewed, consented lessons; retired or withdrawn sources disappear."));
  for(const item of lessons)content.append(action(item.title+(item.completed?" · completed":""),async()=>lesson(item.id)));
  if(!lessons.length)content.append(make("p","No active community lessons yet."));
 }
 async function lesson(id){
  const {lesson:l}=await api("lesson",{lesson:id});heading(l.title);content.append(make("p",l.prompt));
  l.choices.forEach((choice,n)=>content.append(action(choice,async()=>{
   const r=await api("lesson-answer",{lesson:id,answer:n});
   heading("Research debrief");content.append(make("p",r.correct?"Correct":"Learning opportunity","verdict"),make("p",r.explanation),action("Back to research lab",lab));
  })));
 }
 async function progress(){
  const {progress:p}=await api("progress");heading("Collective progress");
  const grid=make("div",undefined,"metric-grid");
  for(const [label,value] of [["Contributors",p.contributors],["Completed missions",p.completed],["Catalog covered",p.covered+"/"+p.catalog_size],["Shared milestone",p.completed+"/"+p.goal]]){
   const box=make("div",undefined,"metric");box.append(make("small",label),make("strong",String(value)));grid.append(box);
  }
  content.append(grid,make("p","Observed opt-in activity, not membership, individual rank or investment performance.","fine"));
 }
 async function expeditions(){
  stopLive();
  const r=await api("expedition-hub");heading("Classified expedition archive");
  content.append(make("p","Three chapters. Two or three real analysts. Private clues and locked crew decisions. No prizes or financial risk."));
  const catalog=make("div",undefined,"expedition-catalog");
  for(const e of r.episodes){
   const card=make("article",undefined,"expedition-card");
   card.append(make("small","CLASSIFIED / "+e.id.toUpperCase()),make("h3",e.title),make("p",e.teaser),
     action("Create "+e.title,async()=>showExpedition(await api("expedition-create",{episode:e.id}))));
   catalog.append(card);
  }
  content.append(catalog,make("h3","Recruiting crews"));
  for(const room of r.rooms.filter(x=>x.participants<3))content.append(action("Join "+room.title+" · "+room.code,async()=>showExpedition(await api("expedition-join",{code:room.code}))));
  if(!r.rooms.length)content.append(make("p","No crews are recruiting. Start an expedition and invite another member."));
  content.append(make("h3","Your dossiers"));
  for(const room of r.mine)content.append(action("Open "+room.title+" · "+room.code,async()=>showExpedition(await api("expedition-status",{code:room.code}))));
  content.append(make("h3","Your seals"));
  for(const seal of r.seals)content.append(make("span",seal,"expedition-seal"));
 }
 async function showExpedition(r){
  stopLive();
  heading(r.title);
  const badge=make("p",r.state.toUpperCase()+" / "+r.participants+"/3 ANALYSTS","eyebrow");
  content.append(badge,make("p","Crew code: "+r.code,"fine"),make("p",r.role,"expedition-role"),make("p",r.teaser));
  const track=make("div",undefined,"expedition-track");
  for(let i=0;i<r.chapters;i++){
   const done=i<r.chapter,step=make("span",String(i+1).padStart(2,"0"),done?"done":i===r.chapter?"current":"");
   if(i===r.chapter)step.setAttribute("aria-current","step");
   track.append(step);
  }
  content.append(track);
  if(r.history.length){
   const last=r.history.at(-1);
   const panel=make("article",undefined,"lineage");
   panel.append(make("small","LAST TRANSMISSION"),make("p",last.outcome));
   content.append(panel);
  }
  if(r.expired||r.state==="abandoned")content.append(make("p","Signal lost. No penalty; return to the archive."));
  else if(r.state==="lobby"){
   content.append(make("p","Share the crew code privately with an enrolled member or ask them to join from the archive."));
   if(r.participants>=2)content.append(action("Launch expedition",async()=>showExpedition(await api("expedition-start",{code:r.code}))));
  }else if(r.state==="active"){
   content.append(make("h3",r.chapter_title),make("p",r.briefing));
   const secret=make("article",undefined,"expedition-secret");
   secret.append(make("small","EYES ONLY / YOUR CLASSIFIED CLUE"),make("p",r.private_clue));
   content.append(secret,make("h3","Shared intelligence"));
   for(const x of r.shared){
    const clue=make("article",undefined,"lineage");
    clue.append(make("small",x.role+" / "+x.source),make("p",x.clue));content.append(clue);
   }
   if(!r.shared.length)content.append(make("p","No clues have been shared."));
   content.append(make("p",r.votes+"/"+r.participants+" decisions locked","verdict"));
   if(!r.revealed)content.append(action("Decrypt & share clue",async()=>showExpedition(await api("expedition-reveal",{code:r.code,chapter:r.chapter}))));
   else if(!r.voted)r.choices.forEach((c,n)=>content.append(action(c,async()=>showExpedition(await api("expedition-vote",{code:r.code,chapter:r.chapter,answer:n})))));
   else content.append(make("p","Decision locked. Refresh to retrieve the next transmission."));
  }else if(r.state==="complete"){
   content.append(make("h3","Dossier resolved"),make("p",r.correct+"/"+r.chapters+" supported team decisions","verdict"));
   for(const h of r.history)content.append(make("p","Chapter "+(h.chapter+1)+" · "+h.outcome));
   if(r.seal)content.append(make("span",r.seal,"expedition-seal"),make("p","Passport seal recorded. No additional XP.","fine"));
  }
  content.append(action("Refresh dossier",async()=>showExpedition(await api("expedition-status",{code:r.code}))),action("Expedition archive",expeditions));
  if(!r.expired&&["active","lobby"].includes(r.state))content.append(action("Leave crew",async()=>{
   content.append(make("p","Withdraw from this unfinished crew? Existing seals remain."),
    action("Confirm leave",async()=>{await api("expedition-leave",{code:r.code,confirm:true});await expeditions()}));
  }));
 }
 async function vault(){
  stopLive();
  const {dossiers}=await api("vault-hub");
  heading("MIRAGE VAULT");
  content.append(make("p","Recovered transmissions. Four sealed exhibits. One verdict. Investigate at your own pace."));
  for(const d of dossiers){
   const card=make("article",undefined,"expedition-card");
   card.append(make("small",d.complete?"RESOLVED":d.inspected+"/4 EXHIBITS"),make("h3",d.title),
      make("p",d.premise),action("Open "+d.title,async()=>showVault(await api("vault-open",{dossier:d.id}))));
   content.append(card);
  }
 }
 async function showVault(r){
  heading(r.title);content.append(make("p","CLASSIFIED // MIRAGE VAULT","eyebrow"),make("p",r.premise));
  const track=make("div",undefined,"expedition-track");
  for(let i=0;i<r.exhibits.length;i++)track.append(make("span",String.fromCharCode(65+i),r.exhibits[i].text?"done":""));
  content.append(track,make("p",r.inspected+"/4 exhibits examined","verdict"));
  for(const x of r.exhibits){
   const card=make("article",undefined,x.text?"lineage":"expedition-secret");
   card.append(make("small",x.label),make("p",x.text||"SEALED / evidence not yet examined"));
   if(!x.text)card.append(action("Inspect "+String.fromCharCode(65+x.index),async()=>showVault(await api("vault-inspect",{dossier:r.id,exhibit:x.index}))));
   content.append(card);
  }
  if(r.choices){
   content.append(make("h3","Your verdict"));
   r.choices.forEach((c,n)=>content.append(action(c,async()=>showVault(await api("vault-answer",{dossier:r.id,answer:n})))));
  }
  if(r.complete){
   content.append(make("h3","Verdict recorded"),make("p",r.correct?"Supported conclusion":"Learning opportunity","verdict"),
     make("p",r.debrief),make("span",r.seal,"expedition-seal"));
  }
  content.append(action("Vault archive",vault),action("View the Constellation",constellation));
 }
 async function constellation(){
  stopLive();
  const r=await api("constellation");heading("THE CONSTELLATION");
  content.append(make("p","A shared fictional archive, unlocked by distinct real opted-in investigators. No individual rankings."),
    make("p",r.contributors+" current investigators","verdict"));
  const map=make("div",undefined,"constellation-map");
  for(const node of r.nodes){
   const item=make("article",undefined,"constellation-node"+(node.unlocked?" unlocked":""));
   const marker=make("span",node.unlocked?"◆":"◇","constellation-marker");marker.setAttribute("aria-hidden","true");
   const body=make("div");
   body.append(make("small",node.unlocked?"SIGNAL RECOVERED":"SIGNAL DORMANT"),make("h3",node.title),
    make("p",node.unlocked?node.lore:"Milestone: "+node.threshold+" distinct investigators"));
   item.append(marker,body);map.append(item);
  }
  content.append(map,make("p","Previously reached anonymous lore remains unlocked. No deadlines, prizes, or scarcity.","fine"),
   action("Investigate the Vault",vault),action("Assemble an expedition",expeditions));
 }
 async function multiverse(){
  stopLive();
  const r=await api("multiverse-hub");heading("MULTIVERSE");
  content.append(make("p","One world. Different decisions. Distinct endings. Spend fictional analytical capacity wisely."));
  for(const w of r.worlds){
   const card=make("article",undefined,"expedition-card");
   card.append(make("h3",w.title),make("p",w.premise),action("Enter "+w.title,async()=>showTimeline(await api("multiverse-start",{world:w.id}))));
   content.append(card);
  }
  content.append(make("h3","Your timelines"));
  for(const x of r.runs)content.append(action("Open "+x.title+" · "+(x.ending|| (x.abandoned?"Closed":"Active"))+" · "+x.id.slice(0,6),async()=>showTimeline(await api("multiverse-status",{run:x.id}))));
  const completed=r.runs.filter(x=>x.complete);
  if(completed.some((x,i)=>completed.slice(i+1).some(y=>y.world===x.world))){
   const section=make("div",undefined,"expedition-card");
   section.append(make("h3","Compare parallel timelines"));
   const first=make("select"),second=make("select");
   first.setAttribute("aria-label","First timeline");second.setAttribute("aria-label","Second timeline");
   for(const x of completed){
    for(const select of [first,second]){
     const option=make("option",x.title+" · "+x.ending+" · "+x.id.slice(0,6));option.value=x.id;select.append(option);
    }
   }
   second.selectedIndex=1;
   section.append(first,second,action("Compare timelines",async()=>{
    const data=await api("multiverse-compare",{first:first.value,second:second.value});
    heading("COUNTERFACTUAL REVIEW");
    for(const x of [data.first,data.second]){
     const card=make("article",undefined,"expedition-card");card.append(make("h3",x.ending));
     for(const h of x.history)card.append(make("p",h.choice+" — "+h.outcome));
     card.append(make("p","Evidence "+x.evidence+" · Resilience "+x.resilience+" · Capacity "+x.capacity,"verdict"));content.append(card);
    }
    content.append(make("p","Second minus first: "+Object.entries(data.delta).map(([k,v])=>k+" "+(v>0?"+":"")+v).join(" · ")),make("p",data.qualification,"fine"),action("Multiverse hub",multiverse));
   }));content.append(section);
  }
 }
 async function showTimeline(r){
  heading(r.title);content.append(make("p",r.premise));
  const metrics=make("div",undefined,"timeline-metrics");
  for(const [label,value] of [["Evidence",r.evidence],["Resilience",r.resilience],["Capacity",r.capacity]]){
   const box=make("div",undefined,"timeline-metric");box.append(make("small",label),make("strong",String(value)));metrics.append(box);
  }
  content.append(metrics);
  if(r.history.length)content.append(make("p",r.history.at(-1).outcome,"verdict"));
  if(r.complete){
   content.append(make("h3",r.ending),make("p","Timeline completed. Replay for a different ending; your seal is recorded once."));
   for(const h of r.history)content.append(make("p",h.choice+" — "+h.outcome));
  }else if(r.abandoned)content.append(make("p","Timeline closed."));
  else{
   content.append(make("h3",r.scene),make("p",r.briefing),make("p","Stage "+(r.stage+1)+"/"+r.stages,"eyebrow"));
   for(const c of r.choices){
    const button=action(c.label+" · cost "+c.cost,async()=>showTimeline(await api("multiverse-choice",{run:r.id,stage:r.stage,choice:c.index})));
    button.disabled=!c.available;content.append(button);
   }
   content.append(action("Abandon timeline",async()=>content.append(action("Confirm abandon",async()=>{await api("multiverse-abandon",{run:r.id,confirm:true});await multiverse()}))));
  }
  content.append(action("Multiverse hub",multiverse));
 }
 async function oracle(){
  stopLive();
  const {trials}=await api("oracle-hub");heading("ORACLE TRIALS");
  content.append(make("p","Estimate exact probabilities. Six locked decisions per trial. The mathematical explanations unlock when all six are submitted."));
  for(const t of trials){
   const card=make("article",undefined,"expedition-card");
   card.append(make("h3",t.title.split("//").at(-1).trim()),
    action((t.started?"Resume ":"Begin ")+t.title.split("//").at(-1).trim(),async()=>showOracle(await api("oracle-open",{trial:t.id}))));
   content.append(card);
  }
 }
 async function showOracle(r){
  heading(r.title);
  if(r.complete){
   content.append(make("h3","Mathematical debrief"));
   const metrics=make("div",undefined,"metric-grid");
   for(const [label,value] of [["Expected Brier regret",r.regret.toFixed(6)],["Neutral 50% reference",r.neutral_regret.toFixed(6)]]){
    const m=make("div",undefined,"metric oracle-metric");m.append(make("small",label),make("strong",value));metrics.append(m);
   }
   content.append(metrics,make("p","Lower is better. This measures squared error against known authored probabilities, not realized forecasting calibration.","fine"));
   for(const [i,q] of r.debrief.entries()){
    const card=make("article",undefined,"lineage");
    card.append(make("small","QUESTION "+(i+1)),make("p",q.prompt));
    const bars=make("div",undefined,"oracle-bars");
    for(const [label,value] of [["Your estimate",q.estimate],["Exact probability",q.percent]]){
     const line=make("div"),track=make("div",undefined,"oracle-track"),fill=make("span",undefined,"oracle-fill");
     fill.style.width=value+"%";track.append(fill);
     line.append(make("p",label+" · "+value+"%","fine"),track);bars.append(line);
    }
    card.append(bars,make("p",q.explanation));content.append(card);
   }
   content.append(make("span",r.seal,"expedition-seal"));
  }else{
   content.append(make("p","QUESTION "+(r.stage+1)+"/"+r.total,"eyebrow"),make("p",r.prompt,"brief"));
   const form=make("form"),label=make("label","Your probability estimate (0–100%)"),field=make("input");
   field.type="number";field.min="0";field.max="100";field.step="1";field.required=true;
   field.setAttribute("aria-label","Probability estimate");field.value="50";
   label.append(field);
   const button=make("button","Lock estimate","primary");button.type="submit";
   form.append(label,button);
   form.addEventListener("submit",e=>{e.preventDefault();run(async()=>{
    const value=field.valueAsNumber;
    if(!Number.isInteger(value)||value<0||value>100)throw Error("Enter an integer probability between 0 and 100.");
    await showOracle(await api("oracle-answer",{trial:r.id,stage:r.stage,probability:value}));
   })});
   content.append(form,make("p","Your first estimate is locked. No score or exact answer is shown until the final question.","fine"));
  }
  content.append(action("Oracle archive",oracle));
 }
 const world=worldExperiences({api,content,heading,make,action,stopLive});
 const cinema=cinemaExperience({content,heading,make,action,stopLive,enterCity:world.civilization,enterMetropolis:async()=>metropolis()});
 const odyssey=odysseyExperiences({api,content,heading,make,action,run,stopLive,
  destinations:{missions:mission,vault,multiverse,oracle,tribunal:world.tribunal,expedition:expeditions}});
 async function triad(){
  stopLive();const r=await api("triad-status");heading("TRIAD // NETWORK ARCHITECT");
  content.append(make("p","Introduce three interested friends. Earn a permanent Passport distinction and unlock a bonus dossier."));
  const track=make("div",undefined,"expedition-track");
  for(let i=0;i<3;i++)track.append(make("span",i<Math.min(3,r.qualified)||r.award?"◆":"◇",i<Math.min(3,r.qualified)||r.award?"done":""));
  content.append(track,make("p",r.qualified+" qualified · "+r.pending+" pending","verdict"),
    make("p",r.architects+" enrolled profiles have earned Network Architect. Every member can qualify."));
  if(r.code)content.append(make("p","Your attribution code: "+r.code));
  if(r.own_status)content.append(make("p","Your invitation attribution: "+r.own_status));
  if(r.award){
   content.append(make("span",r.award,"expedition-seal"),action("Open TRIAD dossier",async()=>showTriad(await api("triad-dossier"))));
  }else content.append(make("p",r.remaining+" more qualified friend(s) to unlock your award."));
  content.append(make("p","Create your personal code, credit a friend, and verify activation inside Discord using /expedition odyssey triad. Core access never requires referrals. No cash value or unsolicited messages.","fine"));
 }
 async function showTriad(r){
  heading("TRIAD // THE NETWORK DOSSIER");
  if(r.complete){
   content.append(make("p",r.correct+"/"+r.total+" supported decisions","verdict"));
   for(const x of r.debrief)content.append(make("h3",x.title),make("p",x.explanation));
  }else{
   content.append(make("p","TRANSMISSION "+(r.stage+1)+"/"+r.total,"eyebrow"),make("h3",r.title),make("p",r.prompt));
   r.choices.forEach((c,n)=>content.append(action(c,async()=>showTriad(await api("triad-answer",{stage:r.stage,choice:n})))));
  }
  content.append(action("TRIAD progress",triad));
 }
 const arcade=arcadeExperience({api,content,heading,make,action,run,stopLive});
 const shared=liveWorld({api,content,heading,make,action,run,visible:()=>Boolean(session)&&!document.hidden&&!el("panel-linked").hidden});
 const foundry=foundryExperience({api,content,heading,make,action,run,launch:launchWorld,launchMap,studioDraft});
 const avatar=avatarExperience({api,content,heading,make,action,run,apply:applyAvatar});
 const campus=campusExperience({token:()=>session,content,heading,make,action,visible:()=>Boolean(session)&&!document.hidden&&!el("panel-linked").hidden});
 const metropolis=metropolisExperience({api,content,heading,make,action,navigate:async name=>{stopLive();await handlers[name]()}});
 const handlers={passport,mission,rooms,atlas,events,transfer,lab,progress,expeditions,vault,constellation,multiverse,oracle,civilization:world.civilization,cinema,odyssey:odyssey.campaign,triad,arcade,shared:shared.hub,foundry,avatar,campus:campus.hub,metropolis};
 setInterval(()=>{if(session&&!busy&&!document.hidden&&!el("panel-linked").hidden)run(async()=>shared.poll(),true)},3000);
 // One opt-in room, no background-tab or hidden-panel polling; every request is
 // authenticated by the existing membership check. Busy user actions take priority.
 setInterval(()=>{
  if(!session||!liveRoom||busy||document.hidden||el("panel-linked").hidden)return;
  const code=liveRoom;
  run(async()=>{
   const r=await api("room",{code});
   if(liveRoom===code&&!el("panel-linked").hidden&&JSON.stringify(r)!==lastRoom)await showRoom(r);
  });
 },pollMs);
 new MutationObserver(()=>{if(el("panel-linked").hidden)stopLive()}).observe(el("panel-linked"),{attributes:true,attributeFilter:["hidden"]});
 document.querySelectorAll("[data-panel]").forEach(b=>b.addEventListener("click",()=>{if(b.dataset.panel!=="linked")stopLive()}));
 document.querySelectorAll("[data-member]").forEach(b=>b.addEventListener("click",()=>{stopLive();run(handlers[b.dataset.member])}));
 el("pair-form").addEventListener("submit",e=>{e.preventDefault();run(async()=>{
  const code=el("pair-code").value.trim();el("pair-code").value="";
  const data=await api("pair",{code});session=data.session;el("pair-form").hidden=true;el("member-actions").hidden=false;await passport();
 })});
 el("member-logout").addEventListener("click",()=>run(async()=>{try{await api("logout")}finally{clear()}}));
}
