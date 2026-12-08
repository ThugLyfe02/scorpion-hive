import {GENERATOR} from "./infinite.mjs";
export function foundryExperience({api,content,heading,make,action,launch,run}){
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
  content.append(make("h3","Propose a world"),form,make("p","No executable content, private data or client-reported victories. Published world codes can still be typed manually after withdrawal; withdrawal removes the listing, not the deterministic generator.","fine"));
 }
 return hub;
}
