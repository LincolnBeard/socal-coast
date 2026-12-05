# Wash fix: separate canvas, coastline clip, no compounding.
import asyncio, sys
from playwright.async_api import async_playwright

SAMPLE = """(pts) => {
  const src = document.querySelector('#wash');
  const t = document.createElement('canvas');
  t.width = src.width; t.height = src.height;
  const tc = t.getContext('2d', { willReadFrequently: true });
  tc.drawImage(src, 0, 0);
  const m = window.__socalMap;
  return pts.map(([lon, lat]) => {
    const p = m.project([lon, lat]);
    const d = tc.getImageData(Math.round(p.x * (src.width / src.clientWidth || 1) / (window.devicePixelRatio > 2 ? 2 : window.devicePixelRatio || 1) * (window.devicePixelRatio || 1)), 0, 1, 1);
    return null;
  });
}"""
SAMPLE2 = """(pts) => {
  const src = document.querySelector('#wash');
  const out = [];
  const m = window.__socalMap;
  const t = document.createElement('canvas');
  t.width = src.width; t.height = src.height;
  const tc = t.getContext('2d', { willReadFrequently: true });
  tc.drawImage(src, 0, 0);
  const sx = src.width / document.getElementById('map').clientWidth;
  for (const [lon, lat] of pts) {
    const p = m.project([lon, lat]);
    const x = Math.min(src.width - 1, Math.max(0, Math.round(p.x * sx)));
    const y = Math.min(src.height - 1, Math.max(0, Math.round(p.y * sx)));
    const d = tc.getImageData(x, y, 1, 1).data;
    out.push({ lon, lat, rgba: [d[0], d[1], d[2], d[3]] });
  }
  return out;
}"""

PTS = [[-117.955, 33.595],   # open water off Newport
       [-117.935, 33.585],   # open water SW of the harbor entrance
       [-117.9095, 33.6065], # Balboa Island (land)
       [-117.925, 33.6155],  # Balboa Peninsula (land)
       [-117.907, 33.616]]   # bay water inside the backbeach line (no wash, by the field's own water test)

async def run(b, url, reduced, shot):
    ctx = await b.new_context(viewport={"width": 440, "height": 956}, device_scale_factor=2, is_mobile=True, has_touch=True,
        reduced_motion="reduce" if reduced else "no-preference",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15")
    await ctx.add_init_script("() => { sessionStorage.setItem('socal-intro', '1'); }")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(url, wait_until="load")
    await pg.wait_for_selector(".pin", state="attached", timeout=30000)
    await pg.wait_for_timeout(4000)
    await pg.evaluate("() => window.__socalMap.jumpTo({ center: [-117.918, 33.618], zoom: 13.2 })")
    await pg.wait_for_timeout(2500)
    res = await pg.evaluate(SAMPLE2, PTS)
    for r in res: print(("reduced " if reduced else "live    "), r)
    if shot: await pg.screenshot(path=shot)
    await ctx.close()
    return res, errs

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        res, errs = await run(b, "http://127.0.0.1:8077/index.html?theme=dark", False, "/tmp/wash_after_bands.png")
        land = [r for r in res if r["lat"] in (33.6065, 33.6155, 33.616)]
        water = [r for r in res if r["lat"] in (33.595, 33.585)]
        assert all(r["rgba"][3] == 0 for r in land), f"wash over land: {land}"
        assert all(30 < r["rgba"][3] < 170 for r in water), f"wash alpha offshore out of range: {water}"
        res2, errs2 = await run(b, "http://127.0.0.1:8077/index.html?theme=dark", True, None)
        assert all(r["rgba"][3] == 0 for r in res2 if r["lat"] in (33.6065, 33.6155, 33.616)), "reduced: wash over land"
        assert not (errs or errs2), f"page errors: {errs + errs2}"
        print("VERIFY55 PASS")
        await b.close()

asyncio.run(main())
