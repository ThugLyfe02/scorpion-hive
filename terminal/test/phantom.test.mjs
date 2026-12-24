import test from "node:test";
import assert from "node:assert/strict";
import {createPhantom,stepPhantom,blocked,visible,SECTORS} from "../src/phantom-engine.mjs";
test("guard vision is occluded, crouch reduces detection, and decoys are edge-triggered",()=>{
 const a=createPhantom();assert.equal(visible({x:280,y:260},{x:360,y:260},a.map.walls),false);
 a.guards=[{x:100,y:260,ax:100,ay:260,bx:100,by:260,target:1,angle:0,alert:0,state:"patrol",investigate:null}];a.p.x=220;
 stepPhantom(a,{crouch:true});assert.equal(a.alarm,0);
 stepPhantom(a);assert.ok(a.alarm>0);
 stepPhantom(a,{decoy:true});stepPhantom(a,{decoy:true});assert.equal(a.decoys,1);
 stepPhantom(a);stepPhantom(a,{decoy:true});assert.equal(a.decoys,0);
});
test("movement cannot tunnel through walls and all cores and exits are geometrically reachable",()=>{
 for(let index=0;index<SECTORS.length;index++){
  const g=createPhantom(index),q=[g.map.spawn],seen=new Set([g.map.spawn.join(",")]);
  while(q.length){const [x,y]=q.shift();for(const [dx,dy] of [[5,0],[-5,0],[0,5],[0,-5]]){const a=x+dx,b=y+dy,k=a+","+b;if(seen.has(k)||blocked(a,b,g.map.walls))continue;seen.add(k);q.push([a,b])}}
  for(const [x,y] of [...g.map.cores,g.map.exit])assert.ok(seen.has(x+","+y));
  const x=g.p.x;for(let i=0;i<12;i++)stepPhantom(g,{right:true,crouch:true});assert.ok(g.p.x>x);
 }
});
test("sustained unobstructed exposure causes defeat, extraction requires every core",()=>{
 const g=createPhantom();g.guards=[{x:100,y:260,ax:100,ay:260,bx:100,by:260,target:1,angle:0,alert:0,state:"patrol",investigate:null}];g.p.x=220;
 for(let i=0;i<120&&g.status==="playing";i++)stepPhantom(g);
 assert.equal(g.status,"lost");
 const h=createPhantom();h.guards=[];h.p.x=h.map.exit[0];h.p.y=h.map.exit[1];stepPhantom(h);assert.equal(h.status,"playing");
 for(const [x,y] of h.map.cores){h.p.x=x;h.p.y=y;stepPhantom(h)}
 h.p.x=h.map.exit[0];h.p.y=h.map.exit[1];stepPhantom(h);assert.equal(h.status,"won");
});
