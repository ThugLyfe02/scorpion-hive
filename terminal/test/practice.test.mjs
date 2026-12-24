import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import {newPractice,decide,resetScenario,answerTransfer,summary,receipt} from "../src/practice.mjs";
const scenario=JSON.parse(readFileSync(new URL("../../hive/community/scenarios.json",import.meta.url),"utf8"));
const transfer=JSON.parse(readFileSync(new URL("../../hive/community/transfer.json",import.meta.url),"utf8"));
test("actual decisions populate practice record and replay keeps completed outcomes",()=>{
 let s=newPractice(scenario);
 s=decide(scenario,s,1);s=decide(scenario,s,0);
 assert.deepEqual(summary(s),{runs:1,uniqueEndings:1,bestRisk:2,transferCompleted:0,transferCorrect:0});
 assert.equal(s.trail.length,2);
 s=resetScenario(scenario,s);s=decide(scenario,s,0);s=decide(scenario,s,0);
 assert.equal(summary(s).uniqueEndings,2);assert.equal(summary(s).bestRisk,0);
});
test("first transfer answer locked; no identity or official XP",()=>{
 let s=newPractice(scenario);
 const q=transfer[0];
 s=answerTransfer(transfer,s,q.id,q.answer);
 assert.equal(answerTransfer(transfer,s,q.id,(q.answer+1)%3),s);
 assert.equal(summary(s).transferCorrect,1);
 assert.throws(()=>answerTransfer(transfer,s,"bad",0));
 assert.equal(receipt(s).mode,"unverified-local-practice");
 assert.equal(Object.hasOwn(receipt(s),"actor"),false);
 assert.equal(Object.hasOwn(receipt(s),"xp"),false);
});
test("scenario outcomes retained within bounded session history",()=>{
 let s=newPractice(scenario);
 for(let n=0;n<25;n++){s=decide(scenario,s,0);s=decide(scenario,s,0);s=resetScenario(scenario,s)}
 assert.equal(s.outcomes.length,20);
});
