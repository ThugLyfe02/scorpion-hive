import test from "node:test";import assert from "node:assert/strict";
import {createRace,stepRace,gate,onTrack,TRACKS,ghostAt,ghostRecord,raceTime} from "../src/gravity-engine.mjs";
test("thrust, inertia, brake, boost and track collision",()=>{
 const r=createRace();const x=r.x;
 for(let i=0;i<24;i++)stepRace(r,{right:true,boost:true});
 assert.ok(r.x>x+30);assert.ok(r.energy<100);
 const v=r.vx;stepRace(r);assert.ok(r.vx>0&&r.vx<v);
 const old=r.vx;stepRace(r,{brake:true});assert.ok(Math.abs(r.vx)<old);
 for(let i=0;i<500;i++)stepRace(r,{up:true});
 assert.ok(onTrack(r.track,r.x,r.y));assert.ok(r.hits>0);assert.ok(r.penalty>=60);
});
test("track gates must be collected in order; two laps and bounded ghost record",()=>{
 for(let i=0;i<TRACKS.length;i++){
  const r=createRace(i);Object.assign(r,gate(r.track,4));stepRace(r);assert.equal(r.passed,0);
  for(let n=1;n<=16;n++){Object.assign(r,gate(r.track,n%8));stepRace(r);assert.equal(r.passed,n)}
  assert.equal(r.status,"finished");assert.equal(r.lap,2);const t=r.ticks;stepRace(r,{right:true});assert.equal(r.ticks,t);
  const g=ghostRecord(r);assert.equal(g.time,raceTime(r));assert.ok(ghostAt(g,7));
 }
});
test("both circuits can be driven to completion using continuous thrust",()=>{
 for(let i=0;i<TRACKS.length;i++){
  const r=createRace(i);
  // Follow the curved centerline using 8 waypoints per gate. A straight
  // chord driven at full thrust can collide on the narrow circuit.
  let waypoint=1;
  for(let n=0;n<12000&&r.status==="racing";n++){
   let target=gate(r.track,waypoint/8);
   if(Math.hypot(target.x-r.x,target.y-r.y)<9&&waypoint<128){waypoint++;target=gate(r.track,waypoint/8)}
   const dx=target.x-r.x-r.vx*.16,dy=target.y-r.y-r.vy*.16;
   stepRace(r,{right:dx>2,left:dx< -2,down:dy>2,up:dy< -2,brake:true});
  }
  assert.equal(r.status,"finished",r.track.name+" gates "+r.passed);
  assert.ok(onTrack(r.track,r.x,r.y));assert.equal(r.hits,0);
 }
});

test("gate spans the track width and an infield position cannot qualify",()=>{
 const r=createRace(1),g=gate(r.track,1);
 r.x=480+(g.x-480)*.90;r.y=320+(g.y-320)*.90;stepRace(r);assert.equal(r.passed,1);
 const next=gate(r.track,2);r.x=480+(next.x-480)*.5;r.y=320+(next.y-320)*.5;stepRace(r);assert.equal(r.passed,1);
});
