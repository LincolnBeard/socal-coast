# Waves

Live surf and water conditions for the Orange County to Los Angeles coast.

Renamed from SoCal Coast on Dec 4, 2026. The repository, the site URL, and the API host keep the socal-coast name; only the product's display name changed.

**Status: v1.** Live at https://lincolnbeard.github.io/socal-coast/ . The map, rain field, gauges, flood layers and time slider are working upstream features. v1 adds the Liquid Glass UI pass and a working Surf mode (see below).

## Based on LA Rain

Waves is a fork / adaptation of [LA Rain](https://github.com/pachterlab/larain) by Lior Pachter / Pachter Lab, used under the BSD 2-Clause License. The original license is kept in `LICENSE`, and the upstream README is preserved in `UPSTREAM_README.md`. All upstream data credits apply: NOAA MRMS, National Weather Service, LA County Public Works, USGS, NOAA NWPS, CHP, NIFC, FEMA, RainViewer, Iowa Environmental Mesonet, OpenStreetMap / OpenFreeMap.

Not for life-safety decisions. Always follow official NWS warnings.

## What changed in v0

- Name and title: SoCal Coast
- Default map view: centered on the OC coast (Costa Mesa / Newport, 33.72, -117.98) instead of central LA
- Coastal landmarks added: Newport Pier / Blackies, Huntington Pier, Crystal Cove, San Clemente Pier, Costa Mesa
- Sources tab now credits both this repo and upstream

## What is in v1

- Liquid Glass UI, following Apple's rule and this project's design rule: glass only in the functional layer (brand capsule, Rain / Surf / Flood mode capsule, panel tab pill, time bar). Content surfaces (panel, tiles, spot cards) are matte and near-opaque. Tint only on the selected segment. No glass on glass.
- Mode capsule: Rain, Surf and Flood each apply a layer preset, so the map shows one job at a time instead of every layer at once. Falling raindrops are off in every preset.
- Surf mode: ranked spot cards for Blackies / Newport Pier, Newport low 30s, Huntington Pier, Crystal Cove and San Clemente Pier. Each card shows offshore swell (Open-Meteo Marine), live wind, next tide (NOAA, Newport station), and a conditions call per spot.
- Rain to surf link, first version: when the nearest rain gauge to a spot shows 0.25 in or more in 72 hours, the card carries a runoff watch with the gauge totals and the standard 72 hour ocean advisory note.

## Phase 1: our own brain (in progress)

Done:

- **Runoff engine** (`docs/surf.js`, mirrored in `server/coast_server.py`): per-spot water status with a countdown. Dirty when the wettest of the three nearest gauges recorded 0.25 in or more; the 72 hour clock runs from the rain end, bounded by the gauge window totals. Clears late, never early, on purpose.
- **NWS Surf Zone Forecast** in the Surf tab: rip current risk, surf height, water temperature, advisories for Orange County, parsed live from SRFSGX.
- **Honest scoring**: spot scores now use total wave height (swell plus wind waves), and every card labels its swell source.
- **Our data server** (`server/`): from-scratch aggregator for NDBC buoy swell (46222 / 46224 / 46086), tides, wind, gauges, and the runoff engine. Tested locally; deployment is the remaining step. When it is live, set `window.SOCAL_API` in `docs/config.js` and buoy readings replace model swell on the cards.

## Roadmap

1. Deploy `server/coast_server.py` on a US host; point the frontend at it
2. CDIP (Scripps) wave data alongside NDBC
3. OC Health beach status in the runoff line
4. Own rain data path, replacing the temporary use of the upstream API in `docs/config.js`

## Run locally

```sh
./run.sh            # first run creates .venv and installs numpy + pygrib
open http://localhost:8787
```

The frontend in `docs/` can also be served by GitHub Pages. In that setup `docs/config.js` currently points at the upstream data server (api.larain.info) for the v0 prototype.

## License

BSD 2-Clause, see `LICENSE`. Data belongs to its respective providers.
