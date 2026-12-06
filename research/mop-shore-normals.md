# MOP shore normals for the 38 mapped breaks

Written 2026-12-06 for the peel-crest build (`research/PEEL_CREST_BRIEF.md`,
Phase 0). Mirrored in `docs/surf.js` as `MOP_NORMALS`, keyed by MOP point label.

## Source

CDIP MOP v1.1 transect definitions,
`https://cdip.ucsd.edu/MOP_v1.1/CA_v1.1_transect_definitions.txt`
(fetched 2026-12-06, HTTP 200, 777,921 B, same file and size as the one
`research/cdip-mop-access.md` used). Column 8 is the shore normal in degrees
true, and column 9 is the shore-type flag (1 natural/planar, 0 coastal structures,
2 complex bathymetry). This is the same quantity THREDDS serves as
`metaShoreNormal`. I spot-checked one point live:
`OC077_nowcast.nc.ascii?metaShoreNormal` returned 215.01, which matches the file.

All 36 distinct points behind the 38 breaks in `server/coast.py` MOP_SPOTS
resolved to a real normal. None carries the 999.99 fill value. **UNVERIFIED
points: none.**

## Convention (pinned by the brief, not re-derived)

- MOP directions (`waveDp`) are **coming-from** directions, pinned by
  `server/engine/tests/test_partition.py::test_cdip_convention_sample`.
- A shore normal is the coming-from direction of a swell that arrives
  straight-on at that break. So delta = wrap-safe |dp − normal|, where 0 is
  straight-on and 90 is running along the beach.
- JS form: `Math.abs(((a - b + 540) % 360) - 180)`. This is the same as
  `angdiff` in `server/engine/partition.py`, and `angdiff(10, 350) == 20`.

## Table

| Break | MOP point | Shore normal (°T) | Type |
|---|---|---|---|
| Seal Beach Pier | OC660 | 225.66 | 2 |
| Bolsa Chica | OC580 | 232.52 | 1 |
| Huntington Cliffs | OC544 | 226.52 | 1 |
| Huntington Pier | OC515 | 220.51 | 1 |
| Huntington Beach Pier | OC515 | 220.51 | 1 |
| Magnolia Street | OC483 | 212.01 | 1 |
| River Jetties | OC463 | 213.54 | 1 |
| 56th Street | OC451 | 213.99 | 1 |
| 54th Street | OC450 | 213.49 | 1 |
| 40th Street | OC441 | 227.99 | 1 |
| 36th Street | OC438 | 230.03 | 1 |
| Blackies / Newport Pier | OC427 | 221.97 | 2 |
| Blackies | OC427 | 221.97 | 2 |
| Newport Pier | OC425 | 192.48 | 1 |
| Newport, low 30s | OC447 | 215.96 | 1 |
| 15th Street | OC419 | 193.02 | 1 |
| The Wedge | OC381 | 196.03 | 2 |
| Corona del Mar | OC376 | 191.99 | 0 |
| Crystal Cove | OC337 | 215.59 | 1 |
| Crescent Bay | OC285 | 196.53 | 1 |
| Rockpile | OC274 | 199.49 | 1 |
| Thalia Street | OC259 | 237.95 | 1 |
| Agate Street | OC249 | 226.50 | 1 |
| Brooks Street | OC218 | 232.46 | 1 |
| Aliso Beach | OC219 | 234.58 | 1 |
| Salt Creek | OC175 | 245.01 | 1 |
| Doheny State Beach | OC113 | 189.94 | 2 |
| Poche Beach | OC077 | 215.01 | 1 |
| 204s | OC045 | 235.97 | 2 |
| San Clemente Pier | OC043 | 235.98 | 1 |
| T-Street | OC039 | 234.04 | 1 |
| San Clemente State Beach | OC019 | 235.99 | 1 |
| San Onofre | D1177 | 216.50 | 1 |
| Cottons | OC008 | 251.01 | 1 |
| Upper Trestles | OC003 | 245.05 | 1 |
| Middles | D1210 | 232.51 | 1 |
| Lower Trestles | D1207 | 209.49 | 1 |
| Church | D1202 | 214.00 | 1 |

## Notes

- **Poche.** The brief cites Poche's normal as 221.5. That's the old OC087 row in
  `research/cdip-mop-access.md`. Commit 4aa78d9 remapped Poche to **OC077**,
  and OC077's normal is **215.01**. The table is keyed by point label, so the
  remap carries its own normal, which is what the brief intends.
- **Doheny (OC113)** is the stacked harbor-mouth point. OC106–OC129 share one
  prediction site, and only the normal rotates. Its normal is what CDIP assigns
  to the OC113 transect, but the wave field is the one outside the harbor
  mouth. The sheet line already says "harbor-mouth proxy", and the angle read
  inherits that caveat.
