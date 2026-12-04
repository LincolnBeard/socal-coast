import asyncio, json, sys, urllib.request

MAR = {"current": {"wave_height": 1.8, "wave_direction": 270, "wave_period": 11},
       "hourly": {"time": ["2026-12-04T%02d:00" % (i % 24) for i in range(144)],
                  "swell_wave_height": [0.7] * 144, "swell_wave_period": [11] * 144,
                  "swell_wave_direction": [270] * 144, "wind_wave_height": [1.0] * 144,
                  "wave_height": [1.2] * 144}}
WX = {"current": {"wind_speed_10m": 8, "wind_direction_10m": 300},
      "hourly": {"time": ["2026-12-04T%02d:00" % (i % 24) for i in range(144)],
                 "wind_speed_10m": [8] * 144, "wind_direction_10m": [300] * 144}}

async def stub_routes(pg):
    async def any_meteo(route):
        url = route.request.url
        lat = url.split("latitude=")[1].split("&")[0]
        one = MAR if "marine" in url else WX
        body = [one] * len(lat.split(",")) if "," in lat else one
        await route.fulfill(content_type="application/json", body=json.dumps(body))
    await pg.route("**open-meteo.com**", any_meteo)

sys.path.insert(0, "shots")
from playwright.async_api import async_playwright

SPOTS = json.load(urllib.request.urlopen("https://socal-coast-api.vercel.app/api/spots"))
B = {s["name"]: s["buoy"] for s in SPOTS["spots"]}
def fmt_ft(v):
    r = round(v * 2) / 2
    return str(int(r)) if r == int(r) else f"{r:.1f}"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15",
            geolocation={"latitude": 33.655, "longitude": -118.003}, permissions=["geolocation"])
        pg = await ctx.new_page()
        await stub_routes(pg)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.add_init_script("localStorage.setItem('socal-favs', JSON.stringify(['Huntington Pier']))")
        await pg.goto("http://127.0.0.1:8077/index.html?theme=dark", wait_until="load")
        await pg.wait_for_selector(".spot .big", state="attached", timeout=30000)
        await pg.wait_for_timeout(2500)

        # 1. strip chip: water word leads when capped
        l2 = await pg.inner_text(".hs-chip .hs-l2")
        print("chip l2:", l2)
        assert l2.split("·")[0].strip().lower() in ("dirty water", "county posted", "rain runoff"), "cap word does not lead"

        # 2. Huntington sheet (favorite chip), then Blackies via All spots
        await pg.tap(".hs-chip")
        await pg.wait_for_selector("#sheet.open .spot .big", timeout=15000)
        await pg.wait_for_timeout(800)
        row = pg.locator("[data-arow='Blackies / Newport Pier']")
        await row.scroll_into_view_if_needed(); await row.tap()
        await pg.wait_for_timeout(1200)
        big = await pg.inner_text("#sheet-card .spot .big")
        exp = fmt_ft(B["Blackies / Newport Pier"]["wvht_ft"])
        print("big:", big, "| expected total:", exp)
        assert big.startswith(exp + " ft"), "headline is not the total"
        assert "swell" in big and "wind waves" in big, "subline missing components"
        grid = await pg.inner_text("#sheet-card .spot .grid")
        print("source:", [ln for ln in grid.split("\n") if "Buoy" in ln])
        assert "measured" in grid, "buoy obs age missing"
        mop = await pg.inner_text("#sheet-card .spot .src-line")
        print("mop:", mop)
        assert "ago" in mop, "mop age missing"
        fs = await pg.evaluate("getComputedStyle(document.querySelector('#sheet-card .src-line')).fontSize")
        assert fs == "12px", f"mop line size {fs}"
        dl = await pg.inner_text("#sheet-card .dl-best")
        print("dl-best:", dl)
        assert dl.startswith("No window today"), "capped day still offers a window"

        # 3. scrub to Saturday 7 AM: chip follows, MOP says now
        await pg.tap("#sheet-scrim", position={"x": 15, "y": 120})
        await pg.wait_for_timeout(500)
        ticks = pg.locator("button.lv-tick")
        await ticks.nth(1).tap()
        await pg.wait_for_timeout(1500)
        chip = await pg.inner_text("#bestchip")
        print("chip scrubbed:", chip)
        assert "Sat" in chip, "capsule chip did not follow the lever"
        await pg.tap(".hs-chip")
        await pg.wait_for_selector("#sheet.open .spot .big", timeout=15000)
        await pg.wait_for_timeout(800)
        row = pg.locator("[data-arow='Blackies / Newport Pier']")
        await row.scroll_into_view_if_needed(); await row.tap()
        await pg.wait_for_timeout(1200)
        mop2 = await pg.inner_text("#sheet-card .spot .src-line")
        print("mop scrubbed:", mop2)
        assert "model now" in mop2, "MOP line not labeled now on forecast view"
        await pg.tap("#sheet-scrim", position={"x": 15, "y": 120}); await pg.wait_for_timeout(400)
        await pg.tap("#sc-now"); await pg.wait_for_timeout(1200)

        # 4. check-in carries total_ft, call line shows the total
        await pg.tap(".hs-chip")
        await pg.wait_for_selector("#sheet.open .spot .big", timeout=15000)
        await pg.wait_for_timeout(600)
        row = pg.locator("[data-arow='Blackies / Newport Pier']")
        await row.scroll_into_view_if_needed(); await row.tap()
        await pg.wait_for_timeout(1000)
        btn = pg.locator("[data-ci]")
        await btn.scroll_into_view_if_needed(); await btn.tap()
        await pg.wait_for_timeout(600)
        call = await pg.inner_text(".ci-call")
        print("ci call:", call)
        assert exp + " ft" in call, "check-in call line is not the total"
        await pg.tap("[data-ci-rate='right']")
        await pg.wait_for_timeout(300)
        await pg.tap("[data-ci-save]")
        await pg.wait_for_timeout(600)
        rec = await pg.evaluate("JSON.parse(localStorage.getItem('socal-logbook') || '[]').find(r => r.spot === 'Blackies / Newport Pier')")
        print("rec.call:", rec["call"])
        assert rec["call"]["total_ft"] is not None and rec["call"]["swell_ft"] is not None

        # 5. lever label + readout
        await pg.tap("[data-ci-done]"); await pg.wait_for_timeout(400)
        await pg.tap("#sheet-scrim", position={"x": 15, "y": 120}); await pg.wait_for_timeout(400)
        lab = await pg.inner_text(".lv-scale .lv-h span")
        swt = await pg.inner_text("#sw-text")
        print("lever:", lab, "|", swt)
        assert lab.lower() == "waves · map center" and swt.endswith("ft")

        assert not errs, f"page errors: {errs}"
        print("VERIFY41 PASS")
        await b.close()

asyncio.run(main())
