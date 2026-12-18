> Adopted 2026-12-17: this draft was adopted into `research/scoring-rules.md` (Rules v3 restatement) with decisions D1-D14 accepted as recommended. This file remains the drafting record.

# Proposed scoring rules v3 amendment and restatement

**Status: DRAFT for Kevin's review, drafted 2026-12-17. Not adopted.
Nothing in this file governs until Kevin approves it and it is committed
into `research/scoring-rules.md` with the adoption date set at commit.
Until then, rules v2 (2026-12-05) plus Rule 7 (2026-12-06) govern, and
no v3 number is published.**

Source: `research/swarm-review-1.md` ranked item 1, adopted in principle
by Kevin on 2026-12-17. This draft covers every component of that item.
Governance parameters Kevin must set are marked **DECISION** inline and
collected in section 4 with a recommended default and reasoning. No
governance parameter is silently picked.

---

## 1. Proposed amendment text

*The text in this section is written to be pasted into
`research/scoring-rules.md` as a new dated section, in that file's
register, on adoption.*

### Rules v3 restatement (adoption date set at commit)

Adopted after swarm review 1 (`research/swarm-review-1.md`, ranked
item 1), before the first 30-day publication under any rule. This
section changes the publication, sampling-unit, interval, ranking,
diagnostic, Rule 3, Rule 6, Rule 5 and Rule 7 provisions as stated
below. Rules and provisions not named here are unchanged, including
the check-in kill criteria, the check-in weighting rules, the water
cap, and every honesty label. The scorer implements v3 from the
adoption date; figures computed under v2 are restated under v3
wherever the archive allows it (section 2 of the draft this text was
adopted from).

**No publishable figure is retracted by this restatement, because none
exists.** As of 2026-12-17 the archive holds 15 daily snapshots
(2026-12-03 to 2026-12-17) and the largest cell in `scores.json`
carries 13 days against the 30-day minimum. Every Rule 1, 2, 6 and 7
cell is below its minimum; Rule 5 is not computable. What v3 changes
is what the output contains and how future cells will be computed,
before any cell crosses the floor. The withdrawn v1 Rule 1 lead-0
skill of -1.257 (n = 35) stays withdrawn under the v2 restatement and
does not reappear in any v3 output, table, or scoreboard draft,
except in the restatement note that records its withdrawal.

**1. Suppression: below-minimum metrics are absent, not flagged.**
Below a cell's minimum sample, `scores.json` and every scoreboard
draft contain counts only where counts are publishable (Rules 1, 2
and 6: n and issue days; Rule 7: no count, "not enough reports yet"),
and null for every metric, interval, skill, ratio and diagnostic
value. Derived per-day series that would reveal a below-minimum
metric (for example the Rule 6 SRF per-day claim/truth rows, from
which the ratio track is arithmetic) are suppressed until the cell
they feed is publishable. **DECISION D1** (per-day SRF rows).
Presentational gating is abolished: if a number is in the committed
file, it is published. The `published` flag may remain as a label; it
is no longer the mechanism. `scores.json` gains `generated_at`,
`rules_version`, bootstrap seed and block length on every run.

This clause exists because the v2 output does not meet the v2 text.
The rules have said "counts only" below 30 days since 2026-12-05; the
2026-12-17 `scores.json` nevertheless carries metric values and
intervals in below-minimum cells, marked `published: false`. That
ends at v3 adoption, and the restatement in section 2 records the
exposure honestly rather than describing the flag as suppression.

**2. Day unit: the issue day.** The sampling unit is the issue day:
the local date of the archive file (Rules 1 and 6 hourly sources),
the `forecast_issued` date (Rule 2 and the CDIP MOP source in
Rule 6), or the SRF issuance date (Rule 6 surf-claim cells), that
carried the forecast. `n_days` means distinct issue days contributing
a complete bin (clause 3). Distinct target days are reported as a
secondary count where they differ. Rule text promising "distinct
target days" (v2 Rules 1 and 6, Rule 7's minimum sample) is
superseded by this clause wherever it appears; Rule 7's floor becomes
30 matched records spanning at least 10 distinct issue days and at
least 5 distinct devices. **DECISION D2** (issue day versus target
day).

Rationale, stated once: forecasts issued on the same morning share
one model run, one capture, and overlapping target windows with the
mornings beside them. The archive file is also the unit that can be
missing (three Open-Meteo days of fifteen are absent), so it is the
unit whose absence the sample size must reflect. The v2 scorer
already keys its day blocks by archive date; v3 makes the text match
the computation instead of the reverse.

**3. Complete bins only.** A lead bin for an issue day counts toward
a cell only when (a) the bin window has fully elapsed, (b) truth
coverage extends past the bin end, and (c) at least half the bin's
expected hours are scored per deduplicated series. **DECISION D3**
(the one-half completeness threshold). Partial final bins are
excluded from metrics and from `n_days`. Excluded issue days are
counted and listed by date in the coverage block, so exclusion is
visible rather than silent. The same completeness rule applies to
diagnostic strata and to SRF period cells (a period cell counts an
issue day only when that period's daylight window has fully elapsed
and zone truth exists for it).

**4. Moving-block bootstrap.** Every interval resamples circular
moving blocks of consecutive issue days, 2,000 resamples, seed
recorded with the run. Block length is **DECISION D4**; the draft
recommendation is 4 issue days primary, with block lengths 3 and 5
reported as sensitivity in the scoreboard supplement. The v2
independent-day bootstrap is retired: daily errors are autocorrelated
(overlapping target windows guarantee it at longer leads), and
independent resampling understates interval width. One seed is
recorded per run and used across cells, so cell intervals are
comparable within a run; the seed changes only by dated amendment.

**5. Paired-difference ranking with a minimum important difference.**
Sources are ranked only on paired differences over identical issue
days and identical target hours: a paired moving-block interval for
the MAE difference (or, for face and water claims, the hit-rate,
interval-score or Brier difference named in their rules). A ranking
is stated only when the paired interval excludes 0 **and** the point
estimate exceeds the minimum important difference, delta_min.
**DECISION D5** (delta_min values; draft recommendation: 0.02 m MAE
for Hs claims, 10 percentage points for face band hit rate at no
greater mean width or 5 percent interval-score improvement at the
declared nominal level, Rule 5's existing +0.03 Brier skill bar
unchanged for water). Non-overlap of marginal intervals is retired
as a ranking rule; it wastes the pairing and was the v2 text's
standard. Within each lead-bin family of comparisons, Holm adjustment
applies. **DECISION D6** (family definition). A difference that is
statistically distinguishable but smaller than delta_min is reported
as "distinguishable, below the important-difference floor", never as
a win.

**6. The .spec period index defect, corrected.** The archived NDBC
`.spec` rows are `[time, WVHT, SwH, SwP, WWH, SwD]`
(`server/collect_archive.py`). The v2 scorer's `spec_index` reads
row index 2 as swell period; index 2 is swell height in metres.
Swell period is index 3. Every period-band diagnostic computed under
v2 therefore classified rows by swell height, and in practice every
row landed in "under 8 s". This is a defect correction, not a rule
change: the period bands themselves (under 8 s, 8-12 s, over 12 s)
are unchanged from v2. Affected output: the Rule 1
`by_period_band` diagnostic only. Direction-sector diagnostics read
index 5 (SwD) and are unaffected; no primary metric in any rule uses
the period field. On adoption the index is corrected, covered by a
fixture test that names each column, and period-band diagnostics are
scored within lead bin under the same 30-issue-day minimum per
stratum. Pooled-across-lead diagnostics are retired, because they mix
lead effects into strata. All v2 period-band figures are withdrawn
as miscomputed; none was publishable (clause 1), so nothing public
is retracted.

**7. Frozen terciles.** Observed-Hs tercile thresholds are fixed
numbers per buoy, computed once from NDBC history before adoption
and printed in this section. **DECISION D7** (freeze source; draft
recommendation: NDBC WVHT history 2015-2025 per station, thresholds
inserted at adoption from that computation). Strata never recompute
from the accumulating scored sample. The v2 scorer recomputes tercile
edges from the pooled scored observations on every run, so the
stratum definitions drift as the archive grows, contrary to the v2
text's "these bins are fixed here, in advance". V3 makes the text
true. Until the frozen thresholds are printed here, tercile
diagnostics are not published at any sample size.

**8. Rule 3: one row per break-day, frozen county matcher.** Rule 3
remains agreement, not accuracy, with its v1 caveat unchanged and
stated wherever the numbers appear. What changes is the counting:

- One row per break-day. Where a break appears in both the core-spot
  snapshot and the library outlooks (as five core breaks do, under
  name variants), the library row supersedes the core duplicate. No
  break-day is counted twice, and no break-day can be both flagged
  and not flagged.
- One flag definition for every row: runoff state dirty or raining,
  or outlook level high or elevated where an outlook exists. Unknown
  runoff with no outlook is "unknown", a separate reported category,
  never "not flagged". **DECISION D8** (unknown category and
  same-day versus next-day posting).
- The county matcher is a versioned key table printed in this
  section and frozen. The scorer no longer imports the live
  production matcher, whose keys can change without a rules version.
  Every archived county posting either matches its intended break
  under the frozen table or is listed explicitly as no-break;
  unmatched posting text is logged, never silently dropped. The
  motivating misses, measured in swarm review 1: a Seal Beach
  posting (14th Street, posted 2026-12-09, in the archived text
  Dec 10-16) never matched its break, and a Broadway Creek /
  Laguna Main Beach advisory (posted 2026-12-15) maps to no break.
  A frozen table that still misses either is a failed implementation
  of this clause, not a data problem.
- Same-day posting is the primary comparison; next-day posting is a
  separately reported sensitivity, because county postings lag.
  Core and library strata are reported separately before any pooled
  2x2. Time-to-flag is reported beside the counts. Never accuracy.

**9. SRF period cells.** The Rule 6 surf-claim scoring is unchanged
in substance (zone level only; ratio track, discrimination and
change skill; "units differ: surf height vs significant height" on
every figure; never fitted into a transfer function; no coverage
rate against Hs truth) and changes in cell structure:

- Period 1 ("TODAY") and period 2 (the next named day) are separate
  cells, each with its own 30-issue-day minimum. Later periods, if
  archived, are recorded and not scored until a dated amendment
  names them.
- Each issued claim is scored once per issue-target pair. The v2
  scorer's collapse to the latest claim per target date is retired;
  it hid period overlap across issue days and made period 2
  unscoreable as its own cell.
- Sets parsing covers both "with sets to S feet" and "feet, sets to
  S feet", fixture-tested against archived text. S remains recorded,
  not scored.
- T1 zone truth is the mean of the two buoy daylight means (equal
  buoy weight), not a pool of both buoys' rows. T3 zone truth remains
  the median across the five MOP points, min-max beside it.
- A period whose daylight window had begun before issue is not a
  forecast and is excluded, as in v2; the exclusion is counted in
  coverage, not silent.

**10. Climatology skill against offshore truth is retired.** The
climatology baseline is the CDIP MOP hindcast median at a nearshore
10 m point. Scoring its skill against offshore buoy truth (T1, deep
water tens of kilometres away) compares a nearshore quantity to an
offshore one; the resulting skill measures location mismatch, not
forecast quality. From adoption: climatology is scored only against
truth at the same MOP point (Rule 2 model-as-truth, and Rule 6 T3,
and T2 where the point matches). Skill versus climatology against
T1 is retired in Rules 1 and 6, and existing v2 climatology-skill
figures against T1 are withdrawn on restatement; none was
publishable. Persistence remains the offshore baseline. A
buoy-location climatology built from NDBC history at the buoy itself
may be added later by dated amendment with frozen construction; v3
does not add one, and no placeholder figure is published in its
place. **DECISION D9** (retire outright versus commission the
buoy-location climatology now).

**11. Named-model identity and null integrity.** A source is its
series, not its label:

- Identical series are one source. Where two named sources serve
  identical values on the same grid (measured in December 2026:
  Open-Meteo best match and MFWAM are the same series in this
  archive), they are reported as one source, labeled with the model
  best match resolved to on each day, and the duplicate leaves every
  ranking table. Identity is checked per archive day by series hash,
  not assumed from names.
- An all-null source is "no data", never zero error and never a
  ranked cell. Measured case: ECMWF WAM (`ecmwf_wam01`) is all-null
  on all 11 model days archived through 2026-12-17. Such a source is
  labeled all-null in coverage, absent from ranked tables, and
  returns only after it serves non-null values for a declared run of
  consecutive archive days. **DECISION D10** (return run length;
  draft recommendation: 7 consecutive days non-null at at least 4 of
  5 spots, matching the collector-repair pass test in swarm review 1
  item 2).
- A source named in the rules but not archived (GFS Wave and NWPS
  today) is listed as not archived, with no cell. Naming a source in
  this file does not create its data.
- Driver-specific Rule 2 series start at the first driver-recorded
  day. Pre-driver days are excluded from driver cells, not pooled
  into them under a "mixed drivers" label. The pooled Rule 2 cell
  keeps its driver provenance note.

**12. Rule 5 packet freeze, incorporated by reference.** Rule 5's
bar is unchanged: pooled Brier skill versus the calibrated flat
72-hour rule at least +0.03 with the storm-bootstrap interval's
lower bound above 0; miss rate at least 10 points under the rule's;
skill versus persistence above 0; and until samples exist, no water
accuracy claim is made anywhere. What v3 adds is the freeze
requirement: the scoring packet defined in
`research/RULE5_PACKET_BRIEF.md` (private probability mirror with
hash commitment, public level-to-probability fallback derived only
from historical out-of-fold predictions, storm definition, join
keys, county-forced-day handling, miss denominator, multi-winter
decision rule with alpha spending) must be frozen, dated and
committed before the first 2026-27 BeachWatch results are joined to
the archive. The join refuses to run against an undated or
post-dated packet. The v1 wording "the archived level stands as the
prediction" is superseded prospectively: from the packet's freeze
date the archived risk r is the prediction, archived privately with
public hash commitments; archive days before the mirror exists are
scored only through the packet's frozen level-to-probability
fallback. Threshold policy is not changed by this clause and stays
parked to its own checkpoint. Water copy is unchanged: no figure,
label or note under this rule asserts that water is clean, safe, or
an all-clear.

**13. Rule 7 archive discipline.** Rule 7's forecast quantity, truth,
metrics, floors, calibration separation, privacy rules and labeling
are unchanged. V3 incorporates the archive discipline that makes the
rule computable, per `research/FACE_ARCHIVE_BRIEF.md` as built:

- The face forecast is archived as issued: exact per-break hourly
  ranges [F_lo, F_hi], set height (recorded, not scored), issue
  time, engine version and code hash, leads 0-72 h, in a private
  exact archive. A daily public SHA-256 hash-chained commitment
  (`data/face-archive/commitments.jsonl`) proves each day existed as
  issued. A delayed coarsened cluster archive is the only public
  range data. Public exact per-break ranges are not published,
  because they would invert to fitted per-break factors; public
  reproducibility of exact values is explicitly not claimed, and
  Rule 7 results are labeled "scored from hash-committed private
  archive; metrics at cluster level".
- Genesis is the 2026-12-17 evening capture, live from that date,
  daily thereafter aligned to the verification collector. A failed
  capture is a labeled hole in both archive and commitments; the
  chain continues past it. Holes are permanent once committed.
- Matching and reconstruction follow Rule 7 as written (same break,
  forecast hour equal to the record's hour on its date, daylight
  only, edit window, weighting rules). A Rule 7 cell must
  reconstruct from the private archive alone, nothing recomputed;
  recomputing a past range with current code is not the forecast
  that was issued and is never scored as one.
- Engine versions are separate sources, never pooled, in the archive
  as in scoring. A parameter change is a new source whether or not
  it ships.
- Sub-floor cells show "not enough reports yet" without the count,
  in `scores.json` as everywhere else (clause 1). No per-break or
  per-day check-in count appears in any output.

**14. Champion/challenger alpha spending.** Descriptive scores
publish on the 30-day floor cadence; that is not a decision.
Promotion and adoption decisions (a challenger engine, model or
source replacing a champion, or a claim that one source beats
another) spend from a declared error budget:

- One champion/challenger family at a time. Every candidate is
  entered in a registry (version, code hash, start date) before its
  first scored day. Selecting the best of k candidates on a period
  and testing it on the same period is forbidden; selection and
  confirmation periods are disjoint. Stopped candidates stay in the
  registry with their outcome; nothing is silently dropped.
- Decision looks occur at declared information points only.
  **DECISION D11** (total budget, spending function and look
  schedule; draft recommendation: two-sided family alpha 0.05,
  Lan-DeMets O'Brien-Fleming spending, looks at 30, 60, 90 and 180
  scored issue days for Hs claims, with matched-record and storm
  equivalents pre-declared per rule for face and water claims;
  cumulative alpha spent approximately 0.0000 / 0.0007 / 0.0056 /
  0.0500, exact boundaries computed by the scorer from the spending
  function and recorded with the run).
- Promotion requires all of: the paired-difference statistic
  (clause 5) crosses the look boundary; the point estimate exceeds
  delta_min; width and coverage guardrails named in the relevant
  rule are not violated; and no regime cell (frozen tercile, sector,
  lead) degrades beyond a pre-declared tolerance.
- Futility: a candidate stops at a look if conditional power for
  delta_min at the final look falls below 20 percent.
  **DECISION D12** (futility threshold).
- Peeks between looks for safety or regression are allowed and
  logged; any adoption-relevant look off schedule spends alpha as if
  it were the next scheduled look. Recycling one champion's scored
  days across many challengers is capped. **DECISION D13** (cap;
  draft recommendation: at most 2 families per quarter against the
  same champion period).
- Shadow scoring against MOP nowcast is a divergence monitor labeled
  model-as-truth wherever it appears, never a promotion gate and
  never in a ranking table with observed-truth cells. Promotion is
  against observed truth or samples only: T1/T2 for Hs claims,
  Rule 7 reported size for face claims, Rule 5 samples for water.

---

## 2. Restatement

**What is restated.** Every count the v2 scorer produced from the
2026-12-03 to 2026-12-17 archive, under v3 definitions, once the
scorer implements v3. Until that implementation exists, the counts
below are the v2 counts renamed to their v3 meaning, and are labeled
provisional where a v3 clause can still move them.

**Counts that carry over unchanged:**

- Archive: 15 daily snapshots, 2026-12-03 to 2026-12-17.
- Coverage: Open-Meteo section absent on 3 of 15 days (Dec 3, 5, 17;
  HTTP 429); CDIP forecast hours awaiting their nowcast day: 1,140
  at the 2026-12-17 run.
- Largest cell: 13 days (the Rule 6 SRF summary: 15 days claimed,
  13 with truth). No Rule 1, 2, 6 or 7 cell meets its minimum. Rule 5
  absent from `scores.json`, not computable, no water accuracy claim
  made.
- Rule 7: face archive live from the 2026-12-17 genesis capture;
  matched records below floor, shown without a count.

**Counts that change meaning or value under v3:**

- Every `n_days` is renamed from "distinct target days" (v2 text) to
  distinct issue days (clause 2). The v2 scorer already counted
  archive dates, so the numbers do not change; the label stops
  misdescribing them. Complete-bin exclusion (clause 3) can only
  reduce these counts; the exact v3 counts exist only after
  implementation and are not estimated here.
- Rule 3 counts (v2: flagged and posted 10, flagged not posted 44,
  not flagged posted 0, neither 405, over 459 counted break-days) do
  not carry over. They double-count the five core breaks on library
  days under two flag definitions, and the matcher behind them is
  the unfrozen production matcher with measured misses. Under v3
  they are recomputed one row per break-day under the frozen table,
  with an unknown category; the v2 figures are withdrawn as
  uninterpretable, not restated as approximations.
- Rule 4's capped/uncapped split carries over as counts of spot-days
  with the label corrected if D8/D14 so decide (see section 5,
  conflict F6); no v2 Rule 4 figure was gated by a minimum, and none
  is retracted, but the split's definition must match the cap the
  user saw before the table is read as calibration.
- Diagnostics: direction-sector strata carry over as counts;
  period-band strata are withdrawn as miscomputed (clause 6);
  tercile strata are withdrawn until frozen thresholds are printed
  (clause 7), because their edges moved with the sample.

**Output changes versus v2, exhaustively:**

1. Below-minimum metric, interval, skill, ratio and diagnostic
   values become null; counts remain where publishable (clause 1).
2. `n_days` means issue days; distinct target days appear as a
   secondary count (clause 2). Complete-bin exclusions are listed by
   date in coverage (clause 3).
3. Intervals come from moving-block resampling; block length, seed,
   `generated_at` and `rules_version` are recorded (clauses 1, 4).
4. Ranking statements come from paired differences against delta_min
   with Holm adjustment; marginal-interval non-overlap statements
   disappear (clause 5).
5. Period-band diagnostics use swell period, within lead bin;
   pooled-across-lead diagnostics disappear (clause 6).
6. Tercile diagnostics use frozen printed thresholds or do not
   appear (clause 7).
7. Rule 3 is one row per break-day under a frozen printed matcher,
   with unknown category, strata separated, time-to-flag reported
   (clause 8).
8. SRF output is period 1 and period 2 cells, one row per
   issue-target pair, both sets phrasings parsed, T1 as mean of buoy
   means (clause 9).
9. Climatology cells and skill versus climatology disappear from
   T1 (offshore) tables; they remain where truth is at the MOP point
   (clause 10).
10. Identical named sources merge into one labeled source; all-null
    and not-archived sources appear in coverage with those labels
    and in no ranked table; driver cells exclude pre-driver days
    (clause 11).
11. Rule 5 remains absent from output until the packet is frozen and
    samples are joined under it; then it appears only as the packet
    defines (clause 12).
12. Rule 7 output appears only above floor, at cluster level,
    labeled as scored from the hash-committed private archive
    (clause 13).
13. Promotion decisions, when any exist, report the look, the alpha
    spent and the boundary crossed (clause 14).

**Exposure restatement.** Between the first v2 `scores.json` and v3
adoption, below-minimum metric values were present in a committed
file marked `published: false`. They were never publishable under
the rules then in force and are not cited anywhere as results; v3
records that the gating was presentational, removes the values, and
does not describe the episode as suppression. No publishable figure
is retracted by this restatement, because no cell had reached its
minimum. The withdrawn v1 figure (minus 1.257) stays withdrawn and
does not reappear.

---

## 3. Implementation checklist

Headline pass test (swarm review 1, item 1): **the scorer implements
v3, prior counts are restated, and no below-minimum metric is present
in the output.** Each item below maps a clause to its scorer change,
its own pass test, and a rough effort. Efforts are for the scorer and
its tests only; collector changes (swarm item 2) are out of scope.

| # | Clause | Scorer change | Pass test | Effort |
|---|--------|---------------|-----------|--------|
| 1 | Suppression | `cell()` and `skill()` return counts with null metrics below minimum; SRF summary and per-day rows gated the same way; scoreboard draft prints counts only; add `generated_at`, seed, block length | Grep-level test over generated `scores.json`: zero non-null metric/interval/skill/ratio values in any below-minimum cell; fixture archive with a 29-day and a 30-day cell | Small |
| 2 | Day unit | Rename day keys to issue day throughout; add distinct-target-days secondary count; Rule 7 floor wording in code comments | Fixture where issue and target dates differ across a month boundary; counts match hand computation | Small |
| 3 | Complete bins | Bin completeness check (elapsed window, truth past bin end, scored-hours fraction per deduplicated series); exclusions listed by date in coverage | Fixture with a truncated final bin and a truth gap; excluded days listed, `n_days` reduced exactly as hand-computed | Small-medium |
| 4 | Moving-block bootstrap | Replace independent day resampling in `_boot_ci` and skill intervals with circular moving blocks; sensitivity block lengths in supplement output | Seeded fixture reproduces recorded intervals bit-for-bit; autocorrelated synthetic series yields wider intervals than independent resampling | Small-medium |
| 5 | Paired ranking | Paired-difference computation over identical issue days/hours per source pair; delta_min gate; Holm within family; ranking statements generated only through this path | Fixture pair with known paired difference; identical-series pair reports difference 0 and no ranking; below-delta difference reported as below floor | Medium |
| 6 | Period index | `spec_index` reads index 3 as SwP; diagnostics within lead bin; pooled diagnostics removed | Fixture `.spec` row with distinct WVHT/SwH/SwP/WWH values lands in the hand-computed period band; column-naming test fails if indices shift | Small |
| 7 | Frozen terciles | Threshold constants per buoy printed in rules and code; sample-derived edges deleted | Changing the scored sample does not move a fixed observation's stratum; thresholds in code match rules text exactly | Small (plus threshold computation at adoption) |
| 8 | Rule 3 dedupe + matcher | One row per break-day, library supersedes core; single flag definition; unknown category; frozen key table in code matching rules text; unmatched-text log; strata separated; time-to-flag | Archived Seal Beach and Broadway Creek postings match their breaks or list as no-break with reason; zero silent misses over the 15-day archive; no break-day counted twice | Medium |
| 9 | SRF period cells | Period 1/2 cells; one row per issue-target pair; both sets phrasings; T1 mean of buoy means; exclusion counting | Fixture SRF texts incl. "feet, sets to 6 feet" parse correctly; same target from two issues yields two rows in the right period cells | Small-medium |
| 10 | Climatology retirement | Remove climatology cell and skill from T1 tables (Rules 1, 6); keep at MOP-point truth | Generated output contains no climatology figure against T1; Rule 2 climatology unchanged | Small |
| 11 | Named-model integrity | Per-day series hashing and alias merge with resolved-model label; all-null and not-archived coverage labels; return-run gate; driver cells exclude pre-driver days | December archive fixture: best match and MFWAM merge to one source; ECMWF WAM labeled all-null, absent from ranked tables; GFS/NWPS labeled not archived | Medium |
| 12 | Rule 5 packet | No scorer change until packet freezes; then join + Brier/miss/persistence computation exactly as packet defines; join refuses undated packet | Packet pass tests in `research/RULE5_PACKET_BRIEF.md`, incl. synthetic-label end-to-end run | Half day-medium (packet itself) |
| 13 | Rule 7 archive discipline | Scorer reads private exact archive; reconstruction path; sub-floor no-count output; cluster metrics only above floor | Past cell reconstructs from private archive alone; tampered day file breaks hash verification; sub-floor cell shows no count anywhere in output | Small-medium (archive already live) |
| 14 | Alpha spending | Candidate registry file; look schedule and Lan-DeMets boundaries computed and recorded; promotion gate checks boundary + delta_min + guardrails | Boundary values at the four looks match published O'Brien-Fleming spending values within tolerance; off-schedule look spends as next look in fixture | Medium |

Sequencing note: item 1 (suppression) first, because the exposure is
live in the committed file. Items 6, 7 and 10 are small and remove
known-wrong output. Items 5, 8, 11 and 14 are the medium core. The
whole checklist is the swarm's "medium" effort; data needed is the
existing archive plus the tercile threshold computation.

---

## 4. Decisions for Kevin

Each decision: the parameter, the recommended default, and why.
Defaults are recommendations only; the draft text marks every one
inline so nothing is adopted by silence.

**D1. Suppressed per-day SRF rows.** Recommendation: suppress the
per-day claim/truth rows in `scores.json` until the SRF cell is
publishable. The rows make the ratio track arithmetic for any reader,
which is the below-minimum metric clause 1 exists to remove. The
underlying archive files already contain the SRF text and buoy rows;
suppression governs the score output, not the archive. Cost: the
scoreboard loses a convenient per-day table until day 30, which is
the point of the floor.

**D2. Day unit: issue day.** Recommendation: issue day. It is the
unit that shares a model run and a capture, the unit that goes
missing when collection fails, and the unit the scorer already
counts. Target day would spread one morning's forecast across six
"days" of sample it did not independently earn. The cost is slower
apparent progress: `n_days` grows by one per morning, not per target
date, which is the honest rate.

**D3. Complete-bin threshold: one half.** Recommendation: a bin
counts when at least half its expected hours are scored per
deduplicated series, with the window elapsed and truth past bin end.
Stricter (for example 90 percent) would discard bins to ordinary
buoy gaps and delay every cell; looser lets a bin carried by a few
hours pose as a day of evidence. One half is the swarm seat's
proposal and matches the SRF zone-truth rule already in the scorer
(at least 6 of 11 daylight hours). Excluded days are listed either
way, so the threshold's effect stays visible.

**D4. Block length: 4 issue days.** Recommendation: 4 primary, 3 and
5 as reported sensitivity. Daily MAE autocorrelation in the December
archive is material at short lead and high at long lead (overlapping
target windows), so independent resampling understates width; blocks
of 3-5 days are the standard honest range at this sample size. Four
sits mid-range without pretending the December data can identify the
length precisely. Sensitivity reporting keeps the choice from hiding
inside a single interval.

**D5. Minimum important differences.** Recommendation: 0.02 m MAE
for Hs claims; 10 percentage points band hit rate at no greater mean
width, or 5 percent interval-score improvement at the declared
nominal level, for face claims; Rule 5's +0.03 Brier skill bar
unchanged. Reasoning: paired power math on the December archive puts
the detectable MAE gap between similar models at roughly 0.01-0.02 m
at 30 days, so 0.02 m is about the smallest gap that is both
detectable in reasonable time and worth a user's attention (about
0.07 ft). A 10-point hit-rate gap needs roughly 200 pooled matched
records to detect, which states the volume requirement honestly
instead of promising a verdict at the 30-record floor.

**D6. Holm family definition.** Recommendation: family = all source
pairs compared within one lead bin and truth tier at one look.
That is the set of claims a reader sees together and could
cherry-pick from. Wider families (all bins, all tiers) would punish
unrelated comparisons; narrower (per pair) would not correct the
selection the ranking table invites.

**D7. Tercile freeze source.** Recommendation: per-buoy thresholds
from NDBC WVHT history 2015-2025, computed once, printed in the
rules at adoption. A decade of the same instrument at the same
station is the population the strata claim to describe. Freezing
from the accumulating archive would bake December's swell regime into
permanent strata; freezing from MOP hindcast would mix the
nearshore/offshore location mismatch clause 10 removes. The
threshold values are inserted at adoption from that computation, not
estimated in this draft.

**D8. Rule 3 unknown category and posting lag.** Recommendation:
unknown is its own reported category, never folded into not flagged;
same-day posting primary, next-day as labeled sensitivity. Folding
unknown into not flagged manufactured agreement on days we had no
call (Dec 13 in the current archive). Same-day primary keeps the
comparison the product actually makes each morning; the sensitivity
acknowledges county lag without letting it redefine the primary
table after the fact.

**D9. Climatology: retire versus replace.** Recommendation: retire
climatology skill against offshore truth now; do not commission a
buoy-location climatology in v3. Persistence is the offshore
baseline that answers the user's question (better than assuming
tomorrow looks like now), and a second baseline built in haste
reopens the location and construction questions clause 10 closes. A
buoy-history climatology can arrive later by dated amendment with
frozen construction if a decision ever needs it.

**D10. All-null source return run: 7 days.** Recommendation: a
source labeled all-null returns to ranked tables after 7 consecutive
archive days non-null at at least 4 of 5 spots. This matches the
collector-repair pass test already in swarm review 1 item 2, so the
collector fix and the scoring return are the same gate. Shorter
invites a flickering source in and out of tables; longer delays a
genuinely repaired source past usefulness.

**D11. Alpha budget and look schedule.** Recommendation: two-sided
family alpha 0.05, Lan-DeMets O'Brien-Fleming spending, looks at 30,
60, 90 and 180 scored issue days (matched-record and storm
equivalents pre-declared per rule for face and water). O'Brien-
Fleming spends almost nothing early, which matches the reality that
30-day verdicts should require overwhelming evidence, and reserves
the budget for the 180-day look where power exists. The schedule
also caps total peeking: four looks, declared now, instead of a
verdict whenever a chart looks good.

**D12. Futility threshold: 20 percent conditional power.**
Recommendation: stop a candidate at a look if conditional power for
delta_min at the final look falls below 20 percent, and report the
stop in the registry. Below that, continued scoring spends alpha
and attention on a candidate that will not clear the bar, and silent
continuation is how registries fill with zombies. The stop is
reported, not hidden, so futility cannot become a quiet kill switch
for inconvenient challengers.

**D13. Challenger family cap: 2 per quarter.** Recommendation: at
most 2 champion/challenger families per quarter against the same
champion period. Without a cap, recycling the same scored days
across many challengers manufactures a winner by selection even with
per-family alpha control. Two per quarter keeps the pipeline moving
at the speed the data can actually judge.

**D14. Rule 4 cap-state definition.** Recommendation: redefine the
split to the cap the user actually saw (dirty or raining anywhere;
outlook high anywhere; outlook elevated at outlet breaks only), and
restate the December counts under it. The scorer's current split
flags elevated everywhere, which is broader than the product's cap,
so the table does not describe the verdicts users received. This is
flagged here rather than folded silently into clause 8 because swarm
item 1 did not name Rule 4; adopting the fix is Kevin's call, and
declining it leaves a known label mismatch on the record.

---

## 5. Factual conflicts flagged, not resolved silently

**F1. Below-minimum cell count.** The tasking for this draft stated
20 cells carry metrics with `published: false`. The committed
2026-12-17 `scores.json` contains 249 nodes with `published: false`,
of which 152 carry metric values (MAE/bias/RMSE/correlation/scatter)
and the remainder carry skill values or the SRF summary. The swarm
report itself gives no count. This draft uses the measured 249/152
and treats "20" as superseded; if 20 counted something narrower
(for example pooled headline cells), the suppression clause is
unaffected, but the exposure restatement should use the measured
numbers.

**F2. Face archive status.** `research/FACE_ARCHIVE_BRIEF.md` still
says "brief for build, not yet built", and swarm review 1 says Rule 7
has no archived face forecast. Both were true when written; the
archive went live 2026-12-17 with that evening as genesis. Clause 13
is written to the live state. The brief's status line should be
updated at adoption so the record does not contradict itself.

**F3. Day-unit text versus computation.** V2 text promises distinct
target days; the v2 scorer keys day blocks by archive (issue) date
in Rules 1, 2 and 6. Clause 2 resolves this in favor of the
computation, but until adoption the published text and the code
disagree, and any v2 `n_days` quoted before adoption should be
described as issue days.

**F4. Tercile and period diagnostics versus v2 text.** V2 says
diagnostic bins are "fixed here, in advance". Tercile edges are in
fact recomputed from the scored sample each run, and period bands
are computed from swell height, not period (clause 6). Both
diagnostics as currently output contradict the governing text;
clauses 6 and 7 fix computation to match intent, and section 2
withdraws the affected strata.

**F5. Named sources named versus archived.** Rule 6 names ECMWF WAM,
GFS Wave, MFWAM, best match and NWPS. In the December archive ECMWF
WAM is all-null, GFS Wave and NWPS are not archived, and best match
is identical to MFWAM. Clause 11 governs labels and ranking
eligibility; it does not fix collection, which is swarm item 2 and
remains separately necessary before any named-model ranking exists.

**F6. Rule 4 cap definition.** The scorer's capped split (elevated
anywhere) is broader than the product cap (elevated at outlet breaks
only, per Kevin's 2026-12-03 decision). Swarm item 1 does not name
Rule 4. Surfaced as decision D14 rather than silently corrected or
silently kept.

**F7. Rule 5 prediction object.** V1/v2 text says the archived level
stands as the prediction; the outlook spec and the packet brief
treat risk r as the prediction object, and the archive stores level
only. Clause 12 supersedes prospectively via the packet freeze; days
before the mirror exists are scoreable only through the frozen
fallback, which does not exist until the packet is built. Until
then Rule 5 remains not computable and no interim figure is
published.

---

*End of draft. Adoption path: Kevin sets D1-D14, tercile thresholds
are computed and inserted, the amendment text (section 1) is
committed into `research/scoring-rules.md` with the adoption date,
and the scorer is brought into compliance per section 3, suppression
first. Nothing in this draft edits the rules file, the scorer, or
`scores.json`.*
