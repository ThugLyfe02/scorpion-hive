// Bounded non-executable level format. No scripts, URLs, custom textures or scores.
export const COLS=21,ROWS=15,VERSION="foundry-map-v1";
const interior=n=>Number.isInteger(n)&&n>0&&n<COLS*ROWS&&n%COLS>0&&n%COLS<COLS-1&&Math.floor(n/COLS)>0&&Math.floor(n/COLS)<ROWS-1;
const xy=n=>[n%COLS,Math.floor(n/COLS)];
export function blankMap(){return {version:VERSION,walls:[],cores:[3*COLS+4,11*COLS+16],exit:13*COLS+19}}
export function qualifyMap(m){
 if(!m||typeof m!=="object"||Array.isArray(m)||Object.keys(m).sort().join(",")!=="cores,exit,version,walls"||m.version!==VERSION)throw Error("Unsupported level format.");
 if(!Array.isArray(m.walls)||m.walls.length>80||!Array.isArray(m.cores)||m.cores.length<1||m.cores.length>6||!interior(m.exit))throw Error("Use up to 80 walls, 1–6 cores and one interior exit.");
 const start=COLS+1,all=[...m.walls,...m.cores,m.exit,start];
 if(!all.every(interior)||new Set(all).size!==all.length)throw Error("Objects overlap or occupy an invalid tile.");
 const walls=new Set(m.walls),seen=new Set([start]),queue=[start],distance=new Map([[start,0]]);
 for(let i=0;i<queue.length;i++){
  const n=queue[i];
  for(const k of [n-1,n+1,n-COLS,n+COLS]){
   if(!interior(k)||walls.has(k)||seen.has(k))continue;
   seen.add(k);queue.push(k);distance.set(k,distance.get(n)+1);
  }
 }
 if(![...m.cores,m.exit].every(n=>seen.has(n)))throw Error("Every core and exit must be reachable from the spawn.");
 return {version:VERSION,walls:[...m.walls].sort((a,b)=>a-b),cores:[...m.cores].sort((a,b)=>a-b),exit:m.exit,reachable:seen.size,exitDistance:distance.get(m.exit)};
}
export function compileMap(m){
 const q=qualifyMap(m);
 return {name:"FOUNDRY STUDIO",walls:q.walls.map(n=>[...xy(n),1,1]),cores:q.cores.map(xy),exit:xy(q.exit),patrols:[],generator:VERSION};
}
export function editMap(m,n,tool){
 if(!interior(n)||n===COLS+1||!["wall","core","exit","erase"].includes(tool))throw Error("Select an interior tile other than spawn.");
 const next=structuredClone(m);
 if(tool==="erase"&&n===next.exit)throw Error("Move the exit instead of erasing it.");
 if(tool!=="exit"&&n===next.exit)throw Error("Move the exit first.");
 next.walls=next.walls.filter(k=>k!==n);next.cores=next.cores.filter(k=>k!==n);
 if(tool==="wall"){if(next.walls.length>=80)throw Error("Wall limit reached.");next.walls.push(n)}
 if(tool==="core"){if(next.cores.length>=6)throw Error("Core limit reached.");next.cores.push(n)}
 if(tool==="exit")next.exit=n;
 return next;
}
