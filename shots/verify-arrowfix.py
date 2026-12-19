import asyncio, json, sys
from playwright.async_api import async_playwright
PORT=sys.argv[1] if len(sys.argv)>1 else "8231"
BASE=f"http://127.0.0.1:{PORT}/"
OUT="/home/hatch/workspace/socal-coast/shots"
PROXY={"server":"http://127.0.0.1:8899","bypass":"127.0.0.1,localhost"}
ARGS=["--ignore-certificate-errors","--use-gl-angle=swiftshader","--enable-unsafe-swiftshader"]
UA="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R={}
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(args=ARGS,proxy=PROXY)
  ctx=await browser.new_context(viewport={"width":390,"height":844},user_agent=UA,device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
  page=await ctx.new_page(); errors=[]
  page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
  page.on("pageerror",lambda e: errors.append(str(e)))
  await page.goto(BASE,wait_until="domcontentloaded",timeout=90000)
  await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug",timeout=90000)
  await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0",timeout=90000)
  await page.wait_for_timeout(2500)
  R["cam"]=await page.evaluate("()=>{const m=window.__socalMap,c=m.getCenter();return{lng:+c.lng.toFixed(5),lat:+c.lat.toFixed(5),zoom:+m.getZoom().toFixed(2),pitch:+m.getPitch().toFixed(1),bearing:+m.getBearing().toFixed(1)}}")
  R["wave"]=await page.evaluate("()=>window.__surfaceDebug.state().wave")
  R["buoys"]=await page.evaluate("()=>window.__surfaceDebug.state().buoyState")
  R["march"]=await page.evaluate("""()=>{const d=window.__surfaceDebug,w=d.state().wave;if(!w)return null;
   const lng=-117.94,lat=33.60;const a=d.elevation(lng,lat,10);
   const b=d.elevation(lng+w.dir[0]*100/92800,lat+w.dir[1]*100/110540,10);
   const c=d.elevation(lng,lat,15);
   return{dpDeg:w.dpDeg,travelDeg:w.travelDeg,dir:w.dir,tp:w.tp,L:w.L,
    phaseDeltaAhead100m:+(b.phase-a.phase).toFixed(3),
    phaseDeltaLater5s:+(c.phase-a.phase).toFixed(3)}}""")
  await page.screenshot(path=f"{OUT}/arrowfix-cold-390x844.png")
  # flat north-up close on Newport Pier buoy: arrows must point NE
  await page.evaluate("()=>window.__socalMap.jumpTo({center:[-117.9408,33.6008],zoom:15.2,pitch:0,bearing:0})")
  await page.wait_for_timeout(1800)
  R["buoys_flat"]=await page.evaluate("()=>window.__surfaceDebug.state().buoyState")
  await page.screenshot(path=f"{OUT}/arrowfix-flat-390x844.png")
  R["errors"]=errors[:10]
  print(json.dumps(R,indent=1,default=str))
  await browser.close()
asyncio.run(main())
