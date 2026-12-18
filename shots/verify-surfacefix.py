"""Verify surface fixes + pitched cold open (2026-12-18).

Serves docs/ locally (caller starts on 8143); APIs production via relay.
Screenshots 390x844.
"""
import asyncio, hashlib, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8143/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
R = {}


async def new_page(browser, init=None, reduced=False):
    ctx = await browser.new_context(
        viewport={"width": 390, "height": 844}, user_agent=UA,
        device_scale_factor=2, is_mobile=True, has_touch=True,
        reduced_motion="reduce" if reduced else "no-preference")
    script = "try{localStorage.setItem('socal-lyr-fronts','on');"
    if init:
        script += init
    script += "}catch(e){}"
    await ctx.add_init_script(script)
    page = await ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(BASE, wait_until="load", timeout=60000)
    await page.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
    await page.wait_for_function(
        "() => window.__socalMap && document.querySelectorAll('.pin').length > 0",
        timeout=30000)
    await page.wait_for_timeout(5000)
    return ctx, page, errors


async def wait_ready(page):
    await page.wait_for_function(
        "() => { const em = document.querySelector(\".lg-row[data-lg='crest'] em\");"
        " return em && em.textContent.includes('schematic model surface')"
        " && typeof window.__surfaceDrawMs === 'number'; }",
        timeout=60000)


async def cam(page):
    return await page.evaluate(
        "() => { const m = window.__socalMap, c = m.getCenter();"
        " return {lng: +c.lng.toFixed(4), lat: +c.lat.toFixed(4),"
        " zoom: +m.getZoom().toFixed(2), pitch: +m.getPitch().toFixed(1),"
        " bearing: +m.getBearing().toFixed(1)}; }")


async def set_cam(page, center, zoom, pitch=0, bearing=0):
    await page.evaluate(
        f"() => window.__socalMap.jumpTo({{center:{json.dumps(center)},"
        f" zoom:{zoom}, pitch:{pitch}, bearing:{bearing}}})")
    await page.wait_for_timeout(2000)


async def alpha(page):
    return await page.evaluate(
        """() => { const c = document.querySelector('#surfacefield');
          if (!c) return -1;
          const gl = c.getContext('webgl');
          const buf = new Uint8Array(c.width*c.height*4);
          gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,buf);
          let n=0; for (let i=3;i<buf.length;i+=16) if (buf[i]>0) n++;
          return {samples: n, w: c.width, h: c.height}; }""")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)

        # A: cold open, no favorite/last -> Newport low 30s default pitched
        ctx, page, errors = await new_page(browser)
        await wait_ready(page)
        R["cold_default_cam"] = await cam(page)
        R["tiltbtn_label"] = await page.evaluate(
            "() => document.querySelector('#tiltbtn')?.textContent")
        await page.screenshot(path=f"{OUT}/surfacefix-cold-default-390x844.png")
        # flatten via button, must stick
        await page.click("#tiltbtn")
        await page.wait_for_timeout(1200)
        R["flattened_cam"] = await cam(page)
        R["tiltbtn_after_flat"] = await page.evaluate(
            "() => document.querySelector('#tiltbtn')?.textContent")
        await page.screenshot(path=f"{OUT}/surfacefix-flattened-390x844.png")
        await page.wait_for_timeout(3000)
        R["flattened_sticks_pitch"] = (await cam(page))["pitch"]

        # B: bug views top-down near/coast, pitched, bearing, zoomed out
        await set_cam(page, [-117.952, 33.610], 13.0)
        await page.screenshot(path=f"{OUT}/surfacefix-near-390x844.png")
        R["near_alpha"] = await alpha(page)
        R["draw_ms_near"] = await page.evaluate("() => window.__surfaceDrawMs")
        await set_cam(page, [-117.985, 33.612], 11.2)
        await page.screenshot(path=f"{OUT}/surfacefix-coast-390x844.png")
        R["draw_ms_coast"] = await page.evaluate("() => window.__surfaceDrawMs")
        await set_cam(page, [-117.952, 33.610], 12.6, pitch=45, bearing=0)
        await page.screenshot(path=f"{OUT}/surfacefix-pitch45-390x844.png")
        R["pitch45_cam"] = await cam(page)
        await set_cam(page, [-117.952, 33.610], 12.6, pitch=45, bearing=40)
        await page.screenshot(path=f"{OUT}/surfacefix-bearing40-390x844.png")
        R["bearing40_cam"] = await cam(page)
        # LA basin zoomed out, pitched+rotated like Kevin shot, and flat
        await set_cam(page, [-118.05, 33.85], 8.8, pitch=45, bearing=25)
        await page.screenshot(path=f"{OUT}/surfacefix-zoomout-390x844.png")
        R["zoomout_alpha"] = await alpha(page)
        await set_cam(page, [-118.05, 33.85], 9.4)
        R["zoom94_alpha"] = await alpha(page)
        R["errors_a"] = [e for e in errors if "404" not in e][:5]
        await ctx.close()

        # C: cold open with favorite (no last spot)
        ctx, page, errors = await new_page(
            browser, init="localStorage.setItem('socal-favs',"
                          "JSON.stringify(['Huntington Pier']));")
        await wait_ready(page)
        R["cold_fav_cam"] = await cam(page)
        await page.screenshot(path=f"{OUT}/surfacefix-cold-fav-390x844.png")
        await ctx.close()

        # D: cold open last-viewed beats favorite; reduced motion instant
        ctx, page, errors = await new_page(
            browser, reduced=True,
            init="localStorage.setItem('socal-favs',"
                 "JSON.stringify(['Huntington Pier']));"
                 "localStorage.setItem('socal-last-spot','Crystal Cove');")
        await wait_ready(page)
        R["cold_last_cam"] = await cam(page)
        h1 = await page.evaluate(
            "() => document.querySelector('#surfacefield').toDataURL()")
        await page.wait_for_timeout(900)
        h2 = await page.evaluate(
            "() => document.querySelector('#surfacefield').toDataURL()")
        R["reduced_static"] = hashlib.sha256(h1.encode()).hexdigest() == \
            hashlib.sha256(h2.encode()).hexdigest()
        await page.screenshot(path=f"{OUT}/surfacefix-cold-last-reduced-390x844.png")
        await ctx.close()

        await browser.close()
    print(json.dumps(R, indent=1, default=str))


asyncio.run(main())
