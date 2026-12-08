// GRAVITY ZERO: local deterministic time trial with momentum and recorded ghosts.
export const STEP=1/60, WIDTH=960, HEIGHT=640, CX=480,CY=320;
const TAU=Math.PI*2;
export const TRACKS=Object.freeze([
 Object.freeze({name:"ORBITAL CIRCUIT",rx:340,ry:222,width:.24,accent:"#56d8e2"}),
 Object.freeze({name:"ECLIPSE RING",rx:365,ry:205,width:.17,accent:"#bd9af5"})
]);
export function onTrack(track,x,y){
 const radius=Math.hypot((x-CX)/track.rx,(y-CY)/track.ry);
 return radius>=1-track.width&&radius<=1+track.width;
}
export function gate(track,n){
 const a=-Math.PI/2+n*TAU/8;
 return {x:CX+Math.cos(a)*track.rx,y:CY+Math.sin(a)*track.ry,angle:a};
}
export function createRace(index=0){
 const track=TRACKS[index];if(!track)throw Error("Unknown circuit");
 const start=gate(track,0);
 return {index,track,x:start.x,y:start.y,vx:0,vy:0,heading:0,energy:100,ticks:0,penalty:0,next:1,passed:0,lap:1,
 status:"racing",hits:0,trail:[],samples:[{tick:0,x:start.x,y:start.y,heading:0}],ghostValid:true};
}
function progress(r){
 const g=gate(r.track,r.next%8);
 // A gate spans the entire legal track width, matching the rendered line.
 const angle=Math.atan2((r.y-CY)/r.track.ry,(r.x-CX)/r.track.rx);
 const delta=Math.atan2(Math.sin(angle-g.angle),Math.cos(angle-g.angle));
 if(Math.abs(delta)>.045||!onTrack(r.track,r.x,r.y))return;
 r.passed++;r.next++;
 if(r.passed===8){r.lap=2}
 if(r.passed===16)r.status="finished";
}
export function stepRace(r,input={}){
 if(r.status!=="racing")return r;
 r.ticks++;
 let dx=Number(Boolean(input.right))-Number(Boolean(input.left)),dy=Number(Boolean(input.down))-Number(Boolean(input.up));
 const mag=Math.hypot(dx,dy);if(mag){dx/=mag;dy/=mag}
 const boost=Boolean(input.boost)&&r.energy>0&&mag>0;
 r.energy=Math.max(0,Math.min(100,r.energy+(boost?-37:18)*STEP));
 const accel=boost?650:350,drag=input.brake?.87:.982;
 r.vx=(r.vx+dx*accel*STEP)*drag;r.vy=(r.vy+dy*accel*STEP)*drag;
 const limit=boost?365:235,vel=Math.hypot(r.vx,r.vy);
 if(vel>limit){r.vx*=limit/vel;r.vy*=limit/vel}
 if(vel>5)r.heading=Math.atan2(r.vy,r.vx);
 const x=r.x+r.vx*STEP,y=r.y+r.vy*STEP;
 if(onTrack(r.track,x,y)){r.x=x;r.y=y}
 else{
  // A boundary impact dissipates momentum, never teleports across the track.
  if(Math.hypot(r.vx,r.vy)>65){r.hits++;r.penalty+=60}
  r.vx*=-.24;r.vy*=-.24;
 }
 progress(r);
 if(r.ticks%3===0){
  r.trail.push({x:r.x,y:r.y});if(r.trail.length>30)r.trail.shift();
  if(r.samples.length<3600)r.samples.push({tick:r.ticks,x:r.x,y:r.y,heading:r.heading});else r.ghostValid=false;
 }
 return r;
}
export function raceTime(r){return (r.ticks+r.penalty)/60}
export function ghostRecord(r){
 if(r.status!=="finished"||!r.ghostValid)return null;
 return {index:r.index,time:raceTime(r),samples:[...r.samples,{tick:r.ticks,x:r.x,y:r.y,heading:r.heading}]};
}
export function ghostAt(record,tick){
 if(!record||!record.samples.length)return null;
 const a=record.samples;let lo=0,hi=a.length-1;
 while(lo<hi){const m=Math.ceil((lo+hi)/2);if(a[m].tick<=tick)lo=m;else hi=m-1}
 const p=a[lo],q=a[Math.min(lo+1,a.length-1)],f=q.tick===p.tick?0:Math.max(0,Math.min(1,(tick-p.tick)/(q.tick-p.tick)));
 return {x:p.x+(q.x-p.x)*f,y:p.y+(q.y-p.y)*f,heading:p.heading};
}
