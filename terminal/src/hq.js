import {createWebGL} from "./hq-webgl.js";
import {drawPerspective} from "./hq-3d.mjs";
import {createHQ,customize,walk,nearby,enterPortal,PORTALS,WALLS,SUITS,WIDTH,HEIGHT,STEP} from "./hq-engine.mjs";
export function initHQ(navigate){
 const el=id=>document.getElementById(id),panel=el("panel-hq"),canvas=el("hq-canvas"),ctx=canvas.getContext("2d");
 const gpuCanvas=el("hq-gpu-canvas");let gpu=null,gpuAttempted=false;
 const keys={KeyW:"up",ArrowUp:"up",KeyS:"down",ArrowDown:"down",KeyA:"left",ArrowLeft:"left",KeyD:"right",ArrowRight:"right",ShiftLeft:"sprint"};
 let h=createHQ(),active=false,frame=0,last=0,acc=0,W=760,H=480;const held=new Set(),touch=new Map();
 const reduce=matchMedia("(prefers-reduced-motion: reduce)");
 function input(){return Object.fromEntries([...held].map(k=>keys[k]).concat([...touch.values()]).map(k=>[k,true]))}
 function clear(){held.clear();touch.clear();for(const b of panel.querySelectorAll("[data-hq-control]"))b.setAttribute("aria-pressed","false")}
 function enter(){const id=enterPortal(h);if(id)navigate(id)}
 function sync(){
  const p=nearby(h);el("hq-enter").disabled=!p;el("hq-enter").textContent=p?"Enter "+p.title:"Approach a portal";
  el("hq-location").textContent=p?p.title+" // "+p.subtitle:"CENTRAL ATRIUM";
  el("hq-visited").textContent=h.visited.size+"/"+PORTALS.length;
  canvas.dataset.x=h.x.toFixed(2);canvas.dataset.y=h.y.toFixed(2);canvas.dataset.ticks=String(h.ticks);
 }
 function poly(points,fill,stroke){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.stroke()}}
 function glow(x,y,r,color){const gr=ctx.createRadialGradient(x,y,0,x,y,r);gr.addColorStop(0,color);gr.addColorStop(1,"transparent");ctx.fillStyle=gr;ctx.fillRect(x-r,y-r,r*2,r*2)}
 function draw(){
  W=innerWidth<=600?480:760;H=480;const dpr=Math.min(2,devicePixelRatio||1);
  if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)}
  ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
  const mode=el("hq-projection").value;
  const world={width:WIDTH,height:HEIGHT,walls:WALLS,portals:PORTALS,suits:SUITS};
  if(mode==="gpu"){
   if(!gpuAttempted){gpuAttempted=true;try{gpu=createWebGL(gpuCanvas)}catch{gpu=null}}
   let rendered=false;
   try{rendered=Boolean(gpu&&gpu.draw(h,W,H,world,dpr))}catch{gpu=null}
   if(rendered){
    gpuCanvas.hidden=false;ctx.clearRect(0,0,W,H);miniMap();
    el("hq-render-status").textContent="WebGL depth renderer · hardware acceleration depends on device";return;
   }
  }
  gpuCanvas.hidden=true;
  el("hq-render-status").textContent=mode==="gpu"?"WebGL unavailable · software perspective fallback":mode==="perspective"?"Software perspective renderer":"Top-down tactical renderer";
  if(mode==="perspective"||mode==="gpu"){
   drawPerspective(ctx,h,W,H,{width:WIDTH,height:HEIGHT,walls:WALLS,portals:PORTALS,suits:SUITS});
   miniMap();return;
  }
  const x=Math.max(0,Math.min(WIDTH-W,h.x-W/2)),y=Math.max(0,Math.min(HEIGHT-H,h.y-H/2)),t=reduce.matches?0:h.ticks/60;
  ctx.fillStyle="#0b1118";ctx.fillRect(0,0,W,H);ctx.save();ctx.translate(-x,-y);
  // Perspective-inspired floor panels, inset architecture, illuminated corridors.
  for(let a=Math.floor(x/40)*40;a<x+W;a+=40)for(let b=Math.floor(y/40)*40;b<y+H;b+=40){
   ctx.fillStyle=((a+b)/40)%2===0?"#151e29":"#111923";ctx.fillRect(a,b,39,39);
   ctx.strokeStyle="#ffffff08";ctx.strokeRect(a+.5,b+.5,39,39);
  }
  for(const p of PORTALS){
   const middle=p.y===400,top=p.y<400,xx=p.x-(middle?80:170),yy=middle?330:top?50:505;
   ctx.fillStyle=p.color+"0c";ctx.fillRect(xx,yy,middle?160:340,middle?140:240);ctx.strokeStyle=p.color+"55";ctx.lineWidth=2;ctx.strokeRect(xx,yy,middle?160:340,middle?140:240);
   glow(p.x,p.y,105,p.color+"29");
   ctx.save();ctx.translate(p.x,p.y);ctx.rotate(t*.25);
   for(let n=0;n<3;n++){ctx.strokeStyle=p.color+(n===0?"cc":"55");ctx.lineWidth=n===0?3:1;ctx.beginPath();ctx.arc(0,0,33+n*9,n*.6,n*.6+Math.PI*1.6);ctx.stroke()}
   ctx.restore();ctx.fillStyle=p.color;ctx.font="bold 15px system-ui";ctx.textAlign="center";ctx.fillText(p.title,p.x,p.y-75);
   ctx.font="11px system-ui";ctx.fillStyle="#bfcbd4";ctx.fillText(p.subtitle,p.x,p.y+75);
   if(h.visited.has(p.id)){ctx.fillStyle=p.color;ctx.fillText("VISITED",p.x,p.y+91)}
  }
  ctx.strokeStyle="#a58a4950";ctx.lineWidth=2;ctx.setLineDash([8,10]);ctx.beginPath();ctx.moveTo(80,400);ctx.lineTo(1200,400);ctx.stroke();ctx.setLineDash([]);
  for(const w of WALLS){
   ctx.fillStyle="#0008";ctx.fillRect(w.x+8,w.y+10,w.w,w.h);ctx.fillStyle="#253441";ctx.fillRect(w.x,w.y,w.w,w.h);
   poly([[w.x,w.y],[w.x+w.w,w.y],[w.x+w.w-6,w.y+6],[w.x+6,w.y+6]],"#60727c");
   ctx.strokeStyle="#8c9b9f44";ctx.strokeRect(w.x+4,w.y+4,w.w-8,w.h-8);
  }
  glow(640,400,150,"#d4af3729");ctx.save();ctx.translate(640,400);
  ctx.strokeStyle="#e7c676";ctx.lineWidth=2;ctx.beginPath();ctx.arc(0,0,33,0,Math.PI*2);ctx.stroke();ctx.fillStyle="#e7c676";ctx.font="bold 27px system-ui";ctx.textAlign="center";ctx.fillText("S",0,9);ctx.restore();
  const c=SUITS[h.suit];glow(h.x,h.y,42,c+"44");
  ctx.save();ctx.translate(h.x,h.y);ctx.rotate(Math.atan2(h.dy,h.dx)+Math.PI/2);
  if(h.armor==="heavy")ctx.scale(1.18,1);if(h.armor==="recon")ctx.scale(.86,1);
  ctx.fillStyle="#0008";ctx.beginPath();ctx.ellipse(3,6,15,13,0,0,Math.PI*2);ctx.fill();
  // Armored humanoid silhouette, directional visor and shoulder plates.
  poly([[-10,-5],[-17,0],[-12,10],[-6,5],[6,5],[12,10],[17,0],[10,-5]],"#283b4e",c);
  poly([[-7,4],[-9,17],[-2,17],[0,8],[2,17],[9,17],[7,4]],"#192b39",c);
  ctx.fillStyle="#3b5265";ctx.fillRect(-7,-10,14,14);
  ctx.beginPath();ctx.arc(0,-9,8,0,Math.PI*2);ctx.fill();ctx.strokeStyle=c;ctx.stroke();
  ctx.fillStyle=c;ctx.fillRect(-5,-13,10,3);ctx.restore();
  if(h.aura==="halo"){ctx.strokeStyle=c;ctx.beginPath();ctx.arc(h.x,h.y,24,0,Math.PI*2);ctx.stroke()}
  if(h.aura==="ion"){ctx.fillStyle=c;ctx.fillRect(h.x-22,h.y-2,4,4);ctx.fillRect(h.x+18,h.y-2,4,4)}
  ctx.restore();miniMap();
 }
 function miniMap(){
  const m=.09,mx=W-WIDTH*m-10,my=10;ctx.fillStyle="#070b10e8";ctx.fillRect(mx-4,my-4,WIDTH*m+8,HEIGHT*m+8);
  ctx.fillStyle="#455868";for(const w of WALLS)ctx.fillRect(mx+w.x*m,my+w.y*m,w.w*m,w.h*m);
  for(const p of PORTALS){ctx.fillStyle=p.color;ctx.fillRect(mx+p.x*m-2,my+p.y*m-2,4,4)}ctx.fillStyle="#fff";ctx.fillRect(mx+h.x*m-2,my+h.y*m-2,4,4);
 }
 function stop(){active=false;cancelAnimationFrame(frame);clear();last=acc=0;if(!panel.hidden){sync();draw()}}
 function loop(t){if(!active||panel.hidden||document.hidden){stop();return}if(last)acc+=Math.min(.1,(t-last)/1000);last=t;while(acc>=STEP){walk(h,input());acc-=STEP}sync();draw();frame=requestAnimationFrame(loop)}
 function start(){if(active||panel.hidden||document.hidden)return;active=true;last=acc=0;sync();draw();frame=requestAnimationFrame(loop)}
 for(const id of ["hq-projection","hq-armor","hq-aura"])el(id).addEventListener("change",()=>{customize(h,el("hq-armor").value,el("hq-aura").value);draw()});
 el("hq-enter").addEventListener("click",enter);el("hq-suit").addEventListener("change",()=>{h.suit=el("hq-suit").value;draw()});
 canvas.addEventListener("pointerdown",()=>canvas.focus({preventScroll:true}));
 canvas.addEventListener("keydown",e=>{if(e.code==="KeyE"||e.code==="Enter"){e.preventDefault();enter()}else if(keys[e.code]){e.preventDefault();if(active)held.add(e.code)}});
 canvas.addEventListener("blur",()=>held.clear());window.addEventListener("keyup",e=>held.delete(e.code));
 for(const b of panel.querySelectorAll("[data-hq-control]")){
  b.addEventListener("pointerdown",e=>{e.preventDefault();b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.hqControl);b.setAttribute("aria-pressed","true")});
  for(const event of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(event,e=>{touch.delete(e.pointerId);b.setAttribute("aria-pressed",String([...touch.values()].includes(b.dataset.hqControl)))});
  b.addEventListener("keydown",e=>{if(e.code==="Space"||e.code==="Enter"){e.preventDefault();touch.set(b.dataset.hqControl,b.dataset.hqControl)}});
  b.addEventListener("keyup",e=>{if(e.code==="Space"||e.code==="Enter")touch.delete(b.dataset.hqControl)});
  b.addEventListener("blur",()=>touch.delete(b.dataset.hqControl));
 }
 window.addEventListener("blur",stop);window.addEventListener("focus",()=>{if(!panel.hidden)start()});
 document.addEventListener("visibilitychange",()=>{if(document.hidden)stop();else if(!panel.hidden)start()});
 sync();draw();return {enter(){start();canvas.focus({preventScroll:true})},leave:stop,equip(v){if(!Object.hasOwn(SUITS,v.suit))throw Error("Invalid suit");customize(h,v.armor,v.aura);h.suit=v.suit;el("hq-suit").value=v.suit;el("hq-armor").value=v.armor;el("hq-aura").value=v.aura;draw()}};
}
