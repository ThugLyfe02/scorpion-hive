// GENESIS perspective view: original software-projected 3D geometry on Canvas.
// Painter sorting is an inexpensive approximation, not a depth-buffered GPU engine.
export const NEAR=45;
export function cameraFor(h,w,height){
 const y=h.y+460,z=400,dy=-490,dz=-400,length=Math.hypot(dy,dz);
 return {x:h.x,y,z,fy:dy/length,fz:dz/length,uy:dz/length,uz:-dy/length,w,height,f:Math.min(w,height)*1.20};
}
function view(p,c){
 const x=p[0]-c.x,y=p[1]-c.y,z=p[2]-c.z;
 return {x,up:y*c.uy+z*c.uz,d:y*c.fy+z*c.fz};
}
export function projectPolygon(points,c){
 if(points.length<3)return null;
 const vertices=points.map(p=>view(p,c)),clipped=[];
 for(let i=0;i<vertices.length;i++){
  const a=vertices[i],b=vertices[(i+1)%vertices.length],ia=a.d>=NEAR,ib=b.d>=NEAR;
  if(ia)clipped.push(a);
  if(ia!==ib){const t=(NEAR-a.d)/(b.d-a.d);clipped.push({x:a.x+(b.x-a.x)*t,up:a.up+(b.up-a.up)*t,d:NEAR})}
 }
 if(clipped.length<3)return null;
 const polygon=clipped.map(p=>[c.w/2+p.x*c.f/p.d,c.height/2-p.up*c.f/p.d]);
 if(polygon.some(p=>!p.every(Number.isFinite)))return null;
 return {points:polygon,depth:clipped.reduce((s,p)=>s+p.d,0)/clipped.length};
}
function face(faces,c,points,color,stroke=null){
 const p=projectPolygon(points,c);if(p)faces.push({...p,color,stroke,vertices:points});
}
function cuboid(faces,c,x,y,z,w,d,h,colors){
 const v=[[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z],[x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]];
 for(const [indices,color] of [[[0,1,5,4],colors[1]],[[1,2,6,5],colors[2]],[[2,3,7,6],colors[1]],[[3,0,4,7],colors[2]],[[4,5,6,7],colors[0]]])
  face(faces,c,indices.map(i=>v[i]),color,"#90b0ba24");
}
function ring(faces,c,x,y,z,r,thickness,color){
 for(let i=0;i<24;i++){
  const a=i*Math.PI/12,b=(i+1)*Math.PI/12,point=(a,r)=>[x+Math.cos(a)*r,y+Math.sin(a)*r,z];
  face(faces,c,[point(a,r),point(b,r),point(b,r-thickness),point(a,r-thickness)],color);
 }
}
export function scene(h,c,world){
 const f=[];
 // Local floor patch; actual topology and dimensions shared with top-down mode.
 const x0=Math.max(0,Math.floor((h.x-600)/80)*80),y0=Math.max(0,Math.floor((h.y-700)/80)*80);
 for(let x=x0;x<Math.min(world.width,h.x+600);x+=80)for(let y=y0;y<Math.min(world.height,h.y+500);y+=80){
  const x1=Math.min(x+80,world.width),y1=Math.min(y+80,world.height);
  face(f,c,[[x,y,0],[x1,y,0],[x1,y1,0],[x,y1,0]],(x/80+y/80)%2?"#14212d":"#192b38","#263f4e");
 }
 for(const w of world.walls){
  const height=w.w>140&&w.h>60?60:48;
  cuboid(f,c,w.x,w.y,0,w.w,w.h,height,["#435c6b","#263d4b","#1b303d"]);
 }
 for(const p of world.portals){
  ring(f,c,p.x,p.y,1,44,6,p.color);ring(f,c,p.x,p.y,2,32,2,p.color);
  // Four pillars with colored caps and a vertical portal ring.
  for(const sx of [-1,1])cuboid(f,c,p.x+sx*40-4,p.y-8,0,8,16,38,[p.color,"#293e4c","#1b2935"]);
  for(let i=0;i<24;i++){
   const a=i*Math.PI/12,b=(i+1)*Math.PI/12,point=(a,r)=>[p.x+Math.cos(a)*r,p.y,45+Math.sin(a)*r];
   face(f,c,[point(a,38),point(b,38),point(b,34),point(a,34)],p.color);
  }
 }
 // Avatar uses separate 3D body, leg, visor, armor and shoulder geometry.
 const armor=h.armor||"standard",wide=armor==="heavy"?23:armor==="recon"?13:17,col=world.suits[h.suit];
 ring(f,c,h.x,h.y,1,23,3,col);
 cuboid(f,c,h.x-8,h.y-5,0,6,10,17,["#4a6779","#1b3140","#233c4b"]);
 cuboid(f,c,h.x+2,h.y-5,0,6,10,17,["#4a6779","#1b3140","#233c4b"]);
 cuboid(f,c,h.x-wide/2,h.y-7,17,wide,14,22,["#547489","#304b5d","#243e50"]);
 for(const s of [-1,1])cuboid(f,c,h.x+s*(wide/2+2)-4,h.y-6,18,8,12,19,[col,"#294758","#203847"]);
 cuboid(f,c,h.x-7,h.y-7,39,14,14,13,[col,"#354e62","#263b4c"]);
 cuboid(f,c,h.x-6,h.y-8,43,12,2,4,[col,col,col]);
 if(h.aura==="halo")ring(f,c,h.x,h.y,53,19,2,col);
 if(h.aura==="ion")for(const s of [-1,1])cuboid(f,c,h.x+s*18-1,h.y+5,3,2,2,16,[col,col,col]);
 return f.sort((a,b)=>b.depth-a.depth);
}
export function drawPerspective(ctx,h,w,height,world){
 const c=cameraFor(h,w,height),sky=ctx.createLinearGradient(0,0,0,height);
 sky.addColorStop(0,"#050912");sky.addColorStop(1,"#182d3b");ctx.fillStyle=sky;ctx.fillRect(0,0,w,height);
 ctx.save();ctx.beginPath();ctx.rect(0,0,w,height);ctx.clip();
 for(const p of scene(h,c,world)){
  ctx.beginPath();p.points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();
  ctx.fillStyle=p.color;ctx.fill();if(p.stroke){ctx.lineWidth=.8;ctx.strokeStyle=p.stroke;ctx.stroke()}
 }
 for(const p of world.portals){
  const q=view([p.x,p.y,95],c);if(q.d<NEAR)continue;
  const x=w/2+q.x*c.f/q.d,y=height/2-q.up*c.f/q.d;
  if(x<0||x>w||y<0||y>height)continue;
  ctx.font="bold 11px system-ui";ctx.textAlign="center";ctx.fillStyle="#060b12dd";ctx.fillRect(x-65,y-14,130,22);
  ctx.fillStyle=p.color;ctx.fillText(p.title,x,y);
 }
 ctx.restore();
}
