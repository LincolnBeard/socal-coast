# SoCal Coast

Live rain, floods and (soon) surf for the Orange County to Los Angeles coast.

**Status: v0 prototype.** This is a rebranded starting point, published so the design and surf work can happen in the open. The map, rain field, gauges, flood layers and time slider are working upstream features. Surf is on the roadmap below, not live yet.

## Based on LA Rain

SoCal Coast is a fork / adaptation of [LA Rain](https://github.com/pachterlab/larain) by Lior Pachter / Pachter Lab, used under the BSD 2-Clause License. The original license is kept in `LICENSE`, and the upstream README is preserved in `UPSTREAM_README.md`. All upstream data credits apply: NOAA MRMS, National Weather Service, LA County Public Works, USGS, NOAA NWPS, CHP, NIFC, FEMA, RainViewer, Iowa Environmental Mesonet, OpenStreetMap / OpenFreeMap.

Not for life-safety decisions. Always follow official NWS warnings.

## What changed in v0

- Name and title: SoCal Coast
- Default map view: centered on the OC coast (Costa Mesa / Newport, 33.72, -117.98) instead of central LA
- Coastal landmarks added: Newport Pier / Blackies, Huntington Pier, Crystal Cove, San Clemente Pier, Costa Mesa
- Sources tab now credits both this repo and upstream

## Roadmap

1. Cleaner UI: three modes (Rain / Surf / Flood), fewer default layers, spot cards instead of only map pins, mobile bottom sheet instead of a side panel
2. Surf mode: CDIP (Scripps) wave data, NOAA buoys and tides, NWS Surf Zone Forecast (surf height, rip current risk), forecast swell via Open-Meteo Marine
3. Rain to surf link: rain totals by watershed turned into a runoff / water quality clock per spot (72 hour advisory), plus OC Health beach status
4. Personal go / no-go filter for a beginner longboarder: swell size, period, wind and tide scored per spot
5. Own data server: `server.py` on a US host, replacing the temporary use of the upstream API in `docs/config.js`

## Run locally

```sh
./run.sh            # first run creates .venv and installs numpy + pygrib
open http://localhost:8787
```

The frontend in `docs/` can also be served by GitHub Pages. In that setup `docs/config.js` currently points at the upstream data server (api.larain.info) for the v0 prototype.

## License

BSD 2-Clause, see `LICENSE`. Data belongs to its respective providers.
