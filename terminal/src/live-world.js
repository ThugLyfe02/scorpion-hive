// Two real linked members, one server-owned board. No fake player or local score.
export function liveWorld({api,content,heading,make,action,run,visible}){
 let room=null,epoch=0,last=0,active=false;
 function stop(){active=false;room=null;epoch++}
 function draw(r){
  room=r;heading(r.mode==="raid"?"HIVE LIVE // LEVIATHAN RAID":"HIVE LIVE // THE TWIN GATE");
  const code=make("strong",r.code);code.id="live-crew-code";
  content.append(make("p","Private crew code — share only with your chosen partner."),code,
   make("p",r.players.length+"/2 real participants","verdict"));
  const grid=make("div",undefined,"live-grid");grid.setAttribute("role","group");grid.setAttribute("aria-label","Shared crew map");
  const at=(a,x,y)=>a[0]===x&&a[1]===y;
  for(let y=0;y<r.height;y++)for(let x=0;x<r.width;x++){
   const people=r.players.filter(p=>p.x===x&&p.y===y),me=people.some(p=>p.slot===r.you),peer=people.some(p=>p.slot!==r.you);
   const wall=r.walls.some(p=>at(p,x,y)),gate=at(r.gate,x,y),plate=r.plates.some(p=>at(p,x,y)),
     core=r.cores.some((p,i)=>!r.collected.includes(i)&&at(p,x,y)),exit=at(r.exit,x,y);
   let label=wall?"Wall":gate?r.gate_open?"Open gate":"Sealed gate":plate?"Pressure plate":core?"Signal core":exit?"Extraction":"Floor";
   const raidPad=r.raid?.ready&&r.raid.pads.some(p=>at(p,x,y));
   const tile=make("span",me&&peer?"◈":me?"◆":peer?"◇":wall?"":gate?r.gate_open?"·":"║":raidPad?"⊕":plate?"◎":core?"✦":exit?"⇥":"·","live-tile");
   tile.classList.add(me?"self":peer?"peer":wall?"wall":gate?r.gate_open?"open":"gate":raidPad?"raid-pad":plate?"plate":core?"core":exit?"exit":"floor");
   if(raidPad)label+="; phase relay pad";if(me)label+="; you";if(peer)label+="; partner";
   tile.setAttribute("aria-label","Column "+(x+1)+", row "+(y+1)+": "+label);grid.append(tile);
  }
  content.append(grid,make("p","Gate "+(r.gate_open?"OPEN":"SEALED")+" · "+r.collected.length+"/2 cores","verdict"));
  const you=r.players.find(p=>p.slot===r.you);
  content.append(make("p","Your position: "+you.x+","+you.y+" · revision "+r.revision,"fine"));
  if(r.raid){content.append(make("p","Leviathan shield: "+(r.raid.total-r.raid.phase)+"/"+r.raid.total+" · "+r.raid.locked.length+"/2 phase locks","verdict"));
   if(r.raid.ready&&r.raid.phase<r.raid.total){const pad=r.raid.pads[r.you];content.append(make("p","Your assigned relay pad: "+pad[0]+","+pad[1]+". Lock a pulse there; moving revokes your lock.","fine"));
    const pulse=action("Lock shield pulse",()=>request("live-step",{code:r.code,revision:room.revision,move:"P"}));pulse.disabled=you.x!==pad[0]||you.y!==pad[1]||r.raid.locked.includes(r.you);content.append(pulse)}
  }
  if(r.complete)content.append(make("h3","JOINT EXTRACTION COMPLETE"),make("p","Both players reached extraction. No official score or reward."));
  else if(r.players.length===1)content.append(make("p","Waiting for your partner to join. Keep this screen open."));
  else{
   const controls=make("div",undefined,"live-controls");
   for(const [d,name] of [["N","North"],["W","West"],["S","South"],["E","East"]]){
    const b=action(name,()=>request("live-step",{code:r.code,revision:room.revision,move:d}));controls.append(b);
   }
   content.append(controls,make("p","Both players stand on separate plates to open the gate; collect both cores and meet at extraction. Cyan is you; violet is your partner.","fine"));
  }
  content.append(action("Leave shared room",async()=>{
   const c=room?.code;try{if(c)await request("live-leave",{},false)}finally{stop();await hub()}
  }));
 }
 async function request(name,body,render=true){
  // Manual requests wait for the server's per-actor budget rather than
  // competing with the presence poll. No concurrent API calls from this UI.
  const ticket=epoch,delay=Math.max(0,850-(performance.now()-last));
  if(delay)await new Promise(resolve=>setTimeout(resolve,delay));
  if(ticket!==epoch||!visible())return;
  last=performance.now();const r=await api(name,body);
  if(render&&ticket===epoch&&visible()){active=true;draw(r)}
  return r;
 }
 async function hub(){
  stop();active=true;heading("HIVE LIVE");
  content.append(make("p","Play a private two-person cooperative puzzle. Your partner sees a temporary anonymous avatar and board position, not your Discord identity. Both must consent; rooms close after 30 seconds without a heartbeat from either player."));
  const label=make("label","Crew code"),field=make("input");field.maxLength=16;field.autocomplete="off";field.setAttribute("aria-label","Shared crew code");label.append(field);
  const consent=make("input");consent.type="checkbox";consent.id="live-consent";
  const agreement=make("label"," I consent to temporary shared avatar presence.");agreement.prepend(consent);
  function requireConsent(){if(!consent.checked)throw Error("Consent is required before joining a shared room.")}
  content.append(agreement,action("Create private crew",async()=>{requireConsent();await request("live-create",{consent:true,mode:"twin"})}),
   action("Create Leviathan raid",async()=>{requireConsent();await request("live-create",{consent:true,mode:"raid"})}),
   label,action("Join private crew",async()=>{requireConsent();await request("live-join",{code:field.value.trim(),consent:true})}),
   make("p","No room directory, public identities, chat, voice, scores or recruitment requirement.","fine"));
 }
 async function poll(){
  if(!active||!room||!visible()||performance.now()-last<3000)return;
  const ticket=epoch;
  try{
   last=performance.now();const r=await api("live-snapshot",{code:room.code});
   if(ticket===epoch&&visible()&&JSON.stringify(r)!==JSON.stringify(room))draw(r);
  }catch(e){
   if(ticket===epoch&&visible()){stop();heading("HIVE LIVE // Room unavailable");content.append(make("p","The room expired or the connection failed. Reopen HIVE LIVE to create or join a room."),action("Return to crew lobby",hub))}
   throw e;
  }
 }
 return {hub,poll,stop};
}
