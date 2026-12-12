import {WIDTH,HEIGHT,TILE,LOADOUTS} from "./rift-engine.mjs";
// All art is original procedural Canvas geometry; no remote assets or shaders.
const palettes=[
 ["#08121a","#1e3440","#3d6670","#5cc7cc"],
 ["#10101b","#30283f","#69527e","#a68de4"],
 ["#10171a","#253b35","#4e7763","#7de1ae"],
 ["#180d16","#3c2437","#84455a","#ff8fa2"]
];
const TAU=Math.PI*2;
function poly(ctx,pts,fill,stroke){
 ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();
 if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.stroke()}
}
function glow(ctx,x,y,r,color){
 const g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,"transparent");
 ctx.fillStyle=g;ctx.fillRect(x-r,y-r,r*2,r*2);
}
function ring(ctx,x,y,r,color,width=1){
 ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.stroke();
}
function tileHash(x,y){return ((Math.imul(x+19,73856093)^Math.imul(y+73,19349663))>>>0)%100}
export function drawRift(ctx,g,W,H,running,{reduced=false}={}){
 const p=g.player,m=g.map,[floor,wall,edge,accent]=palettes[g.index],t=reduced?0:g.ticks/60;
 const camX=Math.max(0,Math.min(WIDTH-W,p.x-W/2)),camY=Math.max(0,Math.min(HEIGHT-H,p.y-H/2));
 const atmosphere=ctx.createRadialGradient(W*.48,H*.45,0,W*.48,H*.45,Math.max(W,H)*.8);
 atmosphere.addColorStop(0,wall);atmosphere.addColorStop(.55,floor);atmosphere.addColorStop(1,"#030609");
 ctx.fillStyle=atmosphere;ctx.fillRect(0,0,W,H);
 ctx.save();ctx.translate(-camX,-camY);
 const firstX=Math.max(0,Math.floor(camX/TILE)),lastX=Math.min(WIDTH/TILE,Math.ceil((camX+W)/TILE));
 const firstY=Math.max(0,Math.floor(camY/TILE)),lastY=Math.min(HEIGHT/TILE,Math.ceil((camY+H)/TILE));
 // Visible tiles only: subtle procedural floor variation and circuit traces.
 for(let y=firstY;y<lastY;y++)for(let x=firstX;x<lastX;x++){
  const a=x*TILE,b=y*TILE,h=tileHash(x,y);
  ctx.fillStyle=h<30?"#ffffff05":h>75?"#00000016":"#ffffff02";ctx.fillRect(a+1,b+1,TILE-2,TILE-2);
  ctx.strokeStyle="#ffffff08";ctx.lineWidth=1;ctx.strokeRect(a+.5,b+.5,TILE-1,TILE-1);
  if(h<15){ctx.strokeStyle=accent+"32";ctx.beginPath();ctx.moveTo(a+9,b+24);ctx.lineTo(a+24,b+24);ctx.lineTo(a+24,b+9);ctx.stroke();ctx.fillStyle=accent+"66";ctx.fillRect(a+22,b+7,4,4)}
 }
 // Architectural floor inlays, deterministic and independent of simulation.
 for(let y=firstY;y<lastY;y++)for(let x=firstX;x<lastX;x++){
  if(x%4===0&&y%4===0){const a=x*TILE,b=y*TILE;
   ctx.strokeStyle=accent+"38";ctx.lineWidth=2;ctx.beginPath();
   ctx.moveTo(a+6,b+TILE-6);ctx.lineTo(a+6,b+6);ctx.lineTo(a+TILE-6,b+6);ctx.stroke();
   ctx.fillStyle=accent+"66";ctx.fillRect(a+4,b+4,4,4);
  }
 }
 // Precomputed-style beveled architecture, with occlusion shadows.
 for(const w of m.walls){
  if(w.x+w.w<camX-20||w.x>camX+W+20||w.y+w.h<camY-20||w.y>camY+H+20)continue;
  ctx.fillStyle="#00000055";ctx.fillRect(w.x+8,w.y+10,w.w,w.h);
  const metal=ctx.createRadialGradient(w.x,w.y,0,w.x,w.y,Math.max(1,w.w,w.h));
  metal.addColorStop(0,edge);metal.addColorStop(.35,wall);metal.addColorStop(1,"#0a1018");
  ctx.fillStyle=metal;ctx.fillRect(w.x,w.y,w.w,w.h);
  poly(ctx,[[w.x,w.y],[w.x+w.w,w.y],[w.x+w.w-7,w.y+7],[w.x+7,w.y+7]],edge);
  poly(ctx,[[w.x,w.y],[w.x+7,w.y+7],[w.x+7,w.y+w.h-7],[w.x,w.y+w.h]],edge+"aa");
  poly(ctx,[[w.x,w.y+w.h],[w.x+7,w.y+w.h-7],[w.x+w.w-7,w.y+w.h-7],[w.x+w.w,w.y+w.h]],"#070b11");
  ctx.strokeStyle=edge;ctx.lineWidth=1;ctx.strokeRect(w.x+7,w.y+7,w.w-14,w.h-14);
  for(let x=w.x+16;x<w.x+w.w-12;x+=48){ctx.fillStyle=accent+"66";ctx.fillRect(x,w.y+11,12,2)}
  for(let y=w.y+24;y<w.y+w.h-12;y+=48){ctx.fillStyle=accent+"33";ctx.fillRect(w.x+11,y,2,13)}
 }
 const unlocked=g.collected.size===m.cores.length&&(!g.boss||!g.boss.hp);
 const ex=m.exit.x,ey=m.exit.y;
 glow(ctx,ex,ey,68,unlocked?"#62d6a744":"#b86f4430");
 ring(ctx,ex,ey,25,unlocked?"#7be1b0":"#bd8b6e",2);
 ctx.save();ctx.translate(ex,ey);ctx.rotate(t*.6);ctx.strokeStyle=unlocked?"#a5f8ce":"#a67a5d";ctx.strokeRect(-16,-16,32,32);ctx.restore();
 ctx.font="bold 9px system-ui";ctx.textAlign="center";ctx.fillStyle=unlocked?"#b9ffda":"#d6a185";ctx.fillText(unlocked?"EXTRACT":"LOCKED",ex,ey+40);
 for(const [i,c] of m.cores.entries())if(!g.collected.has(i)){
  const bob=Math.sin(t*2+i)*4,r=17+Math.sin(t*2+i)*2;
  glow(ctx,c.x,c.y,43,"#e9b84c44");ring(ctx,c.x,c.y,r,"#d8af61",1);
  ctx.save();ctx.translate(c.x,c.y+bob);ctx.rotate(t*.6+i);
  poly(ctx,[[0,-12],[8,0],[0,12],[-8,0]],"#e6b74f","#ffe4a6");
  poly(ctx,[[0,-12],[0,12],[-8,0]],"#fff0b9");ctx.restore();
 }
 for(const d of g.drones){
  if(d.hp<=0)continue;
  const hunt=d.mode==="hunt",angle=Math.atan2(p.y-d.y,p.x-d.x);
  glow(ctx,d.x,d.y,hunt?43:28,hunt?"#ff5d6044":"#cb5a6233");
  ctx.save();ctx.translate(d.x,d.y);ctx.rotate(angle);
  poly(ctx,[[-13,-10],[8,-10],[15,0],[8,10],[-13,10],[-8,0]],"#5b2939",hunt?"#ff9e91":"#bd697a");
  ctx.fillStyle="#f99e95";ctx.fillRect(4,-4,7,8);
  ctx.fillStyle="#d77c82";ctx.fillRect(-10,-12,6,3);ctx.fillRect(-10,9,6,3);
  ctx.restore();if(hunt)ring(ctx,d.x,d.y,17,"#ed727777");
  if(d.hp>1){ctx.fillStyle="#f7a39c";ctx.fillRect(d.x-8,d.y-20,16,2)}
 }
 if(g.boss&&g.boss.hp>0){
  const b=g.boss,shield=g.collected.size!==m.cores.length;
  glow(ctx,b.x,b.y,110,b.phase===2?"#ff476655":"#b15bea44");
  ctx.save();ctx.translate(b.x,b.y);ctx.rotate(t*.45);
  const vertices=Array.from({length:12},(_,i)=>[Math.cos(i*TAU/12)*(i%2?27:39),Math.sin(i*TAU/12)*(i%2?27:39)]);
  poly(ctx,vertices,"#3d203c",b.phase===2?"#ff899b":"#c9a0ed");
  ring(ctx,0,0,23,"#eeb9ff",2);poly(ctx,[[0,-14],[13,0],[0,14],[-13,0]],"#e69dc5","#fff0ff");ctx.restore();
  if(shield)ring(ctx,b.x,b.y,46,"#81baff",3);
  if(b.telegraph){ring(ctx,b.x,b.y,52+(42-b.telegraph)*1.5,"#ffae8e",2);ring(ctx,b.x,b.y,58,"#ff7777",1)}
  ctx.fillStyle="#241822";ctx.fillRect(b.x-35,b.y-58,70,5);
  ctx.fillStyle="#f27d91";ctx.fillRect(b.x-35,b.y-58,70*b.hp/b.maxHp,5);
 }
 for(const b of g.bolts){glow(ctx,b.x,b.y,15,"#ff7a8c55");ctx.fillStyle="#ffcfba";ctx.beginPath();ctx.arc(b.x,b.y,4,0,TAU);ctx.fill()}
 for(const f of g.effects){
  const a=1-f.life/f.max;
  if(f.kind==="pulse"){const r=LOADOUTS[g.loadout].pulse*a;ring(ctx,f.x,f.y,Math.max(1,r),"#8fe4ff"+Math.round((1-a)*240).toString(16).padStart(2,"0"),3)}
  else{
   const color=f.kind==="core"?"#f2cc72":f.kind==="damage"?"#ff858c":"#c0eaff";
   ring(ctx,f.x,f.y,8+32*a,color+"88",2);
   if(!reduced)for(let i=0;i<7;i++){const q=i*TAU/7;ctx.fillStyle=color;ctx.fillRect(f.x+Math.cos(q)*a*35,f.y+Math.sin(q)*a*35,3*(1-a)+1,3*(1-a)+1)}
  }
 }
 glow(ctx,p.x,p.y,p.dash?76:51,p.dash?"#e4c67555":"#7ad9ff44");
 ctx.save();ctx.translate(p.x,p.y);ctx.rotate(Math.atan2(p.dy,p.dx)+Math.PI/2);
 if(p.dash){for(let n=1;n<=4;n++)poly(ctx,[[0,8+n*7],[10,20+n*7],[0,16+n*7],[-10,20+n*7]],"#d4af3733")}
 poly(ctx,[[0,-17],[9,-2],[15,11],[5,8],[0,13],[-5,8],[-15,11],[-9,-2]],p.invulnerable?"#a5d8ef":"#274c60","#b3eaff");
 poly(ctx,[[0,-13],[5,0],[0,6],[-5,0]],"#d6b96a","#ffe0a0");
 ctx.fillStyle="#70dfff";ctx.fillRect(-7,8,3,6);ctx.fillRect(4,8,3,6);ctx.restore();
 // Local illumination and a soft screen-space vignette, without hiding objectives.
 ctx.restore();const v=ctx.createRadialGradient(p.x-camX,p.y-camY,40,p.x-camX,p.y-camY,Math.max(W,H)*.78);
 v.addColorStop(0,"transparent");v.addColorStop(.5,"#02050b0a");v.addColorStop(1,"#02050b99");ctx.fillStyle=v;ctx.fillRect(0,0,W,H);
 const scale=.105,mx=W-WIDTH*scale-12,my=12;
 ctx.fillStyle="#080b10ee";ctx.fillRect(mx-5,my-5,WIDTH*scale+10,HEIGHT*scale+10);ctx.strokeStyle=edge;ctx.strokeRect(mx-5,my-5,WIDTH*scale+10,HEIGHT*scale+10);
 ctx.fillStyle=edge;for(const w of m.walls)ctx.fillRect(mx+w.x*scale,my+w.y*scale,w.w*scale,w.h*scale);
 for(const [i,c] of m.cores.entries())if(!g.collected.has(i)){ctx.fillStyle="#f0c76c";ctx.fillRect(mx+c.x*scale-2,my+c.y*scale-2,4,4)}
 ctx.fillStyle=unlocked?"#8fe1b1":"#ac8068";ctx.fillRect(mx+ex*scale-2,my+ey*scale-2,4,4);
 if(g.boss?.hp){ctx.fillStyle="#ff8ea1";ctx.fillRect(mx+g.boss.x*scale-3,my+g.boss.y*scale-3,6,6)}
 ctx.fillStyle="#9feaff";ctx.beginPath();ctx.arc(mx+p.x*scale,my+p.y*scale,3,0,TAU);ctx.fill();
 // Compact tactical HUD: real simulation state, no fabricated telemetry.
 const hudW=Math.min(250,W*.55);
 ctx.fillStyle="#060a12e8";ctx.fillRect(10,10,hudW,65);
 ctx.strokeStyle=accent+"77";ctx.strokeRect(10.5,10.5,hudW,65);
 ctx.fillStyle=accent;ctx.fillRect(10,10,3,65);
 ctx.textAlign="left";ctx.font="bold 11px system-ui";ctx.fillStyle="#f1ce83";ctx.fillText("RIFT // SECTOR 0"+(g.index+1),20,25);
 ctx.font="bold 12px system-ui";ctx.fillStyle="#e2eaf0";ctx.fillText(m.name,20,42);
 ctx.font="10px system-ui";ctx.fillStyle=accent;ctx.fillText("CORES  "+g.collected.size+" / "+m.cores.length,20,59);
 const bw=Math.max(10,hudW-105);ctx.fillStyle="#ffffff19";ctx.fillRect(94,53,bw,5);
 ctx.fillStyle="#e7c676";ctx.fillRect(94,53,bw*g.collected.size/Math.max(1,m.cores.length),5);
 ctx.strokeStyle=accent+"55";ctx.lineWidth=1;for(const [x,y,sx,sy] of [[6,6,1,1],[W-6,6,-1,1],[6,H-6,1,-1],[W-6,H-6,-1,-1]]){
  ctx.beginPath();ctx.moveTo(x+sx*18,y);ctx.lineTo(x,y);ctx.lineTo(x,y+sy*18);ctx.stroke();
 }
 if(!running||g.status!=="playing"){
  ctx.fillStyle="#05080cc9";ctx.fillRect(0,H/2-42,W,84);ctx.strokeStyle=accent+"99";ctx.beginPath();ctx.moveTo(0,H/2-42);ctx.lineTo(W,H/2-42);ctx.moveTo(0,H/2+42);ctx.lineTo(W,H/2+42);ctx.stroke();
  ctx.textAlign="center";ctx.fillStyle="#f0d18a";ctx.font="bold 22px system-ui";
  ctx.fillText(g.status==="won"?"EXTRACTION COMPLETE":g.status==="lost"?"SIGNAL LOST":"PAUSED",W/2,H/2-2);
  ctx.font="11px system-ui";ctx.fillStyle="#c1ccd3";ctx.fillText(g.status==="playing"?"RESUME WHEN READY":g.status==="won"?"SECTOR SECURED":"RETRY THIS SECTOR",W/2,H/2+21);
 }
}
