// Original procedural scenes. Pure geometry is independent of DOM and rendering.
export const WIDTH=720,HEIGHT=310;
const TAU=Math.PI*2;
export function cinematicFrame(index){
 if(!Number.isInteger(index)||index<0||index>2)throw Error("Unknown transmission.");
 const stars=Array.from({length:72},(_,i)=>({x:(i*137+31)%WIDTH,y:(i*97+17)%HEIGHT,r:i%13===0?1.8:.6}));
 const rings=[34,56,84,115];
 const center=[360,145];
 const nodes=Array.from({length:index===2?6:3},(_,i)=>{
  const a=i*TAU/(index===2?6:3)-Math.PI/2;
  return {x:center[0]+Math.cos(a)*(index===2?108:125),y:center[1]+Math.sin(a)*100,kind:index===1&&i>0?"dependent":"source"};
 });
 const edges=index===1?[[0,1],[0,2]]:nodes.map((_,i)=>[i,-1]);
 const skyline=index===2?Array.from({length:15},(_,i)=>({x:i*49+5,y:270-(35+(i*61)%100),w:33,h:35+(i*61)%100})): [];
 return {index,stars,rings,center,nodes,edges,skyline,palette:["#76d9f2","#c8a4ff","#e7c676"][index]};
}
