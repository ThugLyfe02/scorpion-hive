import test from "node:test";import assert from "node:assert/strict";
import {meshVertices} from "../src/hq-webgl.js";
import {scene,cameraFor} from "../src/hq-3d.mjs";
import {createHQ,PORTALS,WALLS,SUITS,WIDTH,HEIGHT} from "../src/hq-engine.mjs";
test("world-space mesh uses finite triangles and bounded colors",()=>{
 const h=createHQ(),world={width:WIDTH,height:HEIGHT,walls:WALLS,portals:PORTALS,suits:SUITS};
 const m=meshVertices(scene(h,cameraFor(h,720,480),world));
 assert.ok(m.length>0&&m.length<360000&&m.length%18===0);
 assert.ok(m.every(Number.isFinite));
 for(let i=0;i<m.length;i+=6)assert.ok(m.slice(i+3,i+6).every(n=>n>=0&&n<=1));
});
