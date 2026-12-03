# BeachWatch backtest: does per-break clearing time beat the flat 72-hour rule?

Date: 2026-12-03. This is the two-week prototype from the innovation whiteboard (Brief 1), run early. Its question: after a storm, do contrasting Orange County breaks clear at times different enough that a per-break runoff outlook is a real product, or is the flat "72 hours after 0.20 in" rule all there is?

## Verdict

**Build it.** The spread is not subtle, and it clears the whiteboard's kill bar (about a day at the median) several times over. Exceedance probability per storm ranges from 6% to 43% across four stations, median observed clearance from 3 days to 10, and the flat 72-hour rule clears too early in about 3 of 4 exceedance storms at Doheny while being about right at Crystal Cove. A single clock is the wrong model for this coast.

![Backtest chart](beachwatch-backtest.svg)

## The numbers (storms of 0.20 in or more, 2010 to 2026)

| Station | Storms | Storms with an exceedance | Median last failing sample | Median first passing sample | Still failing when window closed | 72h rule too early | Dry-weather exceedance rate |
|---|---|---|---|---|---|---|---|
| Crystal Cove (39S) | 144 | 9 (6%) | day 0 | day 3 | 0 | 2 of 9 | 0.4% |
| Santa Ana River mouth (Huntington SB, stn 0) | 144 | 46 (32%) | day 1 | day 6 | 9 | 17 of 46 (20 indeterminate) | 1.7% |
| Doheny State Beach (S-0) | 157 | 67 (43%) | day 4 | day 10 | 32 | 50 of 67 | 9.8% |
| San Juan Creek point zero (SJC1Z) | 157 | 60 (38%) | day 4 | day 9 | 34 | 48 of 60 | 13.1% |

Full storm-by-storm table: `beachwatch-backtest-storms.csv`.

## Method

- **Labels.** BeachWatch fecal indicator bacteria results (data.ca.gov), Enterococcus against the California single-sample standard of 104 MPN/100 mL. 5,102 samples across the four stations, 2010 to 2026. Same-day replicates resolve to the worst result.
- **Storms.** Hourly precipitation from Iowa State's IEM ASOS archive, John Wayne (SNA) for the two north stations, Camp Pendleton (NFG) for the two south stations, summed to Pacific days. A storm is a run of wet days (0.02 in or more, at most one dry day inside) totalling 0.20 in or more. Storm end is its last wet day.
- **Clearance, honestly measured.** For each storm, samples are examined from storm end to 21 days later, but the window is censored at the next storm's start, so a wet winter's second storm cannot inflate the first storm's clearing time. (An uncensored first pass overstated medians badly, 13 to 14 days at the river mouth and Doheny. Those numbers are wrong and should not be quoted.) Clearance is interval-censored by sampling: the truth lies between the last failing and first passing sample, and both are reported.
- **Cadence.** Median sampling gap: 1 day at the river mouth (the county resamples posted beaches near-daily), 6 days at Crystal Cove and Doheny, 7 at the creek point zero. Sparser sampling biases last-fail times down and first-pass times up, so Doheny's long tail is, if anything, understated. Exceedance detection is also cadence-sensitive (dense sampling catches short exceedances the weekly stations miss), which cuts the other way for the river mouth's 32%. The cross-station contrasts are far larger than either bias.

## What it means

1. **The model needs three per-break parameters, not one clock:** the probability a given storm dirties the break at all, how long exceedances last when they happen, and a dry-weather baseline. Doheny fails about 1 in 10 dry-weather samples, a chronic creek signal the cove (0.4%) and the river mouth (1.7%) do not have. "It hasn't rained, so it's clean" is also wrong at Doheny sometimes.
2. **Our current product ships the flat rule.** At creek and river mouths it will call the water clean at 72 hours while the water is still failing in most exceedance storms. The county itself does not make this mistake: its postings lift on passing samples, not on the clock. The 72-hour figure is public guidance, and our countdown currently presents it as the answer. Until the model exists, the Water block at creek and river-mouth breaks should present the countdown as guidance and lean on live county status, which the verification archive now collects daily.
3. **The label set is already running.** The archive's daily OCHCA snapshot plus this historical record are what the outlook model trains and is judged on. The first winter of live labels is 2026-27, and it has already started.
