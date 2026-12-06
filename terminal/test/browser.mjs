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
  assert.deepEqual(errors,[]);
  await page.reload();await page.getByText("Standalone practice",{exact:true}).waitFor();
  await page.getByRole("button",{name:"03 Passport"}).click();
  assert.match(await page.locator("#passport-metrics").textContent(),/Completed timelines0/);
  await page.close();console.log(name+" journey passed");
 }
}finally{if(browser)await browser.close();await new Promise(ok=>server.close(ok))}
