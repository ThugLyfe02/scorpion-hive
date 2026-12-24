import test from "node:test";
import assert from "node:assert/strict";
import {createGame,step,level,blocked,advanceSector,LEVELS,TILE,COLS,ROWS,snapshot,lineClear} from "../src/rift-engine.mjs";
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

test("combat obeys line of sight and cooldown; loadouts preserve sector progression",()=>{
 const g=createGame(0,"striker"),p=g.player,d=g.drones[0];
 g.drones=[d];d.x=p.x+40;d.y=p.y;step(g,{attack:true});assert.equal(d.hp,0);assert.equal(g.defeated,1);
 assert.equal(snapshot(g).pulseReady,false);
 const h=createGame();h.drones=[{...h.drones[0],x:6.5*TILE,y:2.5*TILE,hp:1}];
 h.player.x=4.5*TILE;h.player.y=2.5*TILE;
 assert.equal(lineClear(h.player,h.drones[0],h.map.walls),false);step(h,{attack:true});assert.equal(h.drones[0].hp,1);
 assert.equal(createGame(0,"aegis").player.hp,4);
 g.status="won";assert.equal(advanceSector(g).loadout,"striker");
});
test("Nemesis shield, telegraph, phase transition and extraction",()=>{
 const g=createGame(LEVELS-1,"striker");g.drones=[];const b=g.boss;
 g.player.x=b.x-80;g.player.y=b.y;step(g,{attack:true});assert.equal(b.hp,12);
 for(const [i,c] of g.map.cores.entries())g.collected.add(i);
 g.player.pulse=0;step(g,{attack:true});assert.equal(b.hp,11);
 b.hp=6;b.clock=62;g.player.invulnerable=10000;step(g);assert.equal(b.phase,2);assert.ok(b.telegraph>0);
 b.clock=104;step(g);assert.equal(g.bolts.length,12);
 g.player.x=g.map.exit.x;g.player.y=g.map.exit.y;step(g);assert.equal(g.status,"playing");
 g.player.x=b.x-80;g.player.y=b.y;b.hp=1;g.player.pulse=0;step(g,{attack:true});assert.equal(b.hp,0);assert.equal(g.bolts.length,0);
 g.player.x=g.map.exit.x;g.player.y=g.map.exit.y;step(g);assert.equal(g.status,"won");
});

test("physical traversal reaches all sectors using held inputs, no teleport or invulnerability override",()=>{
 for(let index=0;index<LEVELS;index++){
  const g=createGame(index,"striker");
  function go(point){
   const target=Math.floor(point.y/TILE)*COLS+Math.floor(point.x/TILE);
   const start=Math.floor(g.player.y/TILE)*COLS+Math.floor(g.player.x/TILE);
   const parents=new Map([[start,null]]),queue=[start];
   while(queue.length&&!parents.has(target)){
    const p=queue.shift(),x=p%COLS,y=Math.floor(p/COLS);
    for(const [a,b] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){
     const n=b*COLS+a;if(a<0||a>=COLS||b<0||b>=ROWS||parents.has(n)||blocked((a+.5)*TILE,(b+.5)*TILE,g.map.walls))continue;
     parents.set(n,p);queue.push(n);
    }
   }
   assert.ok(parents.has(target));let n=target,path=[n];while(parents.get(n)!==null){n=parents.get(n);path.push(n)}path.reverse();
   for(const node of path){
    const x=(node%COLS+.5)*TILE,y=(Math.floor(node/COLS)+.5)*TILE;
    for(let k=0;k<80&&g.status==="playing"&&Math.hypot(x-g.player.x,y-g.player.y)>3;k++){
     const dx=x-g.player.x,dy=y-g.player.y;
     step(g,{right:dx>2,left:dx< -2,down:dy>2,up:dy< -2,attack:true});
    }
    assert.notEqual(g.status,"lost",g.map.name);
   }
  }
  for(const c of g.map.cores)go(c);
  assert.equal(g.collected.size,g.map.cores.length);
  if(g.boss){
   go({x:g.boss.x-3*TILE,y:g.boss.y});
   // Keep the striker in range, outside contact distance. Dash when a
   // projectile is approaching, not merely when a distant burst releases.
   for(let k=0;k<1000&&g.boss.hp&&g.status==="playing";k++){
    const b=g.boss,p=g.player;
    const angle=Math.atan2(p.y-b.y,p.x-b.x),desired=160,radial=Math.hypot(p.x-b.x,p.y-b.y);
    const dx=Math.cos(angle+Math.PI/2)*.6+Math.cos(angle)*(radial<desired?.4:-.4);
    const dy=Math.sin(angle+Math.PI/2)*.6+Math.sin(angle)*(radial<desired?.4:-.4);
    step(g,{right:dx>.2,left:dx<-.2,down:dy>.2,up:dy<-.2,attack:true,dash:g.bolts.some(q=>Math.hypot(q.x-p.x,q.y-p.y)<40)});
   }
   assert.equal(g.boss.hp,0);assert.equal(g.status,"playing");
  }
  go(g.map.exit);assert.equal(g.status,"won",g.map.name);
 }
});

test("cores restore one integrity point once, never above the selected loadout maximum",()=>{
 const g=createGame(0,"aegis");g.drones=[];g.player.hp=2;
 Object.assign(g.player,g.map.cores[0]);step(g);assert.equal(g.player.hp,3);
 step(g);assert.equal(g.player.hp,3);
 Object.assign(g.player,g.map.cores[1]);step(g);assert.equal(g.player.hp,4);
 Object.assign(g.player,g.map.cores[2]);step(g);assert.equal(g.player.hp,4);
});
