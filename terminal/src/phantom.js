import {W,H,STEP,SECTORS,createPhantom,stepPhantom} from "./phantom-engine.mjs";
export function initPhantom(){
 const el=id=>document.getElementById(id),panel=el("panel-phantom"),canvas=el("phantom-canvas"),ctx=canvas.getContext("2d");
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",ShiftLeft:"crouch",KeyF:"decoy"};
 let g=createPhantom(),running=false,frame=0,last=0,acc=0,pendingDecoy=false;const held=new Set(),touch=new Map();
 const clear=()=>{pendingDecoy=false;held.clear();touch.clear();for(const b of panel.querySelectorAll("[data-phantom]"))b.setAttribute("aria-pressed","false")};
 const input=()=>Object.fromEntries([...held].map(k=>keys[k]).concat([...touch.values()]).map(k=>[k,true]));
 function sync(){
  canvas.dataset.x=g.p.x.toFixed(2);canvas.dataset.y=g.p.y.toFixed(2);
  el("phantom-sector").textContent=g.map.name;el("phantom-cores").textContent=g.cores.size+"/"+g.map.cores.length;el("phantom-alert").textContent=Math.round(g.alarm)+"%";el("phantom-decoys").textContent=g.decoys;
  el("phantom-pause").textContent=running?"Pause infiltration":"Start / resume infiltration";el("phantom-pause").disabled=g.status!=="playing";
  el("phantom-next").hidden=g.status!=="won"||g.index===SECTORS.length-1;
  el("phantom-status").textContent=g.status==="won"?"EXTRACTION COMPLETE":g.status==="lost"?"SIGNAL COMPROMISED — retry sector":running?"Stay outside search cones; crouch to reduce signature.":"Paused.";
 }
 function ring(x,y,r,c){ctx.strokeStyle=c;ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.stroke()}
 function draw(){
  const d=Math.min(2,devicePixelRatio||1);if(canvas.width!==W*d||canvas.height!==H*d){canvas.width=W*d;canvas.height=H*d}ctx.setTransform(d,0,0,d,0,0);
  ctx.fillStyle="#090f17";ctx.fillRect(0,0,W,H);
  for(let x=0;x<W;x+=40)for(let y=0;y<H;y+=40){ctx.strokeStyle="#36576a35";ctx.strokeRect(x+.5,y+.5,39,39)}
  for(const [x,y,w,h] of g.map.walls){ctx.fillStyle="#243444";ctx.fillRect(x,y,w,h);ctx.strokeStyle="#637d8e";ctx.strokeRect(x+2,y+2,w-4,h-4)}
  for(const guard of g.guards){
   ctx.fillStyle=guard.alert>50?"#e66c7744":"#c4a86c25";ctx.beginPath();ctx.moveTo(guard.x,guard.y);ctx.arc(guard.x,guard.y,155,guard.angle-.58,guard.angle+.58);ctx.closePath();ctx.fill();
   ring(guard.x,guard.y,13,guard.alert>50?"#ff9099":"#e3ba76");ctx.fillStyle="#d4ad6e";ctx.fillRect(guard.x-5,guard.y-5,10,10);
   ctx.fillStyle="#e68b92";ctx.fillRect(guard.x-16,guard.y-21,32*guard.alert/100,3);
  }
  g.map.cores.forEach(([x,y],i)=>{if(!g.cores.has(i)){ring(x,y,17,"#e7c676");ctx.fillStyle="#e7c676";ctx.fillRect(x-5,y-5,10,10)}});
  ring(...g.map.exit,24,g.cores.size===g.map.cores.length?"#95ebbe":"#536f66");ctx.fillStyle="#b6e5cc";ctx.font="bold 10px system-ui";ctx.textAlign="center";ctx.fillText("EXIT",g.map.exit[0],g.map.exit[1]+4);
  if(g.noise){ring(g.noise.x,g.noise.y,18+(180-g.noise.life)%45,"#c2a8ff");ring(g.noise.x,g.noise.y,10,"#c2a8ff")}
  const p=g.p;ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.facing);ctx.fillStyle="#204354";ctx.strokeStyle="#a5e7ff";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(15,0);ctx.lineTo(-10,10);ctx.lineTo(-6,0);ctx.lineTo(-10,-10);ctx.closePath();ctx.fill();ctx.stroke();ctx.restore();
  if(!running){ctx.fillStyle="#05090ccc";ctx.fillRect(0,H/2-30,W,60);ctx.fillStyle="#e7c676";ctx.font="bold 24px system-ui";ctx.textAlign="center";ctx.fillText(g.status==="won"?"EXTRACTION COMPLETE":g.status==="lost"?"SIGNAL COMPROMISED":"PHANTOM ZERO",W/2,H/2+8)}
 }
 function stop(){running=false;cancelAnimationFrame(frame);clear();last=acc=0;sync();draw()}
 function loop(t){if(!running||panel.hidden||document.hidden){stop();return}if(last)acc+=Math.min(.1,(t-last)/1000);last=t;while(acc>=STEP&&g.status==="playing"){const controls=input();stepPhantom(g,{...controls,decoy:pendingDecoy||controls.decoy});pendingDecoy=false;acc-=STEP}if(g.status!=="playing"){stop();return}sync();draw();frame=requestAnimationFrame(loop)}
 function start(){if(running||panel.hidden||g.status!=="playing")return;running=true;last=acc=0;canvas.focus({preventScroll:true});sync();draw();frame=requestAnimationFrame(loop)}
 el("phantom-pause").addEventListener("click",()=>running?stop():start());el("phantom-reset").addEventListener("click",()=>{stop();g=createPhantom(g.index);start()});el("phantom-next").addEventListener("click",()=>{stop();g=createPhantom(g.index+1);start()});
 canvas.addEventListener("keydown",e=>{if(e.code==="Escape"){e.preventDefault();stop()}else if(keys[e.code]){e.preventDefault();if(running){held.add(e.code);if(e.code==='KeyF'&&!e.repeat)pendingDecoy=true}}});canvas.addEventListener("blur",()=>held.clear());canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));window.addEventListener("keyup",e=>held.delete(e.code));
 for(const b of panel.querySelectorAll("[data-phantom]")){
  b.addEventListener("pointerdown",e=>{if(!running)return;e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.phantom);if(b.dataset.phantom==='decoy')pendingDecoy=true;b.setAttribute("aria-pressed","true")});
  for(const ev of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(ev,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(b.dataset.phantom)))});
  b.addEventListener("keydown",e=>{if(running&&(e.code==="Enter"||e.code==="Space")){e.preventDefault();touch.set(b.dataset.phantom,b.dataset.phantom);if(b.dataset.phantom==='decoy'&&!e.repeat)pendingDecoy=true}});
  b.addEventListener("keyup",e=>{if(e.code==="Enter"||e.code==="Space")touch.delete(b.dataset.phantom)});b.addEventListener("blur",()=>touch.delete(b.dataset.phantom));
 }
 window.addEventListener("blur",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
 sync();draw();return {enter(){sync();draw()},leave:stop};
}
