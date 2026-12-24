import test from "node:test";
import assert from "node:assert/strict";
import {cinematicFrame,WIDTH,HEIGHT} from "../src/cinematic-engine.mjs";
test("all three original scenes are deterministic, bounded and referentially valid",()=>{
 for(let i=0;i<3;i++){
  const a=cinematicFrame(i);assert.deepEqual(a,cinematicFrame(i));assert.equal(a.stars.length,72);
  for(const p of [...a.stars,...a.nodes])assert.ok(p.x>=0&&p.x<=WIDTH&&p.y>=0&&p.y<=HEIGHT);
  for(const [x,y] of a.edges){assert.ok(x>=0&&x<a.nodes.length);assert.ok(y===-1||y>=0&&y<a.nodes.length)}
 }
 assert.equal(cinematicFrame(2).nodes.length,6);assert.equal(cinematicFrame(1).edges.length,2);
 assert.throws(()=>cinematicFrame(3));
});
