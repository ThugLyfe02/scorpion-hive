import {performance} from "node:perf_hooks";
import {createGame,step} from "../src/rift-engine.mjs";
import {createRace,stepRace} from "../src/gravity-engine.mjs";
import {createSwarm,swarmStep,upgrade} from "../src/swarm-engine.mjs";
import {createChronos,chronosStep} from "../src/chronos-engine.mjs";
import {createPhantom,stepPhantom} from "../src/phantom-engine.mjs";
import {createHQ,walk} from "../src/hq-engine.mjs";
const tasks=[
 ["rift",()=>createGame(3,"striker"),step],
 ["gravity",()=>createRace(1),stepRace],
 ["swarm",createSwarm,(g,i)=>g.status==="upgrade"?upgrade(g,"rapid"):swarmStep(g,i)],
 ["chronos",()=>createChronos(2),chronosStep],
 ["phantom",()=>createPhantom(1),stepPhantom],
 ["hq",createHQ,walk]
];
const N=6000,REPEATS=5,BATCH=100;
const percentile=(a,q)=>[...a].sort((x,y)=>x-y)[Math.ceil(a.length*q)-1];
function sample([name,create,advance]){
 let g=create(),resets=0,frames=0,elapsed=0;const times=[];
 for(let j=0;j<N;j+=BATCH){
  const start=performance.now();
  for(let i=j;i<j+BATCH;i++){
   if(g.status&&["won","lost","finished","exhausted"].includes(g.status)){g=create();resets++}
   advance(g,{right:i%240<60,down:i%240>=60&&i%240<120,left:i%240>=120&&i%240<180,up:i%240>=180,
     attack:true,dash:i%120===0,boost:i%180<60,crouch:i%180<90});
   frames++;
  }
  const duration=performance.now()-start;elapsed+=duration;times.push(duration);
 }
 return {name,frames,resets,elapsed_ms:+elapsed.toFixed(3),steps_per_second:+(frames/(elapsed/1000)).toFixed(2),
  p95_batch_ms:+percentile(times,.95).toFixed(4),p99_batch_ms:+percentile(times,.99).toFixed(4)};
}
for(const task of tasks)sample(task);
const rows=[];
for(let r=0;r<REPEATS;r++)for(let k=0;k<tasks.length;k++)rows.push({repeat:r+1,...sample(tasks[(k+r)%tasks.length])});
if(!rows.every(r=>Number.isFinite(r.steps_per_second)&&r.steps_per_second>0&&r.frames===N))throw Error("Invalid benchmark evidence");
console.log(JSON.stringify({schema:"game-engine-benchmark-v1",node:process.version,platform:process.platform,arch:process.arch,
 samples:rows,measured_steps:rows.reduce((a,b)=>a+b.frames,0),
 median:tasks.map(([name])=>{const a=rows.filter(x=>x.name===name);return {name,steps_per_second:percentile(a.map(x=>x.steps_per_second),.5),p95_batch_ms:percentile(a.map(x=>x.p95_batch_ms),.5)}}),
 qualification:"Synthetic engine-only workload; excludes rendering, network, GPU and production capacity."},null,2));
