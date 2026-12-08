// Matched scripted pilots. No claim of human difficulty or AI competence.
import {createHash} from "node:crypto";
import {createSwarm,swarmStep,upgrade,W,H} from "../src/swarm-engine.mjs";
import {DIRECTOR_POLICIES} from "../src/nemesis.mjs";
const fixtures=Array.from({length:24},(_,i)=>({id:i,radius:90+(i%6)*22,sign:i%2?1:-1,build:i%3,delay:i%4*9}));
function run(f,mode){
 const g=createSwarm(mode);
 for(let i=0;i<30000&&!["won","lost"].includes(g.status);i++){
  if(g.status==="upgrade"){upgrade(g,["rapid","reach","armor"][(g.wave+f.build)%3]);continue}
  const a=Math.atan2(g.y-H/2,g.x-W/2),r=Math.hypot(g.x-W/2,g.y-H/2),b=r<f.radius?.5:-.5;
  const x=Math.cos(a+f.sign*Math.PI/2)*.65+Math.cos(a)*b,y=Math.sin(a+f.sign*Math.PI/2)*.65+Math.sin(a)*b;
  swarmStep(g,{right:x>.15,left:x<-.15,down:y>.15,up:y<-.15,attack:i%60>=f.delay});
 }
 return {status:g.status,wave:g.wave,hp:g.hp,ticks:g.ticks,kills:g.kills,history:g.history};
}
const rows=fixtures.map(f=>({id:f.id,baseline:run(f,"adaptive"),guardian:run(f,"guardian"),challenger:run(f,"challenger")}));
const summary=Object.keys(DIRECTOR_POLICIES).filter(k=>k!=="adaptive").map(k=>({policy:DIRECTOR_POLICIES[k].version,
 wins:rows.filter(r=>r[k].status==="won").length,baseline_wins:rows.filter(r=>r.baseline.status==="won").length,
 rescued:rows.filter(r=>r[k].status==="won"&&r.baseline.status!=="won").length,
 regressions:rows.filter(r=>r[k].status!=="won"&&r.baseline.status==="won").length,auto_promoted:false}));
console.log(JSON.stringify({schema:"nemesis-matched-pilots-v1",fixture_digest:createHash("sha256").update(JSON.stringify(fixtures)).digest("hex"),fixtures,summary,rows,qualification:"Scripted synthetic pilots; no human balance claim or automatic promotion."},null,2));
