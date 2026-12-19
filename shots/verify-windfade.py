import asyncio, json, sys
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else "8271"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R = {}

async def state(page):
    return await page.evaluate("""()=>{const s=window.__surfaceDebug.state();
      return {windAlpha:s.windAlpha, windAlphaTarget:s.windAlphaTarget,
              crestOn:s.crestOn, flowWind:s.flowWind,
              lsFronts:localStorage.getItem('socal-lyr-fronts'),
              lsWind:localStorage.getItem('socal-lyr-wind')}}""")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, timezone_id="America/Los_Angeles")
        await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');localStorage.setItem('socal-lyr-wind','on');localStorage.setItem('socal-intro','1');sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page = await ctx.new_page(); errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug", timeout=90000)
        await page.wait_for_function("()=>window.__surfaceDebug.state().buoyState.length>0", timeout=90000)
        await page.wait_for_timeout(2500)
        R["surface_on"] = await state(page)
        R["stamp"] = await page.evaluate("""()=>{const el=document.querySelector('.surf-sources');
            const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}""")
        R["legend_wind"] = await page.evaluate("""()=>{const r=document.querySelector(".lg-row[data-lg='wind']");
            return r?{text:r.textContent.trim(),display:r.style.display}:null}""")
        await page.screenshot(path=f"{OUT}/windfade-surface-on-390x844.png")
        # Toggle Surface off in-page: wind alpha should lerp back to 1.
        await page.evaluate("()=>document.querySelector('[data-surf=fronts]').click()")
        await page.wait_for_timeout(350)
        R["mid_transition"] = await state(page)
        await page.wait_for_timeout(2500)
        R["surface_off"] = await state(page)
        await page.screenshot(path=f"{OUT}/windfade-surface-off-390x844.png")
        # Wind toggle off/on both states + persistence.
        await page.evaluate("()=>document.querySelector('[data-surf=wind]').click()")
        await page.wait_for_timeout(600)
        R["wind_off"] = await state(page)
        await page.evaluate("()=>document.querySelector('[data-surf=wind]').click()")
        await page.evaluate("()=>document.querySelector('[data-surf=fronts]').click()")
        await page.wait_for_timeout(2500)
        R["surface_back_on"] = await state(page)
        await page.screenshot(path=f"{OUT}/windfade-surface-back-on-390x844.png")
        R["errors"] = errors[:10]
        await browser.close()
    print(json.dumps(R, indent=1))

asyncio.run(main())
