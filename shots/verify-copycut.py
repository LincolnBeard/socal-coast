import asyncio, json, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8437"
TAG = sys.argv[2] if len(sys.argv) > 2 else "after"
BASE = f"http://127.0.0.1:{PORT}/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
R = {}

TEXT = """(sel)=>{const els=[...document.querySelectorAll(sel)];
  const t=els.filter(e=>e.getClientRects().length).map(e=>e.innerText||e.textContent).join(' ')
    .replace(/\\s+/g,' ').trim();
  return {text:t, words:t?t.split(' ').length:0, chars:t.length}}"""

async def load(browser, cap=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
        device_scale_factor=2, is_mobile=True, has_touch=True,
        timezone_id="America/Los_Angeles")
    await ctx.add_init_script(
        "try{localStorage.setItem('socal-lyr-fronts','on');"
        "localStorage.setItem('socal-favs',JSON.stringify(['Blackies / Newport Pier']));"
        "sessionStorage.setItem('socal-intro','1');}catch(e){}")
    if cap:
        import datetime
        win = {"from": (datetime.date.today()+datetime.timedelta(days=2)).isoformat(),
               "to": (datetime.date.today()+datetime.timedelta(days=4)).isoformat()}
        outlook = {"level": "high", "reason": "Fixture outlook reason sentence.", "window": win}
        async def spots(route):
            resp = await route.fetch()
            d = await resp.json()
            for sp in d.get("spots", []):
                if sp.get("name") == "Blackies / Newport Pier":
                    sp["outlook"] = outlook
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
        async def outlooks(route):
            await route.fulfill(status=200, content_type="application/json",
                body=json.dumps({"breaks": [{"name": "Blackies / Newport Pier", "outlook": outlook}]}))
        await ctx.route("**/api/spots*", spots)
        await ctx.route("**/api/outlooks*", outlooks)
    page = await ctx.new_page(); errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
    await page.wait_for_function("()=>window.__socalMap&&window.__surfaceDebug", timeout=90000)
    await page.wait_for_function("()=>document.querySelectorAll('.hs-chip').length>=1", timeout=90000)
    await page.wait_for_timeout(3000)
    return ctx, page, errors

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx, page, errors = await load(browser)
        R["stamp"] = await page.evaluate("""()=>{const el=document.querySelector('.surf-sources');
            const m=el&&el.textContent.match(/Build surf\\.js v\\d+ · shell v\\d+/);return m?m[0]:null}""")
        R["map"] = await page.evaluate(TEXT, "#scrub, #maplegend, #homestrip, #searchfield, #bestchip")
        await page.screenshot(path=f"{OUT}/copycut-{TAG}-map-390x844.png")
        # buoy tooltip
        pt = await page.evaluate("""()=>{const b=window.__surfaceDebug.buoys()[1];
          const q=window.__socalMap.project([b.lng,b.lat]);
          const r=window.__socalMap.getContainer().getBoundingClientRect();
          return {x:q.x+r.left,y:q.y+r.top}}""")
        await page.touchscreen.tap(pt["x"], pt["y"])
        await page.wait_for_timeout(1000)
        R["tooltip"] = await page.evaluate(TEXT, ".buoy-tip")
        await page.touchscreen.tap(195, 300)
        await page.wait_for_timeout(400)
        # sheet: Blackies chip
        await page.evaluate("()=>document.querySelector('[data-hs=\"Blackies / Newport Pier\"]').click()")
        await page.wait_for_timeout(2500)
        R["sheet"] = await page.evaluate(TEXT, "#sheet-card")
        R["sheet_all"] = await page.evaluate(TEXT, "#sheet-all")
        await page.screenshot(path=f"{OUT}/copycut-{TAG}-sheet-390x844.png")
        # spot view
        sv = await page.query_selector("[data-spotview]")
        if sv:
            await sv.click(); await page.wait_for_timeout(1500)
            R["spotview"] = await page.evaluate(TEXT, "#spotview-card")
            await page.screenshot(path=f"{OUT}/copycut-{TAG}-spotview-390x844.png")
            await page.evaluate("()=>document.querySelector('.sv-exit').click()")
            await page.wait_for_timeout(800)
        # check-in
        ci = await page.query_selector("[data-ci]")
        if ci:
            await ci.click(); await page.wait_for_timeout(800)
            R["checkin"] = await page.evaluate(TEXT, "#sheet-card")
            await page.screenshot(path=f"{OUT}/copycut-{TAG}-checkin-390x844.png")
            await page.evaluate("()=>document.querySelector('[data-ci-back]').click()")
            await page.wait_for_timeout(500)
        await page.evaluate("()=>document.querySelector('.sheet-x').click()")
        await page.wait_for_timeout(600)
        # drawer layers + sources
        await page.evaluate("()=>document.querySelector('#btn-panel').click()")
        await page.wait_for_timeout(800)
        R["layers"] = await page.evaluate(TEXT, "#tab-layers")
        await page.screenshot(path=f"{OUT}/copycut-{TAG}-drawer-390x844.png")
        await page.evaluate("()=>document.querySelector('[data-tab=\"sources\"]').click()")
        await page.wait_for_timeout(600)
        R["sources"] = await page.evaluate(TEXT, "#tab-sources")
        await page.screenshot(path=f"{OUT}/copycut-{TAG}-sources-390x844.png")
        R["errors"] = errors
        await ctx.close()
        # cap fixture: county posting forces cap at Salt Creek
        ctx2, page2, errors2 = await load(browser, cap=True)
        await page2.evaluate("()=>document.querySelector('[data-hs=\"Blackies / Newport Pier\"]').click()")
        await page2.wait_for_timeout(2500)
        R["cap_sheet"] = await page2.evaluate(TEXT, "#sheet-card")
        await page2.screenshot(path=f"{OUT}/copycut-{TAG}-cap-390x844.png")
        R["cap_errors"] = errors2
        await ctx2.close()
        await browser.close()
    print(json.dumps(R, indent=1))

asyncio.run(main())
