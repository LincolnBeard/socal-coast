import asyncio, json, sys
from playwright.async_api import async_playwright
PORT=sys.argv[1] if len(sys.argv)>1 else "8247"
BASE=f"http://127.0.0.1:{PORT}/"
OUT="/home/hatch/workspace/socal-coast/shots"
PROXY={"server":"http://127.0.0.1:8899","bypass":"127.0.0.1,localhost"}
ARGS=["--ignore-certificate-errors","--use-gl-angle=swiftshader","--enable-unsafe-swiftshader"]
UA="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R={}
STATE="""()=>{const s=window.__surfaceDebug.state();return{
 wave:s.wave?{dpDeg:+s.wave.dpDeg.toFixed(2),travelDeg:+s.wave.travelDeg.toFixed(2),dir:s.wave.dir.map(v=>+v.toFixed(4)),tp:+s.wave.tp.toFixed(2),L:Math.round(s.wave.L)}:null,
 target:s.waveTarget,base:s.waveBase?{dpDeg:+s.waveBase.dpDeg.toFixed(2),tp:+s.waveBase.tp.toFixed(2)}:null,
 tier:s.tier,heightFt:s.heightFt,
 buoyTipDots:s.buoyState.map(b=>b.arrow?+b.arrow.tipDotWaveDir.toFixed(2):null),
 buoyTravel:s.buoyState.map(b=>b.travelDeg==null?null:+b.travelDeg.toFixed(2))}}"""
async def scrub(page,idx):
 await page.evaluate(f"""()=>{{const r=document.querySelector('#sc-range');r.value={idx};r.dispatchEvent(new Event('input',{{bubbles:true}}));}}""")
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(args=ARGS,proxy=PROXY)
  ctx=await browser.new_context(viewport={"width":390,"height":844},user_agent=UA,device_scale_factor=2,is_mobile=True,has_touch=True,timezone_id="America/Los_Angeles")
  await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
  page=await ctx.new_page(); errors=[]
  page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
  page.on("pageerror",lambda e: errors.append(str(e)))
  await page.goto(BASE,wait_until="domcontentloaded",timeout=90000)
  await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug",timeout=90000)
  await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0",timeout=90000)
  await page.wait_for_timeout(3000)
  R["now"]=await page.evaluate(STATE)
  await page.screenshot(path=f"{OUT}/dirlive-now-390x844.png")
  # scrub far: forecast direction veers (idx138) - intermediate lerp then settled
  await scrub(page,138)
  await page.wait_for_timeout(350)
  R["idx138_mid_lerp"]=await page.evaluate(STATE)
  await page.wait_for_timeout(3000)
  R["idx138_settled"]=await page.evaluate(STATE)
  await page.screenshot(path=f"{OUT}/dirlive-idx138-390x844.png")
  # scrub to shorter-period hour (idx90)
  await scrub(page,90)
  await page.wait_for_timeout(3000)
  R["idx90_settled"]=await page.evaluate(STATE)
  await page.screenshot(path=f"{OUT}/dirlive-idx90-390x844.png")
  # back to Now
  await page.evaluate("()=>document.querySelector('#sc-now').click()")
  await page.wait_for_timeout(3000)
  R["back_to_now"]=await page.evaluate(STATE)
  R["build_stamp"]=await page.evaluate("()=>{const el=document.querySelector('.surf-sources');const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}")
  R["sw"]=await page.evaluate("async()=>{if(!('serviceWorker' in navigator))return null;const r=await navigator.serviceWorker.getRegistration();return r?{scope:r.scope,active:!!r.active,controller:!!navigator.serviceWorker.controller}:null}")
  R["errors"]=errors[:10]
  await ctx.close()
  # fallback: no flow grid (abort /api/grid + open-meteo), partitions still served
  ctx2=await browser.new_context(viewport={"width":390,"height":844},user_agent=UA,device_scale_factor=2,is_mobile=True,has_touch=True,timezone_id="America/Los_Angeles")
  await ctx2.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');localStorage.removeItem('socal-partitions-cache');}catch(e){}")
  page2=await ctx2.new_page()
  await page2.route("**/api/grid",lambda r:r.abort())
  await page2.route("**open-meteo.com/**",lambda r:r.abort())
  await page2.goto(BASE,wait_until="domcontentloaded",timeout=90000)
  await page2.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug",timeout=90000)
  await page2.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0",timeout=90000)
  await page2.wait_for_timeout(2500)
  await scrub(page2,138)
  await page2.wait_for_timeout(2500)
  R["fallback_scrubbed"]=await page2.evaluate(STATE)
  print(json.dumps(R,indent=1,default=str))
  await browser.close()
asyncio.run(main())
