// The city is a view of canonical account accomplishments, never a local score.
const DEST={arcade:"arcade",tribunal:"civilization",creator:"foundry",odyssey:"odyssey",vault:"vault",convergence:"campus"};
const SYMBOLS={citadel:"◇",observatory:"◎",foundry:"⬡",athenaeum:"✦",rift:"◈",convergence:"⊕"};
export function metropolisExperience({api,content,heading,make,action,navigate}){
 async function hub(){
  const r=await api("metropolis");heading("GENESIS INFINITY // METROPOLIS");
  content.append(make("p","Build the institution together. Each district needs two distinct, voluntary contributions backed by completed experiences."),
   make("p",r.unlocked+"/6 districts constructed","verdict"));
  const grid=make("div",undefined,"metropolis-grid");
  for(const d of r.districts){
   const card=make("article",undefined,"metropolis-district"+(d.unlocked?" online":""));
   const symbol=make("span",SYMBOLS[d.id],"metropolis-symbol");symbol.setAttribute("aria-hidden","true");
   const meter=make("progress");meter.max=d.threshold;meter.value=Math.min(d.support,d.threshold);meter.setAttribute("aria-label",d.title+" support");
   card.append(symbol,make("h4",d.title),make("p",d.description),meter,
    make("p",d.support+"/"+d.threshold+" distinct supporters · "+(d.unlocked?"Constructed":"Under construction"),"fine"));
   if(d.eligible&&!d.contributed)card.append(action("Contribute "+d.id,async()=>{await api("metropolis-support",{district:d.id});await hub()}));
   if(d.contributed)card.append(action("Withdraw "+d.id,async()=>{card.append(action("Confirm withdrawal",async()=>{await api("metropolis-withdraw",{district:d.id,confirm:true});await hub()}))}));
   card.append(action("Explore "+d.id,async()=>navigate(DEST[d.source])));
   if(d.unlocked||d.chapter_complete)card.append(action((d.chapter_complete?"Revisit ":"Enter chapter ")+d.chapter_title,async()=>showChapter(await api("genesis-chapter",{chapter:d.id}))));
   else card.append(make("p","Chapter sealed: "+d.chapter_title,"fine"));
   grid.append(card);
  }
  content.append(grid,make("p",r.chapters_completed+"/6 civic chapters completed","verdict"),make("h3","LEGACY // YOUR CONTRIBUTION PATHS"));
  for(const p of r.paths){
   const card=make("article",undefined,"lineage");card.append(make("h4",p.title),make("p",p.earned+"/"+p.total+" evidence milestones","verdict"));
   for(const m of p.milestones)card.append(make("p",(m.complete?"◆ ":"◇ ")+m.id));content.append(card);
  }
  content.append(make("p",r.qualification+" Districts may relock if supporting evidence is withdrawn. No core experience requires district construction.","fine"));
 }
 async function showChapter(r){
  heading("GENESIS CHRONICLES // "+r.title);
  content.append(make("p","DISTRICT TRANSMISSION "+r.stage+"/"+r.total,"eyebrow"));
  const scene=make("article",undefined,"genesis-transmission");
  scene.append(make("span","⬡","metropolis-symbol"),make("h3",r.title));
  if(r.complete){
   scene.append(make("p",r.correct+"/"+r.total+" supported decisions","verdict"));
   for(const q of r.review)scene.append(make("h4",q.prompt),make("p","Selected: "+q.chosen+" · Supported: "+q.supported),make("p",q.explanation));
   scene.append(make("p","Receipt "+r.digest.slice(0,16)+"…","fine"));
  }else if(!r.unlocked)scene.append(make("p","Current evidence no longer supports district access. Prior decisions remain recorded."));
  else{
   scene.append(make("p",r.prompt,"brief"));
   r.choices.forEach((c,n)=>scene.append(action(c,async()=>showChapter(await api("genesis-answer",{chapter:r.id,stage:r.stage,choice:n})))));
  }
  content.append(scene,action("Return to Metropolis",hub));
 }
 return hub;
}
