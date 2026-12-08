import {COLS,ROWS,blankMap,editMap,qualifyMap,VERSION} from "./studio-engine.mjs";
export function initStudio(launch){
 const el=id=>document.getElementById(id),grid=el("studio-grid"),status=el("studio-status"),field=el("studio-json"),play=el("studio-play");
 let map=blankMap(),tool="wall",qualified=null;
 const tiles=[];
 for(let n=0;n<COLS*ROWS;n++){
  const b=document.createElement("button");b.type="button";b.className="studio-tile";tiles.push(b);
  b.addEventListener("click",()=>{try{map=editMap(map,n,tool);render()}catch(e){status.textContent=e.message}});grid.append(b);
 }
 function render(){
  for(const [n,b] of tiles.entries()){
   const x=n%COLS,y=Math.floor(n/COLS),boundary=x===0||x===COLS-1||y===0||y===ROWS-1;
   const type=boundary||map.walls.includes(n)?"wall":n===COLS+1?"spawn":n===map.exit?"exit":map.cores.includes(n)?"core":"floor";
   b.className="studio-tile "+type;b.textContent={wall:"",spawn:"S",exit:"E",core:"◆",floor:"·"}[type];
   b.disabled=boundary||type==="spawn";b.setAttribute("aria-label","Tile "+x+","+y+" "+type);
  }
  try{qualified=qualifyMap(map);status.textContent="Validated · "+qualified.reachable+" reachable tiles · "+qualified.exitDistance+" steps to exit";play.disabled=false}
  catch(e){qualified=null;status.textContent=e.message;play.disabled=true}
 }
 for(const b of document.querySelectorAll("[data-studio-tool]"))b.addEventListener("click",()=>{
  tool=b.dataset.studioTool;for(const c of document.querySelectorAll("[data-studio-tool]"))c.setAttribute("aria-pressed",String(c===b));
 });
 el("studio-reset").addEventListener("click",()=>{map=blankMap();render()});
 el("studio-export").addEventListener("click",()=>{if(qualified)field.value=JSON.stringify({version:VERSION,walls:qualified.walls,cores:qualified.cores,exit:qualified.exit})});
 el("studio-import").addEventListener("click",()=>{
  try{if(field.value.length>4096)throw Error("Map data too large.");const q=qualifyMap(JSON.parse(field.value));map={version:q.version,walls:q.walls,cores:q.cores,exit:q.exit};render()}
  catch(e){status.textContent="Import refused: "+e.message}
 });
 play.addEventListener("click",()=>{if(qualified)launch(structuredClone(map))});
 render();return {enter:render,leave(){},draft(){const q=qualifyMap(map);return {version:q.version,walls:q.walls,cores:q.cores,exit:q.exit}}};
}
