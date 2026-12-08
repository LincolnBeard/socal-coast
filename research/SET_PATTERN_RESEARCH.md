# Set pattern from buoy and MOP spectra: research note

Written 2026-12-07. Question from Kevin (2026-12-07): how hard would a "set time" based on buoy data be? This note covers the pattern version of that question. The countdown version ("next set in N minutes") is rejected on information grounds, not effort: a wave group's phase does not survive propagation from an offshore buoy to the break, and the public buoy feed is 10-minute averages, so no timer we could show would be measuring anything. What remains is the descriptive version: a typical set pattern (groups of a few waves, roughly every N minutes) derived from the spectrum.

## Method

- Source: CDIP MOP per-site nowcast spectra (OC427, Blackies) fetched from THREDDS with the engine's own access code (server/engine/mop.py, site_series). 20 frequency bands, 0.04 to 0.40 Hz. Correction to an earlier claim in chat: spectra are NOT in the daily verification archive (its cdip_mop section stores bulk parameters only). They are fetchable on demand, which is how this analysis ran. Scripts are kept in the private staging area (research/set-pattern/).
- Descriptors per hour, from the omnidirectional energy spectrum E(f):
  - QC: Hs reconstructed as 4√m0 against the file's bulk waveHs.
  - Longuet-Higgins bandwidth ν = sqrt(m0·m2/m1² − 1). Small ν means a narrow, groupy spectrum; a clean groundswell sits near 0.1, a broad mixed sea at 0.3 and up.
  - Group interval estimate T_g = 1/Δf_hp, where Δf_hp is the half-power width of the spectrum around its peak (the beat-period argument: components Δf apart produce envelope maxima every 1/Δf). Waves per group ≈ T_g / Tp.
- Samples: four hand-picked hours across Dec 4 to 7 (wind event, two mixed days, tonight's regime), then a full scan of every hour from Nov 10 to Dec 8, 2026 (676 hours) at OC427.

## Results

QC is exact: 4√m0 reproduces bulk waveHs to three decimals at every sampled hour (1.108, 0.611, 0.449, 0.469 m). The spectral pipeline is sound; what follows is about interpretation, not data quality.

Picked hours (OC427):

| Hour (UTC) | Hs (m) | Tp (s) | ν | Δf_hp (Hz) | T_g | Waves/group |
|---|---|---|---|---|---|---|
| Dec 4, 17:00 (wind event) | 1.11 | 7.1 | 0.312 | 0.040 | 0.4 min | 3 |
| Dec 5, 21:00 | 0.61 | 6.2 | 0.337 | 0.060 | 0.3 min | 3 |
| Dec 6, 21:00 | 0.45 | 6.2 | 0.376 | 0.060 | 0.3 min | 3 |
| Dec 7, 01:00 | 0.47 | 7.1 | 0.380 | 0.060 | 0.3 min | 2 |

Month scan (676 hours, Nov 10 to Dec 8): ν minimum 0.292, median 0.376, maximum 0.523. **Zero hours below ν = 0.20.** The longest peak period anywhere in the window is 9.1 s. The estimator's output barely moves: T_g between 0.2 and 0.4 min in every regime sampled.

## Interpretation

The total spectrum at the 10 m MOP point is broad in every hour of the sampled month, so a set interval computed from its width carries almost no information: it answers "about 20 seconds" in a wind event and in a calm alike. Two candidate causes, not separated by this pass:

1. Regime: the bight in late fall genuinely mixes local sea over any swell at the nearshore point, so there is rarely an organized group structure to describe. (The 15 s swell the app showed on Dec 6 was the offshore buoy's swell partition; at OC427 that energy is a minor part of the total spectrum.)
2. Product resolution: 20 bands with MOP's spectral smoothing may impose a floor near ν ≈ 0.29 regardless of the incoming sea. The minimum repeating at different heights and periods is consistent with a floor.

The separating test, not run here: compute the same descriptors from a CDIP station's measured spectrum (finer resolution) on a day with a known clean groundswell and compare floors.

## The one remaining variant

Groupiness computed on the dominant swell partition only, instead of the total spectrum. The engine already partitions MOP spectra (server/engine/partition.py), and a single narrow swell partition can be groupy while the total is broad. A shippable form would be gated: show a set-pattern read only when one swell partition is both dominant and narrow, and show nothing otherwise. Costs and gaps:

- Engine work: moderate. Partition descriptors per hour for the core points, plus the gating rule, all offline first.
- Serving: a new /api/mop field, which is a Lockdown decision for Kevin, same as the held 9410660 offset.
- Validation: still no ground truth for sets at any break. The read would ship as a labeled model estimate, and unlike Rule 7 there is no check-in question that could ever calibrate it (a set-pattern check-in is not in the spec and would be a new ask).

## Recommendation

Do not build the interval number from total spectra; this data source cannot support it at our breaks in the sampled month, and a constant "20 seconds" dressed as data would be worse than nothing. Park the feature. Revisit only if a partition-first pass shows the gated case (dominant, narrow swell partition) occurring often enough to matter, and treat the buoy-spectrum floor test as the first step of that pass. No API change is requested by this note.
