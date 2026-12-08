// PHANTOM ZERO: a deterministic fictional stealth adventure.
// Movement, patrol awareness, decoys and extraction share the same simulation.
export const W=800,H=520,STEP=1/60,R=11;
export const SECTORS=[
 {name:"THE GHOST ARCHIVE",walls:[[300,105,32,310],[515,0,32,180],[515,340,32,180]],spawn:[65,260],cores:[[195,65],[425,260],[710,450]],exit:[745,65],guards:[[215,165,215,355],[435,90,435,430],[665,180,665,340]]},
 {name:"THE SILENT CITADEL",walls:[[210,0,32,190],[210,330,32,190],[390,130,32,260],[565,0,32,190],[565,330,32,190]],spawn:[65,260],cores:[[120,80],[320,450],[490,75],[705,450]],exit:[745,65],guards:[[130,180,130,340],[310,100,310,420],[490,180,490,340],[690,165,690,355]]}
];
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
export function blocked(x,y,walls,r=R){return x<r||x>W-r||y<r||y>H-r||walls.some(([a,b,w,h])=>(x-clamp(x,a,a+w))**2+(y-clamp(y,b,b+h))**2<r*r)}
export function visible(a,b,walls){const n=Math.ceil(dist(a,b)/5);for(let i=1;i<n;i++)if(blocked(a.x+(b.x-a.x)*i/n,a.y+(b.y-a.y)*i/n,walls,1))return false;return true}
export function createPhantom(index=0){
 const map=SECTORS[index];if(!map)throw Error("Unknown sector.");
 return {index,map,p:{x:map.spawn[0],y:map.spawn[1],facing:0},guards:map.guards.map(([x,y,bx,by])=>({x,y,ax:x,ay:y,bx,by,target:1,angle:Math.atan2(by-y,bx-x),alert:0,state:"patrol",investigate:null})),
  cores:new Set(),ticks:0,noise:null,decoys:2,decoyLatch:false,status:"playing",alarm:0,peak:0,detected:0};
}
function move(p,dx,dy,speed,walls){const m=Math.hypot(dx,dy);if(m<.01)return;const d=Math.min(m,speed*STEP);dx*=d/m;dy*=d/m;if(!blocked(p.x+dx,p.y,walls))p.x+=dx;if(!blocked(p.x,p.y+dy,walls))p.y+=dy}
export function stepPhantom(g,input={}){
 if(g.status!=="playing")return g;
 g.ticks++;const p=g.p,dx=Number(Boolean(input.right))-Number(Boolean(input.left)),dy=Number(Boolean(input.down))-Number(Boolean(input.up));
 if(dx||dy){p.facing=Math.atan2(dy,dx);move(p,dx*1000,dy*1000,input.crouch?82:158,g.map.walls)}
 if(input.decoy&&!g.decoyLatch&&g.decoys){g.decoys--;const x=clamp(p.x+Math.cos(p.facing)*90,15,W-15),y=clamp(p.y+Math.sin(p.facing)*90,15,H-15);g.noise={x,y,life:180}}
 g.decoyLatch=Boolean(input.decoy);
 if(g.noise&&--g.noise.life<=0)g.noise=null;
 let alarm=0;
 for(const guard of g.guards){
  const d=dist(guard,p),angle=Math.atan2(p.y-guard.y,p.x-guard.x);
  const diff=Math.atan2(Math.sin(angle-guard.angle),Math.cos(angle-guard.angle));
  const seen=d<(input.crouch?95:155)&&Math.abs(diff)<.58&&visible(guard,p,g.map.walls);
  const heard=Boolean(dx||dy)&&!input.crouch&&d<55&&visible(guard,p,g.map.walls);
  if(seen||heard){guard.alert=Math.min(100,guard.alert+(seen?1.8:.65));guard.investigate={x:p.x,y:p.y};guard.state="search"}
  else guard.alert=Math.max(0,guard.alert-.65);
  if(g.noise&&dist(guard,g.noise)<175){guard.investigate={x:g.noise.x,y:g.noise.y};guard.state="decoy"}
  if(guard.alert>=100){g.status="lost";g.detected++;g.alarm=100;return g}
  if(guard.investigate&&dist(guard,guard.investigate)<12){guard.investigate=null;guard.state="patrol"}
  const target=guard.investigate||{x:guard.target?guard.bx:guard.ax,y:guard.target?guard.by:guard.ay};
  if(!guard.investigate&&dist(guard,target)<4)guard.target=1-guard.target;
  else{const x=target.x-guard.x,y=target.y-guard.y;if(Math.hypot(x,y)>1)guard.angle=Math.atan2(y,x);move(guard,x,y,guard.state==="patrol"?48:70,g.map.walls)}
  alarm=Math.max(alarm,guard.alert);
 }
 g.alarm=alarm;g.peak=Math.max(g.peak,alarm);
 g.map.cores.forEach(([x,y],i)=>{if(dist(p,{x,y})<=22)g.cores.add(i)});
 if(g.cores.size===g.map.cores.length&&dist(p,{x:g.map.exit[0],y:g.map.exit[1]})<25)g.status="won";
 return g;
}
