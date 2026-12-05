# Brief: forecast verification research (models, humans, and what else to measure)

## What this is

A research run, not a build. No code changes, no edits to existing
files. The deliverable is one new file, `research/forecast-verification-research.md`,
committed on this branch, plus a summary in the session.

Waves (this app) already runs a daily verification archive and a
pre-registered scorer. The next step is to widen what gets verified:
score published human forecasts and third-party forecasts against the
same ground truth as our models, and check whether we are pulling the
best available data to verify against. Before anything is built, we
want a domain-grade research pass that designs the rule and audits
the data inventory. That is this run.

## Read first

- `CLAUDE.md` (the project's standing rules, especially the scoring
  note and the lockdown section)
- `research/scoring-rules.md` (Rules 1 to 5 as pre-registered; your
  draft rule must be written in this style)
- `server/collect_archive.py` and `server/score_archive.py` (what the
  archive actually collects and scores today)
- `research/cdip-mop-access.md` (the CDIP research this project
  already relies on)
- `research/outlook-model-spec.md` (how the water-quality outlook was
  specified; the standard for a spec in this repo)

## The lenses

Work as two experts and say which one is speaking when it matters:

1. A coastal oceanographer who knows the operational wave-model
   landscape (CDIP MOP, WaveWatch III, NOAA NWPS, SWAN, Copernicus
   Marine products) and how nearshore transformation actually works
   on this coast.
2. A forecast-verification scientist who knows the professional
   standards (WMO / joint working group practice: error decomposition,
   reliability, skill against persistence and climatology, honest
   sample-size handling).

Marine biology is out of scope except where it touches the existing
water-quality outlook, which is already specified and is not being
reopened.

## Questions to answer

1. **Verification method audit.** Are Rules 1 to 5 the right measures
   for what they claim? What would professional practice change:
   additional diagnostics, different lead handling, uncertainty
   reporting, minimum sample sizes before a number is publishable?
   Be specific about anything in the current rules that would not
   survive peer review, and about anything important they miss.

2. **Source inventory.** For each candidate source below, report:
   what it actually provides (variables, resolution, horizon, update
   cadence), how it is accessed (API, files, scrape), its terms for
   daily automated collection and for publishing comparisons against
   it, the integration effort in plain terms, and your verdict
   (adopt, watch, skip) with the reason.
   - NWS surf zone forecasts (already archived as text; the question
     is parsing zone breaker heights into scorable numbers, and how
     zone geography maps to our breaks)
   - CDIP: anything beyond the MOP points and the two buoys we already
     use (other stations, directional spectra products)
   - NOAA NWPS (Nearshore Wave Prediction System)
   - Copernicus Marine wave analysis and forecast products
   - Open-Meteo's named wave models (beyond the best-match default we
     currently archive)
   - SCCOOS / regional IOOS model output and HF radar currents
   - NOAA CO-OPS observed water levels and winds (observed, not
     predicted, as extra ground truth)
   - Public per-break forecast pages (for example surf-forecast.com):
     what is published, and whether a daily read for verification
     fits their terms
   - Surfline: do not propose collection that violates their terms.
     Report what is publicly visible, what the terms say, and whether
     any compliant comparison exists (for example occasional manual
     spot checks). This section is a terms assessment, not a plan to
     scrape.

3. **Draft Rule 6.** Written in the exact style of
   `research/scoring-rules.md`: published human and third-party
   forecasts scored against buoy and nowcast truth, per source, per
   lead, with the same error measures as Rules 1 and 2 where they
   apply. It must state: how a forecast expressed as a range (for
   example "4 to 6 ft") is scored, how zone-level forecasts map to
   breaks (or why they are scored at zone level instead), what counts
   as ground truth for a face-height claim versus a significant-height
   claim (these are not the same quantity, and the rule must not
   pretend they are), minimum samples before any figure is reported,
   and the honesty labels every output carries. The rule is a draft
   for adoption; it gets pre-registered by us before any scoring runs.

4. **Where the models miss.** From the physics and the published
   literature, which effects on this coast (Orange County and north
   San Diego) most plausibly separate a good human forecaster from the
   models we run: island shadowing, refraction over local bathymetry,
   wind-swell contamination, tide-dependent breaking, anything else
   with evidence behind it. For each, name the data that would let us
   detect it in our own error record.

5. **Anything we are not asking.** Data points, models, or published
   research you find that bear on verifying a surf forecast for this
   coast and are not covered above. Surprises are welcome here;
   padding is not.

## Rules for this run

- Research only. Do not edit code, the scorer, the collector, or
  `research/scoring-rules.md`. Your Rule 6 is a draft inside your
  report, not an amendment to the rules file.
- Every factual claim about a data source needs its evidence: the
  page, document, or API reference you read. Where you could not
  verify something, say so in those words.
- Respect the project's honesty conventions throughout: model output
  is labeled model output, significant height and face height are
  different quantities, and no figure appears without its sample size.
- Nothing fitted or private is in scope. This report, like the rest
  of `research/`, is written to be publishable with the repo.

## Deliverable

`research/forecast-verification-research.md`, committed on this
branch, structured by the five questions above, with the draft Rule 6
as its own section. End with a one-page summary: the three findings
that most change what we should build next, in order.
