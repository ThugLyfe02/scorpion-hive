// Original short synthesized game sound effects, opt-in, no downloaded media.
export function arcadeAudio(){
 let ctx=null,enabled=false;const active=new Set();
 const tones={pulse:[220,85,.13],core:[440,880,.17],hit:[110,55,.12],damage:[170,65,.19],burst:[90,35,.23],dash:[200,360,.12],win:[330,660,.24]};
 async function toggle(){
  if(enabled){mute();return false}
  try{
   const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return false;
   ctx??=new Audio();await ctx.resume();enabled=ctx.state==="running";return enabled;
  }catch{return false}
 }
 function mute(){enabled=false;for(const node of active){try{node.stop()}catch{}}active.clear();if(ctx)ctx.suspend().catch(()=>{})}
 function cue(kind){
  if(!enabled||!ctx||ctx.state!=="running"||active.size>=5||!tones[kind])return;
  const [from,to,duration]=tones[kind],osc=ctx.createOscillator(),gain=ctx.createGain(),at=ctx.currentTime;
  osc.type=kind==="damage"||kind==="burst"?"triangle":"sine";
  osc.frequency.setValueAtTime(from,at);osc.frequency.exponentialRampToValueAtTime(to,at+duration);
  gain.gain.setValueAtTime(.0001,at);gain.gain.exponentialRampToValueAtTime(.035,at+.015);
  gain.gain.exponentialRampToValueAtTime(.0001,at+duration);
  osc.connect(gain);gain.connect(ctx.destination);active.add(osc);
  osc.onended=()=>{active.delete(osc);osc.disconnect();gain.disconnect()};osc.start(at);osc.stop(at+duration+.01);
 }
 return {toggle,mute,cue,enabled:()=>enabled};
}
