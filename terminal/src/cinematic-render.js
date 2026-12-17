import {cinematicFrame,WIDTH,HEIGHT} from "./cinematic-engine.mjs";
const NS="http://www.w3.org/2000/svg";
function shape(tag,attrs={}){
 const el=document.createElementNS(NS,tag);
 for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));
 return el;
}
export function transmissionArt(index){
 const scene=cinematicFrame(index),[x,y]=scene.center,c=scene.palette;
 const svg=shape("svg",{viewBox:"0 0 "+WIDTH+" "+HEIGHT,"aria-hidden":"true",class:"cinema-art"});
 const bg=shape("g",{class:"cinema-starfield"});
 for(const p of scene.stars)bg.append(shape("circle",{cx:p.x,cy:p.y,r:p.r,fill:"#bfd5e4",opacity:p.r>1?.7:.3}));
 svg.append(bg);
 const grid=shape("g",{stroke:"#425a6c","stroke-opacity":.25,"stroke-width":.8});
 for(let i=-8;i<=8;i++)grid.append(shape("path",{d:"M"+(360+i*13)+" 172 L"+(360+i*88)+" 310",fill:"none"}));
 for(const h of [186,207,234,270,309])grid.append(shape("path",{d:"M0 "+h+" H720",fill:"none"}));
 svg.append(grid);
 for(const b of scene.skyline){
  svg.append(shape("rect",{x:b.x,y:b.y,width:b.w,height:b.h,fill:"#172a38",stroke:"#48606c","stroke-width":1}));
  for(let i=b.y+8;i<270;i+=11)svg.append(shape("path",{d:"M"+(b.x+8)+" "+i+" h17",stroke:c,"stroke-opacity":.3}));
 }
 const orbit=shape("g",{class:"cinema-orbits"});
 for(const [i,r] of scene.rings.entries())orbit.append(shape("circle",{cx:x,cy:y,r,fill:"none",stroke:c,"stroke-width":i===0?2:1,"stroke-opacity":.32+i*.08,"stroke-dasharray":i%2===0?"4 8":"28 9"}));
 orbit.append(shape("path",{d:"M360 12 V278 M227 145 H493",stroke:c,"stroke-opacity":.18}));
 svg.append(orbit);
 const network=shape("g",{class:"cinema-network"});
 for(const [a,b] of scene.edges){
  const p=scene.nodes[a],q=b<0?{x,y}:scene.nodes[b];
  network.append(shape("path",{d:"M"+p.x+" "+p.y+" L"+q.x+" "+q.y,stroke:c,"stroke-width":2,"stroke-opacity":.75,"stroke-dasharray":"5 7",class:"cinema-signal"}));
 }
 for(const [i,p] of scene.nodes.entries()){
  network.append(shape("circle",{cx:p.x,cy:p.y,r:13,fill:"#142534",stroke:c,"stroke-width":1.5}));
  network.append(shape("circle",{cx:p.x,cy:p.y,r:4,fill:p.kind==="dependent"?"#d898af":c}));
  const label=shape("text",{x:p.x,y:p.y+27,"text-anchor":"middle",fill:"#aebdc7","font-size":9});
  label.textContent=index===2?["CITADEL","OBSERVATORY","FOUNDRY","ATHENAEUM","RIFT","RELAY"][i]:index===1?["ORIGIN","COPY A","COPY B"][i]:"NODE 0"+(i+1);
  network.append(label);
 }
 svg.append(network);
 const core=shape("g",{class:"cinema-core"});
 core.append(shape("path",{d:"M360 111 L390 128 V162 L360 179 L330 162 V128 Z",fill:"#182331",stroke:c,"stroke-width":2}));
 core.append(shape("path",{d:"M360 124 L380 145 L360 166 L340 145 Z",fill:c,"fill-opacity":.22,stroke:c}));
 core.append(shape("circle",{cx:x,cy:y,r:5,fill:c}));
 svg.append(core);
 return svg;
}
