# Swarm review 1: data, models, verification, systems, originality

Date: 2026-12-17 (archive through 2026-12-17). Local review, not yet filed
by decision. Method: six research seats, an adversary pass, revised seats,
a second adversary pass, and two bounded Round 3 experiments (MOP scale-gap
diagnostic; BeachWatch sample-level feasibility). Every empirical claim
below is grounded in the archive, code, or a cited source, or marked theory.
No fitted parameter values appear in this document. Check-in reporting
follows the privacy floors: aggregate state only, no per-break or per-day
counts, and sub-floor cells show no count.

## Headline state

- Archive: 15 daily snapshots, 2026-12-03 to 2026-12-17. Sections ours,
  nws_srf, ndbc, ochca complete; openmeteo missing 3 of 15 days (Dec 3, 5,
  17, HTTP 429); coops from Dec 6; usgs from the Dec 7 file; cdip_mop
  pending Dec 3. Dec 13 archived an empty library outlook list with status
  ok (silent absence, now a named failure shape).
- Scorer re-run 2026-12-17 under rules v2 (2026-12-05): no Rule 1, 2, or 6
  cell is publishable; maximum n_days is 13 against the 30-day minimum.
  Counts only is the honest scoreboard state. Rule 5 is absent from
  scores.json; the rules text stands: not computable yet, and until samples
  exist no water accuracy claim is made anywhere. Rule 7 has no archived
  face forecast and not enough reports yet.
- Named-model archive is partly fictional: ECMWF WAM (ecmwf_wam01) is
  all-null on all 11 model days; Open-Meteo best-match and MFWAM series are
  identical. Two of three named sources are one source and no source.
- scores.json at HEAD already contains below-minimum metric cells with
  published:false. Gating is presentational. Suppression plus a dated
  restatement is required before any scoreboard surface.
- MOP forecast and nowcast live on different scales: forecast below
  nowcast in essentially every matched hour, full gap in lookback rows,
  flat in lead. Round 3 diagnostic: not definition/depth, not time
  misalignment, not nowcast inflation (nowcast about +6% vs the one
  nearshore buoy; gap about 32%). It is a forecast-product construction /
  driver-boundary gap, heterogeneous by point, period, sector, and sea
  fraction, consistent with partial local-sea energy in the forecast.
  No correction is identifiable from this archive; none was fitted.
- Water outlook: fitted per break, live as a one-way cap. Held-out
  historical skill is promising with an interval touching zero. Rule 5's
  bar is a multi-winter test (likely 4 to 6 winters for the miss-rate
  guardrail), and BeachWatch Orange County publication lag is at least
  57 days, so current-winter scoring waits for a batch.
- Systems: CDN cache headers are already live (HIT observed, brotli grid
  about 56.5 KB wire, session about 59.3 KB). CDN requests bind first at
  roughly 6,700 sessions/day on Hobby, before bandwidth or CPU. The
  collector runs on the agent VM, not Vercel egress; its 429s are not own
  quota. As-issued completeness must be defined so late salvage can never
  count as primary.

## Ranked list

Each item: pass test that can fail, data needed, rough effort.

1. **Adopt scoring rules v3 before first 30-day publication.** Dated version
   plus restatement: suppress below-minimum metrics in scores.json, define
   day unit, complete bins only, moving-block bootstrap, paired-difference
   ranking with a minimum important difference, fix the .spec period index
   (scorer currently reads swell height as period), freeze terciles, Rule 3
   one row per break-day with a frozen county matcher, SRF period cells,
   retire climatology skill against offshore truth (location mismatch),
   named-model identity/null integrity, Rule 5 packet freeze, Rule 7
   archive discipline, champion/challenger alpha spending.
   Pass: scorer implements v3, prior counts restated, no below-minimum
   metric present in output. Data: existing archive. Effort: medium.
2. **Collector v6 source repair.** Replace ecmwf_wam01 with ecmwf_wam025
   (height served, partitions null), add GFS Wave (ncep_gfswave025,
   verified served), archive secondary swell period/direction (served,
   currently dropped), archive MOP ecmwf_fc beside the WW3 forecast,
   archive response headers/status per section, label best-match identity.
   Pass: 7 straight days non-null ECMWF025, GFS, and secondary fields at
   at least 4 of 5 spots, else the source leaves Rule 6. Data: collector
   only. Effort: small. Note Open-Meteo free API is non-commercial;
   monetization remains a parked Kevin decision.
3. **Archive face forecast as issued, privately, with hash commitment.**
   Hourly range, set height, engine version and code hash, per break,
   leads 0-72 h. Exact archive private; daily public SHA-256 hash-chained
   commitment; delayed coarsened cluster archive; above-floor cluster
   metrics only. Public exact per-break ranges would invert to fitted
   per-break factors, so public reproducibility is explicitly not claimed.
   Any widening of /api/spots is a separate Kevin decision, not assumed.
   Pass: a past Rule 7 cell reconstructs from the private archive alone,
   nothing recomputed. Effort: small-medium. Every day without it is lost
   Rule 7 sample.
4. **Freeze the Rule 5 packet before any live label is joined.** Private
   probability mirror with hash commitment (archive stores level, not r;
   Brier needs a probability), public level-to-probability fallback derived
   only from historical out-of-fold predictions, storm definition, join
   keys, county-forced-day handling, miss denominator, multi-winter
   decision rule with alpha spending. Pass: packet dated before the first
   2026-27 BeachWatch join; scorer runs end to end on synthetic labels.
   Effort: half day to medium. Highest-value water task.
5. **MOP scale-gap discriminating archive.** Archive ecmwf_fc, forecast
   spectra/partitions, and driver attrs per issue. Pass/fail declared in
   advance: ecmwf_fc near nowcast scale implies WW3 driver scaling;
   ecmwf_fc with the same gap implies common offshore-input construction.
   No correction fitted for publication during the diagnostic. A shadow
   challenger, if any, is private, prospectively scored against observed
   nearshore truth, never against MOP nowcast, with point/period/sector
   strata and a storm stratum observed, not extrapolated.
   Effort: small (collector) plus a season of pairs.
6. **Statistic-identity face model in shadow.** Estimand is the predictive
   distribution of reported most-sets face height, not Hs and not set max.
   Architecture: input harmonization only as a shadow challenger (item 5);
   partitions as diagnostics and uncertainty inputs, never quadrature-summed
   breaker heights; shoreward distribution pushforward with narrowing by
   mechanism, bounded by published surf-zone distribution results; tide
   through depth only, with datum-consistent water level (the archived
   observed-minus-predicted offset is a real evolving regional residual,
   not a datum mix, and absolute residual is not a generic covariate);
   bar depth scenario-only until bathymetry or a passed fit; reported-
   statistic layer fitted only on pre-cutoff check-in bands under Rule 7.
   Scoring pre-registered: ranked probability score only from an explicit
   band-probability distribution, Winkler interval score at one declared
   nominal level, coverage, and width jointly. A hard width cap that
   contradicts nominal coverage on larger days is a display choice, scored
   separately, never a promotion gate.
   Pass gates: simulation-based calibration recovers the statistic layer;
   out-of-sample RPS beats constant-band and persistence baselines with
   interval excluding zero; coverage inside its binomial interval.
   Fail: uncalibrated label stays. Effort: days to build shadow; seasons
   to judge. Kevin decisions: nominal coverage level, headline statistic
   label, sharpness display cap.
7. **Water next-generation model as challenger, data-feasible with traps.**
   Sample-level BeachWatch fields exist (133,256 OC Enterococcus rows,
   2010-2026): concentration, qualifier, method, lab, station history.
   Lethal trap: a 2024-25 lab-specific greater-than-or-equal reporting
   regime and a 2026 lab/method turnover must be era-stratified, or the
   tail is biased by reporting convention confounded with station.
   Architecture: interval-censored log-concentration hierarchical model,
   storm-pulse superposition, sampling-intensity weighting with
   routine-only and unweighted sensitivities, censoring-aware decay,
   discharge branch only for gauged systems with placebo/permutation
   controls, antecedent catalog effect killed (one daily-rain shot under a
   hard kill bar at most). Validation: nested leave-one-water-year-out
   with full pipeline refit inside folds; live winters are a prospective
   test of a historically-fit frozen model, labeled as such.
   Pass: nested logloss improvement at least 0.005/sample with paired
   interval excluding zero, calibration slope in [0.7, 1.4] in both
   classes, headline sign stable across sampling sensitivities.
   Effort: extract small, fit plus nested validation medium-large.
8. **County matching audit and posting-event ledger.** Measured holes:
   a Seal Beach posting never matched its break; a Broadway Creek advisory
   maps to no break. Replace Rule 3 agreement tables (uninterpretable as
   built: double-counted core breaks, two flag definitions, boilerplate
   matching, truncation) with a versioned key table, unmatched-text
   logging, and time-to-flag reporting. Never accuracy.
   Pass: every archived posting matches its intended break or is explicitly
   listed no-break; zero silent misses on archived plus 30 future days.
   Effort: hours to 2 days.
9. **Archive provenance and health assertions.** Per break-day: storm
   size/age, gauge id, ledger-vs-live source, county-posted flag, model
   version hash, explicit outlook_status so empty days are labeled holes.
   Deep health: outlook breaks non-empty, county fresh, gauges fresh,
   yesterday's archive present with primary completeness. Alarm on two
   consecutive failures; Dec 13 replay must fail.
   Pass: Dec 13-style gap and window sliding diagnosable from the archive
   alone. Effort: small to half day. Server-side only; no API widening
   assumed.
10. **Collector salvage with as-issued integrity.** Per-part capture times,
    Retry-After, jittered backoff inside a primary window; late captures
    in a separate labeled arm, never merged, never in the completeness
    numerator. Pass: at least 97% primary completeness over 30 days with
    the late arm reported separately; Dec 3/5/17 replay cannot count as
    complete via late files. Effort: 1 day.
11. **NWPS spectral partitions at both truth buoys.** Verified served:
    SGX point spectra at 46224 and LOX at 46222. Archive derived
    partitions plus hashes, not raw spectra. Pass: 14 cycles, derived Hs
    within 2% of spectrum integral, then 30-day paired comparison against
    incumbent sources; no beat or match, stays verification-only.
    Effort: medium.
12. **CDIP MOP derived spectral partitions.** Measured cost: energy plus
    direction plus first moments about 21.7 KB/day/point; derived summaries
    are bulk-sized. Hindcast backfill plus daily. Pass: derived Hs
    reproduces waveHs within 2% per product on a sampled month.
    Effort: medium. Band edges must be archived from product metadata.
13. **Swift architecture: server-canonical verdicts, optional personal
    layer.** No third runoff engine. Offline water state older than a
    declared age renders unknown, never a green verdict from stale data.
    On-device personal calibration, if ever, is labeled personal, never
    overrides the water cap, never uploaded without separate consent.
    Anonymous push is account-lite (token plus spot list is identifying):
    privacy label, token lifecycle, transition-only hysteresis, cooldowns.
    Pass: airplane-mode stale test; flap simulation yields exactly one
    push; opt-out deletion verified. Effort: native build dependency.
    Kevin decision: canonical only, or canonical plus parked personal layer.
14. **Demand test before moat claims.** No primary demand evidence exists;
    persona results are synthetic. Recruit 12 OC surfers who surfed or
    considered surfing within seven days after rain; pre-register success
    thresholds for choice and unprompted return at a second rain event.
    Below threshold, water-first remains a design posture, not a market
    claim. Effort: recruiting, not code.

## Originality claims that survived the adversary

Narrowly, and only these:

1. Pre-registered scoring rules with a withdrawn figure restated. The
   discipline is real and documented. Incumbent absence claims remain
   unverified; no only/first/transparent claim survives.
2. Water-first veto as product posture: outlook/county cap overriding the
   surf score, copy never asserting clean, safe, or all-clear. Posture and
   honesty stance, not a moat and not an accuracy claim. Other OC water
   products exist; incumbent absence is false.
3. The statistic-identity question: what statistic the face number claims
   versus what most-sets asks. The question is the right center of
   gravity; no answer is yet validated.
4. Archive-as-issued discipline and its catches: level-not-r, driver
   provenance, silent-empty detection, as-issued completeness.
5. Composition discipline, if implemented: explicit estimand,
   hash-committed archives, private fitted factors with delayed coarsened
   reveal, paired promotion gates with alpha spending, refusal to score
   invented distributions. A credibility system and a well-specified
   promise, not evidence and not a feature moat.

## Ideas killed and why

- Statistic-corrected face range [0.59, 1.0] x Hb: biased low for
  most-sets, width games band-overlap hit rate, selection by climatology
  band or SRF overlap is fitting to an SRF proxy under Rules 6/7.
- Tide offset as physical anomaly input in Round 1 form; datum-mix
  explanation also killed in Round 2. Residual is real and evolving;
  absolute residual needs a predeclared reference, and physical depth
  needs datum-consistent water level. Different variables, split by use.
- Layer A MOP correction as a shipped or published factor: operand, target,
  and form ambiguous; December small-Hs support; heterogeneity manufactures
  point-ranking errors. Private shadow challenger only, after item 5.
- Historical discharge backtest as held-out validation, and Prado Dam as
  negative control: same fit data without nested refit is in-sample;
  Prado measures dam operations and season. Discharge survives only as a
  nested-CV branch for gauged systems with valid controls. Gauges cover
  2 of 7 outlet systems; no imputed discharge for the rest.
- Antecedent first-flush / catalog wetness: controlled cuts flat or
  negative. One daily-rain shot under a hard kill bar at most.
- Decay medians as headlines: interval and right censoring; bracket or
  censoring-aware estimator, else not identified within the window.
- Rule 3 agreement as accuracy: uninterpretable as built; posting-event
  ledger instead. County postings lag, persist into dry weather, and had
  measured matching holes.
- One-winter Rule 5 verdict: power math and the 18-year interval say
  multi-winter. Promising a three-winter decision is also optimistic.
- Hierarchical per-break calibration as a current fit: matched records are
  below floor; prior-driven. Gated design only. Device effects killed
  (privacy and identifiability). Pooling can mask per-break bias.
- Ranked probability score from an interval, and coverage claims for a
  statistic range: invented distributions. RPS only from an explicit
  predictive distribution frozen as part of the source version.
- Public exact face archive: inverts to fitted factors. Hash-committed
  private archive instead, labeled honestly, not publicly reproducible.
- Shadow promotion against MOP nowcast: model-as-truth divergence monitor
  only. Promotion against observed truth or samples.
- Set-pattern interval and dominant-partition gate: firing rate 0.6-3% of
  December hours; no validating truth archived. Parked, with new evidence.
- Wind-sea blend: parked. MOP sea-band input structure means the premise
  needs per-point re-verification before any unparking.
- Directional gain as model input or validation: same-model stability,
  endogenous direction conditioning, empty sector. Prior or explanation
  only, never multiplied into MOP output.
- Spread/groupiness as product claims: may measure model spreading
  functions; no shape or set truth. Parked with named validating truths.
- Reported-size truth as near-term asset, break fingerprint, analog days
  as accuracy, embed as moat, open archive under one license, charter as
  moat, uncertainty width from check-ins, persona demand, free as moat,
  ownership percentage as originality. Everything visible is copyable;
  defensible value is accumulated time under pre-registered rules.
- Bandwidth-binds-first and collector-shares-Vercel-egress systems claims:
  compression and live cache checks killed both. CDN requests bind first;
  collector 429 cause remains unresolved shared-egress or reputation,
  to be instrumented, not guessed.

## Parked decisions, unchanged

Outlook threshold policy (Jan 3, 2027 checkpoint; the swarm quantified the
exchange rate and measurement needs, it did not relitigate policy),
wind-sea blend, set-pattern variant, Phase 3 login, monetization.
CDN headers: recommendation is verify-only, already live; any redeploy
must include the outlook parameters file and verify outlooks non-empty in
production within minutes. Widening /api/spots needs Kevin's explicit
approval wherever it appears above.

## Decisions for Kevin

1. Adopt rules v3 (item 1) before first publishable cells, including
   scores.json suppression and restatement of prior exposure.
2. Face archive privacy posture: hash-committed private exact archive
   (recommended) versus public exact ranges with a dated lockdown amendment.
3. Headline statistic label and nominal interval level for any future face
   range; sharpness display cap separate from scoring.
4. Jan 3 loss ratio: exchange rate at current thresholds, cap keying, and
   elevated-caps-at-outlets, from the one-page nested out-of-fold summary.
   Everything else proceeds either way.
5. Swift: server-canonical only, or canonical plus parked personal layer.
6. Claim language: ban only/first/no-incumbent without primary-source
   verification of the exact claim, geography, and date.
7. Demand test approval, or keep water-first explicitly as values posture.
8. Open archive layered rights manifest versus current reserved terms;
   embed stays parked without named-site commitments.
