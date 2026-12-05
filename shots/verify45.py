# Phone fixes (Kevin, Dec 4 evening): spot chip removed, legend
# tucked under the capsule, drawer glued to the viewport bottom,
# Layers/Sources as an Apple segmented control.
import asyncio, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8077/index.html"
        await pg.goto(base + "?theme=dark", wait_until="load")
        await pg.wait_for_selector(".pin", state="attached", timeout=30000)
        await pg.wait_for_timeout(2000)
        top = await pg.evaluate("""() => ({
          chip: getComputedStyle(document.querySelector('#bestchip')).display,
          legendTop: document.querySelector('#maplegend').getBoundingClientRect().top,
        })""")
        print("top:", top)
        assert top["chip"] == "none", "spot chip still visible on phone"
        assert top["legendTop"] <= 92, "legend not tucked under the capsule"
        await pg.evaluate("document.body.classList.remove('panel-hidden')")
        await pg.wait_for_function("getComputedStyle(document.querySelector('#panel')).transform === 'none'", timeout=6000)
        await pg.wait_for_timeout(200)
        out = await pg.evaluate("""() => {
          const panel = document.querySelector('#panel');
          const r = panel.getBoundingClientRect();
          const tabs = document.querySelector('.tabs');
          const tb = tabs.getBoundingClientRect();
          const act = tabs.querySelector('button.active');
          const ab = act.getBoundingClientRect();
          const tcs = getComputedStyle(tabs), acs = getComputedStyle(act);
          return { pos: getComputedStyle(panel).position, bottom: r.bottom, top: r.top, innerH: innerHeight,
                   tabsH: tb.height, tabsBorder: tcs.borderTopColor, tabsBg: tcs.backgroundColor,
                   actH: ab.height, actBg: acs.backgroundColor, actShadow: acs.boxShadow !== 'none',
                   inset: Math.round(ab.top - tb.top) };
        }""")
        print("panel/tabs:", out)
        assert out["pos"] == "fixed"
        assert abs(out["bottom"] - out["innerH"]) <= 1, "drawer bottom not at the viewport bottom"
        assert out["tabsBorder"] == "rgba(0, 0, 0, 0)", "tabs track still has a visible border"
        assert out["actH"] == 40 and out["inset"] <= 4, "selected segment does not fill the track"
        assert out["actBg"] == "rgba(255, 255, 255, 0.18)" and out["actShadow"]
        await pg.screenshot(path="/tmp/drawer45.png")
        assert not errs, f"page errors: {errs}"
        print("VERIFY45 PASS")
        await b.close()

asyncio.run(main())
