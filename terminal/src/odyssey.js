// Server-owned campaign and distributed arithmetic, no local scoring.
export function odysseyExperiences({api,content,heading,make,action,run,stopLive,destinations}){
 function card(title,body,klass="expedition-card"){
  const x=make("article",undefined,klass);x.append(make("h3",title),make("p",body));return x;
 }
 function numericForm(format,onAnswer){
  const form=make("form"),label=make("label","Numeric answer"),input=make("input");
  input.type="text";input.maxLength=32;input.required=true;input.autocomplete="off";
  input.placeholder=format==="fraction"?"1/2":"42";input.setAttribute("aria-label","Numeric answer");
  label.append(input);
  const submit=make("button","Lock numeric answer","primary");submit.type="submit";
  form.append(label,submit);
  form.addEventListener("submit",e=>{e.preventDefault();run(()=>onAnswer(input.value.trim()))});
  return form;
 }
 async function campaign(){
  stopLive();const r=await api("odyssey-hub");heading("ODYSSEY");
  content.append(make("p","THE LOST ARCHIVE // SIX CHECKPOINTS","eyebrow"),
   make("p","Recover evidence from your previous adventures and open the generated Reasoning Lab."),
   make("p",r.claimed+"/6 checkpoints recovered","verdict"));
  const track=make("div",undefined,"odyssey-track");
  for(const [i,x] of r.chapters.entries()){
   const node=card(x.title,x.description,"odyssey-node"+(x.claimed?" recovered":""));
   node.prepend(make("small","CHECKPOINT "+String(i+1).padStart(2,"0")));
   node.append(make("p",x.claimed?"Recovered":x.ready?"Ready to recover":"Unresolved","verdict"));
   if(x.ready&&!x.claimed)node.append(action("Recover "+x.id,async()=>{await api("odyssey-claim",{chapter:x.id});await campaign()}));
   else if(!x.claimed&&destinations[x.source])node.append(action("Explore "+x.id,destinations[x.source]));
   track.append(node);
  }
  content.append(track);
  if(r.lab_ready)content.append(action("Open Reasoning Lab",lab));
  if(r.seal)content.append(make("span","Archive Voyager","expedition-seal"),action("Enter Signal Relay",relay));
 }
 async function lab(){
  const r=await api("odyssey-hub");heading("ODYSSEY // REASONING LAB");
  content.append(make("p",r.puzzles.filter(x=>x.complete).length+"/6 locks evaluated","verdict"));
  if(!r.lab_ready){content.append(make("p","Recover all six campaign checkpoints first."),action("ODYSSEY hub",campaign));return}
  for(const x of r.puzzles){
   const node=card(x.id.toUpperCase(),x.complete?"Evaluated":x.started?"In progress":"Sealed");
   node.append(action("Open lock "+x.id,async()=>showPuzzle(await api("odyssey-open",{kind:x.id}))));content.append(node);
  }
  if(r.seal)content.append(make("span","Archive Voyager","expedition-seal"),action("Enter Signal Relay",relay));
  content.append(action("Recovery Lab",recovery),action("ODYSSEY hub",campaign));
 }
 async function showPuzzle(r){
  heading(r.title);content.append(make("p",r.prompt,"brief"));
  if(r.complete){
   content.append(make("p",r.correct?"Supported answer":"Learning opportunity","verdict"),make("p","Submitted: "+r.submitted+" · Solution: "+r.solution),make("p",r.explanation));
  }else{
   content.append(make("p","Answer format: "+r.format+". Equivalent reduced fractions are accepted. Your first valid answer locks.","fine"),
    numericForm(r.format,async answer=>showPuzzle(await api("odyssey-answer",{kind:r.kind,answer}))));
  }
  content.append(action("Reasoning Lab",lab),action("ODYSSEY hub",campaign));
 }
 async function recovery(){
  const r=await api("recovery-hub");heading("ANTIBODY // RECOVERY LAB");
  content.append(make("p",r.recovered+"/"+r.cases.length+" missed concepts recovered","verdict"),
   make("p","Revisit a missed concept with a different problem. Your original answer stays intact."));
  for(const x of r.cases){
   const node=card(x.title,x.recovered?"Recovered":x.complete?"Evaluated; further study recommended":"Ready for a new variant");
   node.append(action("Review "+x.kind,async()=>showRecovery(await api("recovery-open",{kind:x.kind}))));content.append(node);
  }
  if(!r.cases.length)content.append(make("p","No missed completed locks to revisit."));
  content.append(make("p",r.qualification,"fine"),action("Reasoning Lab",lab));
 }
 async function showRecovery(r){
  heading("ANTIBODY // "+r.title);content.append(make("p",r.prompt,"brief"));
  if(r.complete)content.append(make("p",r.correct?"Supported recovery":"Learning opportunity","verdict"),make("p","Solution: "+r.solution),make("p",r.explanation));
  else content.append(numericForm(r.format,async answer=>showRecovery(await api("recovery-answer",{kind:r.kind,answer}))));
  content.append(action("Recovery Lab",recovery));
 }
 async function relay(){
  stopLive();const r=await api("relay-hub");heading("SIGNAL RELAY");
  content.append(make("p","Two graduates. Three distributed locks. Both investigators must share their private fragments."));
  if(!r.eligible){content.append(make("p","Complete ODYSSEY to enter the relay."),action("ODYSSEY hub",campaign));return}
  content.append(action("Create signal relay",async()=>showRelay(await api("relay-create"))));
  for(const x of r.rooms)content.append(action("Join relay "+x.code,async()=>showRelay(await api("relay-join",{code:x.code}))));
  for(const x of r.mine)content.append(action("Open relay "+x.code+" · "+x.state,async()=>showRelay(await api("relay-status",{code:x.code}))));
  if(r.seal)content.append(make("span","Relay Architect","expedition-seal"));
  content.append(action("ODYSSEY hub",campaign));
 }
 async function showRelay(r){
  heading("SIGNAL RELAY // "+r.state.toUpperCase());
  content.append(make("p","Crew code: "+r.code+" · "+r.participants+"/2 investigators","eyebrow"),make("p",r.role,"expedition-role"));
  if(r.history.length){
   const h=r.history.at(-1);content.append(card("LAST TRANSMISSION",h.explanation+" Solution: "+h.solution,"lineage"));
  }
  if(r.expired||r.state==="closed")content.append(make("p","Relay closed. No participation penalty."));
  else if(r.state==="complete")content.append(make("h3","Signal restored"),make("p",r.supported+"/3 jointly supported rounds","verdict"),make("span","Relay Architect","expedition-seal"));
  else if(r.state==="lobby")content.append(make("p","Invite another Odyssey graduate using the crew code."));
  else{
   content.append(make("h3",r.title),make("p",r.prompt),make("p","ROUND "+(r.stage+1)+"/3","eyebrow"));
   content.append(card("EYES ONLY",r.private_clue,"expedition-secret"));
   content.append(make("h3","Shared evidence"));
   for(const x of r.shared)content.append(card(x.role,x.clue,"lineage relay-fragment"));
   if(!r.shared.length)content.append(make("p","No shared fragments."));
   content.append(make("p",r.locked+"/2 answers locked","verdict"));
   if(!r.revealed)content.append(action("Share fragment",async()=>showRelay(await api("relay-reveal",{code:r.code,stage:r.stage}))));
   if(r.ready&&!r.answered)content.append(numericForm(r.format,async answer=>showRelay(await api("relay-answer",{code:r.code,stage:r.stage,answer}))));
   else if(r.answered)content.append(make("p","Answer locked. Refresh after your partner submits."));
  }
  content.append(action("Refresh relay",async()=>showRelay(await api("relay-status",{code:r.code}))),action("Relay hub",relay));
  if(!r.expired&&["active","lobby"].includes(r.state))content.append(action("Close relay",async()=>content.append(action("Confirm close relay",async()=>{await api("relay-close",{code:r.code,confirm:true});await relay()}))));
 }
 return {campaign,relay};
}
