# Taste review of the Waaves phone screens, 2026-12-24

Run with the `design-taste-frontend` skill, at 390x844, light and dark, on a local copy of the app fed by the Dec 24 archive snapshot. The rain case used made-up gauge totals. The map was a plain stand-in coastline, not real tiles. Identity, tokens, scoring and the cold-open camera were left alone.

## Changed (surf.js v119, glass v92, shell v101)

1. **Water leads the card when water is the reason.** The reason used to be small gray text, with the water block below the wave model. It is now the first thing under the spot name. Answers the jury's Designer: "Skip it" could mean dirty water or big waves.
2. **Spot rows say why.** "Skip it · dirty water" instead of "Skip it · 2.5 ft".
3. **No more false "Best".** The sheet used to say "Best: Blackies · Skip it", and named a winner when all five tied. It now says "Skip it at all 5 spots" or "Good to go at all 5 spots", and "Best" only when one spot is ahead and worth going to.
4. **Bug: wrong water reason.** Since the Dec 19 copy pass, a county posting or dirty water showed as "Rain runoff" on the home strip, and a posting as "dirty water" in the day header. The checks were lowercase and the copy was not.
5. **The headline lost its box.** It is the sheet's title now, clear of the close button.
6. **Map credit moved out from under the home strip**; the scale bar is hidden on phones, where a tilted map makes it wrong.

## Found, not changed: your call

- **The first screen is mostly empty water.** The set camera shows one spot pin at 390 px. It looks good and does not answer "where".
- **Three heights in one card**: 2.5 ft (buoy), 1 ft (model), 0.8 ft (combined model). The last two are the same number rounded differently.
- **The wave model takes about a third of the sheet**, with waves drawn 100 times taller, above the actions.
- **A dry day shows only "69° water".** CLAUDE.md asks for "No runoff flag" with the gauge total and the 0.20 in threshold. The Dec 19 copy pass removed it, so one of the two is out of date.
- **"Until Sun 12 AM"** means Saturday at midnight and is easy to misread by a day.
