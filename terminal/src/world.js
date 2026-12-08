// Shared member API; no founder mutations or provider keys in this module.
export function worldExperiences({api,content,heading,make,action,stopLive}){
 function card(title,body,klass="expedition-card"){
  const a=make("article",undefined,klass);a.append(make("h3",title),make("p",body));return a;
 }
 async function civilization(){
  stopLive();const r=await api("world-city");heading("CIVILIZATION");
  content.append(make("p","Build a research institution from real completed investigations. Each member contributes once per district."),
    make("p",r.unlocked+"/4 districts constructed","verdict"));
  const grid=make("div",undefined,"city-map");
  for(const d of r.districts){
   const x=card(d.title,d.description,"city-district"+(d.unlocked?" unlocked":""));
   x.prepend(make("small",d.unlocked?"DISTRICT ONLINE":"CONSTRUCTION"));
   const progress=make("progress");progress.max=d.threshold;progress.value=Math.min(d.support,d.threshold);
   progress.setAttribute("aria-label",d.title+" construction");
   x.append(progress,make("p",d.support+"/"+d.threshold+" distinct supporters","fine"));
   if(d.eligible&&!d.contributed)x.append(action("Support "+d.id,async()=>{await api("world-support",{district:d.id});await civilization()}));
   else x.append(make("p",d.contributed?"Your contribution recorded.":"Complete the corresponding learning experience first.","fine"));
   if(d.unlocked)x.append(action("Recover transmission",async()=>showDispatch(await api("world-dispatch",{district:d.id}))));
   grid.append(x);
  }
  content.append(grid,make("p","Oracle → Observatory · Multiverse → Citadel · Tribunal → Forum · Vault → Atlas","fine"),
   action("Enter the Tribunal",tribunal),action("Genesis Olympiad",olympiad),action("Infinite Archive",archive),action("Collective discovery",discovery));
 }
 async function showDispatch(r){
  heading(r.title);content.append(make("p",r.prompt,"brief"));
  if(r.complete)content.append(make("p",r.correct?"Supported conclusion":"Learning opportunity","verdict"),make("p",r.explanation));
  else r.choices.forEach((c,n)=>content.append(action(c,async()=>showDispatch(await api("world-dispatch-answer",{district:r.id,choice:n})))));
  content.append(action("Civilization",civilization));
 }
 async function tribunal(){
  const {hearings}=await api("world-tribunal");heading("TRIBUNAL");
  content.append(make("p","Act as a council analyst. Identify relevant evidence, dissent, and a bounded final disposition."));
  for(const h of hearings){const x=card(h.id.toUpperCase(),h.claim);x.append(action("Open "+h.id,async()=>showHearing(await api("world-hearing",{case:h.id}))));content.append(x)}
 }
 async function showHearing(r){
  heading("TRIBUNAL // HEARING");content.append(make("p",r.claim,"brief"));
  if(r.complete){
   content.append(make("h3","Hearing resolved"),make("p",r.supported+"/3 supported decisions","verdict"),make("p",r.debrief));
   for(const x of r.review)content.append(card(x.stage,"Selected: "+x.selected+" · Supported: "+x.supported,"lineage"));
   content.append(action("Return to Civilization",civilization));
  }else{
   content.append(make("p","STAGE "+(r.stage+1)+"/3","eyebrow"),make("h3",r.stage_title));
   r.choices.forEach((c,n)=>content.append(action(c,async()=>showHearing(await api("world-hearing-choice",{case:r.id,stage:r.stage,choice:n})))));
  }
  content.append(action("Tribunal archive",tribunal));
 }
 async function olympiad(){
  const {events}=await api("world-events");heading("GENESIS OLYMPIAD");
  content.append(make("p","Founder-published six-question competitions. Scores unlock at close; anonymous standings are optional."));
  if(!events.length)content.append(make("p","No published events. Founders can publish through Discord."));
  for(const e of events){
   const x=card(e.title,"Closes "+new Date(e.closes*1000).toLocaleString()+(e.cancelled?" · cancelled":""));
   if(e.joined||(!e.cancelled&&Date.now()<e.closes*1000))x.append(action("Open "+e.code,async()=>showEvent(await api("world-event-open",{code:e.code}))));
   content.append(x);
  }
  content.append(action("Civilization",civilization));
 }
 async function showEvent(r){
  heading(r.title);content.append(make("p",r.stage+"/"+r.total+" submitted · "+r.alias,"eyebrow"));
  if(r.cancelled)content.append(make("p","Event cancelled."));
  else if(r.closed){
   content.append(make("h3","Olympiad results"),make("p",r.score+"/"+r.total+" correct","verdict"));
   for(const x of r.debrief)content.append(card(x.topic,x.prompt+" · Your answer: "+x.your_answer+" · Correct: "+x.correct+" · "+x.explanation,"lineage"));
   content.append(action("Anonymous standings",async()=>{
    const d=await api("world-event-results",{code:r.code});heading("Anonymous standings");
    for(const x of d.standings)content.append(make("p","#"+x.rank+" · "+x.alias+" · "+x.score+"/"+d.total));
    if(!d.standings.length)content.append(make("p","No opted-in completed entries."));
    content.append(make("p",d.qualification,"fine"),action("Return to event",async()=>showEvent(await api("world-event-open",{code:r.code}))));
   }));
  }else if(r.complete)content.append(make("p","All answers locked. Scores available after event close."));
  else{
   content.append(make("h3",r.topic),make("p",r.prompt,"brief"));
   r.choices.forEach((c,n)=>content.append(action(c,async()=>showEvent(await api("world-event-answer",{code:r.code,stage:r.stage,choice:n})))));
  }
  if(!r.cancelled)content.append(action(r.visible?"Hide my alias":"Share anonymous alias",async()=>showEvent(await api("world-event-visibility",{code:r.code,visible:!r.visible}))));
  content.append(action("Refresh event",async()=>showEvent(await api("world-event-open",{code:r.code}))),action("Olympiad hub",olympiad));
 }
 async function archive(){
  const r=await api("world-archive");heading("INFINITE ARCHIVE");
  content.append(make("p","Playable challenges authored by members and independently approved by two founders. Create new challenges in Discord using /expedition world create."));
  for(const x of r.published)content.append(action("Play "+x.title,async()=>showChallenge(await api("world-challenge",{id:x.id}))));
  if(!r.published.length)content.append(make("p","No reviewed challenges published yet."));
  content.append(make("h3","Your creations"));
  for(const x of r.mine)content.append(make("p",x.title+" · "+x.state));
  content.append(action("Collective discovery",discovery),action("Civilization",civilization));
 }
 async function showChallenge(r){
  heading(r.title);content.append(make("p",r.prompt,"brief"));
  if(r.complete)content.append(make("p",r.correct?"Supported answer":"Learning opportunity","verdict"),make("p",r.explanation));
  else r.choices.forEach((c,n)=>content.append(action(c,async()=>showChallenge(await api("world-challenge-answer",{id:r.id,answer:n})))));
  content.append(action("Infinite Archive",archive));
 }
 async function discovery(){
  const r=await api("world-discovery");heading("COLLECTIVE DISCOVERY");
  for(const [k,v] of [["Qualified findings",r.qualified_findings],["Released lessons",r.released_lessons],["Published creators",r.published_creators],["Distinct external players",r.distinct_external_players]])content.append(make("p",k+" · "+v));
  for(const x of r.discoveries)content.append(card(x.title,x.unlocked?"Unlocked":"Awaiting evidence","city-district"+(x.unlocked?" unlocked":"")));
  content.append(make("p",r.qualification,"fine"),action("Infinite Archive",archive),action("Civilization",civilization));
 }
 return {civilization,tribunal,olympiad,archive,discovery};
}
