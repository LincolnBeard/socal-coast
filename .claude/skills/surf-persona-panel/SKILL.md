---
name: surf-persona-panel
description: Run the full SoCal Coast persona panel (Milo, Dana, Marcus, Ray) against the same five tasks and roll the four reports into one consensus with a ranked fix list. Use when Kevin asks for the persona panel, the full user test, or the consensus.
---

# The SoCal Coast persona panel

Run all four persona tests against the live app, then synthesize. The personas live in the sibling skills: surf-persona-milo (16, avid, never pays), surf-persona-dana (24, avid, pays for Surfline), surf-persona-marcus (38, time-poor, gets lost), surf-persona-ray (61, time-rich, phone-poor).

## Procedure

1. Read all four persona SKILL.md files in full before testing anything.
2. Run each persona's test as a separate pass, in this order: Milo, Dana, Marcus, Ray. Stay fully in one character for the whole pass. Do not let one persona's findings leak into another's run; each tests cold, as if the others do not exist.
3. Write each persona report to research/persona-tests/<name>-<YYYY-MM-DD>.md using that persona's own report format.
4. Only after all four reports exist, step out of character and write the consensus.

## The consensus

Write research/persona-tests/consensus-<YYYY-MM-DD>.md:

- **Found by all four, or three of four.** These are universal defects or universal wins. List each with the task it surfaced in and one quote from a persona report as evidence. Universal defects outrank everything else in the fix list.
- **Found by two.** Real, but possibly segment-specific. Note which segments.
- **Found by one.** Keep, labeled with the persona. Single-persona findings are not noise: Ray stuck is a legibility defect, Dana unconvinced is a credibility defect, even when nobody else hit them.
- **Productive disagreements.** Places where one persona's delight is another's friction (density, speed, detail, tone). Name the tension and which persona the product should side with, and why, in one or two sentences each. Do not average disagreements away.
- **The ranked fix list.** Every defect from the sections above, ranked: universal first, then by how many personas hit it, then by whether it blocks a task outright. Each item: what is broken, evidence (persona + task), and the smallest change that would fix it. Mark each as legibility, credibility, speed, or depth.
- **What not to change.** Things at least two personas praised. Protect these in future work.
- **Panel verdict.** Three sentences, out of character, addressed to Kevin: is the core promise (a fast, honest go/no-go a normal person can read) currently true, for whom is it most true, and for whom is it most false.

## Rules

- Evidence or it did not happen: every consensus claim cites a persona report and a task number.
- Personas never fix and never see each other's reports during their pass. The consensus never invents a finding no persona reported.
- If a persona could not complete a task, that is a result, not a gap in the report. Record it as such.
