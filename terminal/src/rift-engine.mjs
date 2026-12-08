import {generateSector,parseSeed} from "./infinite.mjs";
// RIFT: deterministic fixed-step top-down action game. No network or official rewards.
export const STEP=1/60, TILE=48, COLS=21, ROWS=15, WIDTH=COLS*TILE, HEIGHT=ROWS*TILE;
export const RADIUS=12;
export const LOADOUTS=Object.freeze({
 scout:Object.freeze({name:"PHANTOM",speed:176,hp:3,pulse:135,recharge:48,dash:90}),
 aegis:Object.freeze({name:"AEGIS",speed:150,hp:4,pulse:150,recharge:54,dash:105}),
 striker:Object.freeze({name:"NEMESIS",speed:164,hp:3,pulse:185,recharge:32,dash:90})
});
const layouts=[
 {name:"THE SILENT VAULT",walls:[[5,1,1,5],[5,8,1,6],[10,3,1,7],[15,1,1,5],[15,8,1,6],[7,11,6,1]],
 cores:[[3,12],[8,2],[13,12],[18,3]],exit:[19,13],patrols:[[[2,7],[4,7]],[[7,6],[9,6]],[[12,7],[14,7]],[[17,8],[19,8]]]},
 {name:"THE FRACTURE",walls:[[4,3,7,1],[4,10,7,1],[7,5,1,4],[13,1,1,5],[13,9,1,5],[16,4,4,1],[16,10,4,1]],
 cores:[[2,12],[9,6],[12,2],[17,7],[19,12]],exit:[19,13],patrols:[[[2,5],[2,9]],[[9,5],[9,9]],[[12,7],[15,7]],[[18,5],[18,9]]]},
 {name:"EVENT HORIZON",walls:[[4,1,1,5],[4,9,1,5],[8,3,1,9],[12,1,1,5],[12,9,1,5],[16,3,1,9]],
 cores:[[2,12],[6,2],[10,12],[14,2],[18,12]],exit:[19,13],patrols:[[[2,5],[2,9]],[[6,5],[6,9]],[[10,5],[10,9]],[[14,5],[14,9]],[[18,5],[18,9]]]},
 {name:"NEMESIS CORE",walls:[[5,3,2,2],[14,3,2,2],[5,10,2,2],[14,10,2,2]],
 cores:[[2,3],[18,3],[2,12],[18,12]],exit:[19,13],patrols:[[[2,6],[4,6]],[[17,6],[19,6]],[[8,12],[12,12]]],boss:[10,7]}
];
const center=([x,y])=>({x:(x+.5)*TILE,y:(y+.5)*TILE});
export function level(index,seed=null){
 const l=seed===null?layouts[index]:generateSector(seed);if(!l)throw Error("Invalid sector");
 const walls=[{x:0,y:0,w:WIDTH,h:TILE},{x:0,y:HEIGHT-TILE,w:WIDTH,h:TILE},{x:0,y:TILE,w:TILE,h:HEIGHT-2*TILE},{x:WIDTH-TILE,y:TILE,w:TILE,h:HEIGHT-2*TILE},
 ...l.walls.map(([x,y,w,h])=>({x:x*TILE,y:y*TILE,w:w*TILE,h:h*TILE}))];
 return {name:l.name,walls,cores:l.cores.map(center),exit:center(l.exit),patrols:l.patrols.map(p=>p.map(center)),spawn:center([1,1]),boss:l.boss?center(l.boss):null,seed:l.seed??null,generator:l.generator??null};
}
export const LEVELS=layouts.length;
export function blocked(x,y,walls,r=RADIUS){
 return walls.some(w=>{const px=Math.max(w.x,Math.min(x,w.x+w.w)),py=Math.max(w.y,Math.min(y,w.y+w.h));return (x-px)**2+(y-py)**2<r*r});
}
export function createGame(index=0,loadout="scout",seed=null){
 const map=level(index,seed===null?null:parseSeed(seed)),kit=LOADOUTS[loadout];if(!kit)throw Error("Invalid loadout");
 return {index,map,loadout,player:{...map.spawn,hp:kit.hp,maxHp:kit.hp,invulnerable:0,dash:0,cooldown:0,pulse:0,dx:1,dy:0},
 drones:map.patrols.map(([a,b],id)=>({id,...a,a,b,target:1,hp:index>=2?2:1,mode:"patrol"})),
 boss:map.boss?{...map.boss,hp:12,maxHp:12,clock:0,phase:1,telegraph:0}:null,
 bolts:[],effects:[],defeated:0,collected:new Set(),ticks:0,status:"playing",dashLatch:false};
}
function moveBody(p,dx,dy,walls,r){
 // Axis-separated swept substeps prevent tunneling and permit wall sliding.
 const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/5));
 for(let i=0;i<steps;i++){
  if(!blocked(p.x+dx/steps,p.y,walls,r))p.x+=dx/steps;
  if(!blocked(p.x,p.y+dy/steps,walls,r))p.y+=dy/steps;
 }
}
const near=(a,b,r)=>Math.hypot(a.x-b.x,a.y-b.y)<r;
export function lineClear(a,b,walls){
 const d=Math.hypot(b.x-a.x,b.y-a.y),n=Math.ceil(d/8);
 for(let i=1;i<n;i++)if(blocked(a.x+(b.x-a.x)*i/n,a.y+(b.y-a.y)*i/n,walls,2))return false;
 return true;
}
function effect(g,kind,x,y){if(g.effects.length<80)g.effects.push({kind,x,y,life:kind==="pulse"?18:25,max:kind==="pulse"?18:25})}
function hurt(g,fast){
 const p=g.player;if(p.invulnerable||fast)return;
 p.hp--;p.invulnerable=90;effect(g,"damage",p.x,p.y);if(p.hp<=0)g.status="lost";
}
function fire(g,angle,speed){
 if(g.bolts.length>=96)return;
 const b=g.boss;g.bolts.push({x:b.x,y:b.y,dx:Math.cos(angle)*speed,dy:Math.sin(angle)*speed,life:240});
}
function bossTick(g,fast){
 const b=g.boss,p=g.player;
 if(b&&b.hp>0&&g.collected.size===g.map.cores.length){
  b.phase=b.hp<=6?2:1;b.clock++;
  const cycle=b.phase===2?105:150,at=b.clock%cycle;
  b.telegraph=at>=cycle-42?cycle-at:0;
  if(at===0){
   const aim=Math.atan2(p.y-b.y,p.x-b.x),count=b.phase===2?12:8;
   for(let n=0;n<count;n++)fire(g,aim+n*Math.PI*2/count,b.phase===2?220:160);
   effect(g,"burst",b.x,b.y);
  }
  if(near(p,b,40))hurt(g,fast);
 }
 const live=[];
 for(const bolt of g.bolts){
  bolt.life--;const next={x:bolt.x+bolt.dx*STEP,y:bolt.y+bolt.dy*STEP};
  if(bolt.life<=0||!lineClear(bolt,next,g.map.walls)||blocked(next.x,next.y,g.map.walls,5))continue;
  Object.assign(bolt,next);
  if(near(p,bolt,17)){hurt(g,fast);continue}
  live.push(bolt);
 }
 g.bolts=live;
}
export function step(g,input={}){
 if(g.status!=="playing")return g;
 g.ticks++;const p=g.player,kit=LOADOUTS[g.loadout];
 g.effects=g.effects.filter(f=>--f.life>0);p.pulse=Math.max(0,p.pulse-1);
 p.invulnerable=Math.max(0,p.invulnerable-1);p.cooldown=Math.max(0,p.cooldown-1);
 let x=Number(Boolean(input.right))-Number(Boolean(input.left)),y=Number(Boolean(input.down))-Number(Boolean(input.up));
 const m=Math.hypot(x,y);if(m){x/=m;y/=m;p.dx=x;p.dy=y}
 if(input.dash&&!g.dashLatch&&!p.cooldown){p.dash=12;p.cooldown=kit.dash}
 g.dashLatch=Boolean(input.dash);
 const fast=p.dash>0;
 if(fast){x=p.dx;y=p.dy;p.dash--}
 moveBody(p,x*(fast?460:kit.speed)*STEP,y*(fast?460:kit.speed)*STEP,g.map.walls,RADIUS);
 if(input.attack&&!p.pulse){
  p.pulse=kit.recharge;effect(g,"pulse",p.x,p.y);
  for(const d of g.drones)if(d.hp>0&&near(p,d,kit.pulse)&&lineClear(p,d,g.map.walls)){
   d.hp--;effect(g,"hit",d.x,d.y);if(!d.hp)g.defeated++;
  }
  const b=g.boss;
  if(b&&b.hp>0&&g.collected.size===g.map.cores.length&&near(p,b,kit.pulse)&&lineClear(p,b,g.map.walls)){
   b.hp--;effect(g,"hit",b.x,b.y);if(!b.hp){g.defeated++;g.bolts=[];effect(g,"burst",b.x,b.y)}
  }
 }
 for(const d of g.drones){
  if(d.hp<=0)continue;
  const sees=near(d,p,155+g.index*15)&&lineClear(d,p,g.map.walls);
  d.mode=sees?"hunt":"patrol";
  const target=sees?p:d.target?d.b:d.a,dx=target.x-d.x,dy=target.y-d.y,dist=Math.hypot(dx,dy),speed=(sees?106+g.index*14:65+g.index*13)*STEP;
  if(dist<=speed&&!sees){d.x=target.x;d.y=target.y;d.target=1-d.target}
  else if(dist>0)moveBody(d,dx/dist*Math.min(speed,dist),dy/dist*Math.min(speed,dist),g.map.walls,10);
  if(near(p,d,24))hurt(g,fast);
  if(g.status==="lost")return g;
 }
 g.map.cores.forEach((c,i)=>{if(!g.collected.has(i)&&near(p,c,23)){g.collected.add(i);p.hp=Math.min(p.maxHp,p.hp+1);effect(g,"core",c.x,c.y)}});
 bossTick(g,fast);
 if(g.status==="lost")return g;
 if(g.collected.size===g.map.cores.length&&(!g.boss||g.boss.hp===0)&&near(p,g.map.exit,24))g.status="won";
 return g;
}
export function advanceSector(g){
 if(g.map.seed||g.status!=="won"||g.index+1>=LEVELS)throw Error("Sector not available.");
 return createGame(g.index+1,g.loadout);
}
export function snapshot(g){
 return {sector:g.index+1,position:{x:g.player.x,y:g.player.y},hp:g.player.hp,cores:g.collected.size,total:g.map.cores.length,
 ticks:g.ticks,status:g.status,dashReady:g.player.cooldown===0,pulseReady:g.player.pulse===0,maxHp:g.player.maxHp,defeated:g.defeated,boss:g.boss?{hp:g.boss.hp,maxHp:g.boss.maxHp,phase:g.boss.phase,shielded:g.collected.size!==g.map.cores.length}:null};
}
