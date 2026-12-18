"""Verify silky per-pixel normals mesh + bearing 40 (Kevin 2026-12-18).

Serves docs/ locally (caller starts server); APIs production via relay.
Cold load carries a hostile URL hash to prove HOME_CAM overrides it.
Screenshots 390x844.
"""
import asyncio, json, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8153"
BASE = f"http://127.0.0.1:{PORT}/#11/33.75/-118.2/0/0"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
R = {}


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(
            viewport={"width": 390, "height": 844}, user_agent=UA,
            device_scale_factor=2, is_mobile=True, has_touch=True)
        await ctx.add_init_script(
            "try{localStorage.setItem('socal-lyr-fronts','on');}catch(e){}")
        page = await ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_selector("canvas.maplibregl-canvas", timeout=90000)
        await page.wait_for_function(
            "() => window.__socalMap && document.querySelectorAll('.pin').length > 0",
            timeout=90000)
        await page.wait_for_timeout(5000)
        await page.wait_for_function(
            "() => { const em = document.querySelector(\".lg-row[data-lg='crest'] em\");"
            " return em && em.textContent.includes('schematic model mesh')"
            " && typeof window.__surfaceDrawMs === 'number'; }",
            timeout=60000)
        await page.wait_for_timeout(1500)

        async def cam():
            return await page.evaluate(
                "() => { const m = window.__socalMap, c = m.getCenter();"
                " return {lng: +c.lng.toFixed(5), lat: +c.lat.toFixed(5),"
                " zoom: +m.getZoom().toFixed(2), pitch: +m.getPitch().toFixed(1),"
                " bearing: +m.getBearing().toFixed(1)}; }")

        async def set_cam(center, zoom, pitch=0, bearing=0):
            await page.evaluate(
                f"() => window.__socalMap.jumpTo({{center:{json.dumps(center)},"
                f" zoom:{zoom}, pitch:{pitch}, bearing:{bearing}}})")
            await page.wait_for_timeout(2000)

        R["legend"] = await page.evaluate(
            "() => document.querySelector(\".lg-row[data-lg='crest'] em\").textContent")
        R["cold_cam"] = await cam()
        await page.screenshot(path=f"{OUT}/silky-cold-390x844.png")
        R["draw_ms_cold"] = await page.evaluate("() => window.__surfaceDrawMs")

        # Flatten via button, must stick; Tilt returns to HOME bearing/pitch
        await page.click("#tiltbtn")
        await page.wait_for_timeout(1200)
        R["flattened_cam"] = await cam()
        await page.screenshot(path=f"{OUT}/silky-flattened-390x844.png")
        await page.wait_for_timeout(2500)
        R["flattened_sticks_pitch"] = (await cam())["pitch"]
        await page.click("#tiltbtn")
        await page.wait_for_timeout(1200)
        R["tilt_back_cam"] = await cam()

        # Close zoom 15.87 smoothness
        await set_cam([-117.93433, 33.59782], 15.87, pitch=60, bearing=40)
        await page.screenshot(path=f"{OUT}/silky-close-390x844.png")
        R["draw_ms_close"] = await page.evaluate("() => window.__surfaceDrawMs")
        # Near top-down
        await set_cam([-117.952, 33.610], 13.0)
        await page.screenshot(path=f"{OUT}/silky-near-390x844.png")
        # Coast
        await set_cam([-117.985, 33.612], 11.2)
        await page.screenshot(path=f"{OUT}/silky-coast-390x844.png")
        R["draw_ms_coast"] = await page.evaluate("() => window.__surfaceDrawMs")
        # Zoomed-out LA clean
        await set_cam([-118.05, 33.85], 8.8, pitch=45, bearing=25)
        await page.screenshot(path=f"{OUT}/silky-zoomout-390x844.png")
        R["zoomout_layer_vis"] = await page.evaluate(
            "() => window.__socalMap.getLayoutProperty('surface-mesh','visibility')")
        R["errors"] = [e for e in errors if "404" not in e][:5]
        await ctx.close()
        await browser.close()
    print(json.dumps(R, indent=1, default=str))


asyncio.run(main())
