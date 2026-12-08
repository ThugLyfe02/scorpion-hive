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
  for(let n=0;n<12000&&r.status==="racing";n++){
   const target=gate(r.track,r.next%8),dx=target.x-r.x-r.vx*.22,dy=target.y-r.y-r.vy*.22;
   stepRace(r,{right:dx>8,left:dx< -8,down:dy>8,up:dy< -8,brake:Math.hypot(dx,dy)<40});
  }
  assert.equal(r.status,"finished",r.track.name+" gates "+r.passed);
  assert.ok(onTrack(r.track,r.x,r.y));
 }
});
