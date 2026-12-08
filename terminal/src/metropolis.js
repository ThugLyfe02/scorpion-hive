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
   grid.append(card);
  }
  content.append(grid,make("h3","LEGACY // YOUR CONTRIBUTION PATHS"));
  for(const p of r.paths){
   const card=make("article",undefined,"lineage");card.append(make("h4",p.title),make("p",p.earned+"/"+p.total+" evidence milestones","verdict"));
   for(const m of p.milestones)card.append(make("p",(m.complete?"◆ ":"◇ ")+m.id));content.append(card);
  }
  content.append(make("p",r.qualification+" Districts may relock if supporting evidence is withdrawn. No core experience requires district construction.","fine"));
 }
 return hub;
}
