import {spawnSync} from "node:child_process";
import {resolve} from "node:path";
import assert from "node:assert/strict";
import {qualifyMap} from "../src/studio-engine.mjs";
const child=spawnSync("python",["-m","hive.studio_qualification"],{cwd:resolve(".."),encoding:"utf8",maxBuffer:2*1024*1024});
if(child.status!==0)throw Error("Python map reference failed: "+child.stderr);
const cases=JSON.parse(child.stdout);assert.equal(cases.length,512);
let accepted=0,rejected=0;
for(const c of cases){
 let result;
 try{
  const q=qualifyMap(c.map);
  result={accepted:true,map:{version:q.version,walls:q.walls,cores:q.cores,exit:q.exit},qualification:{reachable:q.reachable,exit_distance:q.exitDistance,cores:q.cores.length,walls:q.walls.length}};
 }catch{result={accepted:false}}
 assert.deepEqual(result,c.expected,c.id);
 if(result.accepted)accepted++;else rejected++;
}
assert.ok(accepted>0&&rejected>0);
console.log(JSON.stringify({schema:"studio-map-parity-v1",cases:cases.length,accepted,rejected,discrepancies:0,qualification:"Finite deterministic authored and generated map fixtures; not proof of all layouts or real-time playability."},null,2));
