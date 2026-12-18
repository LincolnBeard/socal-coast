import asyncio, hashlib, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8123/"
OUT = "/home/hatch/workspace/socal-coast/shots"
PROXY = {"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"}
ARGS = ["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
R = {}

async def cam(page):
    return await page.evaluate("""() => { const m = window.__socalMap; const c = m.getCenter();
      return {lng: c.lng, lat: c.lat, zoom: m.getZoom(), bearing: m.getBearing(), pitch: m.getPitch()}; }""")

async def open_sheet(page, name):
    await page.evaluate(f"""() => {{ const b = [...document.querySelectorAll('.pin,.lpin')].find(x => x.title === {json.dumps(name)}); if (b) b.click(); }}""")
    await page.wait_for_selector("[data-spotview]", timeout=30000)
    await page.wait_for_timeout(900)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=ARGS, proxy=PROXY)
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
                                        device_scale_factor=2, is_mobile=True, has_touch=True)
        page = await ctx.new_page()
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE, wait_until="load", timeout=60000)
        await page.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
        await page.wait_for_function("() => window.__socalMap && document.querySelectorAll('.pin').length > 0", timeout=30000)
        await page.wait_for_timeout(6000)

        # Blackies sheet: button present, glyph present
        await open_sheet(page, "Blackies / Newport Pier")
        R["glyph_in_sheet"] = await page.evaluate("() => !!document.querySelector('#sheet-card .mop-glyph')")
        R["mop_line"] = await page.evaluate("() => (document.querySelector('#sheet-card .src-line')||{}).textContent || ''")
        await page.evaluate("() => document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(500)
        await page.screenshot(path=f"{OUT}/spotview-sheet-390x844.png")
        before = await cam(page)
        R["cam_before"] = before

        # Enter spot view (Blackies, short period)
        await page.click("[data-spotview]")
        await page.wait_for_timeout(2200)
        R["cam_spot_blackies"] = await cam(page)
        R["card_text"] = await page.evaluate("() => document.querySelector('#spotview-card').textContent.replace(/\\s+/g,' ').trim()")
        R["labels"] = await page.evaluate("() => [...document.querySelectorAll('.sv-label')].map(e => e.textContent + '@' + (e.firstChild ? e.firstChild.style.opacity : '?'))")
        R["attrib_overlap"] = await page.evaluate("""() => {
          const card = document.querySelector('#spotview-card').getBoundingClientRect();
          const at = document.querySelector('.maplibregl-ctrl-attrib');
          if (!at) return 'no-attrib-el';
          const a = at.getBoundingClientRect();
          const overlap = !(card.right < a.left || a.right < card.left || card.bottom < a.top || a.bottom < card.top);
          return {overlap, card: [card.left, card.top, card.right, card.bottom].map(Math.round),
                  attrib: [a.left, a.top, a.right, a.bottom].map(Math.round),
                  attribText: at.textContent.trim().slice(0, 60)};
        }""")
        await page.screenshot(path=f"{OUT}/spotview-blackies-390x844.png")

        # Exit: camera restore exact
        await page.click(".sv-exit")
        await page.wait_for_timeout(1100)
        after = await cam(page)
        R["cam_after_exit"] = after
        R["restore_delta"] = {k: abs(after[k] - before[k]) for k in before}
        R["sheet_back"] = await page.evaluate("() => document.querySelector('#sheet').classList.contains('open') && document.body.classList.contains('sheet-open')")
        await page.screenshot(path=f"{OUT}/spotview-flat-after-exit-390x844.png")

        # Long period: Newport, low 30s via all-spots row
        await page.evaluate("() => { const b = document.querySelector('[data-arow=\"Newport, low 30s\"]'); if (b) b.click(); }")
        await page.wait_for_selector("[data-spotview]", timeout=30000)
        await page.wait_for_timeout(900)
        await page.evaluate("() => document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(400)
        await page.click("[data-spotview]")
        await page.wait_for_timeout(2200)
        R["cam_spot_low30s"] = await cam(page)
        R["card_text_low30s"] = await page.evaluate("() => document.querySelector('#spotview-card').textContent.replace(/\\s+/g,' ').trim()")
        await page.screenshot(path=f"{OUT}/spotview-low30s-390x844.png")
        await page.click(".sv-exit")
        await page.wait_for_timeout(900)
        await page.evaluate("() => document.querySelector('.sheet-x').click()")
        await page.wait_for_timeout(700)

        # Flat layers unchanged: fronts on via localStorage, reload, zoom in
        await page.evaluate("() => localStorage.setItem('socal-lyr-fronts', 'on')")
        await page.reload(wait_until="load")
        await page.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
        await page.wait_for_function("() => window.__socalMap", timeout=30000)
        await page.wait_for_timeout(6000)
        await page.evaluate("() => window.__socalMap.jumpTo({center: [-117.94, 33.615], zoom: 11.5})")
        await page.wait_for_timeout(3500)
        await page.screenshot(path=f"{OUT}/spotview-flat-fronts-390x844.png")
        R["fronts_legend"] = await page.evaluate("() => { const r = document.querySelector('[data-lg=\"fronts\"]'); return r ? r.style.display : 'missing'; }")
        await ctx.close()

        # 440x956 Blackies
        ctx2 = await browser.new_context(viewport={"width": 440, "height": 956}, user_agent=UA,
                                         device_scale_factor=2, is_mobile=True, has_touch=True)
        page2 = await ctx2.new_page()
        page2.on("pageerror", lambda e: errors.append("440: " + str(e)))
        await page2.goto(BASE, wait_until="load", timeout=60000)
        await page2.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
        await page2.wait_for_function("() => window.__socalMap && document.querySelectorAll('.pin').length > 0", timeout=30000)
        await page2.wait_for_timeout(6000)
        await open_sheet(page2, "Blackies / Newport Pier")
        await page2.evaluate("() => document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
        await page2.wait_for_timeout(400)
        await page2.click("[data-spotview]")
        await page2.wait_for_timeout(2200)
        R["cam_spot_440"] = await cam(page2)
        await page2.screenshot(path=f"{OUT}/spotview-blackies-440x956.png")
        await ctx2.close()

        # Reduced motion: instant cut + static crests
        ctx3 = await browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA,
                                         device_scale_factor=2, is_mobile=True, has_touch=True,
                                         reduced_motion="reduce")
        page3 = await ctx3.new_page()
        page3.on("pageerror", lambda e: errors.append("rm: " + str(e)))
        await page3.goto(BASE, wait_until="load", timeout=60000)
        await page3.wait_for_selector("canvas.maplibregl-canvas", timeout=30000)
        await page3.wait_for_function("() => window.__socalMap && document.querySelectorAll('.pin').length > 0", timeout=30000)
        await page3.wait_for_timeout(6000)
        await open_sheet(page3, "Blackies / Newport Pier")
        await page3.evaluate("() => document.querySelector('[data-spotview]').scrollIntoView({block:'center'})")
        await page3.wait_for_timeout(400)
        await page3.click("[data-spotview]")
        await page3.wait_for_timeout(200)
        R["cam_reduced_200ms"] = await cam(page3)
        await page3.wait_for_timeout(1800)
        h1 = await page3.evaluate("() => document.querySelector('#flow').toDataURL()")
        await page3.wait_for_timeout(900)
        h2 = await page3.evaluate("() => document.querySelector('#flow').toDataURL()")
        R["reduced_crest_static"] = hashlib.md5(h1.encode()).hexdigest() == hashlib.md5(h2.encode()).hexdigest()
        await page3.screenshot(path=f"{OUT}/spotview-reduced-390x844.png")
        await ctx3.close()
        await browser.close()
        R["console_errors"] = errors[:12]
        print(json.dumps(R, indent=1))

asyncio.run(main())
