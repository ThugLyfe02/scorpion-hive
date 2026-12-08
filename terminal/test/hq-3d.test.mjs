import test from "node:test";import assert from "node:assert/strict";
import {cameraFor,projectPolygon,scene} from "../src/hq-3d.mjs";
import {createHQ,customize,PORTALS,WALLS,SUITS,WIDTH,HEIGHT,walk} from "../src/hq-engine.mjs";
test("3D projection clips near plane and returns finite geometry",()=>{
 const c={x:0,y:0,z:0,fy:1,fz:0,uy:0,uz:1,w:480,height:480,f:400};
 assert.equal(projectPolygon([[0,1,0],[1,2,0],[0,3,0]],c),null);
 const p=projectPolygon([[0,20,0],[20,80,0],[20,80,20],[0,20,20]],c);
 assert.ok(p.points.length>=3);assert.ok(p.points.flat().every(Number.isFinite));
});
test("all avatar configurations and camera positions produce bounded finite faces",()=>{
 const world={width:WIDTH,height:HEIGHT,walls:WALLS,portals:PORTALS,suits:SUITS};
 for(const p of PORTALS)for(const armor of ["standard","heavy","recon"]){
  const h=createHQ();h.x=p.x;h.y=p.y;customize(h,armor,"halo");
  const faces=scene(h,cameraFor(h,720,480),world);
  assert.ok(faces.length>40&&faces.length<2000);
  assert.ok(faces.every((f,i)=>f.points.flat().every(Number.isFinite)&&(!i||faces[i-1].depth>=f.depth)));
 }
 const h=createHQ(),x=h.x;assert.throws(()=>customize(h,"bad","none"));customize(h,"heavy","ion");walk(h,{right:true});assert.ok(h.x>x);assert.equal(h.armor,"heavy");
});
