// Continuous shared campus. Server owns positions; interpolation is visual only.
const COLORS={phantom:"#84dcff",aegis:"#9fe0a5",nemesis:"#ff9db2",foundry:"#e7c676"};
const KEYS={KeyW:1,ArrowUp:1,KeyS:2,ArrowDown:2,KeyA:4,ArrowLeft:4,KeyD:8,ArrowRight:8};
export function campusExperience({token,content,heading,make,action,visible}){
 let ws=null,frame=0,interval=0,timeout=0,epoch=0,clearEvents=()=>{},scene=null,seq=0,held=new Set(),touch=new Map();
 function stop(){
  epoch++;cancelAnimationFrame(frame);clearInterval(interval);clearTimeout(timeout);
  clearEvents();clearEvents=()=>{};held.clear();touch.clear();scene=null;
  if(ws){const old=ws;ws=null;old.close(1000,'leave')}
 }
 function mask(){return [...held].map(k=>KEYS[k]).concat([...touch.values()]).reduce((a,b)=>a|b,0)}
 function send(){
  if(ws?.readyState===WebSocket.OPEN&&scene&&visible()&&ws.bufferedAmount<2048){
   ws.send(JSON.stringify({seq:seq++,mask:mask()}));
  }
 }
 function lobby(){
  stop();heading("GENESIS LIVE PRIME");
  content.append(make("p","Walk freely with up to three other real members in a private continuous world. Coordinate both relay pads for two simulation seconds to illuminate the station. Temporary position and your saved suit are visible to the crew."));
  const code=make("input");code.maxLength=16;code.autocomplete="off";code.setAttribute("aria-label","Campus crew code");
  const consent=make("input");consent.type="checkbox";consent.id="campus-consent";
  const label=make("label"," I consent to shared campus presence.");label.prepend(consent);
  content.append(label,action("Create live campus",async()=>{if(!consent.checked)throw Error("Consent required.");connect(null)}),
   code,action("Join live campus",async()=>{if(!consent.checked)throw Error("Consent required.");connect(code.value.trim())}),
   make("p","Rooms are ephemeral. Interrupted connections may resume the same position within 20 seconds using the same linked session. Intentional departure releases your slot. Only the two actual relay occupants can earn a durable Convergence milestone; no chat or persistent motion history.","fine"));
 }
 function connect(code,resume=false){
  stop();if(!visible()||!token())return;
  heading("GENESIS LIVE PRIME");content.append(make("p","Connecting to the shared world…"),action("Cancel connection",async()=>lobby()));
  const id=epoch,url=new URL("./campus",location.href);url.protocol=location.protocol==="https:"?"wss:":"ws:";
  const socket=new WebSocket(url);ws=socket;seq=0;
  timeout=setTimeout(()=>{if(id===epoch){stop();heading("Campus unavailable");content.append(action("Return to campus lobby",async()=>lobby()))}},8000);
  socket.onopen=()=>{if(id===epoch)socket.send(JSON.stringify({token:token(),code,consent:true,resume}))};
  socket.onmessage=event=>{
   if(id!==epoch||!visible())return;
   let r;try{r=JSON.parse(event.data)}catch{return}
   if(r.type==="welcome"){clearTimeout(timeout);scene={world:r,latest:r,previous:r,received:performance.now()};build();interval=setInterval(send,100)}
   else if(r.type==="snapshot"&&scene&&r.tick>=scene.latest.tick){
    scene.previous=scene.latest;scene.latest=r;scene.received=performance.now();sync();
   }
  };
  socket.onclose=event=>{if(id===epoch){const prior=scene?.world.code||code;stop();if(visible()){heading("Campus disconnected");content.append(make("p","If the connection was interrupted, your reserved slot can be recovered for up to 20 seconds using this session."));
   if(prior&&(event.code===1001||event.code===1006))content.append(action("Resume interrupted campus",async()=>connect(prior,true)));
   content.append(action("Return to campus lobby",async()=>lobby()))}}};
 }
 let canvas,ctx,status,crew,civic,raid;
 const landmarks={citadel:[170,72],observatory:[480,75],foundry:[790,75],athenaeum:[170,565],rift:[480,565],convergence:[790,565]};
 function sync(){
  if(!scene)return;
  const r=scene.latest,p=r.players.find(p=>p.slot===r.you);
  canvas.dataset.players=String(r.players.length);canvas.dataset.x=String(p.x);canvas.dataset.y=String(p.y);canvas.dataset.tick=String(r.tick);
  civic.textContent="Metropolis: "+(r.districts||[]).filter(d=>d.unlocked).length+"/6 constructed · live aggregate";
  const e=r.eclipse;
  raid.hidden=!e;
  if(e){
   const hp=e.health?.[r.you]??3;
   raid.textContent=e.state==="victory"?"ECLIPSE DEFEATED // all three seals broken":e.state==="dormant"?"CLASSIFIED ENCOUNTER DISCOVERED // occupy the two violet pylons":"ECLIPSE · "+e.name+" · "+Math.round(e.charge/e.target*100)+"% integrity breach · "+hp+"/3 shields"+(hp===0?" · Crew revive needed":e.warning.length?" · MOVE OUT OF RED ZONES":"");
  }
  status.textContent=r.players.length+"/4 real participants · "+(r.complete?(r.recorded?"RELAY SYNCHRONIZED · evidence recorded":"RELAY SYNCHRONIZED · evidence pending"):"Relay "+Math.round(r.progress/40*100)+"%");
 }
 function build(){
  heading("GENESIS LIVE PRIME // THE CONVERGENCE");
  crew=make("strong",scene.world.code);crew.id="campus-code";status=make("p",undefined,"verdict");status.id="campus-status";civic=make("p",undefined,"fine");
  canvas=make("canvas");canvas.id="campus-canvas";canvas.width=960;canvas.height=640;canvas.tabIndex=0;canvas.setAttribute("aria-label","Shared continuous campus. Hold WASD or arrows to move.");
  ctx=canvas.getContext("2d");raid=make("p",undefined,"verdict");raid.id="campus-eclipse";raid.setAttribute("aria-live","polite");raid.hidden=true;content.append(make("p","Private crew code"),crew,status,civic,raid,canvas);
  const controls=make("div",undefined,"live-controls");
  const handlers=[];const on=(target,event,fn)=>{target.addEventListener(event,fn);handlers.push(()=>target.removeEventListener(event,fn))};
  for(const [bit,label] of [[1,"Campus up"],[4,"Campus left"],[2,"Campus down"],[8,"Campus right"]]){
   const b=make("button",label);b.type="button";b.setAttribute("aria-pressed","false");
   on(b,"pointerdown",e=>{e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,bit);b.setAttribute("aria-pressed","true")});
   for(const ev of ["pointerup","pointercancel","lostpointercapture"])on(b,ev,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(bit)))});
   on(b,"keydown",e=>{if(e.code==="Space"||e.code==="Enter"){e.preventDefault();touch.set(label,bit);b.setAttribute("aria-pressed","true")}});
   on(b,"keyup",e=>{if(e.code==="Space"||e.code==="Enter"){touch.delete(label);b.setAttribute("aria-pressed","false")}});
   on(b,"blur",()=>{touch.delete(label);b.setAttribute("aria-pressed","false")});controls.append(b);
  }
  on(canvas,"keydown",e=>{if(KEYS[e.code]){e.preventDefault();held.add(e.code)}});
  on(canvas,"pointerdown",()=>canvas.focus({preventScroll:true}));on(canvas,"blur",()=>held.clear());
  on(window,"keyup",e=>held.delete(e.code));on(window,"blur",()=>{held.clear();touch.clear()});
  on(document,"visibilitychange",()=>{if(document.hidden){stop();heading("Campus paused");content.append(action("Return to campus lobby",async()=>lobby()))}});
  clearEvents=()=>handlers.forEach(f=>f());
  content.append(controls,make("p","Cyan ring = your avatar. Walk to separate gold relay pads with a partner. Both must stay on the pads to synchronize. Explore the violet pylons that appear afterwards: stand on separate pylons to channel, dodge red circles, and approach a downed teammate to revive them.","fine"),action("Leave live campus",async()=>lobby()));
  sync();canvas.focus({preventScroll:true});draw();
 }
 function draw(){
  if(!scene||!visible()){stop();return}
  const {world,latest,previous,received}=scene,dpr=Math.min(2,devicePixelRatio||1),W=world.width,H=world.height;
  if(canvas.width!==W*dpr||canvas.height!==H*dpr){canvas.width=W*dpr;canvas.height=H*dpr}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.fillStyle="#0b1520";ctx.fillRect(0,0,W,H);
  for(let x=0;x<W;x+=40)for(let y=0;y<H;y+=40){ctx.strokeStyle="#344d5e55";ctx.strokeRect(x+.5,y+.5,39,39)}
  for(const [x,y,w,h] of world.walls){ctx.fillStyle="#2c4353";ctx.fillRect(x,y,w,h);ctx.strokeStyle="#6c8795";ctx.strokeRect(x+3,y+3,w-6,h-6)}
  for(const d of latest.districts||[]){
   const location=landmarks[d.id];if(!location)continue;
   const [x,y]=location,c=d.unlocked?"#e7c676":"#6b7c89";
   ctx.fillStyle=d.unlocked?"#49391e":"#16232f";ctx.fillRect(x-68,y-22,136,44);
   ctx.strokeStyle=c;ctx.lineWidth=2;ctx.strokeRect(x-68,y-22,136,44);
   ctx.fillStyle=c;ctx.font="bold 10px system-ui";ctx.textAlign="center";ctx.fillText(d.title,x,y-3);
   ctx.font="10px system-ui";ctx.fillText(d.unlocked?"CONSTRUCTED":d.support+"/"+d.threshold+" SUPPORTERS",x,y+12);
  }
  for(const [x,y] of world.pads){
   const c=latest.complete?"#94e7ba":"#e7c676",g=ctx.createRadialGradient(x,y,0,x,y,65);g.addColorStop(0,c+"66");g.addColorStop(1,"transparent");
   ctx.fillStyle=g;ctx.fillRect(x-65,y-65,130,130);ctx.strokeStyle=c;ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,27,0,Math.PI*2);ctx.stroke();ctx.beginPath();ctx.arc(x,y,35,-Math.PI/2,-Math.PI/2+Math.PI*2*latest.progress/40);ctx.stroke();
  }
  const e=latest.eclipse;
  if(e){
   const cx=480,cy=320,won=e.state==="victory",tone=won?"#9fffd2":"#c89bff",pulse=.6+.4*Math.sin(performance.now()/380);
   ctx.save();ctx.translate(cx,cy);
   const aura=ctx.createRadialGradient(0,0,10,0,0,145);aura.addColorStop(0,tone+"77");aura.addColorStop(1,"#00000000");ctx.fillStyle=aura;ctx.fillRect(-145,-145,290,290);
   ctx.shadowColor=tone;ctx.shadowBlur=18;ctx.strokeStyle=tone;ctx.lineWidth=3;
   for(let j=0;j<3;j++){ctx.save();ctx.rotate((j%2?1:-1)*performance.now()/2900+j);ctx.beginPath();ctx.arc(0,0,39+j*15,0,Math.PI*1.5);ctx.stroke();ctx.restore()}
   ctx.beginPath();for(let i=0;i<6;i++){const a=i*Math.PI/3-Math.PI/2,x=Math.cos(a)*27,y=Math.sin(a)*27; i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.closePath();ctx.fillStyle=won?"#b2ffe3":"#3d2165";ctx.fill();ctx.stroke();ctx.restore();
   ctx.textAlign="center";ctx.fillStyle=tone;ctx.font="bold 15px system-ui";ctx.fillText(won?"ECLIPSE // LIBERATED":"ECLIPSE // "+e.name.toUpperCase(),cx,cy-88);
   ctx.fillStyle="#090914";ctx.fillRect(cx-86,cy-75,172,8);ctx.fillStyle=tone;ctx.fillRect(cx-86,cy-75,172*(won?1:e.charge/e.target),8);
   if(!won){
    for(const [x,y] of e.nodes){
     const glow=ctx.createRadialGradient(x,y,4,x,y,65);glow.addColorStop(0,"#cf99ff88");glow.addColorStop(1,"#00000000");ctx.fillStyle=glow;ctx.fillRect(x-65,y-65,130,130);
     ctx.strokeStyle=tone;ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,e.range,0,Math.PI*2);ctx.stroke();ctx.beginPath();ctx.arc(x,y,e.range+8,-Math.PI/2,-Math.PI/2+Math.PI*2*e.charge/e.target);ctx.stroke();
     if(e.state==="active"){ctx.strokeStyle="rgba(204,155,255,"+(.2+.25*pulse)+")";ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(cx,cy);ctx.stroke()}
    }
    for(const [x,y] of e.warning){
     ctx.fillStyle="rgba(255,57,84,.23)";ctx.strokeStyle="#ff5874";ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,e.blast,0,Math.PI*2);ctx.fill();ctx.stroke();
     ctx.beginPath();ctx.arc(x,y,e.blast*.75,-Math.PI/2,-Math.PI/2+Math.PI*2*Math.min(1,e.warning_ticks/16));ctx.stroke();
     ctx.fillStyle="#ffd9df";ctx.font="bold 11px system-ui";ctx.fillText("DODGE",x,y+4);
    }
   }
  }
  const f=Math.max(0,Math.min(1,(performance.now()-received)/100));
  for(const p of latest.players){
   const q=previous.players.find(v=>v.slot===p.slot)||p,x=q.x+(p.x-q.x)*f,y=q.y+(p.y-q.y)*f,c=COLORS[p.suit]||COLORS.phantom;
   ctx.fillStyle="#283f51";ctx.strokeStyle=c;ctx.lineWidth=2;ctx.beginPath();ctx.roundRect(x-11,y-14,22,28,5);ctx.fill();ctx.stroke();
   ctx.fillStyle=c;ctx.fillRect(x-7,y-9,14,4);ctx.strokeStyle=p.slot===latest.you?"#a6eeff":"#c0b1df";ctx.beginPath();ctx.arc(x,y,20,0,Math.PI*2);ctx.stroke();
   if(e&&! (e.state==="victory")){
    const hp=e.health?.[p.slot]??3;
    for(let i=0;i<3;i++){ctx.fillStyle=i<hp?"#a8f5df":"#50273b";ctx.fillRect(x-13+i*10,y+25,8,3)}
    if(hp===0){ctx.fillStyle="#ffd6dd";ctx.font="bold 10px system-ui";ctx.textAlign="center";ctx.fillText("REVIVE",x,y+42)}
   }
   ctx.fillStyle="#dce8ee";ctx.font="bold 11px system-ui";ctx.textAlign="center";ctx.fillText(p.slot===latest.you?"YOU":"CREW "+(p.slot+1),x,y-25);
  }
  frame=requestAnimationFrame(draw);
 }
 return {hub:lobby,stop};
}

