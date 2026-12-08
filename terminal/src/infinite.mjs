// INFINITE WORLDS: versioned deterministic expedition generator.
// The entire map is a connected floor plan; each vertical barrier has a
// two-tile opening, and horizontal decoration cannot close the reserved spine.
export const GENERATOR="infinite-v1";
export function parseSeed(value){
 if(typeof value!=="string"||!/^[A-Z0-9-]{1,24}$/i.test(value.trim()))throw Error("Use a world code of 1–24 letters, numbers or dashes.");
 return value.trim().toUpperCase();
}
function rngFor(seed){
 let s=2166136261;for(const c of GENERATOR+":"+parseSeed(seed))s=Math.imul(s^c.charCodeAt(0),16777619)>>>0;
 return ()=>{s=(s+0x6d2b79f5)>>>0;let t=s;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return ((t^(t>>>14))>>>0)/4294967296}
}
export function generateSector(seed){
 seed=parseSeed(seed);const rng=rngFor(seed),pick=(n)=>Math.floor(rng()*n);
 const walls=[],barriers=[4,8,12,16],cores=[],patrols=[];
 for(const x of barriers){
  const gap=2+pick(10); // gap in interior y=2..11, always two contiguous tiles
  if(gap>1)walls.push([x,1,1,gap-1]);
  if(gap+2<14)walls.push([x,gap+2,1,14-(gap+2)]);
 }
 // Every chamber has three walkable interior columns. Cores and patrols
 // stay on the chamber centerline; no untested random obstacle placement.
 for(let c=0;c<5;c++){
  const x=2+c*4,y=2+pick(10);
  cores.push([x,y]);
  if(c>0)patrols.push([[x-1,6],[x+1,6]]);
 }
 return {name:"INFINITE // "+seed,walls,cores,patrols,exit:[19,13],seed,generator:GENERATOR};
}
