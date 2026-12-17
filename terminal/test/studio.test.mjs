import test from "node:test";import assert from "node:assert/strict";
import {blankMap,qualifyMap,editMap,COLS,compileMap} from "../src/studio-engine.mjs";
import {createGame,step,advanceSector} from "../src/rift-engine.mjs";
test("studio rejects overlaps, blocked objectives, unknown versions and excess content",()=>{
 const m=blankMap();assert.ok(qualifyMap(m).reachable>0);
 assert.throws(()=>qualifyMap({...m,version:"unknown"}));
 assert.throws(()=>qualifyMap({...m,walls:[m.exit]}));
 assert.throws(()=>qualifyMap({...m,walls:Array.from({length:13},(_,i)=>(i+1)*COLS+2)}));
 assert.throws(()=>qualifyMap({...m,script:"bad"}));
 assert.throws(()=>editMap(m,COLS+1,"wall"));
});
test("qualified custom map is actually playable in RIFT through held movement",()=>{
 const m={...blankMap(),cores:[COLS+3],exit:COLS+5};
 const g=createGame(0,"scout",null,m);
 assert.equal(g.map.cores.length,1);
 for(let i=0;i<150&&g.status==="playing";i++)step(g,{right:true});
 assert.equal(g.status,"won");assert.equal(g.collected.size,1);assert.throws(()=>advanceSector(g));
 const q=compileMap(m);assert.deepEqual(q.exit,[5,1]);
});
