import test from "node:test";import assert from "node:assert/strict";import {createHQ,walk,collision,nearby,enterPortal,PORTALS} from "../src/hq-engine.mjs";
test("headquarters holds continuous movement and blocks furniture",()=>{
 const h=createHQ(),y=h.y;for(let i=0;i<100;i++)walk(h,{up:true});
 assert.ok(h.y<y);assert.ok(h.y>=463);assert.equal(collision(h.x,h.y),false);
});
test("all destinations reachable through actual directional input",()=>{
 for(const p of PORTALS){
  const h=createHQ();
  function go(x,y){for(let i=0;i<1200&&Math.hypot(x-h.x,y-h.y)>4;i++)walk(h,{right:x-h.x>2,left:h.x-x>2,down:y-h.y>2,up:h.y-y>2})}
  // Move horizontally in unobstructed southern cross-corridor before approaching a wing.
  go(p.x,505);if(p.x===640&&p.y<400){go(500,505);go(500,300);go(640,300)}go(p.x,p.y);
  assert.equal(nearby(h)?.id,p.id);assert.equal(enterPortal(h),p.id);assert.equal(h.visited.size,1);
 }
});
