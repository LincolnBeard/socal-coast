# Batch A archive infra (swarm review 1 items 5, 8-12)

Approved by Kevin 2026-12-18. Collector v7. No scoring-rule change,
no live cap/verdict/outlook behavior change, no correction fitted
or published anywhere in this batch. Calendar-bound gates stay
calendar-bound; this file states what would pass them and what
exists today.

## Item 5: MOP scale-gap discriminating archive

The collector archives, per issue and per core point: the WW3
forecast, the ECMWF forecast (`ecmwf_fc`), derived spectral
partitions for both plus the settled nowcast day, and driver
attributes per product (`product_drivers`: initialization file,
driver, global attrs including history and date_created). Raw
spectra are hashed (`raw_spectral_sha256`), not stored; partition
rows carry band range and energy-weighted
`waveModelBinInputCoverage`, so the partial-sea question stays
answerable.

Outcome tree, declared 2026-12-18 before the first ecmwf_fc
archive day (archived in every cdip_mop section and in
`server/archive_health.py` SCALE_GAP_TREE):

- ecmwf_fc median ratio to nowcast in [0.90, 1.10] while the WW3
  forecast keeps the gap: WW3 driver scaling.
- ecmwf_fc median ratio within 0.10 of the WW3 ratio, both below
  0.90: common offshore-input construction.
- Neither: mixed/heterogeneous; stratify by point, period,
  sector, sea fraction before any conclusion.
- Under 100 matched triples or under 3 issue days:
  inconclusive, no outcome declared.

`archive_health.mop_scale_gap_diagnostic(days)` computes matched
triples (forecast and ecmwf_fc rows at/after their own issue
times, nowcast Hs at least 0.2 m) with those strata. Ratios are
diagnostic only. No correction is fitted, and no correction
factor is computed or published. A shadow challenger, if any, is
private and scored against observed nearshore truth, never
against MOP nowcast.

## Item 8: county matcher ledger

Single source: `server/county_ledger.py`, matcher version
`county-matcher-v3-2026-12-17`, the frozen table printed in
scoring-rules.md v3 clause 8. The scorer imports it; changing a
key is a new matcher version plus a rules amendment.

Every parsed posting entry gets a ledger row with disposition
matched (all breaks whose key appears; a San Mateo Creek entry
matches all five Trestles-zone breaks), explicit no-break, or
unmatched with the text logged. The collector archives the day's
rows in `ochca.ledger` and the full section text (the old
1500-character cap was a silent-miss risk), with heading and
truncation diagnostics.

Pass: zero silent misses on archived days, and zero over 30
future archive days from 2026-12-19. The audit
(`county_ledger.silent_miss_audit`) counts parsed-vs-ledger rows,
truncation suspects, heading misses, and county-section holes.
Time-to-flag is reported beside the Rule 3 counts. Never accuracy:
county postings are a lagging, partial label.

## Item 9: provenance and health assertions

Per break-day, archived in `ours.library_outlooks.breaks[].
provenance`: storm size, storm age, gauge id, ledger-vs-live
storm source (`live_gauge` / `storm_ledger` / `none`),
county-posted flag, model version hash (SHA-256 of the exact
parameter-table bytes loaded; no fitted value), partial flag,
runoff state. The day carries explicit `outlook_status` (`ok`,
`partial_coverage`, `empty_no_params`,
`empty_no_breaks_computed`, or `error:...`) and provenance
diagnostics (params loaded, expected/computed breaks, gauge and
county feed health). The risk r is never archived here.

`archive_health.provenance_assertions(day)` checks outlook status
explicit, library outlooks non-empty, per-break provenance
complete, model hash present, county fresh, gauges fresh, and
primary completeness. The collector runs it on the assembled day,
archives it in `health`, prints it for the cron report, and
alarms when two consecutive days fail. The 2026-12-13 replay
(empty library outlooks, status ok) fails, fixture-tested.

## Item 10: collector salvage with as-issued integrity

Primary window: scheduled 06:12 PT slot, start tolerance 30
minutes, completion deadline start plus 60 minutes. Every section
records per-part capture times (section start/complete plus an
HTTP attempt log) and an arm label. A section completing after
the deadline, or a run starting outside the slot, is a late
capture: its payload lands in `late_arm`, the primary slot
records a labeled error, and no scorer can read it as the
as-issued capture. A late rerun never overwrites an existing
primary file; it becomes a salvage capture.

Retries: jittered backoff, Retry-After honored (a wait that would
cross the primary deadline is refused, so a 20-hour Retry-After
becomes a labeled hole, not a hung cron). Open-Meteo keeps its
paced ladder, now jittered and deadline-bounded.

`collect_archive.py <date> --late-salvage` captures only the
primary file's failed sections into `<date>.late.json`, labeled
late, and never touches the primary file. Late captures are
reported beside the completeness rate, never in the numerator:
Dec 3/5/17-style holes stay holes however good a salvage file is.

Pass: at least 97% primary section completeness over 30
primary-eligible days (`archive_health.primary_completeness`).
Until 30 such days exist the status is calendar-bound with counts
shown. Cron wiring for a later salvage slot is an operator step;
the mechanism is in the collector.

## Item 11: NWPS spectral partitions at both truth buoys

SGX point spectra at 46224 (00/12Z cycles) and LOX at 46222
(00/06/12/18Z), verified served on NOMADS 2026-12-18. Files post
about 7.7 h after cycle time, so a cycle is eligible 8 h after
its hour; the collector archives the newest eligible cycle,
falling back to older eligible cycles labeled with the cycle
actually archived. Derived partitions plus the raw file SHA-256;
raw spectra are never archived (NOMADS holds them about five
days).

Pass: 14 cycles with derived Hs within 2% of the spectrum
integral, then a 30-day paired comparison against incumbent
sources under the scoring rules. No beat-or-match, stays
verification-only: the scorer names NWPS in coverage as
`archived_verification_only` and gives it no ranked cell.
`archive_health.nwps_cycle_ledger(days)` counts cycles and says
what remains calendar-bound.

## Item 12: CDIP derived spectral partitions

Daily derived partitions for the settled nowcast day, the WW3
forecast, and ecmwf_fc at the five core points, from
waveEnergyDensity plus first moments plus bin coverage. Band
edges are archived from the product's `waveFrequencyBounds`
metadata, once per product at section level
(`band_metadata_by_product`); a point whose table differed would
keep a labeled override. No partition is dropped, so archived
partitions quadrature-sum to the spectrum integral.

Pass: derived Hs reproduces waveHs within 2% per product on a
sampled month. Hindcast backfill is a standalone CLI, never cron
work:

    python3 server/spectral_partitions.py hindcast-backfill \
        --start 2025-03-01 --end 2025-03-31 --out <dir>

Month chunks, one OPeNDAP request per point-month, derived rows
only, resumable by skipping existing files, written to
`<dir>/cdip_hindcast_partitions/<label>/<YYYY-MM>.json`. Full
range is 2000-01 to 2025-03, 303 months per point; run bounded
batches and check `max_rel_err_vs_wave_hs` per file as it lands.
Where backfilled files live long-term is an operator decision;
the daily archive does not carry them.

## Size note

A v7 day file is about 1.2 MB raw (about 100 KB gzipped), up from
about 0.44 MB (33 KB gzipped) at v5/v6, mostly derived partition
rows. Rows are compact legend arrays for this reason.
