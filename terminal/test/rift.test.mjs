import test from "node:test";
import assert from "node:assert/strict";
import {createGame,step,level,blocked,advanceSector,LEVELS,TILE,COLS,ROWS,snapshot} from "../src/rift-engine.mjs";
test("continuous diagonal motion, normalized speed, dash and solid walls",()=>{
 const a=createGame(),b=createGame();const x=a.player.x,y=a.player.y;
 for(let i=0;i<10;i++){step(a,{right:true});step(b,{right:true,down:true})}
 assert.ok(a.player.x>x+20);assert.ok(Math.abs(Math.hypot(b.player.x-x,b.player.y-y)-(a.player.x-x))<1e-8);
 const c=createGame();step(c,{right:true,dash:true});assert.ok(c.player.x-x>7);assert.equal(snapshot(c).dashReady,false);
 for(let i=0;i<100;i++)step(c,{left:true});assert.ok(c.player.x>=TILE+12-1e-8);assert.equal(blocked(c.player.x,c.player.y,c.map.walls),false);
});
test("all sectors have reachable cores and exit; patrol lines avoid walls",()=>{
 for(let i=0;i<LEVELS;i++){
  const m=level(i),seen=new Set([1+COLS]),q=[1+COLS];
  while(q.length){const p=q.shift(),x=p%COLS,y=Math.floor(p/COLS);for(const [a,b] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){
   const n=b*COLS+a;if(a<0||a>=COLS||b<0||b>=ROWS||seen.has(n)||blocked((a+.5)*TILE,(b+.5)*TILE,m.walls))continue;seen.add(n);q.push(n);
  }}
  for(const p of [...m.cores,m.exit])assert.ok(seen.has(Math.floor(p.y/TILE)*COLS+Math.floor(p.x/TILE)));
  for(const [a,b] of m.patrols)for(let n=0;n<=50;n++)assert.equal(blocked(a.x+(b.x-a.x)*n/50,a.y+(b.y-a.y)*n/50,m.walls,10),false);
 }
});
test("damage cooldown, dash immunity, collection, extraction and sector advancement",()=>{
 const g=createGame();const d=g.drones[0];g.player.x=d.x;g.player.y=d.y;step(g);assert.equal(g.player.hp,2);
 step(g);assert.equal(g.player.hp,2);
 g.player.invulnerable=0;g.player.dash=3;step(g);assert.equal(g.player.hp,2);
 g.player.dash=0;g.player.x=g.map.exit.x;g.player.y=g.map.exit.y;step(g);assert.equal(g.status,"playing");
 for(const c of g.map.cores){g.player.x=c.x;g.player.y=c.y;step(g)}
 g.player.x=g.map.exit.x;g.player.y=g.map.exit.y;step(g);assert.equal(g.status,"won");assert.equal(advanceSector(g).index,1);
 const ticks=g.ticks;step(g,{right:true});assert.equal(g.ticks,ticks);
});
test("deterministic replay, no movement after defeat",()=>{
 const a=createGame(),b=createGame();for(let i=0;i<600;i++){const input={right:i%120<60,down:i%90<45,dash:i%100===0};step(a,input);step(b,input)}
 assert.deepEqual(snapshot(a),snapshot(b));a.player.hp=1;a.player.invulnerable=0;a.player.dash=0;a.status="playing";a.player.x=a.drones[0].x;a.player.y=a.drones[0].y;step(a);assert.equal(a.status,"lost");const s=snapshot(a);step(a,{right:true});assert.deepEqual(snapshot(a),s);
});
