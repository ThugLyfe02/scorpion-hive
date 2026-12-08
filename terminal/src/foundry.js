import {qualifyMap} from "./studio-engine.mjs";
import {GENERATOR} from "./infinite.mjs";
export function foundryExperience({api,content,heading,make,action,launch,launchMap,studioDraft,run}){
 async function hub(){
  const data=await api("foundry-hub");heading("FOUNDRY // WORLD LIBRARY");
  content.append(make("p","Explore a world code in RIFT, then propose it for the community library. Two founders independently review the exact title, code and generator version."));
  for(const w of data.published){
   const card=make("article",undefined,"expedition-card");card.append(make("h3",w.title),make("p",w.seed+" · "+w.generator,"fine"));
   if(w.generator===GENERATOR)card.append(action("Launch "+w.title,async()=>launch(w.seed)));
   content.append(card);
  }
  if(!data.published.length)content.append(make("p","No approved procedural worlds yet."));
  content.append(make("h3","Your submissions"));
  for(const w of data.mine){
   const card=make("article",undefined,"lineage");card.append(make("h3",w.title),make("p",w.id+" · "+w.state));
   if(w.state!=="withdrawn")card.append(action("Withdraw "+w.title,async()=>{
    card.append(action("Confirm withdrawal",async()=>{await api("foundry-withdraw",{id:w.id,confirm:true});await hub()}))
   }));
   content.append(card);
  }
  const form=make("form"),title=make("input"),seed=make("input"),consent=make("input");
  title.required=true;title.maxLength=60;title.minLength=3;title.setAttribute("aria-label","World title");
  seed.required=true;seed.maxLength=24;seed.pattern="[A-Za-z0-9-]{1,24}";seed.setAttribute("aria-label","Foundry world code");
  consent.type="checkbox";consent.required=true;consent.id="foundry-consent";
  const a=make("label","World title"),b=make("label","World code"),c=make("label"," I consent to publication after independent review.");a.append(title);b.append(seed);c.prepend(consent);
  const submit=make("button","Submit world for review","primary");submit.type="submit";
  form.append(a,b,c,submit);form.addEventListener("submit",e=>{e.preventDefault();run(async()=>{await api("foundry-submit",{title:title.value,seed:seed.value,consent:consent.checked});await hub()})});
  content.append(make("h3","Propose a world"),form,make("p","No executable content, private data or client-reported victories. Published world codes can still be typed manually after withdrawal; withdrawal removes the listing, not the deterministic generator.","fine"),action("Custom map library",maps));
 }
 async function maps(){
  const data=await api("studio-hub");heading("FOUNDRY STUDIO // PUBLISHED MAPS");
  content.append(make("p","Design a map in local Studio and submit the exact non-executable layout for independent review. The server checks reachability again."));
  for(const w of data.published){
   const c=make("article",undefined,"expedition-card");c.append(make("h3",w.title),make("p",w.qualification.cores+" cores · "+w.qualification.reachable+" reachable tiles · exit distance "+w.qualification.exit_distance,"fine"),
    action("Play map "+w.title,async()=>{const r=await api("studio-play",{id:w.id});launchMap(r.map)}));content.append(c);
  }
  if(!data.published.length)content.append(make("p","No approved custom maps yet."));
  content.append(make("h3","Your map submissions"));
  for(const w of data.mine){
   const c=make("article",undefined,"lineage");c.append(make("h3",w.title),make("p",w.id+" · "+w.state));
   c.append(action("Preview "+w.title,async()=>{const r=await api("studio-play",{id:w.id});launchMap(r.map)}));
   if(w.state!=="withdrawn")c.append(action("Withdraw map "+w.title,async()=>{c.append(action("Confirm map withdrawal",async()=>{await api("studio-withdraw",{id:w.id,confirm:true});await maps()}))}));
   content.append(c);
  }
  const form=make("form"),title=make("input"),raw=make("textarea"),consent=make("input");
  title.required=true;title.minLength=3;title.maxLength=60;title.setAttribute("aria-label","Custom map title");
  raw.required=true;raw.maxLength=4096;raw.rows=5;raw.setAttribute("aria-label","Custom map JSON");
  consent.type="checkbox";consent.required=true;
  const a=make("label","Map title"),b=make("label","Map JSON"),c=make("label"," I consent to custom map publication.");a.append(title);b.append(raw);c.prepend(consent);
  const draft=action("Use current Studio draft",async()=>{raw.value=JSON.stringify(studioDraft())});
  const submit=make("button","Submit custom map","primary");submit.type="submit";
  form.append(a,b,draft,c,submit);
  form.addEventListener("submit",e=>{e.preventDefault();run(async()=>{
   const q=qualifyMap(JSON.parse(raw.value));const map={version:q.version,walls:q.walls,cores:q.cores,exit:q.exit};
   await api("studio-submit",{title:title.value,map,consent:consent.checked});await maps();
  })});
  content.append(form,action("Procedural world library",hub),make("p","Approved maps are local practice, not official scores. Withdrawal prevents new library launches but cannot revoke copies already exported.","fine"));
 }
 return hub;
}
