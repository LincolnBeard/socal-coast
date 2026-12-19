import asyncio, hashlib, json, re, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8317"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "batchd"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R = {}

MEASURE = """(sel)=>{const el=document.querySelector(sel);if(!el)return null;
  const r=el.getBoundingClientRect(),cs=getComputedStyle(el);
  return {w:Math.round(r.width*10)/10,h:Math.round(r.height*10)/10,
    top:Math.round(r.top),bottom:Math.round(r.bottom),left:Math.round(r.left),right:Math.round(r.right),
    fontSize:cs.fontSize,lineHeight:cs.lineHeight,padding:cs.padding,
    background:cs.backgroundColor,backdrop:cs.backdropFilter,
    text:el.textContent.replace(/\\s+/g,' ').trim()}}"""

async def open_spot(page):
    await page.evaluate("""()=>{const b=[...document.querySelectorAll('.pin,.lpin')]
      .find(x=>x.title==='Blackies / Newport Pier'); if(b)b.click();}""")
    await page.wait_for_selector("[data-spotview]", timeout=30000)
    await page.wait_for_timeout(900)
    R.setdefault("sheet_tile", await page.evaluate(
        "()=>({meshtile:!!document.querySelector('.meshtile'),"
        "spotviewBtn:!!document.querySelector('[data-spotview]')})"))
    await page.evaluate("()=>document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
    await page.wait_for_timeout(400)
    await page.click("[data-spotview]")
    await page.wait_for_timeout(2200)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, timezone_id="America/Los_Angeles")
        await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');"
            "localStorage.setItem('socal-lyr-wind','on');localStorage.setItem('socal-intro','1');"
            "sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page = await ctx.new_page(); errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug", timeout=90000)
        await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0", timeout=90000)
        await page.wait_for_timeout(2500)
        R["stamp"] = await page.evaluate("""()=>{const el=document.querySelector('.surf-sources');
            const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}""")
        R["assets"] = await page.evaluate("""()=>({surf:[...document.scripts].map(s=>s.src).filter(s=>s.includes('surf.js')),
            glass:[...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.href).filter(s=>s.includes('glass'))})""")
        st = await page.evaluate("()=>window.__surfaceDebug.state()")
        R["wind"] = {k: st[k] for k in ("windAlpha", "windAlphaTarget", "crestOn", "flowWind")}
        R["legend"] = await page.evaluate(MEASURE, "#maplegend")
        R["legend_rows"] = await page.evaluate("""()=>[...document.querySelectorAll('.lg-row')].map(r=>{
            const b=r.getBoundingClientRect();return {lg:r.dataset.lg,h:Math.round(b.height*10)/10,
            w:Math.round(b.width*10)/10,whiteSpace:getComputedStyle(r).whiteSpace,
            text:r.textContent.replace(/\\s+/g,' ').trim()}})""")
        await page.screenshot(path=f"{OUT}/{PREFIX}-legend-390x844.png")
        # Mesh color at synthetic heights (labeled synthetic in report).
        for name, ft in [("small2", 2), ("med35", 3.5), ("large7", 7)]:
            await page.evaluate(f"()=>window.__surfaceDebug.setHeightFt({ft}, true)")
            await page.wait_for_timeout(900)
            st = await page.evaluate("()=>window.__surfaceDebug.state()")
            g = st["guide"]
            rgba = [int(x) for x in re.findall(r"\d+", g["guideRGBA"])[:3]]
            R[name] = {"syntheticFt": ft, "tier": st["tier"], "guideRGB": rgba,
                       "guide": g, "heightScale": st["current"]["heightScale"],
                       "windAlpha": st["windAlpha"]}
            await page.screenshot(path=f"{OUT}/{PREFIX}-mesh-{name}-390x844.png")
        await page.evaluate("()=>window.__surfaceDebug.clearHeightOverride()")
        # Spot view card 390.
        await open_spot(page)
        R["spot_card"] = await page.evaluate(MEASURE, "#spotview-card")
        R["spot_parts"] = await page.evaluate("""()=>{const q=s=>{const e=document.querySelector(s);
            if(!e)return null;const r=e.getBoundingClientRect();
            return {h:Math.round(r.height*10)/10,fontSize:getComputedStyle(e).fontSize,
                    text:e.textContent.replace(/\\s+/g,' ').trim()}};
            return {k:q('.sv-k'),v:q('.sv-v'),m:[...document.querySelectorAll('.sv-m')].map(e=>{
              const r=e.getBoundingClientRect();return {h:Math.round(r.height*10)/10,
              text:e.textContent.replace(/\\s+/g,' ').trim()}}),exit:q('.sv-exit')}}""")
        R["attrib"] = await page.evaluate("""()=>{const card=document.querySelector('#spotview-card').getBoundingClientRect();
            const at=document.querySelector('.maplibregl-ctrl-attrib'); if(!at)return 'no-attrib';
            const a=at.getBoundingClientRect();
            return {overlap:!(card.right<a.left||a.right<card.left||card.bottom<a.top||a.bottom<card.top),
              card:[card.left,card.top,card.right,card.bottom].map(Math.round),
              attrib:[a.left,a.top,a.right,a.bottom].map(Math.round),
              attribText:at.textContent.trim().slice(0,80)}}""")
        await page.screenshot(path=f"{OUT}/{PREFIX}-spotview-390x844.png")
        await page.click(".sv-exit"); await page.wait_for_timeout(900)
        R["toggles"] = await page.evaluate("""()=>[...document.querySelectorAll('[data-surf]')]
            .map(e=>({k:e.dataset.surf,checked:e.checked}))""")
        await ctx.close()
        # Spot view 440x956.
        ctx2 = await browser.new_context(viewport={"width": 440, "height": 956}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, timezone_id="America/Los_Angeles")
        await ctx2.add_init_script("try{localStorage.setItem('socal-intro','1');"
            "sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page2 = await ctx2.new_page()
        page2.on("pageerror", lambda e: errors.append("440: " + str(e)))
        await page2.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page2.wait_for_function("()=>window.__socalMap&&document.querySelectorAll('.pin').length>0", timeout=90000)
        await page2.wait_for_timeout(4000)
        await open_spot(page2)
        R["spot_card_440"] = await page2.evaluate(MEASURE, "#spotview-card")
        R["legend_440_hidden_in_spot"] = await page2.evaluate(
            "()=>getComputedStyle(document.querySelector('#maplegend')).opacity")
        await page2.screenshot(path=f"{OUT}/{PREFIX}-spotview-440x956.png")
        await ctx2.close()
        # Reduced motion: spot crests static.
        ctx3 = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion="reduce",
            timezone_id="America/Los_Angeles")
        await ctx3.add_init_script("try{localStorage.setItem('socal-intro','1');"
            "sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page3 = await ctx3.new_page()
        page3.on("pageerror", lambda e: errors.append("rm: " + str(e)))
        await page3.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page3.wait_for_function("()=>window.__socalMap&&document.querySelectorAll('.pin').length>0", timeout=90000)
        await page3.wait_for_timeout(4000)
        await open_spot(page3)
        h1 = await page3.evaluate("()=>document.querySelector('#flow').toDataURL()")
        await page3.wait_for_timeout(900)
        h2 = await page3.evaluate("()=>document.querySelector('#flow').toDataURL()")
        R["reduced_spot_static"] = hashlib.md5(h1.encode()).hexdigest() == hashlib.md5(h2.encode()).hexdigest()
        R["reduced_card"] = await page3.evaluate(MEASURE, "#spotview-card")
        await ctx3.close()
        await browser.close()
    R["errors"] = errors[:10]
    print(json.dumps(R, indent=1))

asyncio.run(main())
