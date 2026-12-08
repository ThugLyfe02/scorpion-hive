import {createSwarm,swarmStep,upgrade,W,H,STEP,MAX_WAVES} from "./swarm-engine.mjs";
export function initSwarm(){
 const el=id=>document.getElementById(id),panel=el("panel-swarm"),canvas=el("swarm-canvas"),ctx=canvas.getContext("2d");
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",KeyF:"attack",Space:"attack"};
 const held=new Set(),touch=new Map();let g=createSwarm(),running=false,frame=0,last=0,acc=0,auto=false,previous="";
 function input(){return {...Object.fromEntries([...held].map(k=>keys[k]).concat([...touch.values()]).map(k=>[k,true])),...auto&&{attack:true}}}
 function sync(){
  canvas.dataset.x=g.x.toFixed(2);canvas.dataset.y=g.y.toFixed(2);canvas.dataset.ticks=String(g.ticks);
  const key=[g.wave,g.hp,g.maxHp,g.kills,Boolean(g.charge),running,g.status,g.tier,g.mode].join(":");if(previous===key)return;previous=key;
  el("swarm-wave").textContent=g.wave+"/"+MAX_WAVES;el("swarm-hp").textContent=g.hp+"/"+g.maxHp;el("swarm-kills").textContent=String(g.kills);el("swarm-pulse").textContent=g.charge?"COOLING":"READY";
  el("swarm-pause").textContent=running?"Pause swarm":"Start / resume swarm";el("swarm-pause").disabled=g.status!=="playing";
  el("swarm-upgrades").hidden=g.status!=="upgrade";
  el("swarm-director-state").textContent=g.mode==="standard"?"STANDARD":(["RELIEF","BALANCED","INTENSE"][g.tier]);
  const h=g.history.at(-1);el("swarm-director-report").textContent=h?"Wave "+h.wave+" · damage "+h.damage+" · tier "+h.from+" → "+h.to+". Changes apply between waves.":"No adaptive decisions recorded.";
  el("swarm-status").textContent=g.status==="won"?"ALL WAVES DEFEATED":g.status==="lost"?"SIGNAL LOST — restart to retry":g.status==="upgrade"?"WAVE CLEARED — choose one upgrade":running?"Move, evade and pulse.":"Paused — start when ready.";
 }
 function ring(x,y,r,color,width=1){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}
 function glow(x,y,r,c){const a=ctx.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,c);a.addColorStop(1,"transparent");ctx.fillStyle=a;ctx.fillRect(x-r,y-r,r*2,r*2)}
 function draw(){
  const dpr=Math.min(2,devicePixelRatio||1);if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)}ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
  ctx.fillStyle="#090d18";ctx.fillRect(0,0,W,H);glow(W/2,H/2,400,"#233e5055");
  for(let x=0;x<W;x+=40)for(let y=0;y<H;y+=40){ctx.strokeStyle="#607c8d15";ctx.strokeRect(x+.5,y+.5,39,39)}
  for(const r of [80,145,210])ring(W/2,H/2,r,"#6eabb52b",2);
  ctx.strokeStyle="#7a9ca9";ctx.lineWidth=2;ctx.strokeRect(6,6,W-12,H-12);
  for(const e of g.enemies){
   const boss=e.type==="boss",color=boss?"#ff92bb":e.type==="hunter"?"#e4a07c":"#ff6f7b";
   glow(e.x,e.y,e.r*3,color+"44");ctx.save();ctx.translate(e.x,e.y);ctx.rotate(Math.atan2(g.y-e.y,g.x-e.x));
   ctx.beginPath();for(let i=0;i<8;i++){const a=i*Math.PI/4,r=e.r*(i%2?.7:1);i?ctx.lineTo(Math.cos(a)*r,Math.sin(a)*r):ctx.moveTo(Math.cos(a)*r,Math.sin(a)*r)}ctx.closePath();ctx.fillStyle="#623344";ctx.fill();ctx.strokeStyle=color;ctx.stroke();ctx.fillStyle=color;ctx.fillRect(0,-3,e.r*.6,6);ctx.restore();
   if(e.maxHp>1){ctx.fillStyle="#38252e";ctx.fillRect(e.x-e.r,e.y-e.r-9,e.r*2,4);ctx.fillStyle=color;ctx.fillRect(e.x-e.r,e.y-e.r-9,e.r*2*e.hp/e.maxHp,4)}
   if(boss){ring(e.x,e.y,e.r+9,color,2);ctx.fillStyle="#ffd1df";ctx.font="bold 10px system-ui";ctx.textAlign="center";ctx.fillText("LEVIATHAN",e.x,e.y-e.r-16)}
  }
  for(const b of g.shots){glow(b.x,b.y,13,"#ff90a755");ctx.fillStyle="#ffd0d5";ctx.fillRect(b.x-3,b.y-3,6,6)}
  for(const f of g.effects){const t=1-f.life/24;ring(f.x,f.y,Math.max(1,(f.kind==="pulse"?g.range:32)*t),f.kind==="damage"?"#ff8a9a":f.kind==="kill"?"#f0cc7b":"#94e9ff",2)}
  glow(g.x,g.y,55,"#80e7ff44");ring(g.x,g.y,15,g.invulnerable?"#fff":"#91e5ff",2);
  ctx.fillStyle="#335669";ctx.beginPath();ctx.moveTo(g.x,g.y-15);ctx.lineTo(g.x+13,g.y+10);ctx.lineTo(g.x,g.y+5);ctx.lineTo(g.x-13,g.y+10);ctx.closePath();ctx.fill();ctx.strokeStyle="#a3e9ff";ctx.stroke();
  if(!running||g.status!=="playing"){ctx.fillStyle="#080b12c9";ctx.fillRect(0,H/2-37,W,74);ctx.textAlign="center";ctx.font="bold 26px system-ui";ctx.fillStyle="#f0ce83";ctx.fillText(g.status==="upgrade"?"WAVE CLEARED":g.status==="won"?"VICTORY":g.status==="lost"?"SIGNAL LOST":"THE SWARM",W/2,H/2+8)}
 }
 function stop(){running=false;cancelAnimationFrame(frame);held.clear();touch.clear();for(const b of panel.querySelectorAll("[data-swarm]"))b.setAttribute("aria-pressed","false");last=acc=0;sync();draw()}
 function loop(t){if(!running||panel.hidden||document.hidden){stop();return}if(last)acc+=Math.min(.1,(t-last)/1000);last=t;while(acc>=STEP&&g.status==="playing"){swarmStep(g,input());acc-=STEP}if(g.status!=="playing"){stop();return}sync();draw();frame=requestAnimationFrame(loop)}
 function start(){if(running||panel.hidden||g.status!=="playing")return;running=true;last=acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 el("swarm-pause").addEventListener("click",()=>running?stop():start());el("swarm-restart").addEventListener("click",()=>{stop();g=createSwarm(el("swarm-director").value);previous="";start()});
 el("swarm-director").addEventListener("change",()=>{stop();el("swarm-status").textContent="Restart arena to apply the selected director mode."});
 el("swarm-auto").addEventListener("change",()=>auto=el("swarm-auto").checked);
 for(const b of panel.querySelectorAll("[data-upgrade]"))b.addEventListener("click",()=>{if(g.status==="upgrade"){upgrade(g,b.dataset.upgrade);start()}});
 canvas.addEventListener("keydown",e=>{if(e.code==="Escape"){e.preventDefault();stop()}else if(keys[e.code]){e.preventDefault();if(running)held.add(e.code)}});
 window.addEventListener("keyup",e=>held.delete(e.code));canvas.addEventListener("blur",()=>held.clear());canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));
 for(const b of panel.querySelectorAll("[data-swarm]")){
  b.addEventListener("pointerdown",e=>{if(!running)return;e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.swarm);b.setAttribute("aria-pressed","true")});
  for(const ev of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(ev,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(b.dataset.swarm)))});
  b.addEventListener("keydown",e=>{if(running&&(e.code==="Enter"||e.code==="Space")){e.preventDefault();touch.set(b.dataset.swarm,b.dataset.swarm);b.setAttribute("aria-pressed","true")}});
  b.addEventListener("keyup",e=>{if(e.code==="Enter"||e.code==="Space"){touch.delete(b.dataset.swarm);b.setAttribute("aria-pressed","false")}});b.addEventListener("blur",()=>{touch.delete(b.dataset.swarm);b.setAttribute("aria-pressed","false")});
 }
 window.addEventListener("blur",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
 sync();draw();return {enter(){sync();draw()},leave:stop};
}
