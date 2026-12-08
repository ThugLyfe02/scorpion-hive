// Reusable, deterministic game primitives. No rendering or runtime dependencies.
export const STEP=1/60;
export function direction(input={}){
 const x=Number(Boolean(input.right))-Number(Boolean(input.left)),y=Number(Boolean(input.down))-Number(Boolean(input.up)),m=Math.hypot(x,y)||1;
 return [x/m,y/m];
}
export function circleRect(x,y,r,b){
 const a=Math.max(b.x,Math.min(x,b.x+b.w)),c=Math.max(b.y,Math.min(y,b.y+b.h));
 return (x-a)**2+(y-c)**2<r*r;
}
export function slide(body,dx,dy,blocked,maxStep=5){
 const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/maxStep));
 for(let i=0;i<n;i++){
  const x=body.x+dx/n,y=body.y+dy/n;
  if(!blocked(x,body.y))body.x=x;
  if(!blocked(body.x,y))body.y=y;
 }
 return body;
}
export const INPUTS=Object.freeze(["up","down","left","right","attack","dash","boost","brake","crouch","decoy","sprint"]);
export function pack(input){return INPUTS.reduce((m,k,i)=>m|(input[k]?1<<i:0),0)}
export function unpack(mask){
 if(!Number.isInteger(mask)||mask<0||mask>=1<<INPUTS.length)throw Error("Invalid input frame");
 return Object.fromEntries(INPUTS.map((k,i)=>[k,Boolean(mask&(1<<i))]));
}
// Replay stores only explicit simulation inputs and bounded runs; no clock or credentials.
export const REPLAY_LIMIT=36000;
export function tape(engine,version,config){
 if(typeof engine!=="string"||typeof version!=="string")throw Error("Versioned engine required");
 return {engine,version,config:structuredClone(config),frames:0,segments:[]};
}
export function record(t,input){
 if(t.frames>=REPLAY_LIMIT)throw Error("Replay limit reached");
 const mask=pack(input),last=t.segments.at(-1);
 if(last?.mask===mask)last.count++;else t.segments.push({mask,count:1});
 t.frames++;return t;
}
export function replay(t,adapter){
 if(t.engine!==adapter.engine||t.version!==adapter.version||!Number.isInteger(t.frames)||t.frames<0||t.frames>REPLAY_LIMIT||!Array.isArray(t.segments)||t.segments.length>t.frames)throw Error("Invalid replay envelope");
 let count=0;const g=adapter.create(structuredClone(t.config));
 for(const seg of t.segments){
  if(!Number.isInteger(seg.count)||seg.count<1||count+seg.count>t.frames)throw Error("Invalid replay segment");
  const input=unpack(seg.mask);
  for(let n=0;n<seg.count;n++)adapter.step(g,input);
  count+=seg.count;
 }
 if(count!==t.frames)throw Error("Incomplete replay");
 return adapter.snapshot(g);
}
