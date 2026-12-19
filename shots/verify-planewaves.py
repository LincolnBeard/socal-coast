"""Verify Sm/Med/Lrg presets + floating buoys (Kevin 2026-12-18).

Preset states exercised via the synthetic __surfaceDebug height
override (labeled synthetic; production input is the lever's
displayed map-center height). Buoy parity: JS getWaveElevation
recomputed independently in-page from exposed state inputs is not
possible without internals, so parity evidence is (a) buoy center
z equals elevation + 0.45*radius at sampled times, (b) tilt normal
matches gradient-derived normal, (c) elevation varies with time
and differs per buoy, (d) formula constants match GLSL by source
inspection in the build report.
"""
import asyncio, json, sys
from playwright.async_api import async_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8173"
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
            "() => window.__socalMap && window.__surfaceDebug"
            " && document.querySelectorAll('.pin').length > 0",
            timeout=90000)
        await page.wait_for_function(
            "() => { const em = document.querySelector(\".lg-row[data-lg='crest'] em\");"
            " return em && em.textContent.includes('presets')"
            " && typeof window.__surfaceDrawMs === 'number'"
            " && window.__surfaceDebug.state().buoyState.length > 0; }",
            timeout=60000)
        await page.wait_for_timeout(2500)

        async def cam():
            return await page.evaluate(
                "() => { const m = window.__socalMap, c = m.getCenter();"
                " return {lng: +c.lng.toFixed(5), lat: +c.lat.toFixed(5),"
                " zoom: +m.getZoom().toFixed(2), pitch: +m.getPitch().toFixed(1),"
                " bearing: +m.getBearing().toFixed(1)}; }")

        R["legend"] = await page.evaluate(
            "() => document.querySelector(\".lg-row[data-lg='crest'] em\").textContent")
        R["cold_cam"] = await cam()
        R["cold_state"] = await page.evaluate("() => window.__surfaceDebug.state()")
        await page.screenshot(path=f"{OUT}/plane-cold-390x844.png")

        # Buoy bobbing: sample elevation at three times per buoy
        R["buoy_samples"] = await page.evaluate(
            "() => { const d = window.__surfaceDebug;"
            " return d.buoys().map(b => ({name: b.name, lng: b.lng, lat: b.lat,"
            "  elev: [0, 7.3, 19.7].map(t => +d.elevation(b.lng, b.lat, t).elevationM.toFixed(3)),"
            "  alpha: +d.elevation(b.lng, b.lat, 0).alpha.toFixed(3)})); }")
        # Parity: buoy center z vs elevation, tilt normal vs gradient
        R["parity"] = await page.evaluate(
            "() => { const d = window.__surfaceDebug, st = d.state();"
            " return st.buoyState.map(b => {"
            "   const ev = d.elevation(b.lng, b.lat, b.time);"
            "   const gx = -ev.gradH[0] * 60, gy = -ev.gradH[1] * 60;"
            "   const nl = Math.hypot(gx, gy, 1);"
            "   const n = [gx / nl, gy / nl, 1 / nl];"
            "   return {name: b.name,"
            "     centerDelta: +(b.centerZM - (ev.elevationM + b.radiusM * 0.45)).toFixed(6),"
            "     elevDelta: +(b.elevationM - ev.elevationM).toFixed(6),"
            "     normalDelta: +Math.max(...n.map((v, i) => Math.abs(v - b.normal[i]))).toFixed(6),"
            "     radiusM: +b.radiusM.toFixed(1)}; }); }")

        # Preset states via synthetic height override (snap)
        for label, ft in [("small", 2.0), ("medium", 4.25), ("large", 7.0)]:
            await page.evaluate(
                f"() => window.__surfaceDebug.setHeightFt({ft}, true)")
            await page.wait_for_timeout(1600)
            R[f"preset_{label}"] = await page.evaluate(
                "() => { const s = window.__surfaceDebug.state();"
                " return {tier: s.tier, heightFt: s.heightFt,"
                "  heightScale: +s.current.heightScale.toFixed(3),"
                "  waveScale: +s.current.waveScale.toFixed(3),"
                "  steep: +s.current.steep.toFixed(3),"
                "  spec: +s.current.spec.toFixed(3),"
                "  buoys: s.buoyState.length}; }")
            R[f"legend_{label}"] = await page.evaluate(
                "() => document.querySelector(\".lg-row[data-lg='crest'] em\").textContent")
            await page.screenshot(path=f"{OUT}/plane-{label}-390x844.png")

        # Timeline scrub lerp: no snap, params move smoothly
        await page.evaluate("() => window.__surfaceDebug.setHeightFt(2.0, true)")
        await page.wait_for_timeout(800)
        await page.evaluate("() => window.__surfaceDebug.setHeightFt(7.0, false)")
        await page.wait_for_timeout(180)
        R["lerp_mid"] = await page.evaluate(
            "() => { const s = window.__surfaceDebug.state();"
            " return {heightScale: +s.current.heightScale.toFixed(3),"
            "  target: +s.target.heightScale.toFixed(3)}; }")
        await page.screenshot(path=f"{OUT}/plane-lerp-390x844.png")
        await page.wait_for_timeout(2200)
        R["lerp_done"] = await page.evaluate(
            "() => +window.__surfaceDebug.state().current.heightScale.toFixed(3)")
        await page.evaluate("() => window.__surfaceDebug.clearHeightOverride()")
        await page.wait_for_timeout(1500)

        # Close zoom buoys + surface
        await page.evaluate(
            "() => window.__socalMap.jumpTo({center:[-117.93433,33.59782],"
            " zoom:15.2, pitch:60, bearing:-35})")
        await page.wait_for_timeout(2200)
        await page.screenshot(path=f"{OUT}/plane-close-390x844.png")
        R["close_buoys"] = await page.evaluate(
            "() => window.__surfaceDebug.state().buoyState.length")
        # Coast view + phase march: crest phase at fixed point
        # decreases with time (ph = k dot r - omega t) and phase
        # increases along +waveDir: trains march shoreward.
        await page.evaluate(
            "() => window.__socalMap.jumpTo({center:[-117.96,33.62],"
            " zoom:11.2, pitch:0, bearing:0})")
        await page.wait_for_timeout(2200)
        await page.screenshot(path=f"{OUT}/plane-coast-390x844.png")
        R["march"] = await page.evaluate(
            "() => { const d = window.__surfaceDebug, w = d.state().wave;"
            " const b = d.buoys()[0];"
            " const p0 = d.elevation(b.lng, b.lat, 0);"
            " const dlng = w.dir[0] * 100 / (Math.cos(33.6*Math.PI/180)*111320);"
            " const dlat = w.dir[1] * 100 / 110540;"
            " const pAhead = d.elevation(b.lng + dlng, b.lat + dlat, 0);"
            " const pLater = d.elevation(b.lng, b.lat, 5);"
            " return {dpDeg: +w.dpDeg.toFixed(1), travelDeg: +w.travelDeg.toFixed(1),"
            "  dir: w.dir.map(v => +v.toFixed(3)), tp: +w.tp.toFixed(2),"
            "  L: +w.L.toFixed(0), totM: +w.totM.toFixed(3),"
            "  phaseAheadDelta: +(pAhead.phase - p0.phase).toFixed(4),"
            "  kTimes100m: +(w.k * 100).toFixed(4),"
            "  phaseLaterDelta: +(pLater.phase - p0.phase).toFixed(4),"
            "  buoyTravelDeg: d.state().buoyState.map(x => x.travelDeg)}; }")
        # LA coast, San Diego coast, full LA-SD regional band
        for label, js in [
            ("la", "{center:[-118.47,33.99], zoom:12.3, pitch:55, bearing:-20}"),
            ("sd", "{center:[-117.27,32.80], zoom:12.3, pitch:55, bearing:-20}"),
            ("regional", "{center:[-117.85,33.45], zoom:8.3, pitch:35, bearing:0}"),
        ]:
            await page.evaluate(f"() => window.__socalMap.jumpTo({js})")
            await page.wait_for_timeout(2600)
            await page.screenshot(path=f"{OUT}/plane-{label}-390x844.png")
            R[f"{label}_vis"] = await page.evaluate(
                "() => window.__socalMap.getLayoutProperty('surface-mesh','visibility')")
        # Zoomed-out clean below regional fade
        await page.evaluate(
            "() => window.__socalMap.jumpTo({center:[-118.05,33.85],"
            " zoom:6.8, pitch:45, bearing:25})")
        await page.wait_for_timeout(2200)
        await page.screenshot(path=f"{OUT}/plane-zoomout-390x844.png")
        R["zoomout_layer_vis"] = await page.evaluate(
            "() => window.__socalMap.getLayoutProperty('surface-mesh','visibility')")
        R["errors"] = [e for e in errors if "404" not in e][:5]
        await ctx.close()
        await browser.close()
    print(json.dumps(R, indent=1, default=str))


asyncio.run(main())
