"""Verify flat surface field (research/SURFACE_FIELD_BRIEF.md).

Serves docs/ locally (started by caller on 8141); APIs hit production
through the relay proxy, except the fetch-failure context which aborts
/api/partitions. Screenshots 390x844.
"""
import asyncio, hashlib, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8141/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
R = {}


async def new_page(browser, reduced=False, fail_partitions=False, fronts_on=True):
    ctx = await browser.new_context(
        viewport={"width": 390, "height": 844}, user_agent=UA,
        device_scale_factor=2, is_mobile=True, has_touch=True,
        reduced_motion="reduce" if reduced else "no-preference")
    if fronts_on:
        await ctx.add_init_script(
            "try{if(localStorage.getItem('socal-lyr-fronts')===null)"
            "localStorage.setItem('socal-lyr-fronts','on')}catch(e){}")
    page = await ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    if fail_partitions:
        await page.route("**/api/partitions", lambda r: r.abort())
    await page.goto(BASE, wait_until="load", timeout=60000)
    await page.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
    await page.wait_for_function(
        "() => window.__socalMap && document.querySelectorAll('.pin').length > 0",
        timeout=30000)
    await page.wait_for_timeout(5000)
    return ctx, page, errors


async def wait_crest_ready(page):
    await page.wait_for_function(
        "() => { const em = document.querySelector(\".lg-row[data-lg='crest'] em\");"
        " return em && em.textContent.includes('schematic model surface')"
        " && typeof window.__surfaceDrawMs === 'number'; }",
        timeout=60000)


async def set_cam(page, center, zoom):
    await page.evaluate(
        f"() => window.__socalMap.jumpTo({{center:{json.dumps(center)}, zoom:{zoom}, pitch:0, bearing:0}})")
    await page.wait_for_timeout(1800)


async def canvas_alpha(page, sel):
    return await page.evaluate(
        f"""() => {{ const c = document.querySelector({json.dumps(sel)});
          if (!c) return -1;
          const gl = c.getContext('webgl');
          if (gl) {{ const buf = new Uint8Array(c.width*c.height*4);
            gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,buf);
            let n=0; for (let i=3;i<buf.length;i+=16) if (buf[i]>0) n++; return n; }}
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
          let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 0) n++;
          return n; }}""")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)

        # A: coast-wide + near, legend, draw cost, attribution
        ctx, page, errors = await new_page(browser)
        await wait_crest_ready(page)
        R["legend"] = await page.evaluate(
            "() => document.querySelector('#maplegend').textContent.replace(/\\s+/g,' ').trim()")
        await set_cam(page, [-117.985, 33.612], 11.2)
        await page.screenshot(path=f"{OUT}/surfacefield-coast-390x844.png")
        R["draw_ms_coast"] = await page.evaluate("() => window.__surfaceDrawMs")
        R["crest_alpha_coast"] = await canvas_alpha(page, "#surfacefield")
        R["wash_alpha_coast"] = await canvas_alpha(page, "#wash")
        R["attribution"] = await page.evaluate(
            "() => { const a = document.querySelector('.maplibregl-ctrl-attrib');"
            " const l = document.querySelector('#maplegend');"
            " if (!a) return 'missing'; const ar = a.getBoundingClientRect(), lr = l.getBoundingClientRect();"
            " const overlap = !(ar.right < lr.left || ar.left > lr.right || ar.bottom < lr.top || ar.top > lr.bottom);"
            " return {text: a.textContent.trim().slice(0, 60), overlap}; }")
        await set_cam(page, [-117.952, 33.610], 13.0)
        await page.screenshot(path=f"{OUT}/surfacefield-near-390x844.png")
        R["draw_ms_near"] = await page.evaluate("() => window.__surfaceDrawMs")
        R["errors_a"] = [e for e in errors if "404" not in e][:5]

        # B: toggle off/on + persistence across reload
        await page.evaluate(
            "() => { const i = document.querySelector('input[data-surf=\"fronts\"]');"
            " i.checked = false; i.dispatchEvent(new Event('change')); }")
        await page.wait_for_timeout(600)
        R["toggle_off"] = {
            "stored": await page.evaluate("() => localStorage.getItem('socal-lyr-fronts')"),
            "crest_alpha": await canvas_alpha(page, "#surfacefield"),
            "legend_row_display": await page.evaluate(
                "() => document.querySelector(\".lg-row[data-lg='crest']\").style.display"),
        }
        await page.reload(wait_until="load")
        await page.wait_for_function(
            "() => window.__socalMap && document.querySelector('input[data-surf=\"fronts\"]')",
            timeout=30000)
        await page.wait_for_timeout(4000)
        R["after_reload_off"] = {
            "checked": await page.evaluate(
                "() => document.querySelector('input[data-surf=\"fronts\"]').checked"),
            "label": await page.evaluate(
                "() => document.querySelector('input[data-surf=\"fronts\"]').closest('label').textContent.replace(/\\s+/g,' ').trim()"),
        }
        await page.evaluate(
            "() => { const i = document.querySelector('input[data-surf=\"fronts\"]');"
            " i.checked = true; i.dispatchEvent(new Event('change')); }")
        await wait_crest_ready(page)
        await set_cam(page, [-117.952, 33.610], 13.0)
        R["toggle_on_alpha"] = await canvas_alpha(page, "#surfacefield")
        await page.reload(wait_until="load")
        await page.wait_for_function(
            "() => window.__socalMap && document.querySelector('input[data-surf=\"fronts\"]')",
            timeout=30000)
        R["after_reload_on_checked"] = await page.evaluate(
            "() => document.querySelector('input[data-surf=\"fronts\"]').checked")
        await wait_crest_ready(page)
        R["after_reload_on_draw_ms"] = await page.evaluate("() => window.__surfaceDrawMs")

        # C: sheet, tile, glyph, spot view unchanged
        await page.evaluate("() => document.querySelector('#searchfield').click()")
        await page.wait_for_selector(".so-in", state="visible", timeout=10000)
        await page.fill(".so-in", "Blackies")
        await page.keyboard.press("Enter")
        await page.wait_for_function(
            "() => [...document.querySelectorAll('.so-results button')]"
            ".some(b => b.textContent.includes('Blackies'))", timeout=20000)
        await page.evaluate(
            "() => [...document.querySelectorAll('.so-results button')]"
            ".find(b => b.textContent.includes('Blackies')).click()")
        await page.wait_for_selector(".meshtile .mt-legend .mt-row", timeout=30000)
        await page.wait_for_timeout(1500)
        R["sheet"] = await page.evaluate(
            "() => ({tile: !!document.querySelector('.meshtile'),"
            " glyph: !!document.querySelector('.mop-shape svg'),"
            " spotviewBtn: !!document.querySelector('.sv-open')})")
        await page.screenshot(path=f"{OUT}/surfacefield-sheet-390x844.png")
        await page.evaluate("() => document.querySelector('.sv-open').click()")
        await page.wait_for_function(
            "() => Math.abs(window.__socalMap.getPitch() - 55) < 1", timeout=15000)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"{OUT}/surfacefield-spotview-390x844.png")
        R["spotview"] = {
            "pitch": await page.evaluate("() => window.__socalMap.getPitch()"),
            "crest_alpha_in_spotview": await canvas_alpha(page, "#surfacefield"),
        }
        await page.evaluate("() => document.querySelector('.sv-exit').click()")
        await page.wait_for_function(
            "() => Math.abs(window.__socalMap.getPitch()) < 1", timeout=15000)
        R["spotview_exit_pitch"] = await page.evaluate("() => window.__socalMap.getPitch()")
        await ctx.close()

        # D: reduced motion static
        ctx, page, errors = await new_page(browser, reduced=True)
        await wait_crest_ready(page)
        await set_cam(page, [-117.952, 33.610], 13.0)
        h1 = await page.evaluate(
            "() => document.querySelector('#surfacefield').toDataURL()")
        await page.wait_for_timeout(900)
        h2 = await page.evaluate(
            "() => document.querySelector('#surfacefield').toDataURL()")
        R["reduced_static"] = hashlib.sha256(h1.encode()).hexdigest() == \
            hashlib.sha256(h2.encode()).hexdigest()
        await page.screenshot(path=f"{OUT}/surfacefield-reduced-390x844.png")
        await ctx.close()

        # E: partitions fetch failure
        ctx, page, errors = await new_page(browser, fail_partitions=True)
        await page.wait_for_function(
            "() => { const em = document.querySelector(\".lg-row[data-lg='crest'] em\");"
            " return em && em.textContent.includes('unavailable'); }", timeout=30000)
        await set_cam(page, [-117.985, 33.612], 11.2)
        R["failure"] = {
            "legend": await page.evaluate(
                "() => document.querySelector('#maplegend').textContent.replace(/\\s+/g,' ').trim()"),
            "crest_alpha": await canvas_alpha(page, "#surfacefield"),
            "pins": await page.evaluate("() => document.querySelectorAll('.pin').length"),
        }
        await page.screenshot(path=f"{OUT}/surfacefield-unavailable-390x844.png")
        await ctx.close()

        await browser.close()
    print(json.dumps(R, indent=1, default=str))


asyncio.run(main())
