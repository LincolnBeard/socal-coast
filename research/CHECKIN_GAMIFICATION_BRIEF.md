# Brief: check-in gamification research (Foursquare pattern, surf edition)

Run this in a fresh Claude Code session. Research and write; do not
build anything and do not edit app code. Output:
research/checkin-gamification.md.

## The question

SoCal Coast wants post-session ground truth from surfers (how the
call held up, actual size, crowd, water state, and an opt-in 48-hour
health follow-up). The collection problem is motivation: why would
anyone answer four questions after every session, for months? Kevin's
direction: study the Foursquare check-in pattern and work out how
its gamification relays into this. The data is the point (it feeds
the verification archive and the runoff outlook's live scoring); the
game is only the collection mechanism.

## Research the record, with sources

1. Foursquare / Swarm mechanics and outcomes: check-ins, points,
   badges, mayorships, the leaderboard. What the mayorship wars and
   badge hunts actually did to check-in volume and retention, the
   2014 Foursquare/Swarm split and what it did to the game, and
   Swarm's later mechanics (streaks, coins, check-in history as the
   retention hook). Find the honest postmortems, not nostalgia.
2. The successors that kept the mechanics alive: Strava (segments,
   Local Legend, challenges, streaks), Untappd (badges, venues),
   Duolingo-style streaks if relevant. Which mechanics survived
   contact with a decade of users, and which were quietly dropped?
3. Surf and outdoor analogues: Surfline session logging and any
   reward layer, Dawn Patrol, Surf Track / surf session apps,
   Fishbrain (catch logging, and how its social layer treats spot
   privacy), iNaturalist / eBird if useful (citizen-science
   contribution loops are the closest cousin to ground-truth
   collection: what makes people contribute observations for free,
   for years?).
4. The surf-culture constraint, treated as a first-class input:
   surfers resist technology that publishes crowds or burns spots.
   Find the evidence (spot-burning controversies, camera backlash,
   apps that died on this). Any mechanic that broadcasts presence,
   ranks people publicly at a break, or shows live crowd levels is
   presumed guilty until the research acquits it.
5. Accuracy as a game resource: our reports can be graded after the
   fact (buoys, county samples, the archive, agreement across
   reporters). Research reputation systems built on verified
   accuracy (eBird reviewer tiers, Waze editor levels, Google Local
   Guides and its failure modes, Stack Overflow reputation) and
   what happens when the reward is status for being right rather
   than being frequent.

## Deliverable shape

- A mechanics inventory: each mechanic, where it ran, what it did
  to behavior, and the evidence quality behind the claim.
- A transfer table: mechanic by mechanic, does it relay into a
  surf ground-truth check-in, and in what form (kept / inverted to
  private / dropped, with the reason).
- A concrete proposal, small enough to build: the v1 game layer for
  the check-in. Name the loop (what the user does, what they get,
  what compounds), the levels or markers if any, what is NEVER
  public, and the failure mode each rule guards against. Include
  the anti-gaming rules (a check-in you can grade can be farmed;
  say how the design notices).
- The data contract: which check-in answers the game is allowed to
  need, and which it must never demand (the game serves the
  dataset, not the reverse). Include the 48-hour health follow-up:
  what citizen-science and health-diary projects learned about
  response rates and sensitivity for exactly this kind of ping.
- Kill criteria: what evidence, after one season, would say the
  game layer is not working and should be stripped back to the
  plain feedback tap we already ship.

Write for Kevin: plain, sourced, no hype. Where the record is
anecdote rather than data, label it.
