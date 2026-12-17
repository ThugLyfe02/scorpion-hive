import {createChronos,chronosStep,rewind,echoPositions,plates,doorOpen,nextChronos,LEVELS,STEP,W,H,LIMIT,MAX_ECHOES} from "./chronos-engine.mjs";
export function initChronos(){
 const el=id=>document.getElementById(id),panel=el("panel-chronos"),canvas=el("chronos-canvas"),ctx=canvas.getContext("2d");
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right"};
 let g=createChronos(),running=false,frame=0,last=0,acc=0,key="";const held=new Set(),touch=new Map();
 function input(){return Object.fromEntries([...held].map(k=>keys[k]).concat([...touch.values()]).map(k=>[k,true]))}
 function clear(){held.clear();touch.clear();for(const b of panel.querySelectorAll("[data-chronos]"))b.setAttribute("aria-pressed","false")}
 function sync(){
  canvas.dataset.x=g.x.toFixed(2);canvas.dataset.y=g.y.toFixed(2);canvas.dataset.tick=String(g.tick);
  const k=[g.index,g.tick/60|0,g.echoes.length,g.status,doorOpen(g),running].join(":");if(k===key)return;key=k;
  el("chronos-level").textContent=g.map.name;el("chronos-echoes").textContent=g.echoes.length+"/"+MAX_ECHOES;
  el("chronos-clock").textContent=Math.ceil((LIMIT-g.tick)/60)+" s";el("chronos-gate").textContent=doorOpen(g)?"OPEN":"SEALED";
  el("chronos-rewind").disabled=g.status!=="playing"||g.tick===0||g.echoes.length>=MAX_ECHOES;
  el("chronos-pause").textContent=running?"Pause timeline":"Start / resume timeline";el("chronos-pause").disabled=g.status!=="playing";
  el("chronos-next").hidden=g.status!=="won"||g.index===LEVELS.length-1;
  el("chronos-status").textContent=g.status==="won"?"TIMELINE RESTORED":g.status==="exhausted"?"Timeline exhausted. Restart to retry.":running?"Record a route to a plate, then rewind.":"Paused — start when ready.";
 }
 function glow(x,y,r,c){const a=ctx.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,c);a.addColorStop(1,"transparent");ctx.fillStyle=a;ctx.fillRect(x-r,y-r,r*2,r*2)}
 function ring(x,y,r,c,w=1){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke()}
 function person(x,y,color,ghost=false){glow(x,y,36,color+"44");ctx.save();ctx.globalAlpha=ghost?.62:1;ctx.fillStyle="#223746";ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x,y-15);ctx.lineTo(x+12,y+7);ctx.lineTo(x,y+12);ctx.lineTo(x-12,y+7);ctx.closePath();ctx.fill();ctx.stroke();ctx.fillStyle=color;ctx.fillRect(x-5,y-5,10,4);ctx.restore()}
 function draw(){
  const d=Math.min(2,devicePixelRatio||1);if(canvas.width!==Math.round(W*d)||canvas.height!==Math.round(H*d)){canvas.width=Math.round(W*d);canvas.height=Math.round(H*d)}ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
  ctx.fillStyle="#0a101e";ctx.fillRect(0,0,W,H);glow(W/2,H/2,400,"#34305b66");
  for(let x=0;x<W;x+=32)for(let y=0;y<H;y+=32){ctx.strokeStyle="#a4b7ec12";ctx.strokeRect(x+.5,y+.5,31,31)}
  const lit=plates(g),open=lit.every(Boolean);
  for(const [i,p] of g.map.plates.entries()){const c=lit[i]?"#92f2c0":"#b9a0ff";glow(...p,48,c+"55");ring(...p,24,c,2);ring(...p,15,c+"88");ctx.fillStyle=c;ctx.font="bold 11px system-ui";ctx.textAlign="center";ctx.fillText("P"+(i+1),p[0],p[1]+4)}
  for(const b of g.map.walls){ctx.fillStyle="#263345";ctx.fillRect(b.x,b.y,b.w,b.h);ctx.strokeStyle="#59667f";ctx.strokeRect(b.x+2,b.y+2,b.w-4,b.h-4)}
  const b=g.map.door;ctx.fillStyle=open?"#60dca330":"#5a395b";ctx.fillRect(b.x,b.y,b.w,b.h);ctx.strokeStyle=open?"#92f2c0":"#ea98c3";ctx.lineWidth=2;ctx.strokeRect(b.x,b.y,b.w,b.h);
  glow(...g.map.exit,44,open?"#92f2c055":"#cf86aa33");ring(...g.map.exit,26,open?"#92f2c0":"#cf86aa",2);ctx.fillStyle="#d8e5eb";ctx.fillText("EXIT",g.map.exit[0],g.map.exit[1]+4);
  for(const e of g.echoes){ctx.strokeStyle="#b9a0ff38";ctx.lineWidth=1;ctx.beginPath();e.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke()}
  for(const p of echoPositions(g))person(...p,"#b9a0ff",true);person(g.x,g.y,"#9be8ff");
  if(!running||g.status!=="playing"){ctx.fillStyle="#060a12c9";ctx.fillRect(0,H/2-32,W,64);ctx.textAlign="center";ctx.font="bold 22px system-ui";ctx.fillStyle="#e9d0ff";ctx.fillText(g.status==="won"?"TIMELINE RESTORED":g.status==="exhausted"?"TIMELINE EXHAUSTED":"CHRONOS",W/2,H/2+7)}
 }
 function stop(){running=false;cancelAnimationFrame(frame);last=acc=0;clear();sync();draw()}
 function loop(t){if(!running||panel.hidden||document.hidden){stop();return}if(last)acc+=Math.min(.1,(t-last)/1000);last=t;while(acc>=STEP&&g.status==="playing"){chronosStep(g,input());acc-=STEP}if(g.status!=="playing"){stop();return}sync();draw();frame=requestAnimationFrame(loop)}
 function start(){if(running||panel.hidden||g.status!=="playing")return;running=true;last=acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 function resetTime(){if(g.status==="playing"&&g.tick>0&&g.echoes.length<MAX_ECHOES){rewind(g);clear();key="";sync();draw();start()}}
 el("chronos-pause").addEventListener("click",()=>running?stop():start());el("chronos-rewind").addEventListener("click",resetTime);
 el("chronos-restart").addEventListener("click",()=>{stop();g=createChronos(g.index);key="";start()});el("chronos-next").addEventListener("click",()=>{stop();g=nextChronos(g);key="";start()});
 canvas.addEventListener("keydown",e=>{if(e.code==="KeyR"){e.preventDefault();resetTime()}else if(e.code==="Escape"){e.preventDefault();stop()}else if(keys[e.code]){e.preventDefault();if(running)held.add(e.code)}});
 canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));canvas.addEventListener("blur",()=>held.clear());window.addEventListener("keyup",e=>held.delete(e.code));
 for(const b of panel.querySelectorAll("[data-chronos]")){
  b.addEventListener("pointerdown",e=>{if(!running)return;e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.chronos);b.setAttribute("aria-pressed","true")});
  for(const ev of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(ev,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(b.dataset.chronos)))});
  b.addEventListener("keydown",e=>{if(running&&(e.code==="Enter"||e.code==="Space")){e.preventDefault();touch.set(b.dataset.chronos,b.dataset.chronos);b.setAttribute("aria-pressed","true")}});
  for(const ev of ["keyup","blur"])b.addEventListener(ev,e=>{if(ev==="blur"||e.code==="Space"||e.code==="Enter"){touch.delete(b.dataset.chronos);b.setAttribute("aria-pressed","false")}});
 }
 window.addEventListener("blur",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
 sync();draw();return {enter(){sync();draw()},leave:stop};
}
