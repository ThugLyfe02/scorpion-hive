// GENESIS HQ: local explorable campus, separate from authenticated member state.
export const WIDTH=1280,HEIGHT=800,STEP=1/60,RADIUS=13;
export const PORTALS=Object.freeze([
 {id:"rift",title:"RIFT",subtitle:"Combat hangar",x:220,y:175,color:"#70deff"},
 {id:"gravity",title:"GRAVITY ZERO",subtitle:"Orbital raceway",x:640,y:175,color:"#b6a2ff"},
 {id:"swarm",title:"THE SWARM",subtitle:"Defense simulator",x:1060,y:175,color:"#ff997f"},
 {id:"scenario",title:"BLACK SWAN",subtitle:"Scenario theatre",x:220,y:625,color:"#e7c676"},
 {id:"transfer",title:"POLYMATH",subtitle:"Reasoning laboratory",x:640,y:625,color:"#91ddc1"},
 {id:"linked",title:"NEXUS",subtitle:"Official member terminal",x:1060,y:625,color:"#e7c676"}
]);
export const WALLS=Object.freeze([
 {x:0,y:0,w:WIDTH,h:36},{x:0,y:HEIGHT-36,w:WIDTH,h:36},{x:0,y:36,w:36,h:HEIGHT-72},{x:WIDTH-36,y:36,w:36,h:HEIGHT-72},
 ...[430,850].flatMap(x=>[{x:x-12,y:36,w:24,h:230},{x:x-12,y:534,w:24,h:230}]),
 {x:556,y:350,w:168,h:100}
]);
export const SUITS=Object.freeze({phantom:"#84dcff",aegis:"#9fe0a5",nemesis:"#ff9db2",foundry:"#e7c676"});
export const ARMOR=Object.freeze(["standard","heavy","recon"]),AURAS=Object.freeze(["none","halo","ion"]);
export function customize(h,armor,aura){if(!ARMOR.includes(armor)||!AURAS.includes(aura))throw Error("Invalid cosmetic selection");h.armor=armor;h.aura=aura;return h}
export function createHQ(suit="phantom"){if(!Object.hasOwn(SUITS,suit))throw Error("Unknown suit");return {x:640,y:505,dx:0,dy:-1,ticks:0,suit,armor:"standard",aura:"none",visited:new Set()}}
export function collision(x,y){
 return WALLS.some(w=>{const a=Math.max(w.x,Math.min(x,w.x+w.w)),b=Math.max(w.y,Math.min(y,w.y+w.h));return (a-x)**2+(b-y)**2<RADIUS**2});
}
export function nearby(h){return PORTALS.find(p=>Math.hypot(p.x-h.x,p.y-h.y)<=60)||null}
export function walk(h,input={}){
 let x=Number(Boolean(input.right))-Number(Boolean(input.left)),y=Number(Boolean(input.down))-Number(Boolean(input.up));
 const m=Math.hypot(x,y);if(m){x/=m;y/=m;h.dx=x;h.dy=y}
 const v=(input.sprint?270:180)*STEP;
 if(!collision(h.x+x*v,h.y))h.x+=x*v;
 if(!collision(h.x,h.y+y*v))h.y+=y*v;
 h.ticks++;return h;
}
export function enterPortal(h){const p=nearby(h);if(!p)return null;h.visited.add(p.id);return p.id}
