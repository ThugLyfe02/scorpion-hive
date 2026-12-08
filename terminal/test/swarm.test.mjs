import test from "node:test";import assert from "node:assert/strict";
import {createSwarm,swarmStep,upgrade,MAX_WAVES,W,H} from "../src/swarm-engine.mjs";
test("continuous movement, boundaries, recharge and damage",()=>{
 const g=createSwarm(),x=g.x;for(let i=0;i<20;i++)swarmStep(g,{right:true,attack:true});assert.ok(g.x>x);assert.ok(g.charge>0);
 for(let i=0;i<200;i++)swarmStep(g,{right:true,attack:true});assert.ok(g.x<=W-14);assert.ok(g.y<=H-14);
 const h=createSwarm();h.enemies=[{x:h.x,y:h.y,hp:2,maxHp:2,r:12,type:"drone"}];swarmStep(h);assert.equal(h.hp,4);swarmStep(h);assert.equal(h.hp,4);
});
test("earned upgrade gates and duplicate protection",()=>{
 const g=createSwarm();assert.throws(()=>upgrade(g,"rapid"));g.spawned=6;swarmStep(g);assert.equal(g.status,"upgrade");
 upgrade(g,"rapid");assert.equal(g.wave,2);assert.equal(g.interval,32);assert.throws(()=>upgrade(g,"armor"));
});
test("complete all six waves with real held inputs and earned upgrades",()=>{
 const g=createSwarm();
 for(let i=0;i<30000&&g.status!=="won"&&g.status!=="lost";i++){
  if(g.status==="upgrade"){upgrade(g,g.wave===1?"reach":g.wave%2===0?"rapid":"armor");continue}
  const a=Math.atan2(g.y-H/2,g.x-W/2),radius=Math.hypot(g.x-W/2,g.y-H/2);
  const x=Math.cos(a+Math.PI/2)*.65+Math.cos(a)*(radius<120?.5:-.5),y=Math.sin(a+Math.PI/2)*.65+Math.sin(a)*(radius<120?.5:-.5);
  swarmStep(g,{right:x>.15,left:x<-.15,down:y>.15,up:y<-.15,attack:true});
 }
 assert.equal(g.status,"won","wave "+g.wave+" hp "+g.hp);assert.equal(g.wave,MAX_WAVES);assert.equal(g.upgrades.length,5);assert.equal(g.kills,66);
});

test("adaptive director changes only at completed wave boundaries and caps tier",()=>{
 const g=createSwarm("adaptive");g.hp=3;g.spawned=6;
 swarmStep(g);assert.equal(g.status,"upgrade");assert.equal(g.tier,0);
 assert.equal(g.history[0].damage,2);upgrade(g,"armor");
 assert.equal(g.wave,2);assert.equal(g.tier,0);
 g.spawned=6;swarmStep(g);assert.equal(g.tier,1);
 upgrade(g,"rapid");g.spawned=10;swarmStep(g);assert.equal(g.tier,2);
 upgrade(g,"rapid");g.spawned=14;swarmStep(g);assert.equal(g.tier,2);
 assert.throws(()=>createSwarm("invalid"));
});
