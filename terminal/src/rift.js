import {arcadeAudio} from "./arcade-audio.js";
import {drawRift} from "./rift-render.js";
import {createGame,step,advanceSector,snapshot,LEVELS,STEP,LOADOUTS} from "./rift-engine.mjs";
// Local action game: render at browser refresh rate, simulate at fixed 60Hz.
export function initRift(){
 const el=id=>document.getElementById(id),panel=el("panel-rift"),canvas=el("rift-canvas"),ctx=canvas.getContext("2d");
 let W=canvas.width,H=canvas.height;
 function adapt(){const compact=window.innerWidth<=600;W=compact?480:720;H=compact?480:450;const dpr=Math.min(2,window.devicePixelRatio||1);if(canvas.width!==W*dpr||canvas.height!==H*dpr){canvas.width=W*dpr;canvas.height=H*dpr}ctx.setTransform(dpr,0,0,dpr,0,0)}
 const held=new Set(),pointers=new Map(),audio=arcadeAudio(),records=new Map();
 let seenEffects=new WeakSet(),wasDash=false;
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",Space:"dash",ShiftLeft:"dash",ShiftRight:"dash",KeyF:"attack",KeyJ:"attack"};
 let g=createGame(),running=false,frame=0,last=0,acc=0,previous="",camera={x:0,y:0};
 const clear=()=>{held.clear();pointers.clear();for(const b of panel.querySelectorAll("[data-rift-control]"))b.setAttribute("aria-pressed","false")};
 function input(){const values=new Set([...Array.from(held,k=>keys[k]),...pointers.values()]);return Object.fromEntries([...values].map(k=>[k,true]))}
 function sync(){
  const s=snapshot(g),key=JSON.stringify([s.sector,s.hp,s.cores,s.status,s.dashReady,s.pulseReady,s.defeated,s.boss,running]);
  // Position is observable for accessibility and browser regression checks.
  canvas.dataset.x=s.position.x.toFixed(2);canvas.dataset.y=s.position.y.toFixed(2);canvas.dataset.ticks=String(s.ticks);canvas.dataset.defeated=String(s.defeated);
  if(key===previous)return;previous=key;
  el("rift-sector").textContent=g.map.custom?"STUDIO MAP":g.map.seed?"WORLD "+g.map.seed:String(s.sector)+" / "+LEVELS;
  el("rift-health").textContent="◆".repeat(s.hp)+"◇".repeat(s.maxHp-s.hp);
  el("rift-cores").textContent=s.cores+" / "+s.total;
  el("rift-dash-state").textContent=s.dashReady?"READY":"RECHARGING";
  el("rift-pulse-state").textContent=s.pulseReady?"READY":"COOLING";
  el("rift-defeated").textContent=String(s.defeated);
  el("rift-boss").hidden=!s.boss;
  if(s.boss)el("rift-boss").textContent=s.boss.hp===0?"NEMESIS DEFEATED":s.boss.shielded?"NEMESIS // SHIELDED — RECOVER CORES":"NEMESIS // PHASE "+s.boss.phase+" · "+s.boss.hp+"/"+s.boss.maxHp;
  el("rift-status").textContent=s.status==="lost"?"Signal lost — retry this sector.":s.status==="won"?(g.map.seed||g.map.custom)?"WORLD EXTRACTED":s.sector===LEVELS?"ALL SECTORS EXTRACTED":"Sector cleared — next sector available.":running?"Recover the cores. Avoid drones. Extract.":"Paused — resume when ready.";
  el("rift-pause").textContent=running?"Pause":"Resume";
  el("rift-pause").disabled=s.status!=="playing";
  el("rift-next").hidden=Boolean(g.map.seed||g.map.custom)||s.status!=="won"||s.sector===LEVELS;
  el("rift-record").textContent=records.has(recordKey())?(records.get(recordKey())/60).toFixed(2)+" s":"—";
  el("rift-report").hidden=s.status==="playing";
  if(s.status!=="playing")el("rift-report").textContent=(s.status==="won"?"EXTRACTION REPORT":"RUN REPORT")+" · "+(s.ticks/60).toFixed(2)+" s · "+s.cores+"/"+s.total+" cores · "+s.defeated+" enemies disabled";

 }
 const reduced=window.matchMedia("(prefers-reduced-motion: reduce)");
 function draw(){adapt();drawRift(ctx,g,W,H,running,{reduced:reduced.matches})}
 function stop(){running=false;cancelAnimationFrame(frame);frame=0;last=0;acc=0;clear();sync();draw()}
 function mute(){audio.mute();el("rift-audio").textContent="Enable sound effects";el("rift-audio").setAttribute("aria-pressed","false")}
 function recordKey(){return g.map.custom?"studio:"+JSON.stringify(g.map.custom):g.map.seed?"seed:"+g.map.seed:"sector:"+g.index}
 function loop(t){
  if(!running||panel.hidden||document.hidden){stop();return}
  if(last)acc+=Math.min(.1,(t-last)/1000);last=t;
  while(acc>=STEP&&g.status==="playing"){step(g,input());acc-=STEP}
  if(g.player.dash>0&&!wasDash)audio.cue("dash");wasDash=g.player.dash>0;
  for(const f of g.effects)if(!seenEffects.has(f)){seenEffects.add(f);audio.cue(f.kind)}
  if(g.status!=="playing"){
   if(g.status==="won"){const old=records.get(recordKey());if(old===undefined||g.ticks<old){if(records.size>=128&&!records.has(recordKey()))records.delete(records.keys().next().value);records.set(recordKey(),g.ticks)}audio.cue("win")}
   stop();return
  }
  sync();draw();frame=requestAnimationFrame(loop);
 }
 function start(){if(running||panel.hidden||g.status!=="playing")return;running=true;last=0;acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 function reset(index,seed=g.map.seed,custom=g.map.custom){stop();g=createGame(index,el("rift-loadout").value,seed,custom);seenEffects=new WeakSet();wasDash=false;previous="";sync();draw();start()}
 function launchCustom(map){const next=createGame(0,el("rift-loadout").value,null,map);stop();g=next;seenEffects=new WeakSet();wasDash=false;previous="";start()}
 function launchSeed(value){const next=createGame(0,el("rift-loadout").value,value);stop();g=next;seenEffects=new WeakSet();wasDash=false;previous="";el("rift-world-code").value=next.map.seed;start()}
 el("rift-world-open").addEventListener("click",()=>{try{launchSeed(el("rift-world-code").value)}catch(e){el("rift-status").textContent=e.message}});
 el("rift-campaign").addEventListener("click",()=>reset(0,null,null));
 el("rift-audio").addEventListener("click",async()=>{const enabled=await audio.toggle();if(panel.hidden){mute();return}el("rift-audio").textContent=enabled?"Mute sound effects":"Enable sound effects";el("rift-audio").setAttribute("aria-pressed",String(enabled))});
 el("rift-fullscreen").addEventListener("click",async()=>{try{if(document.fullscreenElement===panel)await document.exitFullscreen();else if(panel.requestFullscreen)await panel.requestFullscreen();else throw Error("Fullscreen unavailable")}catch{el("rift-status").textContent="Fullscreen is unavailable in this browser."}});
 el("rift-loadout").addEventListener("change",()=>{stop();el("rift-status").textContent="Loadout selected. Restart sector to equip it."});
 el("rift-pause").addEventListener("click",()=>running?stop():start());
 el("rift-restart").addEventListener("click",()=>reset(g.index));
 el("rift-next").addEventListener("click",()=>{stop();g=advanceSector(g);seenEffects=new WeakSet();wasDash=false;previous="";sync();draw();start()});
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
 window.addEventListener("blur",()=>{stop();mute()});
 document.addEventListener("visibilitychange",()=>{if(document.hidden){stop();mute()}});
 sync();draw();
 return {enter(){sync();draw()},leave(){stop();mute()},launchSeed,launchCustom};
}
