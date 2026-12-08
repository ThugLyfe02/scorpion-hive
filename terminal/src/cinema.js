// Original authored cinematic briefing. User-paced, optional synthesized
// nonmusical cue, no auto-play, network, microphone or external media.
export const TRANSMISSIONS=[
 {title:"FIRST SIGNAL",code:"001 / THE FRACTURE",body:"The archive has stopped receiving its primary signal. Three separate analysts hold the evidence. No one has the entire picture.",glyph:"◆"},
 {title:"THE CONTRADICTION",code:"002 / THE TRIBUNAL",body:"A council celebrates an extraordinary conclusion. A single source dependency threatens the entire claim. Your task is not to agree. Your task is to understand.",glyph:"◇"},
 {title:"THE LIVING ARCHIVE",code:"003 / CIVILIZATION",body:"The institution grows only when real investigators contribute completed work. Every district represents a different kind of understanding.",glyph:"⬡"},
];
export function cinemaExperience({content,heading,make,action,stopLive,enterCity}){
 let step=0,sound=false;
 function cue(){
  if(!sound)return;
  try{
   const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return;
   const ctx=new Audio();const oscillator=ctx.createOscillator();const gain=ctx.createGain();
   oscillator.type="sine";oscillator.frequency.setValueAtTime(180,ctx.currentTime);
   oscillator.frequency.linearRampToValueAtTime(90,ctx.currentTime+.18);
   gain.gain.setValueAtTime(.035,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.0001,ctx.currentTime+.2);
   oscillator.connect(gain);gain.connect(ctx.destination);oscillator.onended=()=>ctx.close().catch(()=>{});
   oscillator.start();oscillator.stop(ctx.currentTime+.21);
  }catch{/* audio unavailable: captions remain authoritative */}
 }
 function render(){
  heading("HIVE CINEMA");
  const x=TRANSMISSIONS[step],scene=make("article",undefined,"cinema-scene");
  const glyph=make("div",x.glyph,"cinema-glyph");glyph.setAttribute("aria-hidden","true");
  scene.append(make("small",x.code),glyph,make("h3",x.title),make("p",x.body));
  content.append(scene,make("p","TRANSMISSION "+(step+1)+"/"+TRANSMISSIONS.length,"eyebrow"));
  content.append(action(sound?"Disable sound cues":"Enable sound cues",async()=>{sound=!sound;if(sound)cue();render()}));
  if(step>0)content.append(action("Previous transmission",async()=>{step--;cue();render()}));
  if(step<TRANSMISSIONS.length-1)content.append(action("Next transmission",async()=>{step++;cue();render()}));
  else content.append(action("Enter Civilization",enterCity));
  content.append(make("p","Original fictional briefing · captions always visible · no automatic playback or network audio","fine"));
 }
 return async function cinema(){stopLive();step=0;sound=false;render()};
}
