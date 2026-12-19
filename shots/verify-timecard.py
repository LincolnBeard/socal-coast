import asyncio, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8441"
TAG = sys.argv[2] if len(sys.argv) > 2 else "after"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"

MEASURE = """()=>{
  const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();
    return {x:+b.x.toFixed(1),y:+b.y.toFixed(1),w:+b.width.toFixed(1),h:+b.height.toFixed(1),
      cx:+(b.x+b.width/2).toFixed(1),cy:+(b.y+b.height/2).toFixed(1)}};
  const lab=document.querySelector('#sc-label'), range=document.querySelector('#sc-range');
  const stamp=(document.querySelector('.surf-sources')||{}).textContent||'';
  return {card:r('#scrub'),play:r('#sc-play'),now:r('#sc-now'),range:r('#sc-range'),
    label:r('#sc-label'),ticks:r('.lv-ticks'),data:r('.lv-data'),
    labelText:lab?lab.textContent:null, rangeVal:range?+range.value:null,
    playHTML:(document.querySelector('#sc-play')||{}).innerHTML||'',
    stamp:(stamp.match(/Build surf\\.js v\\d+ \\u00b7 shell v\\d+/)||[null])[0]};
}"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(viewport={"width":390,"height":844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True, timezone_id="America/Los_Angeles")
        await ctx.add_init_script("try{localStorage.setItem('socal-lyr-fronts','on');"
            "localStorage.setItem('socal-favs',JSON.stringify(['Blackies / Newport Pier']));"
            "sessionStorage.setItem('socal-intro','1');}catch(e){}")
        page = await ctx.new_page(); errors=[]
        page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_function("()=>window.__socalMap&&document.querySelector('#scrub')", timeout=90000)
        await page.wait_for_timeout(3500)
        print("initial", await page.evaluate(MEASURE))
        await page.screenshot(path=f"{OUT}/timecard-{TAG}-390x844.png")
        if TAG == "after":
            # scrub mid via real input event at index 72
            await page.evaluate("""()=>{const r=document.querySelector('#sc-range');r.value=72;
                r.dispatchEvent(new Event('input',{bubbles:true}));}""")
            await page.wait_for_timeout(600)
            print("scrub72", await page.evaluate(MEASURE))
            await page.screenshot(path=f"{OUT}/timecard-after-scrubmid-390x844.png")
            # extremes for bubble clamp
            for v in (0,143):
                await page.evaluate(f"""()=>{{const r=document.querySelector('#sc-range');r.value={v};
                    r.dispatchEvent(new Event('input',{{bubbles:true}}));}}""")
                await page.wait_for_timeout(300)
                print(f"scrub{v}", await page.evaluate(MEASURE))
            # Now tap resets
            await page.tap("#sc-now")
            await page.wait_for_timeout(500)
            print("afterNowTap", await page.evaluate(MEASURE))
            # play then pause
            await page.tap("#sc-play")
            await page.wait_for_timeout(1500)
            print("playing", await page.evaluate(MEASURE))
            await page.screenshot(path=f"{OUT}/timecard-after-playing-390x844.png")
            await page.tap("#sc-play")
            await page.wait_for_timeout(300)
            print("paused", await page.evaluate(MEASURE))
        print("errors", errors[:8])
        await browser.close()

asyncio.run(main())
