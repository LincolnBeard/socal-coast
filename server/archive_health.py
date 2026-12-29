#!/usr/bin/env python3
"""Archive provenance, completeness, and diagnostic assertions.

Batch A items 3, 5, 6, 7 (swarm review 1 items 5, 9, 10, 11):

- Provenance/health assertions per archive day, with an alarm on
  two consecutive failures. The 2026-12-13 shape (library outlooks
  empty, section status ok) must fail: empty is a labeled hole,
  never a quiet pass.
- Primary completeness with as-issued integrity: a section counts
  toward the numerator only when it was captured in the primary
  window. Late captures live in a separate labeled arm
  (meta.arm / late_arm / a .late.json salvage file) and are
  reported beside the rate, never inside it. Pass bar: at least
  97% primary section completeness over 30 primary-eligible days;
  until 30 such days exist the status is calendar-bound, with the
  counts shown.
- MOP scale-gap discriminating diagnostic with the outcome tree
  declared in advance (below). It emits ratios for discrimination
  only; no correction is fitted, and no correction factor is
  computed or published anywhere in this module.
- NWPS cycle ledger: 14-cycle and 30-day paired-comparison gates
  are calendar-bound; this counts what exists and says so.
"""

import statistics
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import county_ledger

PT = ZoneInfo("America/Los_Angeles")

EXPECTED_SECTIONS_V7 = ("ours", "nws_srf", "openmeteo", "ndbc",
                        "coops", "usgs", "ochca", "cdip_mop", "nwps")
PRIMARY_COMPLETENESS_TARGET = 0.97
PRIMARY_COMPLETENESS_DAYS = 30

# --- MOP scale-gap outcome tree, declared before the first
# ecmwf_fc archive day (2026-12-18, swarm review 1 item 5). ---
SCALE_GAP_TREE = {
    "question": "Why does the MOP forecast sit below the MOP "
                "nowcast at matched hours?",
    "near_nowcast_scale": "median ecmwf_fc/nowcast Hs ratio in "
                          "[0.90, 1.10]",
    "same_gap": "median ecmwf_fc/nowcast ratio within 0.10 of the "
                "median forecast/nowcast ratio, both below 0.90",
    "outcomes": {
        "ww3_driver_scaling": "ecmwf_fc near nowcast scale while "
                              "the WW3 forecast keeps the gap: the "
                              "gap rides the WW3 driver boundary",
        "common_offshore_input_construction":
            "ecmwf_fc shows the same gap: common offshore-input "
            "construction (partial local-sea energy) in both "
            "forecast products",
        "mixed_or_heterogeneous":
            "neither declared pattern: stratify by point, period, "
            "sector, and sea fraction before any conclusion",
        "inconclusive_insufficient":
            "fewer than 100 matched triples over fewer than 3 "
            "issue days: no outcome declared",
    },
    "no_correction": "No correction is fitted or published during "
                     "the diagnostic. A shadow challenger, if any, "
                     "is private and scored against observed "
                     "nearshore truth, never against MOP nowcast.",
    "min_nowcast_hs_m": 0.2,
    "min_matched": 100,
    "min_issue_days": 3,
}


def _section_arm(day, name):
    sec = day.get(name) or {}
    cap = sec.get("capture") or {}
    if cap.get("arm"):
        return cap["arm"]
    meta = day.get("meta") or {}
    if meta.get("arm"):
        return meta["arm"]
    return "primary"  # legacy days predate arm labeling


def expected_sections(day):
    meta = day.get("meta") or {}
    if meta.get("expected_sections"):
        return list(meta["expected_sections"])
    return [k for k, v in day.items()
            if isinstance(v, dict) and "status" in v]


def _deep_ok(day, name):
    """Section-level deep check: status ok is not enough when the
    payload is an empty shell (the Dec 13 failure shape)."""
    sec = day.get(name) or {}
    if sec.get("status") != "ok":
        return False
    if name == "ours":
        lib = sec.get("library_outlooks") or {}
        return bool(lib.get("breaks"))
    if name == "ochca":
        return county_ledger.sections_readable(sec.get("sections"))
    if name == "cdip_mop":
        pts = sec.get("points") or {}
        if not pts or not any(p.get("forecast") for p in pts.values()):
            return False
        if "scale_gap_diagnostic" in sec:
            # v7 shape: every point carries ecmwf_fc and derived
            # partitions for all three products, or the section is
            # not primary-complete however good the bulk rows are.
            return all(
                p.get("ecmwf_fc")
                and (p.get("forecast_partitions") or {}).get("rows")
                and (p.get("ecmwf_fc_partitions") or {}).get("rows")
                and (p.get("nowcast_partitions") or {}).get("rows")
                for p in pts.values())
        return True
    if name == "nwps":
        sts = sec.get("stations") or {}
        return len(sts) >= 2 and all(s.get("rows")
                                     for s in sts.values()) \
            and sec.get("complete") is not False
    if name == "openmeteo":
        return bool(sec.get("spots"))
    return True


def day_completeness(day):
    """Primary completeness for one archive day. Late-arm sections
    and the late_arm payload never count toward the numerator."""
    expected = expected_sections(day)
    primary_ok, late_ok, missing = [], [], []
    for name in expected:
        if _deep_ok(day, name) and _section_arm(day, name) == "primary":
            primary_ok.append(name)
        elif _deep_ok(day, name):
            late_ok.append(name)
        else:
            missing.append(name)
    late_arm = day.get("late_arm") or {}
    return {
        "date": (day.get("meta") or {}).get("date"),
        "expected_sections": expected,
        "primary_ok": primary_ok,
        "late_ok_not_counted": late_ok,
        "missing_or_failed": missing,
        "late_arm_sections": sorted(
            k for k, v in late_arm.items()
            if isinstance(v, dict) and v.get("status") == "ok"),
        "primary_fraction": (len(primary_ok) / len(expected)
                             if expected else None),
        "fully_primary_complete": len(primary_ok) == len(expected)
        and bool(expected),
    }


def primary_completeness(days, window_days=PRIMARY_COMPLETENESS_DAYS):
    """Rolling primary completeness over the most recent
    window_days primary-eligible archive days (meta.arm primary or
    legacy). Section-level rate is the headline; fully-complete
    days are reported beside it. Late salvage is reported
    separately and never enters the numerator."""
    eligible = [d for d in days
                if (d.get("meta") or {}).get("arm", "primary")
                == "primary"]
    window = eligible[-window_days:]
    per_day = [day_completeness(d) for d in window]
    num = sum(len(p["primary_ok"]) for p in per_day)
    den = sum(len(p["expected_sections"]) for p in per_day)
    rate = num / den if den else None
    enough = len(window) >= window_days
    return {
        "target": PRIMARY_COMPLETENESS_TARGET,
        "window_days": window_days,
        "primary_eligible_days_in_window": len(window),
        "primary_sections_ok": num,
        "primary_sections_expected": den,
        "primary_completeness": rate,
        "fully_complete_days": sum(
            1 for p in per_day if p["fully_primary_complete"]),
        "late_arm_sections_reported_separately": sum(
            len(p["late_arm_sections"]) + len(p["late_ok_not_counted"])
            for p in per_day),
        "status": ("pass" if enough and rate is not None
                   and rate >= PRIMARY_COMPLETENESS_TARGET else
                   "fail" if enough else
                   "calendar_bound_insufficient_days"),
        "per_day": per_day,
        "note": "Late captures never count toward the numerator; "
                "Dec 3/5/17-style holes stay holes however good a "
                "later salvage file is.",
    }


# ---------------- provenance / health assertions ----------------

_PROVENANCE_FIELDS = ("storm_size_in", "storm_age_days", "gauge_id",
                      "storm_source", "county_posted",
                      "model_version_hash")
_STORM_SOURCES = ("live_gauge", "storm_ledger", "none")


def _assertion(name, ok, detail):
    return {"name": name, "ok": bool(ok), "detail": detail}


def provenance_assertions(day):
    """Deep health assertions for one archive day. Returns
    {date, passed, failures, assertions}. Legacy days fail the
    fields they never archived; that is the record, not a bug."""
    meta = day.get("meta") or {}
    ours = day.get("ours") or {}
    lib = ours.get("library_outlooks") or {}
    breaks = lib.get("breaks") or []
    outlook_status = ours.get("outlook_status") or lib.get("outlook_status")
    out = []

    out.append(_assertion(
        "outlook_status_explicit", outlook_status is not None,
        f"outlook_status={outlook_status!r}"))
    out.append(_assertion(
        "library_outlooks_nonempty", bool(breaks),
        f"{len(breaks)} library break outlooks archived"))
    if outlook_status not in (None, "ok"):
        out.append(_assertion(
            "outlook_hole_is_labeled_failure", False,
            f"outlook_status={outlook_status!r} is a labeled hole, "
            "not a pass"))

    missing_fields = []
    bad_source = []
    hash_missing = 0
    for b in breaks:
        prov = b.get("provenance") or {}
        for f in _PROVENANCE_FIELDS:
            if f not in prov:
                missing_fields.append(f"{b.get('name')}:{f}")
        if prov.get("storm_source") not in _STORM_SOURCES:
            bad_source.append(b.get("name"))
        h = prov.get("model_version_hash")
        if not (isinstance(h, str) and len(h) == 64):
            hash_missing += 1
    out.append(_assertion(
        "per_break_provenance_complete",
        bool(breaks) and not missing_fields and not bad_source,
        f"{len(missing_fields)} missing field(s)"
        + (f", first: {missing_fields[0]}" if missing_fields else "")
        + (f"; bad storm_source: {bad_source}" if bad_source else "")))
    out.append(_assertion(
        "model_version_hash_present",
        bool(breaks) and hash_missing == 0,
        f"{hash_missing} break(s) without a 64-hex model version hash"))

    oc = day.get("ochca") or {}
    county_readable = county_ledger.county_readable(day)
    county_fresh = county_readable
    cap = (oc.get("capture") or {}).get("completed_at") \
        or meta.get("captured_at")
    if county_fresh and cap and meta.get("date"):
        try:
            cap_day = datetime.fromisoformat(
                cap.replace("Z", "+00:00")).astimezone(PT).date()
            county_fresh = cap_day.isoformat() == meta["date"]
        except ValueError:
            county_fresh = False
    out.append(_assertion(
        "county_fresh", county_fresh,
        f"ochca status={oc.get('status')!r}, "
        f"page readable={county_readable}, captured {cap}"))

    diag = ours.get("provenance_diagnostics") or {}
    gauges_fresh = bool(diag.get("gauge_feed_ok")) or \
        (day.get("usgs") or {}).get("status") == "ok"
    out.append(_assertion(
        "gauges_fresh", gauges_fresh,
        f"gauge_feed_ok={diag.get('gauge_feed_ok')!r}, "
        f"usgs status={(day.get('usgs') or {}).get('status')!r}"))

    comp = day_completeness(day)
    out.append(_assertion(
        "primary_complete", comp["fully_primary_complete"],
        f"primary {len(comp['primary_ok'])}/"
        f"{len(comp['expected_sections'])} sections; missing "
        f"{comp['missing_or_failed']}"))

    failures = [a["name"] for a in out if not a["ok"]]
    return {"date": meta.get("date"), "passed": not failures,
            "failures": failures, "assertions": out}


def health_sequence(days):
    """Assertions over a sequence, with the two-consecutive-failure
    alarm and archive-gap detection (yesterday present, no silent
    missing dates between first and last)."""
    per_day = [provenance_assertions(d) for d in days]
    dates = [d["meta"]["date"] for d in days if d.get("meta")]
    gaps = []
    if dates:
        cur = date.fromisoformat(dates[0])
        last = date.fromisoformat(dates[-1])
        have = set(dates)
        while cur <= last:
            if cur.isoformat() not in have:
                gaps.append(cur.isoformat())
            cur += timedelta(days=1)
    alarm = len(per_day) >= 2 and not per_day[-1]["passed"] \
        and not per_day[-2]["passed"]
    any_pair = any(not a["passed"] and not b["passed"]
                   for a, b in zip(per_day, per_day[1:]))
    return {
        "days_evaluated": len(per_day),
        "per_day": per_day,
        "missing_archive_dates": gaps,
        "alarm_two_consecutive_failures": alarm,
        "any_two_consecutive_failures": any_pair,
        "alarm_rule": "alarm when the two most recent archive days "
                      "both fail provenance/health assertions",
    }


# ---------------- MOP scale-gap diagnostic ----------------

def _median(vals):
    return statistics.median(vals) if vals else None


def mop_scale_gap_diagnostic(days):
    """Discriminating diagnostic per SCALE_GAP_TREE. Matched
    triples (WW3 forecast, ecmwf_fc, nowcast) at the same point
    and hour, nowcast as model-as-truth reference. Ratios only;
    no correction fitted or emitted."""
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        for label, p in (cd.get("points") or {}).items():
            for row in p.get("nowcast") or []:
                if row[1] is not None:
                    nowcast[(label, row[0])] = row
    triples = []
    issue_days = set()
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, p in (cd.get("points") or {}).items():
            ec = {r[0]: r for r in p.get("ecmwf_fc") or []}
            # partition rows are compact arrays; CDIP_ROW_LEGEND in
            # spectral_partitions.py names the columns
            fc_parts = {r[0]: r for r in
                        (p.get("forecast_partitions") or {}).get("rows")
                        or []}
            for row in p.get("forecast") or []:
                t, fc_hs = row[0], row[1]
                ec_row = ec.get(t)
                nc_row = nowcast.get((label, t))
                if (fc_hs is None or ec_row is None
                        or ec_row[1] is None or nc_row is None
                        or nc_row[1] < SCALE_GAP_TREE["min_nowcast_hs_m"]):
                    continue
                # Only forecast hours at/after issue count; the
                # lookback rows are not forecasts.
                issued = cd.get("forecast_issued")
                if issued and t < issued[:13]:
                    continue
                ec_issued = cd.get("ecmwf_fc_issued")
                if ec_issued and t < ec_issued[:13]:
                    continue
                sea_frac = None
                prow = fc_parts.get(t)
                if prow and prow[1]:
                    sea_m0 = sum(r[1] ** 2 for r in prow[10]
                                 if r[0] in ("wind_sea", "other_sea"))
                    sea_frac = sea_m0 / prow[1] ** 2
                triples.append({
                    "label": label, "t": t,
                    "fc_ratio": fc_hs / nc_row[1],
                    "ec_ratio": ec_row[1] / nc_row[1],
                    "nowcast_tp_s": nc_row[2],
                    "nowcast_dp_deg": nc_row[3],
                    "sea_fraction": sea_frac,
                    "archive_date": d["meta"]["date"],
                })
                issue_days.add(d["meta"]["date"])

    def summarize(rows):
        return {"n": len(rows),
                "median_fc_ratio": _median([r["fc_ratio"] for r in rows]),
                "median_ecmwf_ratio": _median(
                    [r["ec_ratio"] for r in rows])}

    strata = {}
    for label in sorted({r["label"] for r in triples}):
        strata[f"point:{label}"] = summarize(
            [r for r in triples if r["label"] == label])
    for name, pred in (
            ("period:tp_lt_8", lambda r: (r["nowcast_tp_s"] or 99) < 8),
            ("period:tp_8_12",
             lambda r: 8 <= (r["nowcast_tp_s"] or 0) <= 12),
            ("period:tp_gt_12", lambda r: (r["nowcast_tp_s"] or 0) > 12),
            ("sector:dp_180_240",
             lambda r: 180 <= (r["nowcast_dp_deg"] or -1) < 240),
            ("sector:dp_240_300",
             lambda r: 240 <= (r["nowcast_dp_deg"] or -1) < 300),
            ("sea_fraction:lt_0.25",
             lambda r: r["sea_fraction"] is not None
             and r["sea_fraction"] < 0.25),
            ("sea_fraction:0.25_0.5",
             lambda r: r["sea_fraction"] is not None
             and 0.25 <= r["sea_fraction"] <= 0.5),
            ("sea_fraction:gt_0.5",
             lambda r: r["sea_fraction"] is not None
             and r["sea_fraction"] > 0.5)):
        rows = [r for r in triples if pred(r)]
        if rows:
            strata[name] = summarize(rows)

    overall = summarize(triples)
    fc_med, ec_med = overall["median_fc_ratio"], \
        overall["median_ecmwf_ratio"]
    if (len(triples) < SCALE_GAP_TREE["min_matched"]
            or len(issue_days) < SCALE_GAP_TREE["min_issue_days"]):
        outcome = "inconclusive_insufficient"
    elif ec_med is not None and 0.90 <= ec_med <= 1.10 \
            and fc_med is not None and fc_med < 0.90:
        outcome = "ww3_driver_scaling"
    elif ec_med is not None and fc_med is not None \
            and ec_med < 0.90 and fc_med < 0.90 \
            and abs(ec_med - fc_med) <= 0.10:
        outcome = "common_offshore_input_construction"
    else:
        outcome = "mixed_or_heterogeneous"
    return {
        "outcome_tree": SCALE_GAP_TREE,
        "matched_triples": len(triples),
        "issue_days": sorted(issue_days),
        "overall": overall,
        "strata": strata,
        "outcome": outcome,
        "label": "model-as-truth diagnostic ratios; no correction "
                 "fitted or published",
    }


# ---------------- NWPS cycle ledger ----------------

def nwps_cycle_ledger(days):
    """14-cycle / 30-day gates for NWPS partitions (item 11).
    Verification-only until both gates pass and a paired
    comparison against incumbent sources is run under the
    scoring rules; nothing here promotes it."""
    cycles = {}
    max_rel = None
    archive_days = 0
    for d in days:
        nw = d.get("nwps") or {}
        if nw.get("status") != "ok":
            continue
        archive_days += 1
        for stn, s in (nw.get("stations") or {}).items():
            if s.get("cycle"):
                cycles.setdefault(stn, set()).add(s["cycle"])
            rel = s.get("max_rel_err_quadrature_vs_integral")
            if rel is not None:
                max_rel = max(max_rel or 0.0, rel)
    per_station = {stn: {"distinct_cycles": len(cs),
                         "cycles": sorted(cs)}
                   for stn, cs in sorted(cycles.items())}
    min_cycles = min((v["distinct_cycles"] for v in per_station.values()),
                     default=0)
    return {
        "archive_days_with_nwps": archive_days,
        "per_station": per_station,
        "max_rel_err_quadrature_vs_integral": max_rel,
        "derived_hs_within_2pct_of_integral":
            max_rel is not None and max_rel <= 0.02,
        "pass_14_cycles": len(per_station) >= 2 and min_cycles >= 14,
        "cycles_needed_for_14": max(0, 14 - min_cycles),
        "paired_30day_comparison": "calendar_bound_not_run",
        "status": "verification_only",
        "note": "No beat-or-match against incumbent sources, no "
                "promotion; 14 cycles then a 30-day paired "
                "comparison under the scoring rules.",
    }
