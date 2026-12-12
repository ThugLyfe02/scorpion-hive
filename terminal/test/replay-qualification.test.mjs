import test from "node:test";
import assert from "node:assert/strict";
import {qualifyHQ} from "../src/replay-qualification.mjs";
import {tape,record} from "../src/genesis-engine.mjs";
const fixture=()=>{const t=tape("hq","v1",{suit:"phantom"});for(let i=0;i<100;i++)record(t,{right:true});return t};
test("canonical receipts recompute outcome and ignore JSON formatting",()=>{
 const t=fixture(),a=qualifyHQ(JSON.stringify(t)),b=qualifyHQ(JSON.stringify(t,null,2));
 assert.deepEqual(a,b);assert.equal(a.outcome.ticks,100);assert.equal(a.officialReward,false);
 assert.equal(a.digest.length,64);assert.notEqual(a.digest,qualifyHQ(JSON.stringify({...t,config:{suit:"aegis"}})).digest);
});
test("reject forged outcomes, unknown config, invalid masks, noncanonical runs and resource excess",()=>{
 const t=fixture();
 for(const bad of [{...t,outcome:{ticks:100}}, {...t,config:{suit:"phantom",speed:900}},
 {...t,segments:[{mask:8,count:50},{mask:8,count:50}]},{...t,segments:[{mask:99999,count:100}]},
 {...t,frames:99},{...t,frames:36001},{...t,version:"v2"}]){
  assert.throws(()=>qualifyHQ(JSON.stringify(bad)));
 }
 assert.throws(()=>qualifyHQ(" ".repeat(1000001)));
});
