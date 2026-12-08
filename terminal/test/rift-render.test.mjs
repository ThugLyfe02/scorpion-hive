import test from "node:test";import assert from "node:assert/strict";
import {drawRift} from "../src/rift-render.js";import {createGame,LEVELS} from "../src/rift-engine.mjs";
test("all sector render paths use finite geometry including both boss phases",()=>{
 const calls=[];
 const context=new Proxy({createRadialGradient:()=>({addColorStop(){}}),arc(x,y,r){assert.ok([x,y,r].every(Number.isFinite));assert.ok(r>=0);calls.push(r)}},{
  get(o,k){return k in o?o[k]:()=>{}},set(o,k,v){o[k]=v;return true}
 });
 for(let i=0;i<LEVELS;i++){
  const g=createGame(i);g.effects=[{kind:"pulse",x:100,y:100,life:10,max:18}];
  drawRift(context,g,720,450,true);
  if(g.boss){g.boss.phase=2;g.boss.telegraph=20;g.boss.hp=4;g.bolts=[{x:400,y:300}];drawRift(context,g,480,480,true,{reduced:true})}
  g.status="won";drawRift(context,g,480,480,false);
 }
 assert.ok(calls.length>20);
});
