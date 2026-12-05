# Strip gap: 18px at rest, and the dock tracks a lever height change.
import asyncio
from playwright.async_api import async_playwright

GAP = """() => {
  const hs = document.querySelector('#homestrip'), sc = document.querySelector('#scrub');
  const a = hs.getBoundingClientRect(), b = sc.getBoundingClientRect();
  return +(b.top - a.bottom).toFixed(2);
}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(proxy={"server": "http://127.0.0.1:8899", "bypass": "127.0.0.1,localhost"},
            args=["--ignore-certificate-errors", "--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = await b.new_context(viewport={"width": 440, "height": 956}, device_scale_factor=2, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15")
        await ctx.add_init_script("() => { sessionStorage.setItem('socal-intro', '1'); }")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8077/index.html?theme=dark", wait_until="load")
        await pg.wait_for_selector("#homestrip .hs-chip", state="attached", timeout=30000)
        await pg.wait_for_timeout(3000)
        g0 = await pg.evaluate(GAP)
        print("rest gap:", g0)
        assert abs(g0 - 18) < 1.5, f"gap is {g0}, expected 18"
        # grow the lever by 24px: the strip must re-dock and keep the gap
        await pg.evaluate("() => { document.querySelector('#scrub').style.paddingTop = '24px'; }")
        await pg.wait_for_timeout(700)
        g1 = await pg.evaluate(GAP)
        print("gap after lever grew 24px:", g1)
        assert abs(g1 - 18) < 1.5, f"gap after growth is {g1}, dock did not track"
        await pg.evaluate("() => { document.querySelector('#scrub').style.paddingTop = ''; }")
        await pg.wait_for_timeout(700)
        g2 = await pg.evaluate(GAP)
        print("gap after lever shrank back:", g2)
        assert abs(g2 - 18) < 1.5
        assert not errs, f"page errors: {errs}"
        print("VERIFY54 PASS")
        await b.close()

asyncio.run(main())
