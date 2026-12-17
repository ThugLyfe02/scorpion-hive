import {chromium} from "playwright";
import {spawn} from "node:child_process";
import {createInterface} from "node:readline";
import {resolve} from "node:path";
import assert from "node:assert/strict";
const child=spawn("python",["-m","terminal.test.linked_fixture"],{cwd:resolve(".."),stdio:["ignore","pipe","inherit"]});
let browser;
try{
 const line=await new Promise((ok,fail)=>{
  const rl=createInterface({input:child.stdout});
  const timer=setTimeout(()=>fail(Error("Fixture timed out")),15000);
  child.once("exit",()=>{clearTimeout(timer);fail(Error("Fixture exited"))});
  rl.once("line",value=>{clearTimeout(timer);rl.close();ok(value)});
 });
 const [ready,port,a,b]=line.split(" ");
 assert.equal(ready,"READY");
 const origin="http://127.0.0.1:"+port;
 browser=await chromium.launch({headless:true});
 const contexts=await Promise.all([browser.newContext({viewport:{width:390,height:844}}),browser.newContext({viewport:{width:1440,height:1000}})]);
 const pages=await Promise.all(contexts.map(c=>c.newPage()));
 for(const [i,page] of pages.entries()){
  await page.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
  await page.goto(origin);
  await page.getByRole("button",{name:/Linked member/i}).click();
  await page.getByLabel("Private pairing code from /terminal-link").fill(i?b:a);
  await page.getByRole("button",{name:"Connect member session"}).click();
  await page.getByRole("heading",{name:"Official Research Passport"}).waitFor();
 }
 const [p1,p2]=pages;
 await p1.getByRole("button",{name:"Official mission"}).click();
 await p1.getByRole("button",{name:"100%",exact:true}).click();
 await p1.getByText("100 XP recorded in Discord",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Refresh passport"}).click();
 await p1.getByRole("heading",{name:"Official Research Passport"}).waitFor();
 assert.match(await p1.locator("#member-content").textContent(),/Educational XP100/);
 assert.match(await p2.locator("#member-content").textContent(),/Educational XP0/);
 await p1.getByRole("button",{name:"Official transfer",exact:true}).click();
 await p1.getByRole("heading",{name:"Official knowledge transfer"}).waitFor();
 await p1.locator("#member-content button").first().click();
 await p1.getByRole("heading",{name:"Transfer debrief"}).waitFor();
 await p1.getByRole("button",{name:"Collective progress",exact:true}).click();
 await p1.getByRole("heading",{name:"Collective progress"}).waitFor();
 await p1.getByRole("button",{name:"Research lab",exact:true}).click();
 await p1.getByText("No active community lessons yet.").waitFor();
 for(const p of pages){
  await p.getByRole("button",{name:"War rooms"}).click();
  await p.getByRole("button",{name:/Qualification exercise/}).click();
  await p.getByRole("button",{name:/Verify the source/}).waitFor();
 }
 assert.match(await p1.locator("#member-content").textContent(),/Liquidity analyst/);
 assert.match(await p2.locator("#member-content").textContent(),/Evidence analyst/);
 await p1.getByRole("button",{name:"Enable room auto-refresh"}).click();
 await p1.getByRole("button",{name:"Disable room auto-refresh"}).waitFor();
 await p1.getByRole("button",{name:"Disable room auto-refresh"}).click();
 await p1.getByRole("button",{name:"Enable room auto-refresh"}).waitFor();
 await p1.getByRole("button",{name:/Verify the source/}).click();
 await p1.getByText("1/2 decisions recorded",{exact:true}).waitFor();
 await p2.getByRole("button",{name:"Refresh shared room"}).click();
 await p2.getByText("1/2 decisions recorded",{exact:true}).waitFor();
 await p2.getByRole("button",{name:/Verify the source/}).click();
 await p2.getByText("2/2 decisions recorded",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Refresh shared room"}).click();
 await p1.getByText("2/2 decisions recorded",{exact:true}).waitFor();
 for(const [i,p] of pages.entries()){
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.equal(await p.evaluate(()=>localStorage.length+sessionStorage.length),0);
  await p.screenshot({path:"browser-evidence/linked-room-"+i+".png",fullPage:true});
 }
 // Cross-browser, three-chapter shared expedition against the canonical API.
 for(const p of pages)await p.getByRole("button",{name:"Classified expeditions",exact:true}).click();
 await p1.getByRole("button",{name:"Create THE FRACTURE",exact:true}).click();
 await p1.getByText(/Crew code:/).waitFor();
 await p2.getByRole("button",{name:"Classified expeditions",exact:true}).click();
 await p2.getByRole("button",{name:/Join THE FRACTURE/}).click();
 await p1.getByRole("button",{name:"Refresh dossier",exact:true}).click();
 await p1.getByRole("button",{name:"Launch expedition",exact:true}).click();
 await p1.getByText(/EYES ONLY/).waitFor();
 await p2.getByRole("button",{name:"Refresh dossier",exact:true}).click();
 await p2.getByText(/EYES ONLY/).waitFor();
 assert.match(await p1.locator(".expedition-secret").textContent(),/14 minutes/);
 assert.match(await p2.locator(".expedition-secret").textContent(),/same screenshot/);
 await p1.getByRole("button",{name:"Decrypt & share clue",exact:true}).click();
 await p2.getByRole("button",{name:"Decrypt & share clue",exact:true}).click();
 await p2.getByText(/Evidence Architect \/ crew/).waitFor();
 await p1.getByRole("button",{name:"Refresh dossier",exact:true}).click();
 await p1.getByText(/Evidence Architect \/ crew/).waitFor();
 await p1.screenshot({path:"browser-evidence/expedition-private.png",fullPage:true});
 const decisions=["Verify independent, timestamped sources","Stress executable prices and available depth","Rebuild the replay from point-in-time records"];
 for(let n=0;n<decisions.length;n++){
  if(n>0){
   for(const p of pages)await p.getByRole("button",{name:"Decrypt & share clue",exact:true}).click();
  }
  await p1.getByRole("button",{name:decisions[n],exact:true}).click();
  await p1.getByText("1/2 decisions locked",{exact:true}).waitFor();
  await p2.getByRole("button",{name:decisions[n],exact:true}).click();
  if(n<2)await p2.getByRole("button",{name:"Decrypt & share clue",exact:true}).waitFor();
  else await p2.getByRole("heading",{name:"Dossier resolved",exact:true}).waitFor();
  await p1.getByRole("button",{name:"Refresh dossier",exact:true}).click();
  if(n<2)await p1.getByRole("button",{name:"Decrypt & share clue",exact:true}).waitFor();
 }
 for(const p of pages){
  await p.getByRole("heading",{name:"Dossier resolved",exact:true}).waitFor();
  await p.getByText("3/3 supported team decisions",{exact:true}).waitFor();
  await p.getByText("Fracture Archivist",{exact:true}).waitFor();
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 }
 await p2.screenshot({path:"browser-evidence/expedition-resolved.png",fullPage:true});
 await p1.getByRole("button",{name:"Passport & DNA",exact:true}).click();
 await p1.getByText("Fracture Archivist",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Mirage Vault",exact:true}).click();
 await p1.getByRole("button",{name:"Open THE ECHO CHAMBER",exact:true}).click();
 await p1.getByText("0/4 exhibits examined",{exact:true}).waitFor();
 for(let i=0;i<4;i++){
  await p1.getByRole("button",{name:"Inspect "+String.fromCharCode(65+i),exact:true}).click();
  await p1.getByText((i+1)+"/4 exhibits examined",{exact:true}).waitFor();
 }
 await p1.getByRole("button",{name:"Inspect the independent registry and reconcile the correction",exact:true}).click();
 await p1.getByText("Echo Cartographer",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/mirage-vault.png",fullPage:true});
 await p2.getByRole("button",{name:"The Constellation",exact:true}).click();
 await p2.getByText("2 current investigators",{exact:true}).waitFor();
 await p2.getByText("FIRST SIGNAL",{exact:true}).waitFor();
 await p2.screenshot({path:"browser-evidence/constellation.png",fullPage:true});
 await p1.getByRole("button",{name:"Passport & DNA",exact:true}).click();
 await p1.getByText("Echo Cartographer",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Multiverse",exact:true}).click();
 for(const choices of [["Verify the independent feed","Run a bounded falsification test","Defer publication and preserve the evidence"],
                       ["Continue using the cached feed","Publish the popular explanation","Release the strongest narrative"]]){
  await p1.getByRole("button",{name:"Enter THE BLACKOUT",exact:true}).click();
  for(let i=0;i<choices.length;i++){
   await p1.getByRole("button",{name:new RegExp(choices[i])}).click();
   if(i<2)await p1.getByText("Stage "+(i+2)+"/3",{exact:true}).waitFor();
  }
  await p1.getByText("Timeline completed.",{exact:false}).waitFor();
  await p1.getByRole("button",{name:"Multiverse hub",exact:true}).click();
 }
 await p1.getByRole("button",{name:"Compare timelines",exact:true}).click();
 await p1.getByRole("heading",{name:"COUNTERFACTUAL REVIEW",exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/multiverse-review.png",fullPage:true});
 await p1.getByRole("button",{name:"Oracle Trials",exact:true}).click();
 await p1.getByRole("button",{name:"Begin FIRST PRINCIPLES",exact:true}).click();
 for(const [i,value] of [31,64,7,69,70,38].entries()){
  await p1.getByText("QUESTION "+(i+1)+"/6",{exact:true}).waitFor();
  await p1.getByLabel("Probability estimate",{exact:true}).fill(String(value));
  await p1.getByRole("button",{name:"Lock estimate",exact:true}).click();
 }
 await p1.getByRole("heading",{name:"Mathematical debrief",exact:true}).waitFor();
 await p1.getByText("Oracle Initiate: probability-v1",{exact:true}).waitFor();
 assert.equal(await p1.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await p1.screenshot({path:"browser-evidence/oracle-debrief.png",fullPage:true});
 await p1.getByRole("button",{name:"Passport & DNA",exact:true}).click();
 await p1.getByText("Oracle Initiate: probability-v1",{exact:true}).waitFor();
 await p2.getByRole("button",{name:"Passport & DNA",exact:true}).click();
 await p2.getByRole("heading",{name:"Official Research Passport"}).waitFor();
 assert.equal(await p2.getByText("Oracle Initiate: probability-v1",{exact:true}).count(),0);
 await p1.getByRole("button",{name:"Civilization",exact:true}).click();
 await p1.getByRole("heading",{name:"CIVILIZATION",exact:true}).waitFor();
 await p1.getByRole("button",{name:"Enter the Tribunal",exact:true}).click();
 await p1.getByRole("button",{name:"Open echo-v1",exact:true}).click();
 for(const choice of ["All reports quote one original bulletin.","Agreement may reflect a common source.","Withhold corroboration pending independent evidence."]){
  await p1.getByRole("button",{name:choice,exact:true}).click();
 }
 await p1.getByText("3/3 supported decisions",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Return to Civilization",exact:true}).click();
 await p1.getByRole("button",{name:"Support forum",exact:true}).click();
 await p1.getByText("Your contribution recorded.",{exact:true}).waitFor();
 await p1.getByText("1/4 districts constructed",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/civilization.png",fullPage:true});
 await p1.getByRole("button",{name:"Recover transmission",exact:true}).click();
 await p1.getByRole("button",{name:"Record uncertainty and specify what evidence would resolve the dispute",exact:true}).click();
 await p1.getByText("Supported conclusion",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Civilization",exact:true}).last().click();
 await p1.getByRole("button",{name:"Infinite Archive",exact:true}).click();
 await p1.getByRole("button",{name:"Play The creator test",exact:true}).click();
 await p1.getByRole("button",{name:"50%",exact:true}).click();
 await p1.getByText("Supported answer",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/infinite-archive.png",fullPage:true});
 await p1.getByRole("button",{name:"Infinite Archive",exact:true}).click();
 await p1.getByRole("button",{name:"Collective discovery",exact:true}).click();
 await p1.getByText("Distinct external players · 1",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Civilization",exact:true}).last().click();
 await p1.getByRole("button",{name:"Genesis Olympiad",exact:true}).click();
 await p1.getByRole("button",{name:"Open test-olympiad",exact:true}).click();
 for(const choice of ["96","Freeze the candidate and evaluate a distinct partition","Reconcile with authoritative state","56.25%","Reserve interactive capacity and bound research jobs","One at most"]){
  await p1.getByRole("button",{name:choice,exact:true}).click();
 }
 await p1.getByText("All answers locked. Scores available after event close.",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Share anonymous alias",exact:true}).click();
 await p1.getByRole("button",{name:"Hide my alias",exact:true}).waitFor();
 await p1.getByRole("button",{name:"HIVE Cinema",exact:true}).click();
 await p1.getByRole("heading",{name:"FIRST SIGNAL",exact:true}).waitFor();
 await p1.locator(".cinema-art").waitFor();
 await p1.screenshot({path:"browser-evidence/genesis-cinema.png",fullPage:true});
 await p1.getByRole("button",{name:"Next transmission",exact:true}).click();
 await p1.getByRole("heading",{name:"THE CONTRADICTION",exact:true}).waitFor();
 await p1.getByRole("button",{name:"Next transmission",exact:true}).click();
 await p1.getByRole("heading",{name:"THE LIVING ARCHIVE",exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/hive-cinema.png",fullPage:true});
 await p1.getByRole("button",{name:"Enter Civilization",exact:true}).click();
 await p1.getByRole("heading",{name:"CIVILIZATION",exact:true}).waitFor();
 assert.equal(await p1.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await p1.getByRole("button",{name:"ODYSSEY Campaign",exact:true}).click();
 for(const [n,id] of ["first-contact","echo","paradox","oracle","tribunal","crew"].entries()){
  await p1.getByRole("button",{name:"Recover "+id,exact:true}).click();
  await p1.getByText((n+1)+"/6 checkpoints recovered",{exact:true}).waitFor();
 }
 await p1.getByRole("button",{name:"Open Reasoning Lab",exact:true}).click();
 for(const [n,id] of ["bayes","cycles","recovery","dependency","consensus","capacity"].entries()){
  await p1.getByRole("button",{name:"Open lock "+id,exact:true}).click();
  await p1.getByLabel("Numeric answer",{exact:true}).fill(["bayes","recovery"].includes(id)?"1/2":"3");
  await p1.getByRole("button",{name:"Lock numeric answer",exact:true}).click();
  await p1.getByText(/Submitted:.*Solution:/).waitFor();
  await p1.getByRole("button",{name:"Reasoning Lab",exact:true}).click();
  await p1.getByText((n+1)+"/6 locks evaluated",{exact:true}).waitFor();
 }
 await p1.getByText("Archive Voyager",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Recovery Lab",exact:true}).click();
 await p1.getByRole("heading",{name:"ANTIBODY // RECOVERY LAB",exact:true}).waitFor();
 // Dependency always has at least 1+2+2 descendants, so answer 3 missed it.
 await p1.getByRole("button",{name:"Review dependency",exact:true}).click();
 await p1.getByLabel("Numeric answer",{exact:true}).fill("3");
 await p1.getByRole("button",{name:"Lock numeric answer",exact:true}).click();
 await p1.getByText("Learning opportunity",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Recovery Lab",exact:true}).click();
 await p1.getByRole("button",{name:"Reasoning Lab",exact:true}).click();
 await p1.getByText("Archive Voyager",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/odyssey-lab.png",fullPage:true});
 await p1.getByRole("button",{name:"Enter Signal Relay",exact:true}).click();
 await p1.getByRole("button",{name:"Create signal relay",exact:true}).click();
 await p1.getByText(/Crew code:/).waitFor();
 await p2.getByRole("button",{name:"ODYSSEY Campaign",exact:true}).click();
 await p2.getByRole("button",{name:"Enter Signal Relay",exact:true}).click();
 await p2.getByRole("button",{name:/Join relay /}).click();
 await p2.getByRole("button",{name:"Share fragment",exact:true}).waitFor();
 await p1.getByRole("button",{name:"Refresh relay",exact:true}).click();
 await p1.getByRole("button",{name:"Share fragment",exact:true}).waitFor();
 assert.notEqual(await p1.locator(".expedition-secret").textContent(),await p2.locator(".expedition-secret").textContent());
 for(let stage=0;stage<3;stage++){
  for(const p of pages){
   await p.getByRole("button",{name:"Share fragment",exact:true}).click();
   await p.locator(".relay-fragment").first().waitFor();
  }
  await p1.getByRole("button",{name:"Refresh relay",exact:true}).click();
  await p1.getByLabel("Numeric answer",{exact:true}).waitFor();
  await p1.getByLabel("Numeric answer",{exact:true}).fill(stage===0?"1/2":"3");
  await p1.getByRole("button",{name:"Lock numeric answer",exact:true}).click();
  await p1.getByText("1/2 answers locked",{exact:true}).waitFor();
  await p2.getByLabel("Numeric answer",{exact:true}).fill(stage===0?"1/2":"3");
  await p2.getByRole("button",{name:"Lock numeric answer",exact:true}).click();
  if(stage<2)await p2.getByText("ROUND "+(stage+2)+"/3",{exact:true}).waitFor();
  else await p2.getByRole("heading",{name:"Signal restored",exact:true}).waitFor();
  await p1.getByRole("button",{name:"Refresh relay",exact:true}).click();
  if(stage<2)await p1.getByText("ROUND "+(stage+2)+"/3",{exact:true}).waitFor();
 }
 await p1.getByText("Relay Architect",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/signal-relay.png",fullPage:true});
 await p1.getByRole("button",{name:"Passport & DNA",exact:true}).click();
 await p1.getByText("Relay Architect",{exact:true}).waitFor();
 await p2.getByRole("button",{name:"TRIAD · Invite 3",exact:true}).click();
 await p2.getByRole("heading",{name:"TRIAD // NETWORK ARCHITECT",exact:true}).waitFor();
 assert.equal(await p2.getByRole("button",{name:"Open TRIAD dossier",exact:true}).count(),0);
 await p1.getByRole("button",{name:"TRIAD · Invite 3",exact:true}).click();
 await p1.getByRole("button",{name:"Open TRIAD dossier",exact:true}).click();
 for(const choice of ["One underlying source, not three independent confirmations","Offer one relevant starting experience and let them explore","Respect the choice and leave participation voluntary"]){
  await p1.getByRole("button",{name:choice,exact:true}).click();
 }
 await p1.getByText("3/3 supported decisions",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/triad-dossier.png",fullPage:true});
 await p1.getByRole("button",{name:"AFTER DARK Arcade",exact:true}).click();
 await p1.getByRole("button",{name:"Play NEURAL OVERLOAD",exact:true}).click();
 await p1.getByRole("group",{name:"Reactor nodes",exact:true}).waitFor();
 const initial=await p1.locator(".reactor-node").evaluateAll(xs=>xs.reduce((m,x,i)=>m|(x.getAttribute("aria-pressed")==="true"?1<<i:0),0));
 function toggled(mask,n){for(const k of [n,...[n-3,n+3,n-1,n+1].filter(k=>k>=0&&k<9&&Math.abs(Math.floor(k/3)-Math.floor(n/3))+Math.abs(k%3-n%3)===1)])mask^=1<<k;return mask}
 let solution=[];
 for(let m=0;m<512;m++){
  let v=initial,seq=[];for(let n=0;n<9;n++)if(m&(1<<n)){v=toggled(v,n);seq.push(n)}
  if(v===0){solution=seq;break}
 }
 assert.ok(solution.length>0);
 for(const [i,n] of solution.entries()){
  await p1.locator(".reactor-node").nth(n).click();
  await p1.getByText((i+1)+"/12 moves",{exact:true}).waitFor();
 }
 await p1.getByRole("heading",{name:"VICTORY",exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/arcade-reactor.png",fullPage:true});
 await p1.getByRole("button",{name:"Arcade hub",exact:true}).click();
 await p1.getByRole("button",{name:"Play PHANTOM RUN",exact:true}).click();
 await p1.getByRole("group",{name:"Archive map",exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/arcade-maze.png",fullPage:true});
 await p1.getByRole("button",{name:"Arcade hub",exact:true}).click();
 await p1.getByRole("button",{name:"Play ZERO SIGNAL",exact:true}).click();
 await p1.getByLabel("Cipher guess",{exact:true}).fill("0123");
 await p1.getByRole("button",{name:"Submit guess",exact:true}).click();
 await p1.locator(".arcade-code-row").first().waitFor();
 await p1.screenshot({path:"browser-evidence/arcade-cipher.png",fullPage:true});
 await p1.getByRole("button",{name:"Arcade hub",exact:true}).click();
 await p1.getByRole("button",{name:"Play VOID RUNNER",exact:true}).click();
 await p1.getByText("INCOMING WAVE",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Shield",exact:true}).click();
 await p1.getByText("1/12 moves",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/arcade-void.png",fullPage:true});
 await p2.getByRole("button",{name:"AFTER DARK Arcade",exact:true}).click();
 await p2.getByRole("heading",{name:"AFTER DARK",exact:true}).waitFor();
 assert.equal(await p2.getByText("Reactor Architect",{exact:true}).count(),0);
 // Shared server-owned board, independently linked browser accounts.
 for(const p of pages){await p.getByRole("button",{name:"HIVE LIVE · Co-op",exact:true}).click();await p.getByRole("checkbox",{name:/I consent/}).check()}
 await p1.getByRole("button",{name:"Create private crew",exact:true}).click();
 const crew=p1.locator("#live-crew-code");await crew.waitFor();
 await p2.getByLabel("Shared crew code",{exact:true}).fill(await crew.textContent());
 await p2.getByRole("button",{name:"Join private crew",exact:true}).click();
 await p2.getByText("2/2 real participants",{exact:true}).waitFor();
 await p1.getByText("2/2 real participants",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"North",exact:true}).click();await p1.getByText(/Your position: 1,2/).waitFor();
 await p1.getByRole("button",{name:"East",exact:true}).click();await p1.getByText(/Your position: 2,2/).waitFor();
 await p2.getByRole("button",{name:"South",exact:true}).click();await p2.getByText(/Your position: 1,6/).waitFor();
 await p2.getByRole("button",{name:"East",exact:true}).click();await p2.getByText("Gate OPEN · 0/2 cores",{exact:true}).waitFor();
 await p1.getByText("Gate OPEN · 0/2 cores",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/hive-live.png",fullPage:true});
 await p1.getByRole("button",{name:"Leave shared room",exact:true}).click();
 await p1.getByRole("button",{name:"Create private crew",exact:true}).waitFor();
 // Approved creator world opens the actual generated RIFT sector; pending
 // submissions remain private. Existing linked session remains isolated.
 await p1.getByRole("button",{name:"FOUNDRY Worlds",exact:true}).click();
 await p1.getByRole("button",{name:"Launch The approved expedition",exact:true}).waitFor();
 await p1.getByLabel("World title",{exact:true}).fill("Private browser world");
 await p1.getByLabel("Foundry world code",{exact:true}).fill("BROWSER-PRIVATE-01");
 await p1.getByRole("checkbox",{name:/I consent to publication/}).check();
 await p1.getByRole("button",{name:"Submit world for review",exact:true}).click();
 await p1.getByRole("heading",{name:"Private browser world",exact:true}).waitFor();
 await p2.getByRole("button",{name:"FOUNDRY Worlds",exact:true}).click();
 await p2.getByRole("button",{name:"Launch The approved expedition",exact:true}).waitFor();
 assert.equal(await p2.getByRole("heading",{name:"Private browser world",exact:true}).count(),0);
 await p1.screenshot({path:"browser-evidence/foundry.png",fullPage:true});
 await p1.getByRole("button",{name:"Launch The approved expedition",exact:true}).click();
 await p1.locator("#panel-rift").waitFor();
 await p1.getByText("WORLD FOUNDRY-CI-01",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"Pause",exact:true}).click();
 await p1.getByRole("button",{name:"04 Linked member",exact:true}).click();
 await p1.getByRole("button",{name:"Avatar Forge Prime",exact:true}).click();
 await p1.getByLabel("Account suit",{exact:true}).selectOption("aegis");
 await p1.getByRole("button",{name:"Save account loadout",exact:true}).click();
 await p1.getByText(/Revision 1 · aegis/).waitFor();
 await p1.getByRole("button",{name:"Wear saved loadout in HQ",exact:true}).click();
 await p1.locator("#panel-hq").waitFor();
 assert.equal(await p1.locator("#hq-suit").inputValue(),"aegis");
 await p1.getByRole("button",{name:"04 Linked member",exact:true}).click();
 for(const p of pages){
  await p.getByRole("button",{name:"Genesis Live Prime",exact:true}).click();
  await p.getByRole("checkbox",{name:/I consent to shared campus presence/}).check();
 }
 await p1.getByRole("button",{name:"Create live campus",exact:true}).click();
 await p1.locator("#campus-code").waitFor();
 await p2.getByLabel("Campus crew code",{exact:true}).fill(await p1.locator("#campus-code").textContent());
 await p2.getByRole("button",{name:"Join live campus",exact:true}).click();
 await p2.getByText(/2\/4 real participants/).waitFor();await p1.getByText(/2\/4 real participants/).waitFor();
 await p1.locator("#campus-canvas").focus();
 await p1.keyboard.down("KeyD");await p1.waitForFunction(()=>Number(document.querySelector("#campus-canvas").dataset.x)>165);await p1.keyboard.up("KeyD");
 await p1.screenshot({path:"browser-evidence/genesis-live-prime.png",fullPage:true});
 // Real held direction inputs; each axis settles before the next corridor.
 async function campusAxis(page,axis,target){
  const canvas=page.locator("#campus-canvas");await canvas.focus();
  for(let i=0;i<12;i++){
   const v=Number(await canvas.getAttribute("data-"+axis)),distance=Math.abs(v-target);
   if(distance<=14)return;
   const positive=v<target,key=axis==="x"?(positive?"KeyD":"KeyA"):(positive?"KeyS":"KeyW");
   // Snapshots lag motion. Use bounded pulses, then observe after neutral
   // input reaches the server instead of crossing the observed target.
   await page.keyboard.down(key);
   try{await page.waitForTimeout(Math.max(115,Math.min(850,(distance-9)/180*1000)))}
   finally{await page.keyboard.up(key)}
   await page.waitForTimeout(330);
  }
  const actual=Number(await canvas.getAttribute("data-"+axis));
  assert.ok(Math.abs(actual-target)<=16,"campus waypoint "+axis+" target="+target+" actual="+actual);
 }
 await campusAxis(p1,"x",170);await campusAxis(p1,"y",130);
 await campusAxis(p2,"x",390);await campusAxis(p2,"y",130);
 await campusAxis(p2,"x",790);await campusAxis(p2,"y",510);
 await p1.getByText(/CLASSIFIED ENCOUNTER DISCOVERED/).waitFor();
 await p2.screenshot({path:"browser-evidence/eclipse-discovery.png",fullPage:true});
 await campusAxis(p1,"x",260);await campusAxis(p2,"x",700);
 await p2.getByText(/ECLIPSE · Sundering/).waitFor();
 await p2.screenshot({path:"browser-evidence/eclipse-live-raid.png",fullPage:true});
 await p1.screenshot({path:"browser-evidence/eclipse-mobile-raid.png",fullPage:true});

 await p1.getByRole("button",{name:"Leave live campus",exact:true}).click();
 await p2.getByText(/1\/4 real participants/).waitFor();
 await p2.getByRole("button",{name:"Leave live campus",exact:true}).click();
 await p1.getByRole("button",{name:"Genesis Metropolis",exact:true}).click();
 await p1.getByRole("heading",{name:"GENESIS INFINITY // METROPOLIS",exact:true}).waitFor();
 await p1.getByRole("button",{name:"Contribute observatory",exact:true}).click();
 await p1.getByText("1/2 distinct supporters · Under construction",{exact:true}).waitFor();
 await p2.getByRole("button",{name:"Genesis Metropolis",exact:true}).click();
 await p2.getByRole("button",{name:"Contribute observatory",exact:true}).click();
 await p2.getByText("2/2 distinct supporters · Constructed",{exact:true}).waitFor();
 await p2.screenshot({path:"browser-evidence/metropolis.png",fullPage:true});
 await p1.getByRole("button",{name:"Genesis Metropolis",exact:true}).click();
 await p1.getByRole("button",{name:"Enter chapter THE DISSONANT STAR",exact:true}).click();
 await p1.getByRole("button",{name:"One",exact:true}).click();
 await p1.getByRole("button",{name:"Evaluate separately without rewriting the decision-time record",exact:true}).click();
 await p1.getByText("2/2 supported decisions",{exact:true}).waitFor();
 await p1.screenshot({path:"browser-evidence/genesis-chronicles.png",fullPage:true});
 await p1.getByRole("button",{name:"Return to Metropolis",exact:true}).click();
 await p2.getByRole("button",{name:"Withdraw observatory",exact:true}).click();
 await p2.getByRole("button",{name:"Confirm withdrawal",exact:true}).click();
 await p2.getByText("1/2 distinct supporters · Under construction",{exact:true}).waitFor();
 await p1.getByRole("button",{name:"FOUNDRY Worlds",exact:true}).click();
 await p1.getByRole("button",{name:"Custom map library",exact:true}).click();
 await p1.getByRole("button",{name:"Play map Approved custom map",exact:true}).waitFor();
 await p1.getByLabel("Custom map title",{exact:true}).fill("Private custom draft");
 await p1.getByRole("button",{name:"Use current Studio draft",exact:true}).click();
 await p1.getByRole("checkbox",{name:/I consent to custom map publication/}).check();
 await p1.getByRole("button",{name:"Submit custom map",exact:true}).click();
 await p1.getByRole("heading",{name:"Private custom draft",exact:true}).waitFor();
 await p2.getByRole("button",{name:"FOUNDRY Worlds",exact:true}).click();
 await p2.getByRole("button",{name:"Custom map library",exact:true}).click();
 await p2.getByRole("button",{name:"Play map Approved custom map",exact:true}).waitFor();
 assert.equal(await p2.getByRole("heading",{name:"Private custom draft",exact:true}).count(),0);
 await p1.screenshot({path:"browser-evidence/studio-published.png",fullPage:true});
 await p1.getByRole("button",{name:"Play map Approved custom map",exact:true}).click();
 await p1.locator("#panel-rift").waitFor();
 await p1.getByRole("button",{name:"Pause",exact:true}).click();
 await p1.getByRole("button",{name:"04 Linked member",exact:true}).click();
 await p1.getByRole("button",{name:"Disconnect"}).click();
 await p1.getByRole("button",{name:"Connect member session"}).waitFor();
 await p1.getByLabel("Private pairing code from /terminal-link").fill(a);
 await p1.getByRole("button",{name:"Connect member session"}).click();
 await p1.getByText("Invalid or expired pairing code.",{exact:true}).waitFor();
 console.log("Two isolated browser contexts shared real server state; account isolation, replay denial and local storage passed.");
}finally{if(browser)await browser.close();child.kill()}

