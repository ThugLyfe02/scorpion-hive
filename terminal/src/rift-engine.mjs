// RIFT: deterministic fixed-step top-down action game. No network or official rewards.
export const STEP=1/60, TILE=48, COLS=21, ROWS=15, WIDTH=COLS*TILE, HEIGHT=ROWS*TILE;
export const RADIUS=12;
const layouts=[
 {name:"THE SILENT VAULT",walls:[[5,1,1,5],[5,8,1,6],[10,3,1,7],[15,1,1,5],[15,8,1,6],[7,11,6,1]],
 cores:[[3,12],[8,2],[13,12],[18,3]],exit:[19,13],patrols:[[[2,7],[4,7]],[[7,6],[9,6]],[[12,7],[14,7]],[[17,8],[19,8]]]},
 {name:"THE FRACTURE",walls:[[4,3,7,1],[4,10,7,1],[7,5,1,4],[13,1,1,5],[13,9,1,5],[16,4,4,1],[16,10,4,1]],
 cores:[[2,12],[9,6],[12,2],[17,7],[19,12]],exit:[19,13],patrols:[[[2,5],[2,9]],[[9,5],[9,9]],[[12,7],[15,7]],[[18,5],[18,9]]]},
 {name:"EVENT HORIZON",walls:[[4,1,1,5],[4,9,1,5],[8,3,1,9],[12,1,1,5],[12,9,1,5],[16,3,1,9]],
 cores:[[2,12],[6,2],[10,12],[14,2],[18,12]],exit:[19,13],patrols:[[[2,5],[2,9]],[[6,5],[6,9]],[[10,5],[10,9]],[[14,5],[14,9]],[[18,5],[18,9]]]}
];
const center=([x,y])=>({x:(x+.5)*TILE,y:(y+.5)*TILE});
export function level(index){
 const l=layouts[index];if(!l)throw Error("Invalid sector");
 const walls=[{x:0,y:0,w:WIDTH,h:TILE},{x:0,y:HEIGHT-TILE,w:WIDTH,h:TILE},{x:0,y:TILE,w:TILE,h:HEIGHT-2*TILE},{x:WIDTH-TILE,y:TILE,w:TILE,h:HEIGHT-2*TILE},
 ...l.walls.map(([x,y,w,h])=>({x:x*TILE,y:y*TILE,w:w*TILE,h:h*TILE}))];
 return {name:l.name,walls,cores:l.cores.map(center),exit:center(l.exit),patrols:l.patrols.map(p=>p.map(center)),spawn:center([1,1])};
}
export const LEVELS=layouts.length;
export function blocked(x,y,walls,r=RADIUS){
 return walls.some(w=>{const px=Math.max(w.x,Math.min(x,w.x+w.w)),py=Math.max(w.y,Math.min(y,w.y+w.h));return (x-px)**2+(y-py)**2<r*r});
}
export function createGame(index=0){
 const map=level(index);
 return {index,map,player:{...map.spawn,hp:3,invulnerable:0,dash:0,cooldown:0,dx:1,dy:0},
 drones:map.patrols.map(([a,b],id)=>({id,...a,a,b,target:1})),
 collected:new Set(),ticks:0,status:"playing",dashLatch:false};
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
export function step(g,input={}){
 if(g.status!=="playing")return g;
 g.ticks++;const p=g.player;
 p.invulnerable=Math.max(0,p.invulnerable-1);p.cooldown=Math.max(0,p.cooldown-1);
 let x=Number(Boolean(input.right))-Number(Boolean(input.left)),y=Number(Boolean(input.down))-Number(Boolean(input.up));
 const m=Math.hypot(x,y);if(m){x/=m;y/=m;p.dx=x;p.dy=y}
 if(input.dash&&!g.dashLatch&&!p.cooldown){p.dash=12;p.cooldown=90}
 g.dashLatch=Boolean(input.dash);
 const fast=p.dash>0;
 if(fast){x=p.dx;y=p.dy;p.dash--}
 moveBody(p,x*(fast?460:176)*STEP,y*(fast?460:176)*STEP,g.map.walls,RADIUS);
 for(const d of g.drones){
  const target=d.target?d.b:d.a,dx=target.x-d.x,dy=target.y-d.y,dist=Math.hypot(dx,dy),speed=(65+g.index*13)*STEP;
  if(dist<=speed){d.x=target.x;d.y=target.y;d.target=1-d.target}
  else moveBody(d,dx/dist*speed,dy/dist*speed,g.map.walls,10);
  if(!p.invulnerable&&!fast&&near(p,d,24)){p.hp--;p.invulnerable=90;if(!p.hp){g.status="lost";return g}}
 }
 g.map.cores.forEach((c,i)=>{if(near(p,c,23))g.collected.add(i)});
 if(g.collected.size===g.map.cores.length&&near(p,g.map.exit,24))g.status="won";
 return g;
}
export function advanceSector(g){
 if(g.status!=="won"||g.index+1>=LEVELS)throw Error("Sector not available.");
 return createGame(g.index+1);
}
export function snapshot(g){
 return {sector:g.index+1,position:{x:g.player.x,y:g.player.y},hp:g.player.hp,cores:g.collected.size,total:g.map.cores.length,
 ticks:g.ticks,status:g.status,dashReady:g.player.cooldown===0};
}
