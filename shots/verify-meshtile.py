"""Verify partition mesh tile (research/PARTITION_TILE_BRIEF.md).

Serves docs/ locally (started by caller on 8137); /api/partitions is
intercepted and fulfilled from the live Stage 1 fixture
/tmp/partitions-live.json because the endpoint is not deployed yet.
Other APIs hit production through the relay proxy.
"""
import asyncio, hashlib, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8137/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
FIXTURE = open("/tmp/partitions-live.json").read()
R = {}


async def new_page(browser, reduced=False, partitions_body=FIXTURE):
    ctx = await browser.new_context(
        viewport={"width": 390, "height": 844}, user_agent=UA,
        device_scale_factor=2, is_mobile=True, has_touch=True,
        reduced_motion="reduce" if reduced else "no-preference")
    page = await ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.route("**/api/partitions", lambda r: r.fulfill(
        status=200, content_type="application/json", body=partitions_body))
    await page.goto(BASE, wait_until="load", timeout=60000)
    await page.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
    await page.wait_for_function(
        "() => window.__socalMap && document.querySelectorAll('.pin').length > 0",
        timeout=30000)
    await page.wait_for_timeout(6000)
    return ctx, page, errors


async def open_via_search(page, name):
    await page.evaluate("() => document.querySelector('#searchfield').click()")
    await page.wait_for_selector(".so-in", state="visible", timeout=10000)
    await page.fill(".so-in", name)
    await page.keyboard.press("Enter")
    await page.wait_for_function(
        f"""() => [...document.querySelectorAll('.so-results button')]
            .some(b => b.textContent.includes({json.dumps(name)}))""",
        timeout=20000)
    await page.evaluate(f"""() => [...document.querySelectorAll('.so-results button')]
        .find(b => b.textContent.includes({json.dumps(name)})).click()""")
    await page.wait_for_selector(".meshtile .mt-legend .mt-row", timeout=30000)
    await page.wait_for_timeout(1500)


async def tile_shot(page, path):
    await page.evaluate(
        "() => document.querySelector('.meshtile').scrollIntoView({block:'center'})")
    await page.wait_for_timeout(900)
    await page.screenshot(path=path)
    return await page.evaluate(
        "() => document.querySelector('.meshtile .mt-legend').textContent.replace(/\\s+/g,' ').trim()")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)

        # A: multi-component regimes from the live fixture
        ctx, page, errors = await new_page(browser)
        await open_via_search(page, "15th Street")
        R["legend_15th"] = await tile_shot(page, f"{OUT}/meshtile-15th-390x844.png")
        R["canvas_15th"] = await page.evaluate(
            "() => { const c = document.querySelector('.mt-gl');"
            " return {w: c.width, h: c.height, connected: c.isConnected}; }")
        await page.evaluate("() => document.querySelector('.sheet-x').click()")
        await page.wait_for_timeout(700)
        R["sheet_closed"] = await page.evaluate(
            "() => !document.body.classList.contains('sheet-open')")
        await open_via_search(page, "River Jetties")
        R["legend_river"] = await tile_shot(page, f"{OUT}/meshtile-river-390x844.png")
        # spot view still works from a core sheet; flat map after exit
        await page.evaluate("() => document.querySelector('.sheet-x').click()")
        await page.wait_for_timeout(700)
        await page.evaluate("""() => { const b = [...document.querySelectorAll('.pin,.lpin')]
            .find(x => x.title === 'Blackies / Newport Pier'); if (b) b.click(); }""")
        await page.wait_for_selector("[data-spotview]", timeout=30000)
        await page.wait_for_timeout(900)
        R["legend_blackies"] = await tile_shot(page, f"{OUT}/meshtile-blackies-390x844.png")
        await page.evaluate(
            "() => document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(400)
        await page.click("[data-spotview]")
        await page.wait_for_timeout(2200)
        R["spotview_pitch"] = await page.evaluate("() => window.__socalMap.getPitch()")
        await page.screenshot(path=f"{OUT}/meshtile-spotview-390x844.png")
        await page.click(".sv-exit")
        await page.wait_for_timeout(1200)
        R["pitch_after_exit"] = await page.evaluate("() => window.__socalMap.getPitch()")
        R["errors_a"] = errors
        await ctx.close()

        # B: bulk fallback state, labeled combined model
        bulk = json.loads(FIXTURE)
        for b in bulk["breaks"]:
            if b["name"] == "Blackies / Newport Pier":
                b["components"] = [{"hs_m": 0.358, "tp_s": 7.1,
                                    "dp_deg": 234, "kind": "bulk"}]
                b["error"] = "forced failure test"
        ctx, page, errors = await new_page(browser, partitions_body=json.dumps(bulk))
        await page.evaluate("""() => { const b = [...document.querySelectorAll('.pin,.lpin')]
            .find(x => x.title === 'Blackies / Newport Pier'); if (b) b.click(); }""")
        await page.wait_for_selector(".meshtile .mt-legend .mt-row", timeout=30000)
        await page.wait_for_timeout(1500)
        R["legend_bulk"] = await tile_shot(page, f"{OUT}/meshtile-bulk-390x844.png")
        R["errors_b"] = errors
        await ctx.close()

        # C: reduced motion static (tile element bytes identical)
        ctx, page, errors = await new_page(browser, reduced=True)
        await page.evaluate("""() => { const b = [...document.querySelectorAll('.pin,.lpin')]
            .find(x => x.title === 'Blackies / Newport Pier'); if (b) b.click(); }""")
        await page.wait_for_selector(".meshtile .mt-legend .mt-row", timeout=30000)
        await page.evaluate(
            "() => document.querySelector('.meshtile').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(900)
        el = await page.query_selector(".meshtile")
        shot1 = await el.screenshot(path=f"{OUT}/meshtile-reduced-390x844.png")
        await page.wait_for_timeout(900)
        shot2 = await el.screenshot()
        R["reduced_identical"] = hashlib.sha256(shot1).hexdigest() == hashlib.sha256(shot2).hexdigest()
        R["errors_c"] = errors
        await ctx.close()
        await browser.close()
    print(json.dumps(R, indent=1))


asyncio.run(main())
