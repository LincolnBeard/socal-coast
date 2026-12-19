# Rule 5 packet (frozen)

Date frozen: 2026-12-18. Version: rule5-packet-v1.
Status: frozen before the first 2026-27 BeachWatch join. No live
label had been joined when this packet was written; BeachWatch
publishes with a lag of at least 57 days.
Governing: research/scoring-rules.md Rule 5 and v3 clause 12;
research/outlook-model-spec.md section 5.2;
research/RULE5_PACKET_BRIEF.md (swarm review 1, item 4).
Implementation: server/rule5.py, tests server/test_rule5.py.
This packet changes measurement only. No cap, verdict, outlook
level, or wire shape changes. Until samples exist and the decision
rule below fires, no water accuracy claim is made anywhere. Water
copy unchanged: never clean, safe, or all-clear.

## 1. Private probability mirror with hash commitment

From 2026-12-18 forward, the outlook risk r per break-day is
archived exactly as issued, privately, one JSONL file per local day
under ~/workspace/socal-coast-private/rule5-mirror/. Each row carries
break name, pin, r, level, level before county forcing, county
posted flag, storm total inches, storm day t, runoff state, gauge
id, fit status. Genesis capture 2026-12-18: 32 breaks, status ok.

Public commitments live in data/rule5/commitments.jsonl, hash-chained
on the face-archive pattern: each line carries the SHA-256 of that
day's private file and the SHA-256 of the previous commitment line;
genesis prev is null. A failed or empty capture writes a labeled
hole, never a silent gap. Recapture of a committed date is refused;
the mirror is append-only. r is never served on the wire; the outlook
response stays level, window, reason.

Daily capture runs beside the archive collector with the outlook
parameters file in the environment. Wiring it into the daily cron is
an operations step after this packet is approved; until wired, a
missed day is a labeled hole when capture next runs, and hole days
are excluded from scoring, never backfilled.

## 2. Public level-to-probability fallback

Archive days before the mirror exists store level, not r. Those days
score only through data/rule5/level-fallback.json, frozen here:
low 0.0471, elevated 0.1960, high 0.1960.

Derivation, named and reproducible (server/rule5.py derive_fallback):
research/outlook-model-spec.md section 5.1 leave-one-water-year-out
post-storm aggregates, n=7855 samples, 784 fails, miss rate model-low
0.3048, false-alarm rate model-elevated-or-high 0.3161. The two-state
fail rates solve exactly from those published aggregates. Elevated
and high share the flagged rate because the aggregates do not
identify the split; inventing a split would be tuning. No live label
influences this mapping. The same derivation freezes the calibrated
flat-rule probabilities, dirty 0.2202 and clean 0.0596, from the
rule's published miss 0.4477 and false-alarm 0.2168 rates, and the
persistence mapping: prior fail 0.1960, prior pass 0.0471, no prior
0.0998 (pooled post-storm fail rate).

## 3. Storm definition

Prospective, from mirror fields: a break-day is scored when the
issued storm total is at least 0.20 in (the OC Health advisory
threshold, the runoff engine's RAIN_THRESHOLD_IN) and storm day t is
0 to 14 inclusive. Storm day t is the outlook engine's day count
since rain end as issued that morning.

Pre-mirror archive days: a storm day 0 is a local date whose archived
core-spot runoff shows rain_72h_in at least 0.20 at any core spot,
preceded by a below-threshold or absent date. The scored window is
day 0 to 14 after each day 0; overlapping windows merge under the
earliest day 0 as storm id. Two independent implementations of this
definition agree on every archived day to date (test_rule5.py).

The bootstrap cluster unit is the storm: mirror rows group by the
storm episode at their gauge; pre-mirror rows group by storm id
above. A new storm inside a window starts a new cluster for rows
issued after its day 0.

## 4. Join keys

Break to BeachWatch station mapping is versioned in
data/rule5/station-map.json (rule5-station-map-v1), transcribed from
the public station sets in outlook-model-spec.md section 2.1: 38
breaks, worst-of-day across replicates and across the station set.
Exceedance is Enterococcus above 104 per 100 mL; less-than and ND
qualifiers pass; greater-than qualifiers at or above 104 fail.

Date alignment: a sample joins the outlook issued the morning of the
sample date, same local date. Stations in no break set are ignored
and logged by station id in join output, never reassigned after
freeze without a dated packet version. Breaks with no station, and
insufficient-data breaks including the S-23 proxy breaks, are
excluded from primary scoring and listed as excluded; proxy breaks
may appear only in a labeled sensitivity stratum.

The join refuses to run against an undated packet or a packet dated
after the first join date.

## 5. County-forced-day handling

Stratified, declared in advance. Primary scoring excludes break-days
where the county posting forced the level high, because that label
is partly circular (spec 5.2: posting forces high, so agreement
there proves nothing about the outlook). The all-days stratum,
including county-posted days, is reported alongside, labeled. The
county agreement label itself scores only on days the outlook was
issued before the posting appeared, per spec 5.2.

## 6. Miss denominator and competitors

Miss rate is failing samples the outlook called low, divided by all
failing samples in the scored stratum. The rule's miss rate is
failing samples on rule-clean days over the same denominator. The
flat 72-hour rule competitor is its calibrated form frozen in
section 2: dirty 0.2202, clean 0.0596, where dirty means the flat
engine state at issue was raining or dirty. Persistence is the
break set's most recent published result as of issue time, mapped
through the frozen persistence probabilities in section 2, with the
real publication lag; no prior published result uses the pooled rate.

## 7. Multi-winter decision rule with alpha spending

Bar per spec 5.2 and v3 clause 12, unchanged: pooled Brier skill
versus the calibrated rule at least +0.03 with the storm-bootstrap
95 percent interval lower bound above 0; miss rate at least 10
points under the rule's; Brier skill versus persistence above 0.
Bootstrap resamples storms, 2000 resamples, seed 20261218.

Looks occur after each winter, winters 1 to 6, under Lan-DeMets
O'Brien-Fleming alpha spending at family alpha 0.05, the same family
form as v3 clause 14. Winters 1 to 3 are descriptive only: figures
may be reported with intervals and the seasonal scope label, but no
verdict and no water accuracy claim. A verdict may first fire after
winter 4, and the decision window closes after winter 6; if the bar
has not cleared by then, the outlook is reported as not beating the
rule under this packet, whatever later data shows, until a new dated
packet version is registered. Per-break demotion follows spec 5.2:
flagged after one losing winter, demoted to the flat rule after two
consecutive losing winters. If the Brier bar fails but the miss
guardrail holds, spec 5.2's keep-and-say-so rule applies and is
reported as such, not as a beat.

## 8. Dual-gate candidate (recorded, not adopted)

The Gemini swarm dual gate, positive skill on routine
non-rain-capped rows in addition to the all-row bar, is recorded as
a candidate for the item 7 water challenger promotion gate. It is
not adopted into Rule 5: v3 clause 12 fixes the incumbent bar, and
changing it inside the packet would move the goalposts the packet
exists to freeze. The scorer reports the routine stratum (storm
total below 0.20 in) skill as a labeled candidate figure only.

## Pass evidence at freeze

- Packet dated 2026-12-18, before any 2026-27 BeachWatch join; join
  guard refuses undated or post-dated packets (tested).
- Scorer runs end to end on synthetic labels: Brier skill, miss
  rates, persistence skill, storm-bootstrap interval, alpha table
  (server/rule5.py synthetic; tested).
- Two storm-definition implementations agree on all archived days
  2026-12-03 to 2026-12-18 (tested).
- Mirror hash chain verifies from genesis; hole labeling and
  append-only refusal tested.
- Fallback reproduces from the named historical aggregates alone;
  committed JSON equals derivation (tested).
- No fitted parameter values in any public packet file; station sets
  and aggregates were already public in the outlook spec.
