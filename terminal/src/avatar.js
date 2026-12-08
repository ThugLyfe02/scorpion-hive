// Server-owned equipment. The standalone HQ remains an unrestricted local preview.
export function avatarExperience({api,content,heading,make,action,apply,run}){
 async function hub(){
  const r=await api("avatar");heading("AVATAR FORGE PRIME");
  content.append(make("p","Your account loadout is saved across devices. Cosmetics unlock from existing community accomplishments, not local game scores."));
  const form=make("form"),fields={};
  for(const [kind,options] of Object.entries(r.options)){
   const label=make("label",kind[0].toUpperCase()+kind.slice(1)),select=make("select");
   select.setAttribute("aria-label","Account "+kind);
   for(const x of options){const option=make("option",x.id+(x.available?"":" · locked: "+x.requires));option.value=x.id;option.disabled=!x.available;select.append(option)}
   select.value=r.equipped[kind];fields[kind]=select;label.append(select);form.append(label);
  }
  const submit=make("button","Save account loadout","primary");submit.type="submit";form.append(submit);
  form.addEventListener("submit",e=>{e.preventDefault();run(async()=>{
   await api("avatar-equip",{revision:r.revision,...Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]))});await hub()
  })});
  content.append(make("p","Revision "+r.revision+" · "+Object.values(r.equipped).join(" / "),"verdict"),form,
   action("Wear saved loadout in HQ",async()=>apply(r.equipped)),make("p",r.qualification,"fine"));
 }
 return hub;
}
