import test from "node:test";import assert from "node:assert/strict";
import {generateSector,parseSeed} from "../src/infinite.mjs";
import {createGame,blocked,step,TILE,COLS,ROWS,advanceSector} from "../src/rift-engine.mjs";
test("256 seeded sectors reproduce exactly and all objectives are reachable",()=>{
 const distinct=new Set();
 for(let n=0;n<256;n++){
  const code="GENESIS-"+n,a=generateSector(code),b=generateSector(code.toLowerCase());
  assert.deepEqual(a,b);distinct.add(JSON.stringify(a.walls));
  const g=createGame(0,"scout",code),seen=new Set([1+COLS]),q=[1+COLS];
  while(q.length){const p=q.shift(),x=p%COLS,y=Math.floor(p/COLS);for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
   const nx=x+dx,ny=y+dy,k=ny*COLS+nx;
   if(nx<0||nx>=COLS||ny<0||ny>=ROWS||seen.has(k)||blocked((nx+.5)*TILE,(ny+.5)*TILE,g.map.walls))continue;
   seen.add(k);q.push(k);
  }}
  for(const p of [...g.map.cores,g.map.exit])assert.ok(seen.has(Math.floor(p.y/TILE)*COLS+Math.floor(p.x/TILE)));
  for(const [p,b] of g.map.patrols)for(let k=0;k<=10;k++)assert.equal(blocked(p.x+(b.x-p.x)*k/10,p.y+(b.y-p.y)*k/10,g.map.walls,10),false);
 }
 assert.ok(distinct.size>200);assert.throws(()=>parseSeed("bad!"));assert.throws(()=>parseSeed("x".repeat(25)));
 const g=createGame(0,"scout","same");g.status="won";assert.throws(()=>advanceSector(g));
});
test("all loadouts have equal horizontal and vertical speed",()=>{
 for(const kit of ["scout","aegis","striker"]){
  const a=createGame(0,kit),b=createGame(0,kit);const x=a.player.x,y=b.player.y;
  step(a,{right:true});step(b,{down:true});
  assert.ok(Math.abs((a.player.x-x)-(b.player.y-y))<1e-8);
 }
});
