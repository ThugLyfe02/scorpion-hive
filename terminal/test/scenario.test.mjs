import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import {initial,choose} from "../src/scenario.mjs";
const s=JSON.parse(readFileSync(new URL("../../hive/community/scenarios.json",import.meta.url),"utf8"));
test("all four paths terminate with correct state",()=>{
 const expected=[["robust",0],["fragile",2],["recover",2],["fragile",4]];
 let index=0;
 for(let a=0;a<2;a++)for(let b=0;b<2;b++){
   const result=choose(s,choose(s,initial(s),a),b);
   assert.deepEqual([result.node,result.risk],expected[index++]);
   assert.equal(result.revision,2);
   assert.throws(()=>choose(s,result,0));
 }
});
test("reject malformed choice",()=>{for(const i of [-1,2,0.5,"0"])assert.throws(()=>choose(s,initial(s),i))});
