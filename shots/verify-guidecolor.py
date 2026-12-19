import asyncio, json, re, sys
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else "8263"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R = {}

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, timezone_id="America/Los_Angeles")
        await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page = await ctx.new_page(); errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug", timeout=90000)
        await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0", timeout=90000)
        await page.wait_for_timeout(2000)
        R["live"] = await page.evaluate("()=>window.__surfaceDebug.state().guide")
        R["stamp"] = await page.evaluate("""()=>{const el=document.querySelector('.surf-sources');
            const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}""")
        # Synthetic heights, labeled: snap preset so current colors settle exactly.
        for name, ft in [("small2", 2), ("med35", 3.5), ("large7", 7)]:
            await page.evaluate(f"()=>window.__surfaceDebug.setHeightFt({ft}, true)")
            await page.wait_for_timeout(900)
            st = await page.evaluate("()=>window.__surfaceDebug.state()")
            g = st["guide"]
            rgba = [int(x) for x in re.findall(r"\d+", g["guideRGBA"])[:3]]
            R[name] = {"syntheticFt": ft, "tier": st["tier"], "guide": g,
                       "guideRGBA_rgb": rgba,
                       "base_minus_guide": [g["base255"][i] - rgba[i] for i in range(3)],
                       "currentMid_minus_guide": [g["currentMid255"][i] - rgba[i] for i in range(3)],
                       "heightScale": st["current"]["heightScale"]}
            await page.screenshot(path=f"{OUT}/guidecolor-{name}-390x844.png")
        # Lerp check: unsnapped jump 2 -> 7, sample mid-transition color.
        await page.evaluate("()=>window.__surfaceDebug.setHeightFt(2, true)")
        await page.wait_for_timeout(600)
        await page.evaluate("()=>window.__surfaceDebug.setHeightFt(7, false)")
        await page.wait_for_timeout(250)
        R["lerp_mid"] = await page.evaluate("()=>window.__surfaceDebug.state().guide")
        await page.wait_for_timeout(2500)
        R["lerp_settled"] = await page.evaluate("()=>window.__surfaceDebug.state().guide")
        await page.evaluate("()=>window.__surfaceDebug.clearHeightOverride()")
        R["errors"] = errors[:10]
        await browser.close()
    print(json.dumps(R, indent=1))

asyncio.run(main())
