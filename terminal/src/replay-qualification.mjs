import {createHash} from "node:crypto";
import {replay,REPLAY_LIMIT,INPUTS} from "./genesis-engine.mjs";
import {createHQ,walk,PORTALS,SUITS} from "./hq-engine.mjs";
// Offline verifier only. A valid tape proves deterministic execution, not human authorship.
const keys=(o,k)=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).sort().join(",")===k.split(",").sort().join(",");
export function qualifyHQ(raw){
 if(typeof raw!=="string"||Buffer.byteLength(raw)>1000000)throw Error("Bounded JSON required");
 const t=JSON.parse(raw);
 if(!keys(t,"engine,version,config,frames,segments")||t.engine!=="hq"||t.version!=="v1"||
 !keys(t.config,"suit")||!Object.hasOwn(SUITS,t.config.suit)||
 !Number.isSafeInteger(t.frames)||t.frames<1||t.frames>REPLAY_LIMIT||
 !Array.isArray(t.segments)||t.segments.length>t.frames)throw Error("Invalid HQ tape");
 let total=0,previous=-1;
 const segments=t.segments.map(s=>{
  if(!keys(s,"mask,count")||!Number.isSafeInteger(s.mask)||s.mask<0||s.mask>=2**INPUTS.length||
  !Number.isSafeInteger(s.count)||s.count<1||s.mask===previous||(total+=s.count)>t.frames)throw Error("Noncanonical segment");
  previous=s.mask;return {mask:s.mask,count:s.count};
 });
 if(total!==t.frames)throw Error("Frame mismatch");
 const canonical={engine:"hq",version:"v1",config:{suit:t.config.suit},frames:t.frames,segments};
 const visited=new Set();
 const outcome=replay(canonical,{engine:"hq",version:"v1",create:c=>createHQ(c.suit),step:(g,input)=>{
  walk(g,input);for(const p of PORTALS)if(Math.hypot(g.x-p.x,g.y-p.y)<=60)visited.add(p.id);
 },snapshot:g=>({x:g.x,y:g.y,ticks:g.ticks,portals:[...visited].sort()})});
 return {schema:"hq-replay-receipt-v1",digest:createHash("sha256").update(JSON.stringify(canonical)).digest("hex"),
 outcome,qualification:"offline deterministic simulation only",officialReward:false};
}
