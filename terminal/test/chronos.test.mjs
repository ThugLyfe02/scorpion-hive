import test from "node:test";import assert from "node:assert/strict";
import {createChronos,chronosStep,rewind,plates,doorOpen,echoPositions,nextChronos,LEVELS,LIMIT} from "../src/chronos-engine.mjs";
function go(g,x,y){for(let i=0;i<500&&Math.hypot(g.x-x,g.y-y)>3;i++)chronosStep(g,{right:x-g.x>2,left:g.x-x>2,down:y-g.y>2,up:g.y-y>2})}
test("closed door blocks player; no early extraction",()=>{const g=createChronos();go(g,650,230);assert.ok(g.x<350);assert.equal(g.status,"playing");assert.equal(doorOpen(g),false)});
test("all three timelines solved by physical movement and recorded echoes",()=>{
 for(let index=0;index<LEVELS.length;index++){
  const g=createChronos(index);
  for(const p of g.map.plates){go(g,...p);assert.ok(Math.hypot(g.x-p[0],g.y-p[1])<4);rewind(g)}
  // Echoes must reach their recorded plate before the door opens.
  for(let i=0;i<400&&!doorOpen(g);i++)chronosStep(g);
  assert.ok(plates(g).every(Boolean));go(g,650,230);assert.equal(g.status,"won",g.map.name);
  assert.equal(g.echoes.length,g.map.plates.length);assert.ok(g.echoes.every(e=>e.length<=LIMIT+1));
  if(index<LEVELS.length-1)assert.equal(nextChronos(g).index,index+1);
 }
});
test("echo playback, reset and bounded history",()=>{
 const g=createChronos();assert.throws(()=>rewind(g));go(g,180,110);const path=g.path.map(p=>p.slice());rewind(g);
 assert.deepEqual(echoPositions(g)[0],path[0]);chronosStep(g);assert.deepEqual(echoPositions(g)[0],path[1]);
 for(let i=0;i<LIMIT;i++)chronosStep(g);assert.equal(g.status,"exhausted");assert.throws(()=>rewind(g));
});
