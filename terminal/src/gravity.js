import {createRace,stepRace,gate,ghostRecord,ghostAt,raceTime,TRACKS,WIDTH,HEIGHT,CX,CY,STEP} from "./gravity-engine.mjs";
export function initGravity(){
 const el=id=>document.getElementById(id),panel=el("panel-gravity"),canvas=el("gravity-canvas"),ctx=canvas.getContext("2d");
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",Space:"boost",ShiftLeft:"boost",KeyB:"brake"};
 const held=new Set(),touch=new Map(),records=new Map();let race=createRace(),running=false,frame=0,last=0,acc=0;
 function controls(){return Object.fromEntries([...new Set([...Array.from(held,k=>keys[k]),...touch.values()])].map(x=>[x,true]))}
 function clear(){held.clear();touch.clear();for(const b of panel.querySelectorAll("[data-gravity]"))b.setAttribute("aria-pressed","false")}
 const time=n=>n.toFixed(2)+" s";
 function sync(){
  canvas.dataset.x=race.x.toFixed(2);canvas.dataset.y=race.y.toFixed(2);canvas.dataset.ticks=String(race.ticks);
  el("gravity-clock").textContent=time(raceTime(race));el("gravity-lap").textContent=race.lap+"/2";
  el("gravity-gates").textContent=race.passed+"/16";el("gravity-energy").textContent=Math.floor(race.energy)+"%";
  el("gravity-best").textContent=records.has(race.index)?time(records.get(race.index).time):"—";
  el("gravity-pause").textContent=running?"Pause race":"Start / resume race";el("gravity-pause").disabled=race.status==="finished";
  el("gravity-status").textContent=race.status==="finished"?"FINISH // time recorded locally":running?"Follow the gold gate. Brake before turns.":"Paused — ready when you are.";
 }
 function ship(x,y,heading,color,alpha=1){
  ctx.save();ctx.globalAlpha=alpha;ctx.translate(x,y);ctx.rotate(heading);
  ctx.shadowColor=color;ctx.shadowBlur=10;ctx.fillStyle=color;ctx.strokeStyle="#e8faff";ctx.lineWidth=1.4;
  ctx.beginPath();ctx.moveTo(18,0);ctx.lineTo(-10,-11);ctx.lineTo(-5,0);ctx.lineTo(-10,11);ctx.closePath();ctx.fill();ctx.stroke();
  ctx.shadowBlur=0;ctx.fillStyle="#15212a";ctx.fillRect(-3,-3,7,6);ctx.restore();
 }
 function draw(){
  const dpr=Math.min(2,devicePixelRatio||1);if(canvas.width!==WIDTH*dpr||canvas.height!==HEIGHT*dpr){canvas.width=WIDTH*dpr;canvas.height=HEIGHT*dpr}
  ctx.setTransform(dpr,0,0,dpr,0,0);const t=race.track;
  const bg=ctx.createRadialGradient(CX,CY,40,CX,CY,600);bg.addColorStop(0,"#182134");bg.addColorStop(1,"#060a12");ctx.fillStyle=bg;ctx.fillRect(0,0,WIDTH,HEIGHT);
  // Fixed starfield, no random allocations per frame.
  for(let i=0;i<95;i++){ctx.fillStyle=i%7===0?"#a8c7df99":"#8eacbf44";ctx.fillRect((i*193+37)%WIDTH,(i*113+71)%HEIGHT,i%7===0?2:1,i%7===0?2:1)}
  function oval(rx,ry,fill,stroke,width=1){ctx.beginPath();ctx.ellipse(CX,CY,rx,ry,0,0,Math.PI*2);if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}}
  oval(t.rx*(1+t.width),t.ry*(1+t.width),"#263344",t.accent,3);
  oval(t.rx*(1-t.width),t.ry*(1-t.width),"#0c1320",t.accent,3);
  ctx.setLineDash([10,14]);oval(t.rx,t.ry,null,"#75889d66",2);ctx.setLineDash([]);
  oval(t.rx*(1+t.width)-5,t.ry*(1+t.width)-5,null,t.accent+"55",2);
  oval(t.rx*(1-t.width)+5,t.ry*(1-t.width)+5,null,t.accent+"55",2);
  // Stadium/infield ornamentation, radial circuit lines, and sequential gates.
  for(let n=0;n<24;n++){const a=n*Math.PI/12;ctx.strokeStyle="#3c4c6455";ctx.beginPath();ctx.moveTo(CX+Math.cos(a)*55,CY+Math.sin(a)*55);ctx.lineTo(CX+Math.cos(a)*t.rx*.65,CY+Math.sin(a)*t.ry*.65);ctx.stroke()}
  oval(64,64,"#121c2a","#49657c",2);oval(44,44,null,t.accent+"99",2);
  ctx.font="bold 20px system-ui";ctx.textAlign="center";ctx.fillStyle="#c8deec";ctx.fillText("ZERO",CX,CY+7);
  for(let n=0;n<8;n++){
   const g=gate(t,n),active=n===race.next%8&&race.status==="racing",a=g.angle,inner=1-t.width,outer=1+t.width;
   ctx.strokeStyle=active?"#f9d87f":"#62768b";ctx.lineWidth=active?6:2;
   if(active){ctx.shadowColor="#f5cd71";ctx.shadowBlur=16}
   ctx.beginPath();ctx.moveTo(CX+Math.cos(a)*t.rx*inner,CY+Math.sin(a)*t.ry*inner);ctx.lineTo(CX+Math.cos(a)*t.rx*outer,CY+Math.sin(a)*t.ry*outer);ctx.stroke();ctx.shadowBlur=0;
   ctx.font="bold 13px system-ui";ctx.fillStyle=active?"#ffe7a1":"#a9b8cc";ctx.fillText(n===0?"START / FINISH":String(n),g.x,g.y-14);
  }
  for(const [i,p] of race.trail.entries()){ctx.fillStyle="rgba(81,215,232,"+(.04+.24*i/Math.max(1,race.trail.length))+")";ctx.beginPath();ctx.arc(p.x,p.y,3+i*.16,0,Math.PI*2);ctx.fill()}
  const ghost=ghostAt(records.get(race.index),race.ticks);
  if(ghost)ship(ghost.x,ghost.y,ghost.heading,"#c4a6ff",.34);
  ship(race.x,race.y,race.heading,"#6be4f2");
  if(!running||race.status==="finished"){
   ctx.fillStyle="#060a12c7";ctx.fillRect(0,HEIGHT/2-46,WIDTH,92);ctx.fillStyle="#f3d68d";ctx.font="bold 28px system-ui";
   ctx.fillText(race.status==="finished"?"CIRCUIT COMPLETE":"GRAVITY ZERO",WIDTH/2,HEIGHT/2-1);
   ctx.font="15px system-ui";ctx.fillStyle="#bbd8e8";ctx.fillText(race.status==="finished"?time(raceTime(race))+" · "+race.hits+" impacts":"TWO LAPS / FOLLOW THE GOLD GATES",WIDTH/2,HEIGHT/2+23);
  }
 }
 function stop(){running=false;cancelAnimationFrame(frame);last=0;acc=0;clear();sync();draw()}
 function loop(t){
  if(!running||panel.hidden||document.hidden){stop();return}
  if(last)acc+=Math.min(.1,(t-last)/1000);last=t;
  while(acc>=STEP&&race.status==="racing"){stepRace(race,controls());acc-=STEP}
  if(race.status==="finished"){
   const g=ghostRecord(race),old=records.get(race.index);if(g&&(!old||g.time<old.time))records.set(race.index,g);stop();return;
  }
  sync();draw();frame=requestAnimationFrame(loop);
 }
 function start(){if(running||panel.hidden||race.status!=="racing")return;running=true;last=0;acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 el("gravity-pause").addEventListener("click",()=>running?stop():start());
 el("gravity-restart").addEventListener("click",()=>{stop();race=createRace(Number(el("gravity-track").value));start()});
 el("gravity-track").addEventListener("change",()=>{stop();race=createRace(Number(el("gravity-track").value));sync();draw()});
 panel.addEventListener("keydown",e=>{if(e.target!==canvas||panel.hidden)return;if(e.code==="Escape"){e.preventDefault();stop()}else if(keys[e.code]){e.preventDefault();if(running)held.add(e.code)}});
 window.addEventListener("keyup",e=>held.delete(e.code));canvas.addEventListener("blur",()=>held.clear());canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));
 for(const b of panel.querySelectorAll("[data-gravity]")){
  b.addEventListener("pointerdown",e=>{if(!running)return;e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.gravity);b.setAttribute("aria-pressed","true")});
  for(const name of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(name,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(b.dataset.gravity)))});
  b.addEventListener("keydown",e=>{if(running&&(e.code==="Enter"||e.code==="Space")){e.preventDefault();touch.set(b.dataset.gravity,b.dataset.gravity);b.setAttribute("aria-pressed","true")}});
  b.addEventListener("keyup",e=>{if(e.code==="Enter"||e.code==="Space"){touch.delete(b.dataset.gravity);b.setAttribute("aria-pressed","false")}});
  b.addEventListener("blur",()=>{touch.delete(b.dataset.gravity);b.setAttribute("aria-pressed","false")});
 }
 window.addEventListener("blur",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
 sync();draw();return {enter(){sync();draw()},leave:stop};
}
