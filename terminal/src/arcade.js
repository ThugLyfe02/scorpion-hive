// AFTER DARK: server-authoritative visual boards. No local score or secret.
export function arcadeExperience({api,content,heading,make,action,run,stopLive}){
 function card(title,body){
  const node=make("article",undefined,"arcade-card");
  node.append(make("h3",title),make("p",body));return node;
 }
 async function hub(){
  stopLive();const r=await api("arcade-hub");heading("AFTER DARK");
  content.append(make("p","THE SCORPION ARCADE","eyebrow"),make("p","Four playable systems. New layouts every run, personal records, permanent seals. No referrals required."));
  for(const g of r.games){
   const node=card(g.title,g.description);
   node.append(make("p","Wins: "+g.wins+" · Best ("+g.best_label+"): "+(g.best??"—"),"fine"));
   if(g.seal)node.append(make("span",g.seal,"expedition-seal"));
   node.append(action((g.active?"Resume ":"Play ")+g.title,async()=>show(await api("arcade-start",{game:g.id}))));
   content.append(node);
  }
  if(r.master)content.append(make("span","AFTER DARK // Grand Architect","expedition-seal"));
  content.append(make("p","No cash value, no countdowns, no repeat XP. Leave and resume at any time.","fine"));
 }
 async function show(r){
  heading(r.title);content.append(make("p",r.instructions),make("p",r.moves+"/"+r.limit+" moves","verdict"));
  const active=r.state==="active";
  const move=async value=>show(await api("arcade-move",{run:r.id,revision:r.revision,move:value}));
  if(r.game==="circuit-v1"){
   const grid=make("div",undefined,"arcade-reactor");
   grid.setAttribute("role","group");grid.setAttribute("aria-label","Reactor nodes");
   r.cells.forEach((lit,n)=>{
    const node=action(String(n+1),()=>move(n));node.classList.add("reactor-node");
    if(lit)node.classList.add("lit");
    node.disabled=!active;node.setAttribute("aria-label","Node "+(n+1)+(lit?" on":" off"));
    node.setAttribute("aria-pressed",String(lit));grid.append(node);
   });
   content.append(grid,make("p","Gold nodes are energized. Press any node to invert itself and adjacent nodes.","fine"));
  }else if(r.game==="maze-v1"){
   const grid=make("div",undefined,"arcade-maze");grid.setAttribute("role","group");grid.setAttribute("aria-label","Archive map");
   for(let n=0;n<25;n++){
    const isWall=r.walls.includes(n),isCore=r.cores.includes(n)&&!r.collected.includes(n),isPlayer=n===r.pos;
    const label=isPlayer?"You":isWall?"Wall":isCore?"Signal core":n===24?"Exit":"Open";
    const tile=make("span",isPlayer?"◆":isWall?"■":isCore?"✦":n===24?"⇥":"·","maze-tile");
    tile.classList.add(isPlayer?"player":isWall?"wall":isCore?"core":n===24?"exit":"open");
    tile.setAttribute("aria-label","Row "+(Math.floor(n/5)+1)+", column "+(n%5+1)+": "+label);grid.append(tile);
   }
   content.append(grid,make("p",r.collected.length+"/2 cores recovered","verdict"));
   if(active){
    const controls=make("div",undefined,"arcade-directions");
    for(const [d,label] of [["N","↑ North"],["W","← West"],["S","↓ South"],["E","→ East"]]){
     const b=action(label,()=>move(d));b.disabled=!r.directions.includes(d);controls.append(b);
    }
    content.append(controls);
   }
  }else if(r.game==="orbit-v1"){
   content.append(make("p","Shield charges: "+r.shield+" · Signal fragments: "+r.fragments,"verdict"));
   const field=make("div",undefined,"orbit-field");
   for(const [i,w] of r.forecast.entries()){
    const row=make("div",undefined,"orbit-lanes");
    for(let n=0;n<3;n++){
     const hazard=w.hazards.includes(n),fragment=w.fragment===n;
     const cell=make("span",hazard?"✕":fragment?"✦":"·","orbit-cell "+(hazard?"hazard":fragment?"fragment":"safe"));
     cell.setAttribute("aria-label",(i===0?"Incoming":"Next")+" lane "+(n+1)+": "+(hazard?"Hazard":fragment?"Fragment":"Clear"));row.append(cell);
    }
    field.append(make("p",i===0?"INCOMING WAVE":"NEXT WAVE","eyebrow"),row);
   }
   const ship=make("div",undefined,"orbit-lanes");
   for(let n=0;n<3;n++){const c=make("span",r.lane===n?"◆":"·","orbit-cell "+(r.lane===n?"ship":"safe"));c.setAttribute("aria-label","Lane "+(n+1)+(r.lane===n?": Your ship":""));ship.append(c)}
   field.append(make("p","YOUR SHIP","eyebrow"),ship);content.append(field);
   if(active){
    const controls=make("div",undefined,"arcade-directions");
    for(const [d,label,enabled] of [["L","← Left",r.lane>0],["H","Hold",true],["R","Right →",r.lane<2],["S","Shield",r.shield>0]]){
     const b=action(label,()=>move(d));b.disabled=!enabled;controls.append(b);
    }
    content.append(controls,make("p","Shield holds your lane and spends one charge. Dodge incoming hazards. The next wave is a planning preview.","fine"));
   }
  }else{
   const log=make("div",undefined,"arcade-code-log");
   for(const h of r.history){
    const row=make("div",undefined,"arcade-code-row");
    row.append(make("strong",h.guess),make("span",h.exact+" exact · "+h.misplaced+" misplaced"));
    log.append(row);
   }
   content.append(log);
   if(active){
    const form=make("form"),label=make("label","Four distinct digits"),field=make("input");
    field.type="text";field.inputMode="numeric";field.maxLength=4;field.minLength=4;field.required=true;
    field.pattern="[0-9]{4}";field.autocomplete="off";field.setAttribute("aria-label","Cipher guess");label.append(field);
    const submit=make("button","Submit guess","primary");submit.type="submit";form.append(label,submit);
    form.addEventListener("submit",e=>{e.preventDefault();run(async()=>{
     if(!/^[0-9]{4}$/.test(field.value)||new Set(field.value).size!==4)throw Error("Use four distinct digits.");
     await move(field.value);
    })});content.append(form);
   }else if(r.solution)content.append(make("p","Solution: "+r.solution,"verdict"));
  }
  if(r.state==="won")content.append(make("h3","VICTORY"),make("p","Your personal record and game seal are saved."));
  if(r.state==="lost")content.append(make("h3","SIGNAL LOST"),make("p","A new run is available. No penalty."));
  if(r.state==="abandoned")content.append(make("p","Run closed. Your achievements remain."));
  if(active){
   content.append(action("Close run",async()=>content.append(action("Confirm close run",async()=>show(await api("arcade-abandon",{run:r.id,revision:r.revision,confirm:true}))))));
   content.append(action("Refresh board",async()=>show(await api("arcade-status",{run:r.id}))));
  }else content.append(action("New run",async()=>show(await api("arcade-start",{game:r.game}))));
  content.append(action("Arcade hub",hub));
 }
 return hub;
}
