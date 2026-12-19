import asyncio, json, sys
from playwright.async_api import async_playwright
PORT=sys.argv[1] if len(sys.argv)>1 else "8251"
BASE=f"http://127.0.0.1:{PORT}/"
OUT="/home/hatch/workspace/socal-coast/shots"
PROXY={"server":"http://127.0.0.1:8899","bypass":"127.0.0.1,localhost"}
ARGS=["--ignore-certificate-errors","--use-gl-angle=swiftshader","--enable-unsafe-swiftshader"]
UA="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R={}
STATE="""()=>({drawerOpen:!document.body.classList.contains('panel-hidden'),
 sheetOpen:!!document.querySelector('#sheet.open'),
 tapPopup:!!document.querySelector('.tappop'),
 layersText:(document.querySelector('.surf-layers')||{}).innerText||null,
 upstream:Object.fromEntries(['landmarks','alerts','otheralerts','rain','drops'].map(k=>{const c=document.querySelector(`[data-layer="${k}"]`);return[k,c?c.checked:null]})),
 legendRows:[...document.querySelectorAll('#maplegend .lg-row')].map(r=>r.dataset.lg+':'+r.style.display),
 stamp:(()=>{const el=document.querySelector('.surf-sources');const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null})()})"""
async def pin_xy(page):
    return await page.evaluate("""()=>{const pins=[...document.querySelectorAll('.pin,.lpin')];
      for(const el of pins){const r=el.getBoundingClientRect();
        if(r.x>10&&r.x<380&&r.y>60&&r.y<520) return {x:r.x+r.width/2,y:r.y+r.height/2,title:el.title};}
      return null}""")
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(args=ARGS,proxy=PROXY)
  ctx=await browser.new_context(viewport={"width":390,"height":844},user_agent=UA,device_scale_factor=2,is_mobile=True,has_touch=True,timezone_id="America/Los_Angeles")
  # persisted prefs that must now be ignored: swell on, wash contour
  await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-lyr-swell','on');localStorage.setItem('socal-wash','contour');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
  page=await ctx.new_page(); errors=[]
  page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
  page.on("pageerror",lambda e: errors.append(str(e)))
  await page.goto(BASE,wait_until="domcontentloaded",timeout=90000)
  await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug",timeout=90000)
  await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0",timeout=90000)
  await page.wait_for_timeout(2500)
  R["initial"]=await page.evaluate(STATE)
  await page.screenshot(path=f"{OUT}/cleanup-map-390x844.png")
  # open drawer
  await page.evaluate("()=>document.querySelector('#btn-panel').click()")
  await page.wait_for_timeout(800)
  R["drawer_open"]=await page.evaluate(STATE)
  await page.screenshot(path=f"{OUT}/cleanup-layers-390x844.png")
  # tap pin location with drawer open: closes drawer, no sheet
  xy=await pin_xy(page); R["pin"]=xy
  R["pin_debug"]=await page.evaluate("""()=>[...document.querySelectorAll('.pin,.lpin')].slice(0,12).map(el=>{const r=el.getBoundingClientRect();return[el.className,el.title,Math.round(r.x),Math.round(r.y),Math.round(r.width)]})""")
  if xy:
      await page.touchscreen.tap(xy["x"],xy["y"])
      await page.wait_for_timeout(900)
      R["after_drawer_pin_tap"]=await page.evaluate(STATE)
      # drawer closed: same pin tap opens sheet
      xy2=await pin_xy(page); R["pin2"]=xy2
      if xy2:
          await page.touchscreen.tap(xy2["x"],xy2["y"])
          await page.wait_for_timeout(1200)
          R["after_closed_pin_tap"]=await page.evaluate(STATE)
          await page.screenshot(path=f"{OUT}/cleanup-sheet-390x844.png")
          # close sheet via scrim tap if present
          await page.evaluate("()=>{const s=document.querySelector('#sheet-scrim');if(s)s.click();}")
          await page.wait_for_timeout(600)
  # drawer open, tap empty map: closes drawer, no pin-my-spot popup
  await page.evaluate("()=>{if(document.body.classList.contains('panel-hidden'))document.querySelector('#btn-panel').click();}")
  await page.wait_for_timeout(700)
  R["drawer_reopen"]=await page.evaluate(STATE)
  await page.touchscreen.tap(90,240)
  await page.wait_for_timeout(900)
  R["after_drawer_empty_tap"]=await page.evaluate(STATE)
  R["errors"]=errors[:10]
  print(json.dumps(R,indent=1,default=str))
  await browser.close()
asyncio.run(main())
