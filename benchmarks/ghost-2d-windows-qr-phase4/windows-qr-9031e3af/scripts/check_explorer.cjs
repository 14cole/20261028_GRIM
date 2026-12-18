// Optional offline rendering test, separate from the solver environment.
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
(async()=>{
 const [pagePath,edge,out]=process.argv.slice(2);
 const browser=await chromium.launch({executablePath:edge,headless:true,args:["--disable-background-networking","--no-first-run","--disable-component-update","--disable-sync"]});
 try{
  const context=await browser.newContext({viewport:{width:1200,height:1040},offline:true});
  const page=await context.newPage(), errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  await page.goto(pathToFileURL(pagePath).href);
  assert.match(await page.locator("#summary").innerText(),/202 auto \/ 0 support/);
  assert.equal(await page.locator("#plot polyline").count(),3);
  assert.equal(await page.locator("#readout [role=row]").count(),8);
  assert.match(await page.locator("#readout").innerText(),/4.419e−12/);
  await page.screenshot({path:path.join(out,"initial.png"),fullPage:true});
  for(const fit of ["s","t","w"]){
   await page.selectOption("#fit",fit);
   for(const pol of ["VV","HH"]){
    await page.selectOption("#pol",pol);
    for(const metric of ["1","2","0"]){
     await page.selectOption("#metric",metric);
     await page.click("#peak");
     const detail=await page.evaluate(()=>{
      const e=id=>document.getElementById(id);
      const a=JSON.parse(e("data").textContent)[e("fit").value+"-auto"][e("pol").value].map(z=>z[+e("metric").value]);
      return {value:+e("angle").value,top:a.indexOf(Math.max(...a)),count:e("plot").querySelectorAll("polyline")[0].points.numberOfItems};
     });
     assert.equal(detail.top,detail.value);assert.equal(detail.count,361);
    }
   }
  }
  await page.selectOption("#metric","1");
  assert.match(await page.locator("#summary").innerText(),/245 auto \/ 0 support/);
  await page.focus("#angle");await page.keyboard.press("End");
  assert.match(await page.locator("#location").innerText(),/360° · batch 2/);
  await page.emulateMedia({colorScheme:"dark"});
  for (const width of [768,520,390,320]){
   await page.setViewportSize({width,height:934});
   await page.waitForFunction(()=>Math.abs(document.querySelector("#plot").viewBox.baseVal.width-document.querySelector("#plot").clientWidth)<1);
   assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
   if(width===320)await page.screenshot({path:path.join(out,"mobile.png"),fullPage:true});
  }
  assert.deepEqual(errors,[]);
  console.log("Offline, 18 combinations, keyboard, both themes, four resizes passed.");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
