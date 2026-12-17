import test from "node:test";import assert from "node:assert/strict";
import {direction,slide,circleRect,tape,record,replay,REPLAY_LIMIT} from "../src/genesis-engine.mjs";
import {createHQ,walk} from "../src/hq-engine.mjs";
import {createSwarm,swarmStep} from "../src/swarm-engine.mjs";
import {nextTier,DIRECTOR_POLICIES} from "../src/nemesis.mjs";
test("normalized input and substep wall collision",()=>{
 assert.equal(Math.hypot(...direction({right:true,down:true})),1);
 const p={x:10,y:20};slide(p,100,0,(x,y)=>circleRect(x,y,5,{x:35,y:0,w:2,h:50}));assert.ok(p.x<=30);
});
test("versioned replay is deterministic and rejects malformed tapes",()=>{
 const a={engine:"hq",version:"v1",create:()=>createHQ(),step:walk,snapshot:g=>({x:g.x,y:g.y,ticks:g.ticks})};
 const t=tape(a.engine,a.version,{}),g=a.create();
 for(let i=0;i<600;i++){const input={right:i<100,up:i>=100&&i<200};record(t,input);walk(g,input)}
 assert.equal(t.segments.length,3);assert.deepEqual(replay(t,a),a.snapshot(g));
 assert.throws(()=>replay({...t,version:"bad"},a));assert.throws(()=>replay({...t,frames:REPLAY_LIMIT+1},a));
 assert.throws(()=>replay({...t,segments:[{mask:99999,count:600}]},a));
});
test("director policies are bounded and do not alter an active wave",()=>{
 for(const mode of Object.keys(DIRECTOR_POLICIES)){
  for(let tier=0;tier<3;tier++)for(let damage=0;damage<6;damage++)for(const ticks of [0,1500,3000]){
   const n=nextTier(mode,tier,damage,ticks);assert.ok(n>=0&&n<=2&&Math.abs(n-tier)<=1);
  }
  const g=createSwarm(mode);for(let i=0;i<100;i++)swarmStep(g,{right:true});assert.equal(g.tier,1);
 }
});
