import asyncio, json, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8321"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R = {}

BUOY_PT = """(i)=>{const b=window.__surfaceDebug.buoys()[i];
  const p=window.__socalMap.project([b.lng,b.lat]);
  const r=window.__socalMap.getContainer().getBoundingClientRect();
  return {x:p.x+r.left, y:p.y+r.top, name:b.name}}"""

async def load(browser, w, h, reduced=False):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, user_agent=UA,
        device_scale_factor=2, is_mobile=True, has_touch=True,
        timezone_id="America/Los_Angeles",
        reduced_motion="reduce" if reduced else "no-preference")
    await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');"
        "localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
    page = await ctx.new_page(); errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
    await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug", timeout=90000)
    await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0", timeout=90000)
    await page.wait_for_timeout(2500)
    return ctx, page, errors

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx, page, errors = await load(browser, 390, 844)
        R["stamp"] = await page.evaluate("""()=>{const el=document.querySelector('.surf-sources');
            const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}""")
        st = await page.evaluate("()=>window.__surfaceDebug.state()")
        R["buoys_drawn"] = [b["name"] for b in st["buoyState"]]
        R["hitR"] = st["buoyHitR"]
        # Tap Blackies lineup buoy (idx 1) at its projected point.
        pt = await page.evaluate(BUOY_PT, 1)
        R["tap_point"] = pt
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(150)  # mid-splash / impulse
        # Freeze splash animations mid-flight: swiftshader screenshot
        # capture outlasts the 800 ms wall-clock animation.
        R["splash_anim"] = await page.evaluate("""()=>{const as=document.getAnimations()
            .filter(a=>a.animationName&&a.animationName.startsWith('bs-'));
            as.forEach(a=>{a.pause();a.currentTime=300;});
            const sp=document.querySelector('.buoy-splash'); if(sp)sp.remove=()=>{};
            const el=document.querySelector('.buoy-splash');
            const ring=document.querySelector('.bs-ring');
            return {count:as.length, cls:el?el.className:null,
                    ringOpacity:ring?getComputedStyle(ring).opacity:null,
                    ringRect:ring?(()=>{const r=ring.getBoundingClientRect();
                      return {x:r.x,y:r.y,w:r.width,h:r.height}})():null}}""")
        await page.screenshot(path=f"{OUT}/buoytap-splash-390x844.png")
        await page.wait_for_timeout(130)
        st = await page.evaluate("()=>window.__surfaceDebug.state()")
        R["after_tap"] = {"tip": st["buoyTip"], "splash": st["buoySplash"],
                          "impulse": st["buoyImpulse"]}
        R["tip_rect"] = await page.evaluate("""()=>{const el=document.querySelector('.buoy-tip');
            if(!el)return null;const r=el.getBoundingClientRect();
            const a=document.querySelector('.maplibregl-ctrl-attrib');
            const ar=a?a.getBoundingClientRect():null;
            const overlap=ar?!(r.right<ar.left||r.left>ar.right||r.bottom<ar.top||r.top>ar.bottom):null;
            return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,w:r.width,h:r.height,
                    attribOverlap:overlap,bg:getComputedStyle(el).backgroundColor,
                    backdrop:getComputedStyle(el).backdropFilter}}""")
        await page.wait_for_timeout(900)
        await page.screenshot(path=f"{OUT}/buoytap-tip-390x844.png")
        # Tap same buoy dismisses.
        pt = await page.evaluate(BUOY_PT, 1)
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(400)
        R["after_same_tap_tip"] = await page.evaluate("()=>window.__surfaceDebug.state().buoyTip")
        # Reopen, tap elsewhere dismisses, no pin-my-spot popup.
        pt = await page.evaluate(BUOY_PT, 1)
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(400)
        R["reopened"] = await page.evaluate("()=>!!window.__surfaceDebug.state().buoyTip")
        R["elsewhere_el"] = await page.evaluate("()=>{const e=document.elementFromPoint(200,480);return e?e.className||e.tagName:null}")
        await page.touchscreen.tap(200, 480)
        await page.wait_for_timeout(400)
        R["after_elsewhere"] = await page.evaluate(
            "()=>({tip:window.__surfaceDebug.state().buoyTip, popup:!!document.querySelector('.tappop')})")
        # Drawer guard: open drawer, tap buoy, drawer closes, no tip.
        await page.evaluate("()=>{if(document.body.classList.contains('panel-hidden'))document.querySelector('#btn-panel').click();}")
        await page.wait_for_timeout(900)
        pt = await page.evaluate(BUOY_PT, 1)
        R["drawer_el"] = await page.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e?(e.className||e.tagName):null}", [pt["x"], pt["y"]])
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(900)
        R["drawer_guard"] = await page.evaluate(
            "()=>({drawerOpen:!document.body.classList.contains('panel-hidden'),"
            "tip:window.__surfaceDebug.state().buoyTip})")
        # Exposed map tap with drawer open closes drawer only.
        await page.touchscreen.tap(90, 240)
        await page.wait_for_timeout(900)
        R["drawer_empty_tap"] = await page.evaluate(
            "()=>({drawerOpen:!document.body.classList.contains('panel-hidden'),"
            "tip:window.__surfaceDebug.state().buoyTip,popup:!!document.querySelector('.tappop')})")
        # Edge hit: tap 20px from center still fires (44px zone).
        pt = await page.evaluate(BUOY_PT, 1)
        await page.touchscreen.tap(pt["x"] + 20, pt["y"])
        await page.wait_for_timeout(400)
        R["edge_hit_20px"] = await page.evaluate("()=>!!window.__surfaceDebug.state().buoyTip")
        await page.touchscreen.tap(pt["x"], pt["y"])  # dismiss
        await page.wait_for_timeout(300)
        R["errors_390"] = errors[:6]
        await ctx.close()
        # 440x956 tooltip.
        ctx, page, errors = await load(browser, 440, 956)
        pt = await page.evaluate(BUOY_PT, 1)
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(1000)
        R["tip_440"] = await page.evaluate("()=>window.__surfaceDebug.state().buoyTip")
        await page.screenshot(path=f"{OUT}/buoytap-tip-440x956.png")
        R["errors_440"] = errors[:6]
        await ctx.close()
        # Reduced motion: tooltip only, no splash/impulse.
        ctx, page, errors = await load(browser, 390, 844, reduced=True)
        pt = await page.evaluate(BUOY_PT, 1)
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(350)
        st = await page.evaluate("()=>window.__surfaceDebug.state()")
        R["reduced"] = {"tip": bool(st["buoyTip"]), "splash": st["buoySplash"],
                        "impulse": st["buoyImpulse"]}
        await page.screenshot(path=f"{OUT}/buoytap-reduced-390x844.png")
        R["errors_reduced"] = errors[:6]
        await ctx.close()
        await browser.close()
    print(json.dumps(R, indent=1, default=str))

asyncio.run(main())
