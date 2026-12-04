# Waves — SoCal Coast for iOS

Native Swift 6 / SwiftUI iOS evolution of Kevin's [SoCal Coast](https://lincolnbeard.github.io/socal-coast/#9.4/33.72/-117.98), built by **DuganLabs** to pair silky 60/120Hz ocean & wind flow animations with a defensible coastal ground-truth and water-safety moat Surfline cannot replicate.

---

## Why Native Swift + Our 5-Pillar Moat vs. Surfline

Surfline's moat is ~1,300 cameras locked behind \$119.99–\$149.99/yr paywalls. Rather than hanging cameras or shipping generic global WaveWatch III charts, **Waves** compounds local authority where Surfline has structural blind spots:

1. **Per-Break Hydrological Water Safety & 16-Year BeachWatch Profiles**
   - Surfline ships **zero** per-break water-quality warnings, and Heal the Bay's NowCast goes offline October–March (winter rain season — right when SoCal surfers get sick).
   - Grounded in the 5,102-sample BeachWatch backtest (`2010–2026`), every break carries a 3-parameter hydrological profile (**storm exceedance probability**, **median clearance days**, and **dry-weather baseline**) alongside live LA/Ventura/OC ALERT rain gauges (`0.20 in` OC Health threshold) and live `ocbeachinfo.com` postings.
   - **Hard Safety Verdict Cap:** Active storm runoff or county closures automatically cap the break verdict at **`Dirty Water · Hold`** so Waves never calls a break *"Good to go"* over urban runoff.
2. **CoreLocation Beach Geofence Exit → 3-Second Post-Session Ground Truth**
   - Monitors circular `350m` beach geofences around your favorite & primary Orange County breaks (zero GPS tracks or home coordinates ever stored).
   - Exiting a surf session triggers a frictionless 1-tap check-in: **Call Honesty (`Better / Right / Worse`)**, **Actual Lineup Size**, **Crowd Vibe**, and **Water Clarity / Runoff Smell**, plus an opt-in **48-hour anonymous health follow-up** modeled on SCCWRP's Surfer Health Study.
3. **"Forecasts With a Receipt" — Live Buoy vs. Model Scoreboard**
   - Directly parses NDBC directional spectral `.spec` feeds (`46222` San Pedro Channel, `46224` Oceanside Offshore, `46086` San Clemente Basin) to separate groundswell from wind-swell on-device and shows the live **Model Error Delta (`Δ ft`)** right on every spot card.
4. **Morning Glass Window & Civil-Daylight Intelligence**
   - Answers the #1 hyperlocal OC morning question (*"When does the glass window close?"*), restricts best-window highlights strictly to future civil-daylight hours, and pairs NOAA Newport (`9410580`) cosine-interpolated tides with break-specific tide notes across all **35 named Orange County breaks** (Seal Beach Pier → Church / Trestles).
5. **Shareable Coastal Safety Pass (Community Distribution Wedge)**
   - High-DPI `ImageRenderer` **Spot Status & Water-Safety Pass** built for local surf schools, junior guard coaches, Surfrider chapters, and dawn-patrol chats.

---

## Ocean Flow & Wave Front Rendering (`Waves/Rendering/OceanFlowOverlayView.swift`)

- **World-Space Particle Advection (`60–120Hz`):** Swell capsules and wind streamlines maintain geographic `(lon, lat)` histories projected through `MapReader` anchors each frame — eliminating HTML5 screen-space smearing during pinch-zooms and pans.
- **4 Ocean Wash Renderers:** `Smooth` (bilinear swell gradient), `Bands` (5-tier chart iso-bands), `Contours` (smoothed isoline strokes), and `Dots` (dynamic ocean lattice).
- **Refracting Wave Fronts:** Bowed 7-vertex wave-crest arcs marching shoreward at wave-period phase speed and fading near the surf zone.
- **Auto Coastal Rain Drops:** Activates automatically when coastal ALERT gauges detect live rainfall (`15m` or `1h` precipitation).

---

## Project Layout

```text
Waves/
├── Waves.xcodeproj
├── Waves/
│   ├── App/
│   │   ├── WavesApp.swift              # Root scene, sheets & live telemetry bootstrap
│   │   └── WavesTheme.swift            # Liquid Glass modifiers & 6-stop swell color ramp
│   ├── Models/
│   │   ├── SurfSpot.swift              # All 35 OC breaks, aliases, buoys & BeachWatch hydrology
│   │   ├── CoastalModels.swift         # Buoys, tides, runoff, receipts & check-in models
│   │   └── OceanGrid.swift             # 9x6 bilinear vector/scalar field & coastline geometry
│   ├── Services/
│   │   ├── CoastalDataService.swift    # Live NDBC .spec, Open-Meteo, NOAA, NWS, ALERT & OCHCA client
│   │   ├── SurfScoringEngine.swift     # Water-capped scoring, daylight windows & runoff engine
│   │   ├── BeachGeofenceManager.swift  # CoreLocation 350m break geofences & 48h health notifications
│   │   └── CoastStore.swift            # Main @Observable state & 144h forecast playback controller
│   ├── Rendering/
│   │   └── OceanFlowOverlayView.swift  # SwiftUI Canvas + TimelineView fluid & wave-front engine
│   └── Views/
│       ├── CoastMapScreen.swift        # Coastline-framed MapKit HUD, cluster picker & 6-day scrubber
│       ├── SpotDetailSheet.swift       # Verdict card, compass dial, tappable hourly chart & runoff
│       ├── PostSessionCheckInSheet.swift
│       ├── LayersAndMoatDrawer.swift   # Layer toggles, Geofence simulator & live feed status
│       ├── SpotSearchOverlayView.swift # Instant 35-break search + SoCal-bounded MKLocalSearch
│       └── SafetyPassCardView.swift    # Shareable Safety Pass + Verification Receipts Scoreboard
└── WavesTests/
    └── WavesScoringAndHydrologyTests.swift
```

---

## Running in Xcode

1. Open `Waves.xcodeproj` in Xcode 16+.
2. Select an iPhone Simulator or your iPhone (set your Signing Team under **Signing & Capabilities** for physical device install) and press **⌘R**.
3. Open **Controls (`☰`) → Moat Lab → Simulate Exit** to test the beach geofence exit notification and 3-second ground-truth check-in flow immediately.
