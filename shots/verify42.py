# Batch B verification: verdict tokens + pill contrast fills, timeline
# full-height cells, dial swell arrow on live buoy cards + neutral wind,
# pin glyphs, legend ramp, swell scale ticks, range hit zone, light
# theme overrides, tally reword.
import asyncio, json, sys
sys.path.insert(0, "shots")
from playwright.async_api import async_playwright

MAR = {"current": {"wave_height": 1.8, "wave_direction": 270, "wave_period": 11},
       "hourly": {"time": ["2026-12-04T%02d:00" % (i % 24) for i in range(144)],
                  "swell_wave_height": [0.7] * 144, "swell_wave_period": [11] * 144,
                  "swell_wave_direction": [270] * 144, "wind_wave_height": [1.0] * 144,
                  "wave_height": [1.2] * 144}}
WX = {"current": {"wind_speed_10m": 8, "wind_direction_10m": 300},
      "hourly": {"time": ["2026-12-04T%02d:00" % (i % 24) for i in range(144)],
                 "wind_speed_10m": [8] * 144, "wind_direction_10m": [300] * 144}}
RECS = [{"v": 1, "ts": "2026-11-2%dT08:00:00" % d, "device": "t", "spot": "Huntington Pier",
         "date": "2026-11-2%d" % d, "hour": 8, "call": {"verdict": "Skip it", "swell_ft": 2, "total_ft": 3},
         "rating": "right", "size_band": 1, "instruments": {"buoy_ft": 2.4, "buoy_period_s": 11, "mop_ft": 1.9}}
        for d in range(1, 7)]

async def stub(pg):
    async def h(route):
        url = route.request.url
        lat = url.split("latitude=")[1].split("&")[0]
        one = MAR if "marine" in url else WX
        await route.fulfill(content_type="application/json",
                            body=json.dumps([one] * len(lat.split(",")) if "," in lat else one))
    await pg.route("**open-meteo.com**", h)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        # ---------- dark ----------
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15",
            geolocation={"latitude": 33.655, "longitude": -118.003}, permissions=["geolocation"])
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await stub(pg)
        await pg.add_init_script("localStorage.setItem('socal-favs', JSON.stringify(['Huntington Pier']));"
                                 "localStorage.setItem('socal-logbook', JSON.stringify(%s))" % json.dumps(RECS))
        await pg.goto("http://127.0.0.1:8077/index.html?theme=dark", wait_until="load")
        await pg.wait_for_selector(".spot .big", state="attached", timeout=30000)
        await pg.wait_for_timeout(2500)

        await pg.tap(".hs-chip")
        await pg.wait_for_selector("#sheet.open .spot .big", timeout=15000)
        await pg.wait_for_timeout(800)
        pill = await pg.evaluate("""() => { const v = document.querySelector('#sheet-card .verdict.bad'); const cs = getComputedStyle(v);
            return { bg: cs.backgroundColor, col: cs.color, fs: cs.fontSize }; }""")
        print("pill bad:", pill)
        assert pill["bg"] == "rgb(200, 16, 46)" and pill["col"] == "rgb(255, 255, 255)" and pill["fs"] == "12px"

        cell = await pg.evaluate("""() => { const c = document.querySelector('#sheet-card .dl-c:not(.night)'); const b = c.getBoundingClientRect();
            const before = getComputedStyle(c, '::before'); return { h: b.height, bh: before.height, op: before.opacity }; }""")
        print("timeline cell:", cell)
        assert cell["h"] == 32 and float(cell["op"]) >= 0.5

        dial = await pg.evaluate("""() => { const d = document.querySelector('#sheet-card .dial'); if (!d) return null;
            return { lines: d.querySelectorAll('line').length, blue: !!d.querySelector('line[stroke="#4db2ff"]'),
                     label: d.getAttribute('aria-label') }; }""")
        print("dial:", dial)
        assert dial and dial["lines"] == 2 and dial["blue"], "live buoy card still missing its swell arrow"
        assert "dashed onshore" in dial["label"]

        pin = await pg.evaluate("""() => { const p = document.querySelector('.pin.bad:not(.fav):not(.dim)'); if (!p) return null;
            return getComputedStyle(p, '::after').content; }""")
        print("pin glyph:", pin)
        assert pin and "✕" in pin

        ramp = await pg.evaluate("document.querySelectorAll('.lg-ramp i').length")
        assert ramp == 5, "legend ramp missing"
        ticks = await pg.evaluate("[...document.querySelectorAll('.lv-slabels span')].map(s => s.textContent)")
        print("scale ticks:", ticks)
        assert ticks == ["1½", "3", "4½", "6½"]
        rh = await pg.evaluate("document.querySelector('#sc-range').getBoundingClientRect().height")
        print("range height:", rh)
        assert rh == 29
        grad = await pg.evaluate("getComputedStyle(document.querySelector('.lv-grad')).backgroundImage")
        assert "190, 236, 252" in grad, "dark ramp changed"

        await pg.tap("#sheet-scrim", position={"x": 15, "y": 120})
        await pg.wait_for_timeout(500)
        go = await pg.evaluate("""() => { const g = document.querySelector('.cic-b.go'); if (!g) return null;
            const cs = getComputedStyle(g); return { bg: cs.backgroundColor, h: g.getBoundingClientRect().height }; }""")
        print("cic go:", go)
        assert go and go["bg"] == "rgb(0, 111, 214)" and go["h"] >= 44

        await pg.evaluate("document.querySelector('.lb-open').click()")
        await pg.wait_for_timeout(900)
        tally = await pg.inner_text(".lb-tally")
        print("tally:", tally[:80])
        assert "matched the instruments' band" in tally and "not always a misjudge" in tally
        assert not errs, f"page errors: {errs}"
        await ctx.close()

        # ---------- light ----------
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15",
            geolocation={"latitude": 33.655, "longitude": -118.003}, permissions=["geolocation"])
        pg2 = await ctx2.new_page()
        errs2 = []
        pg2.on("pageerror", lambda e: errs2.append(str(e)))
        await stub(pg2)
        await pg2.add_init_script("localStorage.setItem('socal-favs', JSON.stringify(['Huntington Pier']))")
        await pg2.goto("http://127.0.0.1:8077/index.html?theme=light", wait_until="load")
        await pg2.wait_for_selector(".spot .big", state="attached", timeout=30000)
        await pg2.wait_for_timeout(2000)
        grad2 = await pg2.evaluate("getComputedStyle(document.querySelector('.lv-grad')).backgroundImage")
        assert "110, 160, 220" in grad2, "light ramp override missing"
        l2 = await pg2.evaluate("getComputedStyle(document.querySelector('.hs-l2')).color")
        print("light hs-l2:", l2)
        assert l2 == "rgb(64, 69, 75)"
        dot = await pg2.evaluate("""() => { const d = document.querySelector('.hs-dot.bad'); return d ? getComputedStyle(d).backgroundColor : null; }""")
        print("light bad dot:", dot)
        assert dot == "rgb(217, 44, 48)"
        assert not errs2, f"light page errors: {errs2}"
        print("VERIFY42 PASS")
        await b.close()

asyncio.run(main())
