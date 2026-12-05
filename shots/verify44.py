# Desktop fixes (Kevin, Dec 4 evening): legend under the drawer,
# search field as tall as the brand capsule and wide, spot chip
# centered underneath the search.
import asyncio, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = await b.new_context(viewport={"width": 1600, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8077/index.html"
        await pg.goto(base + "?theme=dark", wait_until="load")
        await pg.wait_for_selector(".pin", state="attached", timeout=30000)
        await pg.wait_for_timeout(2500)
        geo = await pg.evaluate("""() => {
          const R = s => { const r = document.querySelector(s).getBoundingClientRect();
            return { x: r.x, y: r.y, w: r.width, h: r.height, cx: r.x + r.width / 2 }; };
          return { brand: R('#brand'), search: R('#searchfield'), chip: R('#bestchip') };
        }""")
        print("brand:", geo["brand"]); print("search:", geo["search"]); print("chip:", geo["chip"])
        assert geo["search"]["h"] == geo["brand"]["h"], "search height != capsule height"
        assert abs(geo["search"]["y"] - geo["brand"]["y"]) <= 1, "search top != capsule top"
        assert geo["search"]["w"] >= 500, "search not wide"
        assert abs(geo["chip"]["cx"] - geo["search"]["cx"]) <= 1, "chip not centered under search"
        assert abs(geo["chip"]["y"] - (geo["search"]["y"] + geo["search"]["h"]) - 8) <= 1.5, "chip not 8px under search"
        # drawer over legend: open the panel if hidden, then hit-test
        await pg.evaluate("document.body.classList.remove('panel-hidden')")
        await pg.wait_for_timeout(600)
        hit = await pg.evaluate("""() => {
          const lg = document.querySelector('#maplegend');
          if (!lg || lg.hidden) return { skip: true };
          const r = lg.getBoundingClientRect();
          const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
          return { hit: el ? (el.id || el.className) : null,
                   inPanel: !!(el && el.closest && el.closest('#panel')) };
        }""")
        print("legend hit test:", hit)
        assert hit.get("inPanel"), "legend still paints over the drawer"
        assert not errs, f"page errors: {errs}"
        print("VERIFY44 PASS")
        await b.close()

asyncio.run(main())
