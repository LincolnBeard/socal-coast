import asyncio, json, sys, time
from playwright.async_api import async_playwright
PORT=sys.argv[1] if len(sys.argv)>1 else "8199"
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
  t0=time.time()
  await page.goto(BASE,wait_until="domcontentloaded",timeout=90000)
  R["domcontentloaded_ms"]=round((time.time()-t0)*1000)
  await page.wait_for_selector("canvas.maplibregl-canvas",timeout=90000)
  R["map_canvas_ms"]=round((time.time()-t0)*1000)
  await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug",timeout=90000)
  R["debug_ready_ms"]=round((time.time()-t0)*1000)
  try:
   await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0&&typeof window.__surfaceDrawMs==='number'",timeout=90000)
   R["surface_ready_ms"]=round((time.time()-t0)*1000)
  except Exception as e:
   R["surface_ready_error"]=str(e)[:200]
  await page.wait_for_timeout(2500)
  R["errors"]=errors[:10]
  R["cam"]=await page.evaluate("()=>{const m=window.__socalMap,c=m.getCenter();return{lng:+c.lng.toFixed(5),lat:+c.lat.toFixed(5),zoom:+m.getZoom().toFixed(2),pitch:+m.getPitch().toFixed(1),bearing:+m.getBearing().toFixed(1)}}")
  R["legend"]=await page.evaluate("()=>{const e=document.querySelector(\".lg-row[data-lg='crest']\");return e?e.textContent.trim():null}")
  R["state"]=await page.evaluate("()=>window.__surfaceDebug.state()")
  R["pins"]=await page.evaluate("""()=>[...document.querySelectorAll('.pin,.lpin')].map(e=>({title:e.title,cls:e.className,transform:e.parentElement?e.parentElement.style.transform:null}))""")
  # direction march test
  R["march"]=await page.evaluate("""()=>{const d=window.__surfaceDebug,w=d.state().wave;if(!w)return null;
   const lng=-117.94,lat=33.60;const a=d.elevation(lng,lat,10);
   const dx=w.dir[0]*100,dy=w.dir[1]*100;
   const b=d.elevation(lng+dx/92800,lat+dy/110540,10);
   const c=d.elevation(lng,lat,15);
   return{dpDeg:w.dpDeg,travelDeg:w.travelDeg,dir:w.dir,tp:w.tp,L:w.L,phase0:a.phase,phaseAhead100m:b.phase,phaseDeltaAhead:+(b.phase-a.phase).toFixed(3),phaseLater5s:c.phase,phaseDeltaLater:+(c.phase-a.phase).toFixed(3)}}""")
  await page.screenshot(path=f"{OUT}/polish-cold-390x844.png")
  # close buoy
  await page.evaluate("()=>window.__socalMap.jumpTo({center:[-117.9408,33.6008],zoom:15.8,pitch:60,bearing:-35})")
  await page.wait_for_timeout(1800)
  R["buoy_close_state"]=await page.evaluate("()=>window.__surfaceDebug.state().buoyState")
  await page.screenshot(path=f"{OUT}/polish-buoy-390x844.png")
  # coast pins flat + pitched Newport/Huntington
  await page.evaluate("()=>window.__socalMap.jumpTo({center:[-117.965,33.635],zoom:12.2,pitch:0,bearing:0})")
  await page.wait_for_timeout(1600); await page.screenshot(path=f"{OUT}/polish-pins-flat-390x844.png")
  await page.evaluate("()=>window.__socalMap.jumpTo({center:[-117.965,33.635],zoom:12.2,pitch:60,bearing:-35})")
  await page.wait_for_timeout(1600); await page.screenshot(path=f"{OUT}/polish-pins-pitched-390x844.png")
  # regional
  await page.evaluate("()=>window.__socalMap.jumpTo({center:[-117.85,33.55],zoom:8.2,pitch:0,bearing:0})")
  await page.wait_for_timeout(2000); await page.screenshot(path=f"{OUT}/polish-regional-390x844.png")
  R["draw_ms"]=await page.evaluate("()=>window.__surfaceDrawMs")
  print(json.dumps(R,indent=1,default=str))
  await browser.close()
asyncio.run(main())
