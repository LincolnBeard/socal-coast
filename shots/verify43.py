# F-4 verification: the wash now reaches the beach at Crystal Cove /
# Laguna. Sample the composited map at projected points: 400 m
# offshore Crystal Cove and Laguna should carry wash-blue pixels in
# Bands mode; an inland point should not.
import asyncio, sys
sys.path.insert(0, "shots")
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8077/index.html"
        await pg.goto(base + "?theme=dark", wait_until="load")
        await pg.wait_for_selector(".pin", state="attached", timeout=30000)
        await pg.wait_for_timeout(3500)
        # jump the map to Crystal Cove and sample around it
        out = await pg.evaluate("""() => {
          const m = window.__socalMap; if (!m) return { err: 'no map' };
          m.jumpTo({ center: [-117.845, 33.565], zoom: 11.5 });
          return { ok: true };
        }""")
        assert out.get("ok"), out
        await pg.wait_for_timeout(2500)
        pts = await pg.evaluate("""() => {
          const m = window.__socalMap;
          const proj = (lon, lat) => { const p = m.project([lon, lat]); return [Math.round(p.x), Math.round(p.y)]; };
          return { cove: proj(-117.858, 33.558), laguna: proj(-117.805, 33.528), inland: proj(-117.790, 33.590) };
        }""")
        print("projected:", pts)
        fr = await pg.evaluate("""(pts) => {
          const cv = [...document.querySelectorAll('canvas')].find(c => !c.className.includes('maplibregl'));
          if (!cv) return { err: 'no flow canvas' };
          const r = cv.getBoundingClientRect();
          const ctx = cv.getContext('2d');
          const sx = cv.width / r.width, sy = cv.height / r.height;
          const frac = ([x, y]) => {
            let n = 0, hit = 0;
            for (let dx = -14; dx <= 14; dx += 2) for (let dy = -14; dy <= 14; dy += 2) {
              const px = Math.round((x - r.left + dx) * sx), py = Math.round((y - r.top + dy) * sy);
              if (px < 0 || py < 0 || px >= cv.width || py >= cv.height) continue;
              n++; if (ctx.getImageData(px, py, 1, 1).data[3] > 8) hit++;
            }
            return hit / Math.max(1, n);
          };
          return { cove: frac(pts.cove), laguna: frac(pts.laguna), inland: frac(pts.inland) };
        }""", pts)
        assert "err" not in fr, fr
        fc, fl, fi = fr["cove"], fr["laguna"], fr["inland"]
        print(f"flow-canvas alpha fraction: Crystal Cove offshore {fc:.2f}, Laguna offshore {fl:.2f}, inland {fi:.2f}")
        assert fc > 0.25, "wash still stops short at Crystal Cove"
        assert fl > 0.25, "wash still stops short at Laguna"
        assert fi < 0.1, "wash is painting inland"
        assert not errs, f"page errors: {errs}"
        print("VERIFY43 PASS")
        await b.close()

asyncio.run(main())
