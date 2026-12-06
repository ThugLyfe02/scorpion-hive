// All identity, answers and scores in linked mode are server-owned.
export function initLinked(){
 const el=id=>document.getElementById(id);
 const content=el("member-content"),state=el("linked-state");
 let session=null, busy=false;
 const make=(tag,text,klass)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(klass)n.className=klass;return n};
 function action(text,fn){const b=make("button",text);b.type="button";b.addEventListener("click",()=>run(fn));return b}
 function clear(){
  session=null;el("pair-form").hidden=false;el("member-actions").hidden=true;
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
 async function run(fn){
  if(busy)return;
  busy=true;state.textContent="Working…";
  try{await fn();state.textContent=session?"Member session connected.":"Not linked. Practice remains available."}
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
  content.append(grid,make("h3","Intelligence DNA"));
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
  heading(r.title);content.append(make("p",r.role,"eyebrow"),make("p",r.clue),make("p",r.votes+"/"+r.participants+" decisions recorded"));
  if(r.closed){r.choices.forEach((choice,n)=>content.append(make("p",choice+" · "+r.tally[n]+" votes")));content.append(make("p",r.debrief))}
  else if(!r.voted&&!r.expired)r.choices.forEach((choice,n)=>content.append(action(choice,async()=>showRoom(await api("vote",{code:r.code,answer:n})))));
  else content.append(make("p",r.expired?"Voting deadline reached. Await operator debrief.":"Your decision is locked. Refresh to see shared progress."));
  content.append(action("Refresh shared room",async()=>showRoom(await api("room",{code:r.code}))),action("Open rooms",rooms));
 }
 async function rooms(){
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
 const handlers={passport,mission,rooms,atlas,events};
 document.querySelectorAll("[data-member]").forEach(b=>b.addEventListener("click",()=>run(handlers[b.dataset.member])));
 el("pair-form").addEventListener("submit",e=>{e.preventDefault();run(async()=>{
  const code=el("pair-code").value.trim();el("pair-code").value="";
  const data=await api("pair",{code});session=data.session;el("pair-form").hidden=true;el("member-actions").hidden=false;await passport();
 })});
 el("member-logout").addEventListener("click",()=>run(async()=>{try{await api("logout")}finally{clear()}}));
}
