import {createGame,step,advanceSector,snapshot,LEVELS,WIDTH,HEIGHT,TILE,STEP} from "./rift-engine.mjs";
// Local action game: render at browser refresh rate, simulate at fixed 60Hz.
export function initRift(){
 const el=id=>document.getElementById(id),panel=el("panel-rift"),canvas=el("rift-canvas"),ctx=canvas.getContext("2d");
 let W=canvas.width,H=canvas.height;
 function adapt(){const compact=window.innerWidth<=600;W=compact?480:720;H=compact?480:450;if(canvas.width!==W||canvas.height!==H){canvas.width=W;canvas.height=H}}
 const held=new Set(),pointers=new Map();
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",Space:"dash",ShiftLeft:"dash",ShiftRight:"dash"};
 let g=createGame(),running=false,frame=0,last=0,acc=0,previous="",camera={x:0,y:0};
 const clear=()=>{held.clear();pointers.clear();for(const b of panel.querySelectorAll("[data-rift-control]"))b.setAttribute("aria-pressed","false")};
 function input(){const values=new Set([...Array.from(held,k=>keys[k]),...pointers.values()]);return Object.fromEntries([...values].map(k=>[k,true]))}
 function sync(){
  const s=snapshot(g),key=JSON.stringify([s.sector,s.hp,s.cores,s.status,s.dashReady,running]);
  // Position is observable for accessibility and browser regression checks.
  canvas.dataset.x=s.position.x.toFixed(2);canvas.dataset.y=s.position.y.toFixed(2);canvas.dataset.ticks=String(s.ticks);
  if(key===previous)return;previous=key;
  el("rift-sector").textContent=String(s.sector)+" / "+LEVELS;
  el("rift-health").textContent="◆".repeat(s.hp)+"◇".repeat(3-s.hp);
  el("rift-cores").textContent=s.cores+" / "+s.total;
  el("rift-dash-state").textContent=s.dashReady?"READY":"RECHARGING";
  el("rift-status").textContent=s.status==="lost"?"Signal lost — retry this sector.":s.status==="won"?s.sector===LEVELS?"ALL SECTORS EXTRACTED":"Sector cleared — next sector available.":running?"Recover the cores. Avoid drones. Extract.":"Paused — resume when ready.";
  el("rift-pause").textContent=running?"Pause":"Resume";
  el("rift-pause").disabled=s.status!=="playing";
  el("rift-next").hidden=s.status!=="won"||s.sector===LEVELS;
 }
 function draw(){
  adapt();const p=g.player,m=g.map;
  camera.x=Math.max(0,Math.min(WIDTH-W,p.x-W/2));camera.y=Math.max(0,Math.min(HEIGHT-H,p.y-H/2));
  ctx.fillStyle="#080e15";ctx.fillRect(0,0,W,H);
  ctx.save();ctx.translate(-camera.x,-camera.y);
  ctx.strokeStyle="#17232d";ctx.lineWidth=1;
  for(let x=0;x<=WIDTH;x+=TILE){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,HEIGHT);ctx.stroke()}
  for(let y=0;y<=HEIGHT;y+=TILE){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(WIDTH,y);ctx.stroke()}
  for(const w of m.walls){ctx.fillStyle="#1a2733";ctx.fillRect(w.x,w.y,w.w,w.h);ctx.strokeStyle="#435667";ctx.strokeRect(w.x+2,w.y+2,w.w-4,w.h-4);ctx.fillStyle="#233849";ctx.fillRect(w.x+5,w.y+5,w.w-10,4)}
  const unlocked=g.collected.size===m.cores.length;
  ctx.fillStyle=unlocked?"#284b3d":"#2b2422";ctx.fillRect(m.exit.x-19,m.exit.y-19,38,38);ctx.strokeStyle=unlocked?"#8fe5b4":"#a97b59";ctx.lineWidth=2;ctx.strokeRect(m.exit.x-19,m.exit.y-19,38,38);
  ctx.fillStyle=unlocked?"#bdf9d2":"#d4a27b";ctx.font="10px system-ui";ctx.textAlign="center";ctx.fillText(unlocked?"EXTRACT":"LOCKED",m.exit.x,m.exit.y+3);
  for(const [i,c] of m.cores.entries())if(!g.collected.has(i)){
   ctx.fillStyle="#d4af3722";ctx.beginPath();ctx.arc(c.x,c.y,24,0,Math.PI*2);ctx.fill();
   ctx.strokeStyle="#efd184";ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(c.x,c.y,18,0,Math.PI*2);ctx.stroke();
   ctx.fillStyle="#f3cb69";ctx.beginPath();ctx.moveTo(c.x,c.y-12);ctx.lineTo(c.x+9,c.y);ctx.lineTo(c.x,c.y+12);ctx.lineTo(c.x-9,c.y);ctx.closePath();ctx.fill();
  }
  for(const d of g.drones){
   ctx.strokeStyle="#b85b5c55";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(d.a.x,d.a.y);ctx.lineTo(d.b.x,d.b.y);ctx.stroke();
   ctx.fillStyle="#722e38";ctx.strokeStyle="#ff9290";ctx.lineWidth=2;ctx.beginPath();ctx.arc(d.x,d.y,11,0,Math.PI*2);ctx.fill();ctx.stroke();
   ctx.fillStyle="#ffb5b0";ctx.fillRect(d.x-5,d.y-2,10,4);
  }
  if(p.dash){ctx.strokeStyle="#e7c97580";ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x-p.dx*35,p.y-p.dy*35);ctx.stroke()}
  ctx.save();ctx.translate(p.x,p.y);ctx.rotate(Math.atan2(p.dy,p.dx)+Math.PI/2);
  ctx.fillStyle=p.invulnerable?"#b7e8ff":"#183d52";ctx.strokeStyle="#91e3ff";ctx.lineWidth=2;
  ctx.beginPath();ctx.moveTo(0,-15);ctx.lineTo(12,11);ctx.lineTo(0,6);ctx.lineTo(-12,11);ctx.closePath();ctx.fill();ctx.stroke();ctx.fillStyle="#eac36b";ctx.fillRect(-3,-4,6,6);ctx.restore();
  ctx.restore();
  // Mini-map reveals all collectibles and the locked extraction gate.
  const scale=.105,mx=W-WIDTH*scale-12,my=12;
  ctx.fillStyle="#070a0ddd";ctx.fillRect(mx-4,my-4,WIDTH*scale+8,HEIGHT*scale+8);
  ctx.fillStyle="#52616e";for(const w of m.walls)ctx.fillRect(mx+w.x*scale,my+w.y*scale,w.w*scale,w.h*scale);
  for(const [i,c] of m.cores.entries())if(!g.collected.has(i)){ctx.fillStyle="#e9c36b";ctx.fillRect(mx+c.x*scale-2,my+c.y*scale-2,4,4)}
  ctx.fillStyle="#8edbad";ctx.fillRect(mx+m.exit.x*scale-2,my+m.exit.y*scale-2,4,4);
  ctx.fillStyle="#8fe4ff";ctx.beginPath();ctx.arc(mx+p.x*scale,my+p.y*scale,3,0,Math.PI*2);ctx.fill();
  ctx.fillStyle="#e3bf69";ctx.textAlign="left";ctx.font="bold 12px system-ui";ctx.fillText(m.name,14,22);
  if(!running||g.status!=="playing"){
   ctx.fillStyle="#05090bb8";ctx.fillRect(0,H/2-37,W,74);
   ctx.textAlign="center";ctx.fillStyle="#f0d18a";ctx.font="bold 22px system-ui";
   ctx.fillText(g.status==="won"?"EXTRACTION COMPLETE":g.status==="lost"?"SIGNAL LOST":"PAUSED",W/2,H/2+7);
  }
 }
 function stop(){running=false;cancelAnimationFrame(frame);frame=0;last=0;acc=0;clear();sync();draw()}
 function loop(t){
  if(!running||panel.hidden||document.hidden){stop();return}
  if(last)acc+=Math.min(.1,(t-last)/1000);last=t;
  while(acc>=STEP&&g.status==="playing"){step(g,input());acc-=STEP}
  if(g.status!=="playing"){stop();return}
  sync();draw();frame=requestAnimationFrame(loop);
 }
 function start(){if(running||panel.hidden||g.status!=="playing")return;running=true;last=0;acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 function reset(index){stop();g=createGame(index);previous="";sync();draw();start()}
 el("rift-pause").addEventListener("click",()=>running?stop():start());
 el("rift-restart").addEventListener("click",()=>reset(g.index));
 el("rift-next").addEventListener("click",()=>{stop();g=advanceSector(g);previous="";sync();draw();start()});
 canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));
 // Scope keyboard control to the game, never intercept another input field.
 panel.addEventListener("keydown",e=>{
  if(panel.hidden||e.target!==canvas)return;
  if(e.code==="Escape"){e.preventDefault();stop();return}
  if(keys[e.code]){e.preventDefault();if(running)held.add(e.code)}
 });
 window.addEventListener("keyup",e=>held.delete(e.code));
 canvas.addEventListener("blur",()=>held.clear());
 for(const b of panel.querySelectorAll("[data-rift-control]")){
  const release=e=>{pointers.delete(e.pointerId);b.setAttribute("aria-pressed",String([...pointers.values()].includes(b.dataset.riftControl)))};
  b.addEventListener("pointerdown",e=>{
   if(!running)return;e.preventDefault();b.setPointerCapture(e.pointerId);pointers.set(e.pointerId,b.dataset.riftControl);b.setAttribute("aria-pressed","true");
  });
  for(const type of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(type,release);
  b.addEventListener("keydown",e=>{if(running&&(e.code==="Space"||e.code==="Enter")){e.preventDefault();pointers.set(b.dataset.riftControl,b.dataset.riftControl);b.setAttribute("aria-pressed","true")}});
  b.addEventListener("keyup",e=>{if(e.code==="Space"||e.code==="Enter"){pointers.delete(b.dataset.riftControl);b.setAttribute("aria-pressed","false")}});
  b.addEventListener("blur",()=>{pointers.delete(b.dataset.riftControl);b.setAttribute("aria-pressed","false")});
 }
 window.addEventListener("resize",()=>{if(!panel.hidden)draw()});
 window.addEventListener("blur",stop);
 document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
 sync();draw();
 return {enter(){sync();draw()},leave:stop};
}
