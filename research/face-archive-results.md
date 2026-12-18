# Face archive build results (2026-12-17)

Build against research/FACE_ARCHIVE_BRIEF.md. Local only: nothing
pushed, no cron changed, no endpoint widened, collector untouched.
Label on all output, unchanged: "model estimate of face height
(CDIP MOP model input, uncalibrated)".

## What was built

- `server/face_archive.py`: capture, verify, publish-coarsened,
  plus Rule 7 cell reconstruction. Standalone beside
  collect_archive.py rather than a collector section, so the
  private exact archive can never ride into data/archive/ by
  construction. Nothing in server/api/ imports it.
- `server/test_face_archive.py`: 5 unit tests, temp dirs, no
  network, no contact with the real archive.
- `server/engine/*.py`: restored byte-identical from remote main
  (the local clone predated the engine merge). Not new code; the
  capture imports engine.partition/transform/mop/tide/net.
- Private exact archive: `~/workspace/socal-coast-private/face-archive/2026-12-17.jsonl`
  (genesis capture, below).
- Public commitments (working tree only, unpushed):
  `data/face-archive/commitments.jsonl`, one genesis row.
- Coarsened archive: implemented, delay-gated; nothing published
  yet (see design choices).

## Design choices (brief's open points, settled as recommended)

- **Cadence: daily**, aligned with the verification collector
  (06:12 PT). Rule 7 lead bins 0-24/24-48/48-72 h are all covered
  by one daily issue. Hourly capture remains a later option; it
  would multiply failure surface before volume justifies it.
- **Coverage: all 38 MOP-mapped breaks** (36 distinct MOP points;
  duplicate names sharing a point each get rows, because check-ins
  match by break name). Break-to-point mapping imported from
  coast.MOP_SPOTS, the single source; its hash rides in each header
  separately from the code hash.
- **Storage: JSONL**, header row then one row per break-hour,
  Rule 7 field names (F_lo, F_hi, face_set_ft, lead_h, issue time,
  engine_version, code_sha256 in the header).
- **Hash chain**: commitment row {date, archive_sha256,
  prev_commitment_sha256, engine_version, status}; genesis prev
  null; prev is the SHA-256 of the previous commitment line's
  bytes, so the chain verifies from the public file alone.
- **Engine source identity**: `face-engine-v1-mop-forecast`. CDIP
  MOP forecast aggregate spectra (socal_alongshore_forecast.nc,
  3-hourly steps, 28 bands) through engine.partition +
  engine.transform, MOP-only (wind-sea blend parked), C_spot 1.2
  published prior (not fitted), R_spot 1.0, tide = CO-OPS 9410580
  predicted eta only. Input file date_created and history are
  recorded in each header.
- **Hourly rows from 3-hourly steps**: F_lo/F_hi/face_set linearly
  interpolated between adjacent native steps, flagged
  interpolated=true; native rows flagged false. Rule 7 matches by
  local hour, so native-only rows would orphan two thirds of
  check-ins. Interpolation is part of this engine version's
  identity. A target hour bracketed by a hole step is a labeled
  hole, never interpolated across.
- **Clusters** (Rule 7 names them; assignment by geography):
  north OC beach breaks = Seal Beach Pier through River Jetties
  (7 breaks); Newport = 56th Street through Corona del Mar (11);
  Laguna = Crystal Cove through Salt Creek (8); south OC = Doheny
  through Church (12).
- **Coarsening**: cluster median over distinct MOP points (duplicate
  names do not double-weight), rounded to 1 ft, published only
  after a 30-day delay. Stated here before first publication, per
  the brief.

## Input path finding

Leads 0-72 h for all 38 breaks are producible from real daily
inputs today. The MOP forecast aggregate file carries spectra at
every site; sliced per point (26 steps) it fetches in about 11 s
total for 36 points at 8 threads. Partition QC passed on all 80
steps at the four points probed (OC660, OC427, OC113, D1207).
Known input quirks, recorded not hidden: the forecast file's run
start predates its date_created by about 3 days (2026-12-15 start,
created 2026-12-18T03:24Z for today's capture), so lead is measured
from our capture issue time, the conservative reading of Rule 7;
steps before issue are used only as interpolation brackets. The
MOP forecast-under-nowcast scale gap (swarm item 5) is inside these
inputs; no correction is fitted, per that item.

## Today's capture (2026-12-17)

Real capture succeeded: issued 2026-12-18T06:43:44Z (22:43 PT
Dec 17, an evening build-time capture, not the 06:12 slot),
2,736 rows (38 breaks x 72 hourly targets), 2,736 ok, 0 holes.
F_lo across the window: 0.84 to 6.0 ft, median 3.83 ft.
Genesis commitment archive_sha256
486207929b335aaf68ca4d74e8c508255d990e6380b31900a76fff6599c44cde,
prev null, status ok. Chain verifies.

Disclosure: the first capture attempt tonight wrote a labeled hole
(IndexError in the new slice code). That unpublished genesis hole
and its commitment were deleted and the capture re-run after the
fix, before anything left this machine. Once commitments are
pushed, that move is off the table forever; holes stay. Also, a
post-capture fix to the reconstruction band-distance math changed
face_archive.py, so today's header code_sha256 (7a0028e3...)
differs from the current file hash (8f25f848...). Capture-path
output is unchanged; future captures carry the new hash under the
same engine_version.

## Pass tests

1. **Rule 7 cell reconstruction: pass.** Unit test on synthetic
   archive, plus evidence run on today's real archive with
   synthetic check-ins (band 1 at 09:00 and 15:00 local at four
   breaks): all four clusters and all three lead bins matched from
   the private archive alone. Example cells (0-24 h): Newport
   matched 2, hit rate 1.0, mean width 0.37 ft; south OC matched
   2, hit rate 0.0, mean band distance 2.0, mean width 1.30 ft.
   Synthetic truth, real archive; daylight/edit exclusions remain
   the scorer's.
2. **Hash chain + tamper: pass.** Unit test: two-day chain
   verifies; appending a forged line to day 1's private file makes
   verification fail naming that date. Real genesis chain verifies
   via `python3 face_archive.py verify`.
3. **Failure hole: pass.** Unit test: simulated failure writes a
   labeled hole header (reason recorded) and a status=hole genesis
   commitment; a following ok day chains past it and verifies.
   Tonight's real IndexError hole (deleted pre-publication, above)
   exercised the same path against live inputs.
4. **Inversion: pass at declared resolution.** Coarsened today's
   capture in memory (nothing published; delay gate correctly
   published []). Best per-break recovery from the cluster median
   alone: residual on F_lo over 2,592 point-hours, median 0.34 ft,
   p90 1.04 ft, 32.5% of point-hours off by more than 0.5 ft,
   10.7% by more than 1 ft, max 3.16 ft. Per-break ranges are not
   recoverable to better than the 1 ft coarsening resolution, and
   a fitted per-break factor would be constrained only through the
   cluster median of its cluster-mates. Caveat: today C_spot is a
   public prior, so exact values are reproducible from public
   inputs regardless; the coarsening protects future fitted
   factors, which is the brief's stated purpose.
5. **No fitted values public: pass.** Grep of created public files
   shows only "C_spot = 1.2 published prior (not fitted)". Programmatic
   check: 789 numeric leaf values from the private runtime outlook
   parameters, zero appear in face_archive.py,
   test_face_archive.py, or commitments.jsonl. Commitments carry
   digests only.

Append-only guard also tested: re-capturing a committed date is
refused.

## Going live daily requires (Kevin's separate approvals)

1. **Cron wiring**: extend the existing daily archive job
   (06:12:59 PT) with one step after the collector:
   `cd ~/workspace/socal-coast/server && python3 face_archive.py capture`
   then `python3 face_archive.py publish-coarsened`, reporting only
   on hole status, same silence rule as the collector. Not done;
   no cron was modified by this build. Note the collector runs
   from the repo root and this script from server/ (engine package
   imports); the job body must cd accordingly.
2. **First public commitments push**: push
   data/face-archive/commitments.jsonl plus server/face_archive.py,
   server/test_face_archive.py, and this note, so the genesis hash
   is public and the append-only rule binds. From that push on,
   holes are permanent record.
3. **Coarsened publication** starts automatically 30 days after
   the first capture once publish-coarsened runs daily; its files
   join the same push path as commitments.
4. Decide whether the Dec 17 evening genesis capture stands as
   day one (it is a real as-issued capture, off-slot) or the
   series formally starts at the first 06:12 capture. Either is
   honest if stated; the archive itself records issue times.
