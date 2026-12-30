#!/usr/bin/env python3
"""County posting-event ledger (swarm review 1 item 8).

One versioned key table, one parser, one matcher: the scorer
(server/score_archive.py) imports these so the frozen table printed
in research/scoring-rules.md v3 clause 8 and the code cannot drift
apart silently. Changing any key is a new matcher version and a
scoring-rules amendment, never an in-place edit.

The ledger records every parsed county posting entry with its
disposition: matched (all breaks whose frozen key appears, not
just the longest-key winner), explicit no-break, or unmatched with
the text logged. A silent miss is a parsed entry with no ledger
row, or a matched break dropped from the row; the audit below
counts both and the pass bar is zero.

This is agreement and time-to-flag reporting. County postings are
a lagging, partial label (they post on samples and outlive the
water); nothing here is, or may be relabeled as, an accuracy
measure. The real water test is Rule 5.
"""

import re
import statistics
from datetime import date

MATCHER_VERSION = "county-matcher-v3-2026-12-17"
# First archive day the ledger mechanism is expected to run daily.
# The 30-future-day pass clock counts archive days on/after this
# date with zero silent misses; it is calendar-bound by design.
# Restarted by rules v3.2: the count that began 2026-12-19 held days
# whose county page was never read. Unreadable days do not count.
LEDGER_ADOPTION_DATE = "2026-12-30"
LEDGER_PASS_FUTURE_DAYS = 30

# Frozen county matcher (scoring-rules.md v3 clause 8). Keys are
# normalized substrings matched against a parsed posting entry,
# never the whole section text (boilerplate must not match).
COUNTY_MATCHER = {
    "15th Street": ["15th street"],
    "204s": ["204s"],
    "36th Street": ["36th street"],
    "40th Street": ["40th street"],
    "54th Street": ["54th street"],
    "56th Street": ["56th street"],
    "Agate Street": ["agate street"],
    "Aliso Beach": ["aliso"],
    "Blackies / Newport Pier": ["blackies", "newport pier"],
    "Bolsa Chica": ["bolsa chica"],
    "Brooks Street": ["brooks street"],
    "Church": ["church", "san mateo creek"],
    "Corona del Mar": ["corona del mar"],
    "Cottons": ["cottons", "san mateo creek"],
    "Crescent Bay": ["crescent bay"],
    "Crystal Cove": ["crystal cove"],
    "Doheny State Beach": ["doheny", "san juan creek"],
    "Huntington Cliffs": ["huntington cliffs"],
    "Huntington Pier": ["huntington pier", "huntington beach pier"],
    "Lower Trestles": ["lower trestles", "san mateo creek"],
    "Magnolia Street": ["magnolia street"],
    "Middles": ["middles", "san mateo creek"],
    "Newport Pier": ["newport pier"],
    "Newport, low 30s": ["newport low 30s", "32nd street", "30th street"],
    "Poche Beach": ["poche"],
    "River Jetties": ["river jetties", "santa ana river"],
    "Rockpile": ["rockpile"],
    "Salt Creek": ["salt creek"],
    "San Clemente Pier": ["san clemente pier"],
    "San Clemente State Beach": ["san clemente state beach"],
    "San Onofre": ["san onofre"],
    "Seal Beach Pier": ["seal beach"],
    "T-Street": ["t street", "t-street"],
    "Thalia Street": ["thalia street"],
    "The Wedge": ["the wedge"],
    "Upper Trestles": ["upper trestles", "san mateo creek"],
}
# Posting places that are explicitly not a scored break. An entry
# matching one of these is listed as no-break with this reason,
# never silently dropped (v3 clause 8).
COUNTY_NO_BREAK = {
    "broadway creek": "Broadway Creek at Laguna Main Beach is not a scored break",
    "laguna main beach": "Laguna Main Beach is not a scored break",
    "huntington harbour": "Huntington Harbour is not a scored break",
    "coral cay": "Coral Cay Beach is not a scored break",
    "newport bay": "Newport Bay is not a scored break",
    "tower harbor": "Tower Harbor Marina is not a scored break",
}
CANONICAL_BREAK = {"Blackies": "Blackies / Newport Pier",
                   "Huntington Beach Pier": "Huntington Pier"}

_BOILERPLATE = (
    "ocean and bay waters are closed when",
    "ocean and bay waters are posted with warning signs",
    "ocean or bay water advisories are issued",
    "no ocean, harbor, or bay water",
    "click a closure", "click a posting", "click an advisory",
)


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


COUNTY_SECTIONS = ("closures", "warnings", "advisories")


def sections_readable(sections):
    """True only when closures, warnings and advisories were all
    found with text. The county page always prints a sentence under
    each heading, "No ocean ... currently in effect" on a quiet day
    included, so empty text means the page was not read. It never
    means nothing was posted."""
    for name in COUNTY_SECTIONS:
        sdoc = (sections or {}).get(name) or {}
        if sdoc.get("heading_found") is False \
                or not (sdoc.get("text") or "").strip():
            return False
    return True


def county_readable(day_doc):
    """Whether an archive day holds a county page we could read. The
    Dec 19, 25 and 28 2026 files say status ok over an empty page."""
    oc = day_doc.get("ochca") or {}
    return oc.get("status") == "ok" and sections_readable(
        oc.get("sections"))


def parse_postings(day_doc):
    """Parsed county posting entries: [{text, posted_on, section}].
    Boilerplate sentences are stripped; entries are split on the
    (posted on ...) / (updated on ...) terminators the county uses.
    Residue without a date terminator is still an entry, so text
    the parser cannot date is logged, never dropped."""
    oc = day_doc.get("ochca") or {}
    entries = []
    if oc.get("status") != "ok":
        return entries
    for section, sdoc in (oc.get("sections") or {}).items():
        text = sdoc.get("text") or ""
        parts = re.split(r"(?<=[.)])\s+", text)
        kept = [p for p in parts
                if not any(p.lower().startswith(b) for b in _BOILERPLATE)
                and "currently in effect" not in p.lower()]
        blob = " ".join(kept).strip()
        if not blob:
            continue
        for m in re.finditer(
                r"(.+?)\((?:posted|updated) on (\d{1,2})/(\d{1,2})/(\d{4})\)",
                blob):
            entry_text = m.group(1).strip(" .")
            if entry_text:
                entries.append({
                    "text": entry_text, "section": section,
                    "posted_on": date(int(m.group(4)), int(m.group(2)),
                                      int(m.group(3))).isoformat()})
        residue = re.sub(r".+?\((?:posted|updated) on [^)]+\)", "",
                         blob).strip(" .")
        if residue:
            entries.append({"text": residue, "section": section,
                            "posted_on": None})
    return entries


def match_posting_all(entry_text):
    """All breaks a posting entry matches under the frozen table.

    Returns (matched_breaks, matched_keys, no_break_reason):
    matched_breaks is every break with a key in the entry (a San
    Mateo Creek posting matches all five Trestles-zone breaks the
    table lists it under; recording only one would be a silent
    miss for the other four). An explicit no-break place wins over
    break keys, as in the v3 scorer. No match at all returns the
    reason "no frozen key matched" so the caller logs the text."""
    hay = norm(entry_text)
    for key, reason in COUNTY_NO_BREAK.items():
        if key in hay:
            return [], {}, reason
    matched, keys = [], {}
    for name, ks in COUNTY_MATCHER.items():
        hits = [k for k in ks if norm(k) in hay]
        if hits:
            matched.append(name)
            keys[name] = hits
    if not matched:
        return [], {}, "no frozen key matched"
    return sorted(matched), keys, None


def match_posting(entry_text):
    """Single-break view kept for the v3 scorer API: longest key
    wins, ties broken by name. New code should use
    match_posting_all; the ledger records every matched break."""
    matched, keys, reason = match_posting_all(entry_text)
    if not matched:
        return None, reason
    matched.sort(key=lambda nm: (-max(len(norm(k)) for k in keys[nm]),
                                 nm))
    return matched[0], None


def flag_state(runoff_state, outlook_level):
    """Rule 3 flag definition (v3 clause 8): dirty/raining runoff,
    or outlook high/elevated. Unknown runoff with no outlook is
    "unknown", never "not flagged"."""
    if runoff_state in ("dirty", "raining"):
        return "flagged"
    if outlook_level in ("high", "elevated"):
        return "flagged"
    if outlook_level is not None:
        return "not_flagged"
    if runoff_state in (None, "unknown"):
        return "unknown"
    return "not_flagged"


def break_flag_rows(day_doc):
    """Canonical break -> flag state for one archive day, library
    row superseding the core duplicate (v3 clause 8)."""
    core, lib = {}, {}
    ours = (day_doc.get("ours") or {}).get("doc") or {}
    for s in ours.get("spots") or []:
        name = CANONICAL_BREAK.get(s["name"], s["name"])
        core[name] = flag_state((s.get("runoff") or {}).get("state"),
                                (s.get("outlook") or {}).get("level"))
    for b in ((day_doc.get("ours") or {}).get("library_outlooks") or {}) \
            .get("breaks") or []:
        name = CANONICAL_BREAK.get(b["name"], b["name"])
        if name in lib and b["name"] != name:
            continue
        lib[name] = flag_state(None, (b.get("outlook") or {}).get("level"))
    merged = dict(core)
    merged.update(lib)
    return merged


def ledger_rows_for_day(day_doc):
    """Ledger rows for one archive day's county section. The
    collector archives these beside the raw section text so the
    disposition of every entry is fixed as issued."""
    date_s = (day_doc.get("meta") or {}).get("date")
    rows = []
    for e in parse_postings(day_doc):
        matched, keys, reason = match_posting_all(e["text"])
        rows.append({
            "archive_date": date_s,
            "section": e["section"],
            "text": e["text"],
            "posted_on": e["posted_on"],
            "disposition": ("matched" if matched else
                            "no_break" if reason != "no frozen key matched"
                            else "unmatched"),
            "matched_breaks": matched,
            "matched_keys": keys,
            "no_break_reason": reason,
            "matcher_version": MATCHER_VERSION,
        })
    return rows


def build_ledger(days):
    """Posting-event ledger over archive days: per-day rows plus
    events deduplicated by (section, normalized text, posted_on),
    with first/last archive day seen. Agreement reporting only."""
    rows, events = [], {}
    for d in days:
        for r in ledger_rows_for_day(d):
            rows.append(r)
            key = (r["section"], norm(r["text"]), r["posted_on"])
            ev = events.setdefault(key, {
                "section": r["section"], "text": r["text"],
                "posted_on": r["posted_on"],
                "disposition": r["disposition"],
                "matched_breaks": r["matched_breaks"],
                "no_break_reason": r["no_break_reason"],
                "matcher_version": MATCHER_VERSION,
                "first_seen_archive_date": r["archive_date"],
                "last_seen_archive_date": r["archive_date"],
                "archive_days_seen": 0,
            })
            ev["last_seen_archive_date"] = r["archive_date"]
            ev["archive_days_seen"] += 1
    return {"matcher_version": MATCHER_VERSION,
            "label": "county posting-event ledger; agreement and "
                     "time-to-flag reporting, never accuracy",
            "rows": rows,
            "events": sorted(events.values(),
                             key=lambda e: (e["posted_on"] or "",
                                            e["section"], e["text"]))}


def silent_miss_audit(days):
    """Zero-silent-miss audit over archived days.

    A silent miss is any of: a parsed entry with no ledger row
    (impossible by construction, checked anyway), an entry whose
    matched breaks are not all recorded, county text at the legacy
    1500-character collector cap (suspected truncation), a county
    section that is missing/error (a hole, listed, not read as
    "no postings"), or a section whose heading was not found.
    The 30-day pass (rules v3.2) counts only days on or after
    LEDGER_ADOPTION_DATE with a readable county page. The others are
    listed as no-county-data days: neither a pass day nor a miss.
    Unmatched and no-break entries are explicit, not silent."""
    since = [d for d in days
             if d["meta"]["date"] >= LEDGER_ADOPTION_DATE]
    no_data = [d["meta"]["date"] for d in days if not county_readable(d)]
    out = _miss_counts(days)
    counted = [d for d in since if county_readable(d)]
    clean = _miss_counts(counted)["silent_misses"] == 0
    out.update({
        "count_started": LEDGER_ADOPTION_DATE,
        "no_county_data_days": no_data,
        "future_days_since_adoption": len(counted),
        "future_days_needed_for_pass": max(
            0, LEDGER_PASS_FUTURE_DAYS - len(counted)),
        "pass_30_future_days": (clean and len(counted)
                                >= LEDGER_PASS_FUTURE_DAYS),
        "label": "agreement ledger audit; never accuracy"})
    return out


def _miss_counts(days):
    ledger = build_ledger(days)
    parsed = sum(len(parse_postings(d)) for d in days)
    holes, truncation_suspects, heading_misses = [], [], []
    for d in days:
        date_s = (d.get("meta") or {}).get("date")
        oc = d.get("ochca") or {}
        if oc.get("status") != "ok":
            holes.append({"archive_date": date_s,
                          "status": oc.get("status")})
            continue
        for section, sdoc in (oc.get("sections") or {}).items():
            if sdoc.get("heading_found") is False:
                heading_misses.append({"archive_date": date_s,
                                       "section": section})
            if (sdoc.get("truncated") or
                    (sdoc.get("text_len") is None
                     and len(sdoc.get("text") or "") >= 1500)):
                truncation_suspects.append(
                    {"archive_date": date_s, "section": section,
                     "text_len": len(sdoc.get("text") or "")})
    unmatched = [r for r in ledger["rows"]
                 if r["disposition"] == "unmatched"]
    multi = [r for r in ledger["rows"] if len(r["matched_breaks"]) > 1]
    silent = (parsed - len(ledger["rows"])) + len(truncation_suspects) \
        + len(heading_misses)
    return {
        "matcher_version": MATCHER_VERSION,
        "archive_days": len(days),
        "parsed_entries": parsed,
        "ledger_rows": len(ledger["rows"]),
        "matched_rows": sum(1 for r in ledger["rows"]
                            if r["disposition"] == "matched"),
        "no_break_rows": sum(1 for r in ledger["rows"]
                             if r["disposition"] == "no_break"),
        "unmatched_rows_logged": len(unmatched),
        "unmatched_texts": sorted({r["text"] for r in unmatched}),
        "multi_break_rows": len(multi),
        "county_section_holes": holes,
        "truncation_suspects": truncation_suspects,
        "heading_misses": heading_misses,
        "silent_misses": silent,
        "pass_archived_days": silent == 0,
    }


def time_to_flag(days):
    """Time-to-flag beside the Rule 3 counts: for each matched
    posting event (break, posted_on), days from posted_on to the
    first flagged archive day (negative: our flag preceded the
    county posting date), and to the first flagged day on/after
    posted_on. Reporting only; never accuracy."""
    dates = [d["meta"]["date"] for d in days]
    flags = {d["meta"]["date"]: break_flag_rows(d) for d in days}
    events = {}
    for d in days:
        for r in ledger_rows_for_day(d):
            if not r["posted_on"]:
                continue
            for name in r["matched_breaks"]:
                events.setdefault((name, r["posted_on"]), r)
    lags, lags_after, never = [], [], 0
    per_event = []
    for (name, posted_on) in sorted(events):
        pdate = date.fromisoformat(posted_on)
        first = next((ds for ds in dates
                      if flags.get(ds, {}).get(name) == "flagged"), None)
        first_after = next(
            (ds for ds in dates if ds >= posted_on
             and flags.get(ds, {}).get(name) == "flagged"), None)
        lag = (date.fromisoformat(first) - pdate).days if first else None
        lag_after = ((date.fromisoformat(first_after) - pdate).days
                     if first_after else None)
        if lag is None:
            never += 1
        else:
            lags.append(lag)
        if lag_after is not None:
            lags_after.append(lag_after)
        per_event.append({
            "break": name, "posted_on": posted_on,
            "first_flag_archive_date": first,
            "days_first_flag_minus_posted_on": lag,
            "first_flag_on_or_after_posted": first_after,
            "days_to_flag_on_or_after_posted": lag_after,
        })
    return {
        "matched_posting_events": len(events),
        "median_days_first_flag_minus_posted_on":
            statistics.median(lags) if lags else None,
        "median_days_to_flag_on_or_after_posted":
            statistics.median(lags_after) if lags_after else None,
        "postings_never_flagged_in_archive": never,
        "events": per_event,
        "label": "time-to-flag; agreement reporting, never accuracy",
    }
