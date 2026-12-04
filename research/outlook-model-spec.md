# Runoff outlook model: spec and fit

Date: 2026-12-03. Research only. Follows research/OUTLOOK_SPEC_BRIEF.md. No app or server code changes. The fitted per-break parameter table is private and lives outside the repo (Kevin's private staging, `outlook-parameters.json`). This document shows station sets, counts, and aggregates only.

## Verdict

Ship it as an outlook at 27 breaks, partially at 5, and keep the flat rule plus county status at 6.

Held out by water year, the model beats persistence clearly and beats a calibrated 72h rule by a smaller margin whose interval still touches zero. Its real gain is the misses: after a storm it calls "low" on 30% of failing samples, where the 72h rule calls 45% of them clean. It pays for that with more false alarms (32% vs 22% of passing samples flagged). At Doheny and Poche the honest output is "no clearing estimate, follow the county", because half of their exceedance storms were still failing when the next storm arrived.

## 1. Data and definitions

Everything below reuses the backtest's definitions (research/beachwatch-backtest.md). Deviations are listed in 1.4.

### 1.1 Labels

- BeachWatch results from data.ca.gov CKAN, dataset "Surface Water - Fecal Indicator Bacteria Monitoring Results", resources "2010-2020" (`04d98c22-...`) and "2020 to present" (`15a63495-...`), pulled with `datastore_search_sql` filtered to `Program = 'BeachWatch'`, Orange County project, `Analyte ILIKE '%enterococc%'`. 133,256 Orange County Enterococcus rows across 221 stations, 2010-01-04 to 2026-10-21.
- Exceedance: result > 104 per 100 mL (the CA single-sample standard; the OC rows are reported in CFU, the threshold is the same). `<` and `ND` qualifiers count as passing. `>`/`>=` at or above 104 count as failing.
- Same-day replicates resolve to the worst result. **A break's station set** (below) also resolves to worst-of-day across its stations.

### 1.2 Storms

- Catalog: the backtest's own storm list, `research/beachwatch-backtest-storms.csv` (storm end date and total), so the two studies use identical storms. SNA (John Wayne) catalog for breaks at or north of 33.49 N (Seal Beach through Aliso), NFG (Camp Pendleton) catalog for Salt Creek south. 144 SNA storms, 157 NFG storms, 2010 to 2026.
- Storm definition (backtest): a run of wet days (>= 0.02 in, at most one dry day inside) totalling >= 0.20 in. Storm end is the last wet day. Day 0 is the storm-end day.
- Storm starts (needed only for censoring) come from IEM ASOS hourly `p01i`, max per routine-observation hour, summed to Pacific days, matched to the catalog storm ending within 2 days.

### 1.3 The three fitted quantities, per break

1. **P(exceedance | storm).** Fraction of storms with at least one failing sample in days 0 to 7, among storms with at least one sample in days 0 to 7. Split into three storm-size buckets (0.20-0.49, 0.50-0.99, 1.00+ in) only when every bucket has >= 10 sampled storms **and** a Cochran-Armitage trend test gives p < 0.10 **and** the trend is increasing. Otherwise a single rate.
2. **Clearance.** For each storm with an exceedance in days 0 to 7, inside the backtest's window (storm end to 21 days later, censored at the day before the next storm's start): last failing sample day L, first passing sample after it F. True clearance lies in (L, F]. Two Kaplan-Meier curves bracket it: optimistic (clears on L+1) and pessimistic (clears on F). Storms still failing at window close are right-censored at max(L, close). Cadence is reported next to every clearance figure.
3. **Dry-weather baseline.** Exceedance rate over samples with no wet day (>= 0.02 in) on the sample day or the 3 days before, and not within 7 days after any storm end.

Sufficiency: a break needs >= 20 storms sampled in days 0 to 7 to fit P, and >= 5 observed first-pass events to fit the clearing window. Fewer events than that gives **partial** (P and baseline fitted, window from the flat rule). Fewer storms, or no representative station, gives **insufficient-data** (flat rule throughout).

### 1.4 Deviations from the backtest, and why

| Deviation | Why |
|---|---|
| Storm catalog taken from the backtest CSV, not re-derived | My re-derivation from IEM hourly data reproduces ~126 of 144 SNA storm ends exactly. The rest land a day off and totals run a few hundredths low (hourly aggregation choices). Using the CSV keeps the storms identical. Storm starts for censoring are the only rain values computed fresh. |
| P(exceedance) counts failures in days 0 to 7, among storms sampled in days 0 to 7 | The backtest counts any failure in the 21-day window, with all storms in the denominator. That lets dry-weather failures on day 15 count as storm exceedances (at Doheny, roughly 1 in 7 dry samples fail), and it counts storms that were never sampled as clean. |
| Storms counted only inside a station set's sampling span | The backtest's San Juan Creek point zero row divides by all 157 storms since 2010. The station starts in 2015. Inside its span it is 61 of 100 storms, not 60 of 157 (38%). |
| Station sets, worst-of-day across stations | Several breaks sit between two stations. Worst-of-day matches what a surfer cares about (is any nearby water failing) but raises rates a little over single-station figures. |
| Clearance as two bracketing KM curves, not medians of L and F | Medians ignore censoring. A Turnbull NPMLE was tried and rejected: inside a 6-day sampling gap it is not identified and piles mass on the earliest consistent day (it put Crystal Cove's median at day 1). |

### 1.5 Pipeline check against the backtest (single stations, backtest definitions)

| Station | Backtest storms / exceed / med last-fail / med first-pass / dry | This pipeline |
|---|---|---|
| Crystal Cove 39S | 144 / 9 (6%) / d0 / d3 / 0.4% | 140 / 9 (6%) / d0 / d3 / 0.3% |
| Santa Ana R. mouth, stn 0 | 144 / 46 (32%) / d1 / d6 / 1.7% | 140 / 40 (29%) / d2 / d6 / 1.7% |
| Doheny S-0 | 157 / 67 (43%) / d4 / d10 / 9.8% | 153 / 68 (44%) / d6.5 / d11 / 9.3% |
| San Juan Creek SJC1Z | 157 / 60 (38%) / d4 / d9 / 13.1% | 100 in span / 61 (61%) / d7 / d9 / 14.5% |

Close enough to treat the two studies as comparable. The 4-storm gaps are storms after the last sample date (2026-10-21).

## 2. Fit results

### 2.1 Coverage, per break

Counts only. Samples = Enterococcus results 2010 to 2026 at the set's stations. Storms = storms sampled in days 0 to 7. Exceed (first pass) = storms with a day 0 to 7 exceedance, and how many of those had an observed first passing sample. Dry n = dry-weather samples. Cadence = median days between sample days, overall / inside post-storm windows (post-storm cadence is denser at many stations because the county resamples after a failure).

| Break | Station set | Gauge | Samples | Storms | Exceed (first pass) | Dry n | Cadence | Status |
|---|---|---|---|---|---|---|---|---|
| Seal Beach Pier | OSB05, OSB04 | SNA | 1730 | 121 | 18 (12) | 664 | 7 / 7 | fitted |
| Bolsa Chica | 39N | SNA | 1354 | 130 | 12 (9) | 968 | 6 / 1 | fitted |
| Huntington Cliffs | 27N (1.4 km) | SNA | 1371 | 130 | 16 (14) | 983 | 6 / 1 | fitted |
| Huntington Pier, Huntington Beach Pier | 15N | SNA | 1348 | 130 | 16 (13) | 962 | 6 / 1 | fitted |
| Magnolia Street | 3N, 6N | SNA | 4180 | 132 | 40 (35) | 1591 | 1 / 1 | fitted |
| River Jetties (outlet) | 0, SAR-N | SNA | 3072 | 131 | 51 (37) | 1480 | 1 / 1 | fitted |
| 56th Street, 54th Street | 6S, 3S | SNA | 2698 | 120 | 30 (19) | 971 | 6 / 1 | fitted |
| Newport low 30s, 40th Street, 36th Street | 9S, 6S | SNA | 2714 | 120 | 19 (12) | 981 | 6 / 1 | fitted |
| Blackies / Newport Pier, Blackies, Newport Pier, 15th Street | 15S | SNA | 1350 | 119 | 10 (9) | 969 | 6 / 1 | fitted |
| The Wedge, Corona del Mar | 27S, 29S | SNA | 2687 | 119 | 17 (14) | 965 | 6 / 1 | fitted |
| Crystal Cove | ONB39, 39S | SNA | 2156 | 118 | 13 (11) | 968 | 6 / 1 | fitted |
| Crescent Bay | OLB05 | SNA | 765 | 89 | 4 (3) | 617 | 7 / 7 | partial |
| Rockpile | OLB05, HEISLRZ | SNA | 1322 | 90 | 5 (4) | 629 | 7 / 7 | partial |
| Thalia Street | S16, VICTRAZ | SNA | 1050 | 106 | 14 (13) | 800 | 6 / 5 | fitted |
| Agate Street | S15, PEARLZ | SNA | 885 | 82 | 10 (10) | 678 | 6 / 4 | fitted |
| Brooks Street | S9, S7 | SNA | 2180 | 123 | 38 (28) | 809 | 6 / 5 | fitted |
| Aliso Beach (outlet) | S9, S10 | SNA | 2173 | 123 | 39 (29) | 808 | 6 / 5 | fitted |
| Salt Creek (outlet) | S2, OSL25 | NFG | 1661 | 118 | 13 (11) | 858 | 5 / 4 | fitted |
| Doheny State Beach (outlet) | S-0, S-3 | NFG | 2044 | 130 | 65 (31) | 770 | 6 / 6 | fitted |
| Poche Beach (outlet) | S-15 | NFG | 940 | 106 | 20 (10) | 712 | 7 / 7 | fitted |
| San Clemente Pier, 204s, T-Street | S-19 | NFG | 912 | 108 | 9 (4) | 687 | 7 / 7 | partial |
| San Clemente State Beach | S-21, S-23 | NFG | 1615 | 105 | 6 (6) | 683 | 7 / 7 | fitted |
| Cottons, Upper Trestles, Middles (outlets) | S-23 (proxy) | NFG | 718 | 86 | 3 (3) | 532 | 7 / 7 | insufficient-data |
| San Onofre, Lower Trestles, Church (outlets) | none usable | | | | | | | insufficient-data |

Station choice: nearest open-coast BeachWatch stations (harbor, bay, and 75-ft follow-up stations excluded) within 1.2 km of the library pin, two at most, point-zero drain stations only where no beach station exists. Overrides:

- **15S** carries a bad latitude in the dataset (33.6563, which is inland). By the county's distance-from-river numbering it sits near Newport Pier, so it is matched there.
- **Doheny** includes S-0 (the backtest's station at the San Juan Creek mouth) alongside S-3, nearest the pin.
- **Poche**: the library pin is about 0.9 km upcoast of the Poche Creek mouth. S-15 is the county's Poche station.
- **Laguna (Rockpile, Thalia, Agate)**: the beach stations S16 and S15 stopped in 2015, so the nearest point-zero station carries 2015 onward. Point zero sits on a drain outlet, so these sets read dirtier than the surf break probably is.

### 2.2 Insufficient-data breaks (flat rule plus county status)

- **San Onofre, Lower Trestles, Church.** The nearest data are San Diego County stations EH-520 and EH-510: 44 culture results 2010 to 2025. The rest are ddPCR copies, which use a different standard and can't be pooled. SONGS_BAC1 has 110 results but covers one year (2024-25), and that's a single winter.
- **Cottons, Upper Trestles, Middles.** S-23 (San Clemente State Beach) has enough samples, but it sits upcoast of San Mateo Creek and stopped in 2026-03. It says nothing about the creek plume, so it is not used as a fit. Labeled insufficient on purpose.
- **Partial (P and baseline fitted, window from the flat rule):** Crescent Bay, Rockpile, San Clemente Pier, 204s, T-Street. All are clean-water breaks with 4 to 9 exceedance storms, so their level is meaningful and their clearing window is not.

### 2.3 Aggregates (22 distinct station sets, fitted or partial)

| Quantity | Open coast (17 sets, 1,942 storm-set pairs, 30,317 samples) | Outlets (5 sets, 608 storm-set pairs, 9,890 samples) |
|---|---|---|
| P(exceedance in days 0 to 7 \| storm) | 0.045 to 0.31, median 0.12 | 0.11 to 0.50, median 0.32 |
| Clearance median, optimistic to pessimistic bracket | 1 to 5 days (optimistic), 5 to 9 days (pessimistic) | 2 to 20 days (optimistic), 6 to 18 (pessimistic) |
| Exceedance storms (first pass observed) | 277 (216) | 188 (118) |
| Dry-weather baseline | 0.8% to 10.6%, median 1.8% | 2.6% to 18.5%, median 3.6% |

- Size buckets pass the test at 6 of 22 sets: the river mouth (0/SAR-N), the Newport beach stations from 3S down to 29S (four sets), and Doheny. Pooled over all sets the size effect is real but flattens: 14% of 0.20-0.49 in storms, 21% of 0.50-0.99, 21% of 1.00+ (1,032 / 746 / 772 storm-set pairs).
- Baselines aren't only a Doheny thing. Poche (S-15, 712 dry samples) is the worst in the county, Doheny's set is next, and two open-coast sets carry a baseline of 4% or more: Magnolia Street (3N/6N, 1,591 dry samples) and Seal Beach (OSB04/05, 664).
- At Poche the storm signal barely clears the chronic baseline. Poche is a dry-weather problem more than a storm problem, and its copy should say so.
- The flat rule is wrong in both directions. For a 0.75 in storm, the model's level is already "low" on day 0 at 15S (Newport Pier), Crescent Bay, Rockpile, Agate and San Clemente State Beach, while the rule says dirty. It is still elevated or high on day 3, when the rule says clean, at Seal Beach, Magnolia, River Jetties, 56th/54th, Brooks, Aliso, Doheny and Poche.

## 3. Model

### 3.1 Inputs (only what the live engine has)

- `storm_in`: the engine's storm total (`storm_total`, the 72h window figure in coast.py).
- `hours_since_end`: hours since the bounded rain end (the engine's longest dry window). Storm day `t = floor(hours_since_end / 24)`.
- The break's fitted parameters: P (single or by bucket), the optimistic KM clearance curve S(t), baseline b, status.
- County posting state for the break (`/api/county`): posted, not posted, unknown.

### 3.2 Risk curve

```
if storm_in < 0.20:          r = b
else:                        p = P(bucket(storm_in)) or P
                             r(t) = p * S(t) + (1 - p * S(t)) * b
```

`S(t)` is the optimistic bracket: the probability an exceedance storm is still failing on day t, taking the clear day as last-fail + 1. Held-out scoring picked it over the midpoint and pessimistic curves (section 5.1). The pessimistic curve carries the weekly cadence's late bias.

### 3.3 Level

| Level | Rule | Copy direction (not final copy) |
|---|---|---|
| high | county posted, or r >= 0.30 | Likely dirty |
| elevated | r >= max(0.10, b + 0.05) | Possibly dirty |
| low | otherwise | Typical for this break |

- A county posting forces high, always. The outlook never overrides OC Health. A break that isn't posted is not cleared by the outlook either, because the county samples on a cadence.
- "Low" at a high-baseline break still carries the baseline in the reason line (e.g. Poche: "fails about 1 in 5 samples even in dry weather").
- These are water outlook levels, separate from the verdict labels. The existing water cap (score capped at 20 while dirty) should key off level high, plus elevated at outlet spots. That's a product decision for Kevin. It is not decided here.

### 3.4 Clearing window

A range of storm days, never one time. Both ends are read off the same risk curve, so the range holds steady from one day to the next:

- **Window start** = first day r(t) drops below 0.30 (leaves high).
- **Window end** = first day r(t) drops below the elevated line (reaches low).
- Both are clamped to today or later. An end beyond day 21 is reported as "past day 21; the county's samples decide". Doheny and Poche land there for most storms, and that's the honest answer: 34 of 65 Doheny exceedance storms and 10 of 20 at Poche were still failing when the window closed.
- Partial breaks use the flat 72h clock for the window, phrased as guidance. Insufficient breaks use the flat rule throughout, as now, with outlets keeping the county-first Water block.

A conditional window ("given it is still dirty, when will it clear") was tried and dropped. It slides later every day (at River Jetties: day 5 to 14 on day 0, day 15 on day 4, day 16 to 17 on day 7). That's a real effect, since storms that haven't cleared by day 4 tend to run two weeks, but a window that keeps moving away reads as broken.

### 3.5 Known weakness (v1 work)

Calibration, held out, all fitted sets pooled (7,855 post-storm samples):

| Storm days | 0-1 | 2-3 | 4-5 | 6-7 | 8-10 | 11-14 |
|---|---|---|---|---|---|---|
| Observed fail rate | 0.27 | 0.09 | 0.06 | 0.05 | 0.06 | 0.06 |
| Model mean r | 0.18 | 0.12 | 0.11 | 0.09 | 0.08 | 0.08 |
| Samples | 1291 | 1303 | 1250 | 998 | 1556 | 1457 |

The curve is too flat: it under-calls days 0 to 1 and over-calls days 2 to 7. P is estimated per storm over a week, so it gets spread across the week. The v1 fix is a per-break day-bin risk curve shrunk toward the coast-wide curve, with the resample-after-failure selection handled explicitly (the county samples more often after a failure, which inflates per-sample rates on the days right after one).

## 4. Worked examples

Three storms at three contrasting breaks: Crystal Cove (clean, clears fast), River Jetties (river mouth), Doheny (Doheny-class). For each storm, the model was refit with that storm's water year held out, so the outlook below didn't see these samples. Outlook: **H** high, E elevated, L low. Samples are the set's worst-of-day results. A blank means no sample that day.

#### Storm ending 2011-01-03 (0.74 in SNA, 0.94 in NFG)

| Break | | d0 | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Crystal Cove | outlook | E | L | L | L | L | L | L | L | L | L | L |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | pass | pass | pass | pass | pass | | | pass | pass | pass | pass |
| River Jetties | outlook | **H** | **H** | **H** | E | E | E | E | E | E | E | E |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | **FAIL** | **FAIL** | **FAIL** | **FAIL** | **FAIL** | pass | | **FAIL** | **FAIL** | **FAIL** | **FAIL** |
| Doheny | outlook | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | | **FAIL** | | | | | | **FAIL** | | | |

Day-0 windows: Crystal Cove leaves elevated by day 1. River Jetties day 3 to day 16. Doheny past day 21.

What happened: the cove never failed, and the model dropped to low a day after the rain while the rule held "dirty" for three days. The river mouth failed every sampled day except day 5, a single pass that persistence would have read as clean, then failed again from day 7. The rule called it clean from day 3. The model stayed elevated the whole way, inside its day 3 to 16 window. Doheny failed on day 1 and day 7. The model held high, the rule went clean on day 3.

#### Storm ending 2015-09-15 (1.18 in SNA, 1.53 in NFG)

| Break | | d0 | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Crystal Cove | outlook | E | L | L | L | L | L | L | L | L | L | L |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | **FAIL** | pass | | | | | | pass | pass | | |
| River Jetties | outlook | **H** | **H** | **H** | E | E | E | E | E | E | E | E |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | **FAIL** | **FAIL** | | | | | | pass | pass | | |
| Doheny | outlook | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | | | **FAIL** | | | | | pass | | | |

Day-0 windows: Crystal Cove by day 1. River Jetties day 3 to day 16. Doheny past day 21.

What happened: a big early-season storm, and the one case here where the cove failed (day 0). The model had it elevated on day 0 and low on day 1, and day 1 passed. The river mouth failed through day 1 and passed by day 7, consistent with both the rule and the model's window. There were no samples on days 2 to 6, so nobody can say which was closer. Doheny failed on day 2 and passed on day 7. Here the model stayed high past the pass. That's the over-call at a high-baseline break, and it is the cost side of section 5.

#### Storm ending 2025-02-14 (1.84 in SNA, 1.92 in NFG)

| Break | | d0 | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Crystal Cove | outlook | E | L | L | L | L | L | L | L | L | L | L |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | | | | | | pass | | | | | |
| River Jetties | outlook | **H** | **H** | **H** | E | E | E | E | E | E | E | E |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | | | | | pass | pass | | | | | |
| Doheny | outlook | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** | **H** |
| | 72h rule | dirty | dirty | dirty | · | · | · | · | · | · | · | · |
| | samples | | | | | **FAIL** | | **FAIL** | | | | |

Day-0 windows: Crystal Cove by day 1. River Jetties day 3 to day 18. Doheny past day 21.

What happened: the river mouth passed on days 4 and 5. The rule did better than the model's elevated call there, and the model's day 3 to 18 window was honest but wide. Doheny failed on days 4 and 6, both after the rule had called it clean. This is the pattern the backtest found, and the outlook's whole reason to exist.

Across the three storms the 72h rule called clean on 9 failing samples: River Jetties days 3, 4 and 7 to 10 in 2011, Doheny day 7 in 2011, and Doheny days 4 and 6 in 2025. The model called none of them low. The model's misses come elsewhere, mostly open-coast day 0 to 1 failures (section 3.5).

## 5. Evaluation

### 5.1 Historical, held out by water year (done)

Every fitted or partial set, refit 18 times with one water year left out, then scored on that year's samples. Forecasts are probabilities scored with Brier. Competitors:

- **72h rule (calibrated):** the shipping rule's dirty/clean call mapped to its pooled held-out fail rate for each state. This is generous to the rule: the shipped rule is binary.
- **Persistence:** the set's most recent sample at least 1 day earlier, mapped to its pooled held-out fail rate. Also generous: BeachWatch results publish with a lag.

Intervals are 95% bootstrap over water years.

| Scope | Samples (fails) | Brier model / rule / persistence | Skill vs rule | Skill vs persistence | Miss rate (fails called low / clean): model vs rule | False alarm (passes called elevated+ / dirty): model vs rule |
|---|---|---|---|---|---|---|
| Post-storm, days 0 to 14 | 7855 (784) | 0.0815 / 0.0856 / 0.0871 | +0.047 [-0.024, +0.092] | +0.064 [+0.034, +0.087] | 0.30 vs 0.45 | 0.32 vs 0.22 |
| All sample days | 28359 (1592) | 0.0490 / 0.0511 / 0.0501 | +0.042 [-0.012, +0.080] | +0.023 [+0.007, +0.041] | 0.63 vs 0.73 | 0.09 vs 0.06 |
| River Jetties, d0-14 | 538 (103) | 0.140 / 0.150 / 0.151 | +0.063 [-0.089, +0.150] | +0.071 [-0.020, +0.157] | 0.01 vs 0.41 | 0.99 vs 0.20 |
| Doheny, d0-14 | 290 (112) | 0.236 / 0.322 / 0.277 | +0.267 [-0.010, +0.417] | +0.147 [-0.033, +0.262] | 0.00 vs 0.68 | 1.00 vs 0.19 |
| Crystal Cove, d0-14 | 377 (18) | 0.043 / 0.047 / 0.049 | +0.100 [+0.024, +0.194] | +0.128 [+0.081, +0.179] | 0.39 vs 0.33 | 0.06 vs 0.26 |
| Aliso, d0-14 | 292 (55) | 0.131 / 0.144 / 0.161 | +0.089 [+0.055, +0.107] | +0.184 [+0.112, +0.275] | 0.13 vs 0.36 | 0.74 vs 0.18 |

Against the rule as actually shipped (binary 0/1), post-storm Brier is 0.240 for the rule vs 0.082 for the model. That gap is mostly the cost of a hard 0/1 call, so the calibrated comparison above is the fair one.

Read honestly:

- At river and creek mouths the level carries little discrimination (it is elevated or high on nearly every post-storm day), and the gain comes from the right base rate. That is still the product: "after rain this water usually fails for a week or two" is true, and the rule says the opposite on day 3.
- At clean breaks the model earns its keep by standing down early. At Crystal Cove its false-alarm rate is 6% vs the rule's 26%.
- The risk curve was picked from three variants (optimistic, midpoint, pessimistic) on this same evaluation. Midpoint scores +0.032 / +0.049, pessimistic +0.006 / +0.024. Treat the headline as slightly optimistic for that reason.

### 5.2 Live scoring (2026-27 winter on)

Labels, all from the verification archive (`data/archive/<date>.json`) plus BeachWatch as it publishes:

- **Sample label:** each BeachWatch Enterococcus result at a break's station set, scored against the outlook as archived the morning of the sample date. The archive must store the outlook (level, r, window) daily from launch; it can't be reconstructed later without storing inputs, which the archive already does for the engine.
- **County label:** daily OC Beachinfo posting state for outlet breaks. Scored separately, as agreement between level high and posted. This label is partly circular (posting forces high), so it only counts on days the outlook was issued before the posting appeared.

Competitors, same as 5.1: the flat 72h rule (calibrated on the historical table, frozen) and persistence (latest published result as of the outlook's issue time, with the real publication lag, which is less generous than 5.1).

What counts as "beats the rule" after one winter. One SoCal winter is about 8 to 15 storms per gauge. Water-year bootstrap intervals on a single year are useless, so:

1. **Primary:** pooled Brier skill vs the calibrated rule over post-storm samples (days 0 to 14) across fitted breaks, with the interval from bootstrapping storms (not years). It counts as a beat if the skill is >= +0.03 and the interval's lower bound is above 0. That's below the historical +0.047, leaving room for an ordinary winter.
2. **Guardrail:** the miss rate (failing samples the outlook called low) is at least 10 points under the rule's. That's the reason this exists, and it held historically (30 vs 45).
3. **Guardrail:** skill vs persistence > 0 pooled. If persistence wins, the product should lead with the latest sample instead.
4. A break whose own winter goes the wrong way is not demoted on one winter. It is flagged, and demoted to the flat rule after two consecutive losing winters.

If 1 fails but 2 holds, keep it: the model is buying fewer misses with more false alarms, which is the right trade for water you put your face in. Say so in the release note.

## 6. API and placement

Server-side only. The fitted parameters are private material under the lockdown note in CLAUDE.md. They load from a Vercel environment variable or a private blob in the functions, never from the repo or the static site. Client/server parity governs the threshold engine, not this model, so nothing here gets mirrored into surf.js.

Proposed placement: a field on each spot in `/api/spots` (and the library preview path), computed in coast.py next to `runoff_status`. The flat engine keeps running underneath, since it supplies `storm_in` and `hours_since_end`, and it remains the fallback.

Response shape, per spot, and nothing more:

```json
"outlook": {
  "level": "high",
  "window": { "from": "2026-12-06", "to": "2026-12-19" },
  "reason": "River mouth: after rain this size, samples here usually fail for a week or more. OC Health has the official status."
}
```

- `level`: `"high" | "elevated" | "low"`, or the field is absent at insufficient-data breaks (the client keeps today's flat-rule block).
- `window`: dates (Pacific) for the range in 3.4. `to` is `null` when the end is past day 21, and the client then says the county's samples decide. `window` is `null` when level is low, or at partial breaks (where the client keeps the flat countdown phrased as guidance).
- `reason`: one line, written server-side. It leads with the county posting when posted, mentions the baseline at high-baseline breaks, and never says "clean", "safe", or "all-clear". OC Health (ocbeachinfo.com) is linked from the Water block by the client, not inside the string.
- No probabilities, no P, no b, no curves on the wire. A visitor could otherwise rebuild the parameter table from enough responses. Level plus date range is coarse enough that they can't.

## 7. Reproduction

Scripts lived in a session scratch folder and were not committed (they'd embed the per-break table). They're short to rebuild from this document: CKAN SQL pull (section 1.1, via curl, since the macOS system Python's TLS is refused by data.ca.gov), the backtest storm CSV, IEM ASOS hourly `p01i` for SNA and NFG, then the definitions in 1.3. The private parameters file records station sets, every count, both KM curves, the (L, F) intervals per break, and the held-out evaluation, so the numbers here can be checked against it.
