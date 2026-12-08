import {chromium} from "playwright";
import {createServer} from "node:http";
import {readFile,mkdir} from "node:fs/promises";
import {resolve} from "node:path";
import assert from "node:assert/strict";
const root=resolve("dist"), evidence=resolve("browser-evidence");
await mkdir(evidence,{recursive:true});
const allowed={"/":["index.html","text/html"],"/app.js":["app.js","text/javascript"],"/style.css":["style.css","text/css"]};
const server=createServer(async(req,res)=>{
 const entry=allowed[req.url];
 if(!entry){res.writeHead(404);return res.end()}
 try{const body=await readFile(resolve(root,entry[0]));res.writeHead(200,{"Content-Type":entry[1]});res.end(body)}
 catch{res.writeHead(500);res.end()}
});
await new Promise((ok,fail)=>{server.once("error",fail);server.listen(0,"127.0.0.1",ok)});
const origin="http://127.0.0.1:"+server.address().port;
let browser;
async function checkOverflow(page){
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,"horizontal overflow");
}
try{
 browser=await chromium.launch({headless:true});
 for(const [name,viewport] of [["desktop",{width:1440,height:1000}],["mobile",{width:390,height:844}],["compact",{width:320,height:720}]]){
  const page=await browser.newPage({viewport,reducedMotion:"reduce",acceptDownloads:true});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.route("**/*",route=>route.request().url().startsWith(origin+"/")?route.continue():route.abort());
  await page.goto(origin);
  await page.getByText("Standalone practice",{exact:true}).waitFor();
  await checkOverflow(page);
  await page.screenshot({path:resolve(evidence,name+"-arrival.png"),fullPage:true});
  await page.getByRole("button",{name:/Enter the simulation/}).click();
  await page.getByRole("button",{name:/Verify sources and depth/}).click();
  await page.getByRole("button",{name:/Stress test several exit assumptions/}).click();
  assert.equal(await page.locator("#stage").textContent(),"DEBRIEF");
  assert.equal(await page.locator("#risk").textContent(),"0");
  assert.equal(await page.locator("#trail li").count(),2);
  await page.screenshot({path:resolve(evidence,name+"-debrief.png"),fullPage:true});
  await page.getByRole("button",{name:/Test knowledge transfer/}).click();
  await page.getByRole("button",{name:"25%",exact:true}).click();
  assert.equal(await page.locator("#transfer-score").textContent(),"1/5");
  await page.getByRole("button",{name:/View practice passport/}).click();
  assert.equal(await page.locator("#passport-metrics .metric").count(),4);
  assert.match(await page.locator("#passport-metrics").textContent(),/Transfer correct1\/1/);
  await checkOverflow(page);
  await page.screenshot({path:resolve(evidence,name+"-passport.png"),fullPage:true});
  const download=page.waitForEvent("download");
  await page.getByRole("button",{name:"Save practice record"}).click();
  const saved=await download;
  assert.equal(saved.suggestedFilename(),"scorpion-practice.json");
  const record=JSON.parse(await readFile(await saved.path(),"utf8"));
  assert.equal(record.mode,"unverified-local-practice");
  assert.equal(record.summary.runs,1);assert.equal(record.summary.transferCorrect,1);
  // Exercise real continuous input, collision, pointer hold and lifecycle.
  await page.getByRole("button",{name:"05 RIFT Arcade",exact:true}).click();
  const canvas=page.locator("#rift-canvas");
  await canvas.waitFor();
  await page.getByRole("button",{name:"Resume",exact:true}).click();
  const startX=Number(await canvas.getAttribute("data-x"));
  await page.keyboard.down("KeyD");
  await page.waitForFunction(x=>Number(document.querySelector("#rift-canvas").dataset.x)>x+30,startX);
  await page.keyboard.up("KeyD");
  const releasedX=Number(await canvas.getAttribute("data-x"));
  await page.waitForTimeout(150);
  assert.ok(Math.abs(Number(await canvas.getAttribute("data-x"))-releasedX)<4,"release stops movement");
  const right=page.getByRole("button",{name:"Move right",exact:true});
  await right.scrollIntoViewIfNeeded();
  const rect=await right.boundingBox();
  await page.mouse.move(rect.x+rect.width/2,rect.y+rect.height/2);await page.mouse.down();
  await page.waitForFunction(x=>Number(document.querySelector("#rift-canvas").dataset.x)>x+20,releasedX);
  await page.mouse.up();
  await page.getByRole("button",{name:"Pause",exact:true}).click();
  const paused=await canvas.getAttribute("data-ticks");
  await page.waitForTimeout(150);assert.equal(await canvas.getAttribute("data-ticks"),paused);
  await checkOverflow(page);
  await page.screenshot({path:resolve(evidence,name+"-rift-paused.png"),fullPage:true});
  await page.getByRole("button",{name:"Resume",exact:true}).click();
  await page.keyboard.down("Space");
  await page.getByText("RECHARGING",{exact:true}).waitFor();
  await page.keyboard.up("Space");
  await page.keyboard.down("KeyF");
  await page.getByText("COOLING",{exact:true}).waitFor();
  await page.keyboard.up("KeyF");
  await page.screenshot({path:resolve(evidence,name+"-overdrive.png"),fullPage:true});
  await page.getByRole("button",{name:"03 Passport",exact:true}).click();
  const left=await canvas.getAttribute("data-ticks");
  await page.waitForTimeout(150);assert.equal(await canvas.getAttribute("data-ticks"),left);
  await page.getByRole("button",{name:"05 RIFT Arcade",exact:true}).click();
  await page.getByRole("button",{name:"Resume",exact:true}).waitFor();
  await page.getByRole("button",{name:"06 Gravity Zero",exact:true}).click();
  const race=page.locator("#gravity-canvas");await race.waitFor();
  await page.getByRole("button",{name:"Start / resume race",exact:true}).click();
  const raceStart=Number(await race.getAttribute("data-x"));
  await page.keyboard.down("KeyD");await page.keyboard.down("Space");
  await page.waitForFunction(x=>Number(document.querySelector("#gravity-canvas").dataset.x)>x+25,raceStart);
  await page.keyboard.up("KeyD");await page.keyboard.up("Space");
  await page.getByRole("button",{name:"Pause race",exact:true}).click();
  const raceTicks=await race.getAttribute("data-ticks");await page.waitForTimeout(150);assert.equal(await race.getAttribute("data-ticks"),raceTicks);
  await page.screenshot({path:resolve(evidence,name+"-gravity-zero.png"),fullPage:true});
  await page.getByLabel("Circuit",{exact:true}).selectOption("1");
  await checkOverflow(page);assert.deepEqual(errors,[]);
  await page.reload();await page.getByText("Standalone practice",{exact:true}).waitFor();
  await page.getByRole("button",{name:"03 Passport"}).click();
  assert.match(await page.locator("#passport-metrics").textContent(),/Completed timelines0/);
  await page.close();console.log(name+" journey passed");
 }
}finally{if(browser)await browser.close();await new Promise(ok=>server.close(ok))}
