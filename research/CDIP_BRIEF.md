# Brief: CDIP MOP access research (read-only, write only the report)

Paste line for the session: Read research/CDIP_BRIEF.md and follow it exactly.

## Job

Work out exactly how SoCal Coast should read CDIP's nearshore MOP
model output, and prove it with live queries. Another build is in
flight in docs/ and server/ right now: do not edit anything outside
research/. Your only deliverable is research/cdip-mop-access.md.

## Why

Two consumers are waiting on this:

1. The verification archive (server/collect_archive.py) has a
   cdip_mop section stubbed as "pending" since day one. The
   scoreboard needs a surf-height reference, and the plan is to score
   surf height against CDIP MOP, labeled model-as-truth.
2. The IP research recommended pulling MOP per spot to replace the
   app's hand-tuned swell direction windows with modeled nearshore
   values, instead of building learned break models.

## Questions the report must answer, with evidence

- Where does MOP output live? Find the current CDIP THREDDS (or
  successor) service, the relevant datasets (hindcast and forecast),
  and the access patterns that actually work from a script: NCSS,
  OPeNDAP, or file download. Run real queries and show real sample
  output (trimmed) in an appendix.
- MOP points are an alongshore grid. Which MOP point is nearest each
  of our spots? Cover the five core spots (Blackies/Newport Pier
  33.607,-117.929; Newport low 30s 33.618,-117.945; Huntington Pier
  33.655,-118.003; Crystal Cove 33.575,-117.842; San Clemente Pier
  33.418,-117.622) and give the method for the rest of the library,
  with a table for at least the Trestles zone and Doheny.
- What variables are available per point (Hs, Tp, Dp, directional
  spectra or summaries), at what cadence, with what latency, and how
  far back the archive goes.
- Terms: is scripted access permitted, any keys or rate limits, and
  what attribution CDIP requires.
- Failure modes: what does the service do during storms (exactly
  when we care most), and how stale can the "latest" forecast be?

## Verdict section (required)

End the report with the exact integration spec for the archive
collector: dataset URL, query parameters per spot, response format,
fields to store, and expected daily payload size. If MOP access
turns out to be impractical, say so plainly and name the best
alternative reference for surf height, with the same specifics.

## Rules

- Live queries or it did not happen: every endpoint claim must come
  from a request you actually ran in the session, with the URL shown.
- Anything you could not verify is labeled unverified, never smoothed
  over.
- No code changes. No edits outside research/cdip-mop-access.md.
