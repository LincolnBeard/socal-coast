import Foundation

enum SurfScoringEngine {
    static let rainAdvisoryThresholdInches: Double = 0.20
    static let dryWindowThresholdInches: Double = 0.01
    static let activelyRainingThresholdInches: Double = 0.02
    static let standardAdvisoryHours: Int = 72

    private static let cumulativeWindows: [(hours: Int, key: String)] = [
        (1, "1h"), (3, "3h"), (6, "6h"), (12, "12h"),
        (24, "24h"), (48, "48h"), (72, "72h"), (96, "96h")
    ]

    // MARK: - Wind & Wave Scoring (Parity with surf.js & coast.py + Water Safety Verdict Cap)

    static func classifyWind(directionDeg: Double?, mph: Double?) -> WindReading? {
        guard let mph, let directionDeg, !mph.isNaN, !directionDeg.isNaN else { return nil }
        if mph < 6.0 {
            return WindReading(mph: mph, directionDeg: directionDeg, quality: .light, severeOnshore: false)
        }
        if directionDeg >= 20.0 && directionDeg <= 130.0 {
            return WindReading(mph: mph, directionDeg: directionDeg, quality: .offshore, severeOnshore: false)
        }
        if directionDeg >= 190.0 && directionDeg <= 320.0 {
            return WindReading(mph: mph, directionDeg: directionDeg, quality: .onshore, severeOnshore: mph > 14.0)
        }
        return WindReading(mph: mph, directionDeg: directionDeg, quality: .crossShore, severeOnshore: false)
    }

    struct ScoreResult: Sendable {
        let rawScore: Int
        let effectiveScore: Int
        let rawVerdict: SurfVerdictKind
        let effectiveVerdict: SurfVerdictKind
        let reasons: [String]
    }

    static func scoreConditions(
        totalHeightFt: Double?,
        swellHeightFt: Double?,
        periodSec: Double?,
        windWaveFt: Double?,
        wind: WindReading?,
        waterUnsafe: Bool,
        waterHazardReason: String?
    ) -> ScoreResult {
        guard let sizeFt = totalHeightFt, !sizeFt.isNaN else {
            return ScoreResult(
                rawScore: 0,
                effectiveScore: 0,
                rawVerdict: .noData,
                effectiveVerdict: .noData,
                reasons: ["Swell feed unavailable right now."]
            )
        }

        var score = 100
        var reasons: [String] = []
        let displaySwell = swellHeightFt ?? sizeFt

        if sizeFt < 0.7 {
            score -= 35
            reasons.append("Swell under 1 ft, likely too small to catch much.")
        } else if displaySwell <= 3.0 && sizeFt <= 3.5 {
            reasons.append(String(format: "Swell at %.1f ft sits right in the clean 1–3 ft sweet spot.", displaySwell))
        } else if displaySwell <= 3.0 && sizeFt > 3.5 {
            score -= 25
            reasons.append(String(format: "%.1f ft groundswell mixed with %.1f ft total storm chop.", displaySwell, sizeFt))
        } else if sizeFt <= 4.5 {
            score -= 22
            reasons.append(String(format: "Solid %.1f ft swell pushing into the lineup.", displaySwell))
        } else {
            score -= 55
            reasons.append(String(format: "Heavy %.1f ft swell — serious overhead energy and strong currents.", max(displaySwell, sizeFt)))
        }

        if let ww = windWaveFt, let sw = swellHeightFt, ww >= 3.0, ww > sw {
            score -= 12
            reasons.append(String(format: "Wind waves (%.0f ft) stacked over groundswell — mixed up and peaky.", ww))
        }

        if let period = periodSec, !period.isNaN {
            if period >= 11.0 {
                reasons.append("Clean \(Int(round(period)))s groundswell period.")
            } else if period < 7.0 {
                score -= 18
                reasons.append("Short \(Int(round(period)))s period, choppy and weak.")
            }
        }

        if let wind {
            switch wind.quality {
            case .light:
                reasons.append("Glassy / light wind at \(Int(round(wind.mph))) mph.")
            case .offshore:
                reasons.append("Clean offshore wind at \(Int(round(wind.mph))) mph grooming faces.")
            case .onshore:
                score -= wind.severeOnshore ? 30 : 15
                reasons.append("Onshore wind at \(Int(round(wind.mph))) mph will rough it up.")
            case .crossShore:
                reasons.append("Cross-shore breeze at \(Int(round(wind.mph))) mph.")
            }
            if wind.mph > 22.0 {
                score -= 20
                reasons.append("Strong wind overall.")
            }
        }

        let clampedRaw = min(100, max(0, score))
        let rawVerdict: SurfVerdictKind
        if clampedRaw >= 75 {
            rawVerdict = .good
        } else if clampedRaw >= 45 {
            rawVerdict = .window
        } else {
            rawVerdict = .skip
        }

        // Persona Consensus #1 Fix: Never tell a surfer "Good to go" over active storm runoff or county postings.
        if waterUnsafe {
            let rawCallout = waterHazardReason ?? "Water quality hold: active post-rain runoff or county beach posting."
            let punctuated = rawCallout.hasSuffix(".") ? rawCallout : "\(rawCallout)."
            var cappedReasons = [punctuated]
            cappedReasons.append(contentsOf: reasons)
            return ScoreResult(
                rawScore: clampedRaw,
                effectiveScore: min(clampedRaw, 20),
                rawVerdict: rawVerdict,
                effectiveVerdict: .dirtyHold,
                reasons: cappedReasons
            )
        }

        return ScoreResult(
            rawScore: clampedRaw,
            effectiveScore: clampedRaw,
            rawVerdict: rawVerdict,
            effectiveVerdict: rawVerdict,
            reasons: reasons
        )
    }

    // MARK: - Hydrological Runoff Engine (0.20 in OC Health Threshold + BeachWatch Backtest Context)

    static func stormTotalInches(windows: [String: Double]) -> Double? {
        var vals: [Double] = ["24h", "48h", "72h"].compactMap { windows[$0] }
        if windows["72h"] == nil, let w96 = windows["96h"] {
            vals.append(w96)
        }
        return vals.max()
    }

    static func evaluateRunoff(
        spot: SurfSpot,
        gauge: RainGaugeReading?,
        countyPostingsText: String?,
        now: Date = Date()
    ) -> RunoffAssessment {
        let hydro = spot.hydrology
        let loweredPostings = (countyPostingsText ?? "").lowercased()
        let countyHit = hydro.isCreekOrRiverOutlet && hydro.countyMatchTokens.contains { loweredPostings.contains($0) }

        let countyLine: String
        if countyPostingsText == nil {
            countyLine = hydro.isCreekOrRiverOutlet
                ? "Live OC Health posting check unavailable — verify ocbeachinfo.com before paddling out."
                : "Open-coast station; check ocbeachinfo.com after storms."
        } else if countyHit {
            countyLine = "Active OC Health water-quality posting matches \(spot.name) (\(hydro.drainName ?? "outlet"))."
        } else if hydro.isCreekOrRiverOutlet {
            countyLine = "County hasn't posted an active closure here right now (not an automatic all-clear after rain)."
        } else {
            countyLine = "No OC Health advisory posted for this stretch."
        }

        guard let gauge else {
            let state: RunoffState = countyHit ? .countyPosted : .unknown
            return RunoffAssessment(
                state: state,
                stormTotalInches: nil,
                rain24hInches: 0,
                hoursRemaining: nil,
                estimatedClearDate: nil,
                gauge: nil,
                countyPostingActive: countyHit,
                countyStatusText: countyLine,
                headlineCallout: countyHit ? "Stay out: active OC Health beach posting" : "Gauge telemetry unavailable",
                detailExplanation: countyHit ? countyLine : "Nearest rain gauge did not report usable windows. Check ocbeachinfo.com."
            )
        }

        guard let stormTotal = stormTotalInches(windows: gauge.windowsInches) else {
            return RunoffAssessment(
                state: countyHit ? .countyPosted : .unknown,
                stormTotalInches: nil,
                rain24hInches: gauge.rain24hInches,
                hoursRemaining: nil,
                estimatedClearDate: nil,
                gauge: gauge,
                countyPostingActive: countyHit,
                countyStatusText: countyLine,
                headlineCallout: countyHit ? "Stay out: active OC Health posting" : "Runoff status unknown",
                detailExplanation: "No cumulative 24h–96h window reported at \(gauge.shortName) (\(String(format: "%.1f", gauge.distanceMiles)) mi \(gauge.compassDirection))."
            )
        }

        let gaugeLabel = "\(gauge.shortName) (\(String(format: "%.1f", gauge.distanceMiles)) mi \(gauge.compassDirection))"

        // 1. Actively raining over >= 0.20 in storm threshold
        if stormTotal >= rainAdvisoryThresholdInches && (gauge.windowsInches["1h"] ?? 0) >= activelyRainingThresholdInches {
            let detail = if let drain = hydro.drainName {
                "Still raining near \(gaugeLabel). The 72h clock starts when rain stops — and \(spot.name) drains \(drain), where county samples often keep failing past the clock."
            } else {
                "Still raining near \(gaugeLabel). Standard 72-hour ocean advisory clock starts once rainfall ends."
            }
            return RunoffAssessment(
                state: .raining,
                stormTotalInches: stormTotal,
                rain24hInches: gauge.rain24hInches,
                hoursRemaining: standardAdvisoryHours,
                estimatedClearDate: now.addingTimeInterval(Double(standardAdvisoryHours) * 3600),
                gauge: gauge,
                countyPostingActive: countyHit,
                countyStatusText: countyLine,
                headlineCallout: "Stay out: active rain & first-flush runoff",
                detailExplanation: detail
            )
        }

        // 2. Inside 72-hour post-storm window (>= 0.20 in)
        if stormTotal >= rainAdvisoryThresholdInches {
            var longestDryHours = 0
            for (hrs, key) in cumulativeWindows {
                if let val = gauge.windowsInches[key], val <= dryWindowThresholdInches {
                    longestDryHours = hrs
                }
            }
            let remaining = max(0, standardAdvisoryHours - longestDryHours)
            if remaining > 0 {
                let clearDate = now.addingTimeInterval(Double(remaining) * 3600)
                let fmt = DateFormatter()
                fmt.dateFormat = "EEE h a"
                let clearStr = fmt.string(from: clearDate)

                let headline = "Stay out until at least \(clearStr) (\(remaining)h left)"
                let detail = if let drain = hydro.drainName {
                    "Dirty water from \(String(format: "%.2f", stormTotal)) in storm at \(gaugeLabel). Standard 72h wait ends \(clearStr), but this break drains \(drain) where county postings lift on passing samples, not the clock. Treat 72h as a floor."
                } else {
                    "Dirty water after \(String(format: "%.2f", stormTotal)) in storm at \(gaugeLabel) (OC Health advisory threshold is 0.20 in). Expected clean around \(clearStr)."
                }

                return RunoffAssessment(
                    state: .dirty,
                    stormTotalInches: stormTotal,
                    rain24hInches: gauge.rain24hInches,
                    hoursRemaining: remaining,
                    estimatedClearDate: clearDate,
                    gauge: gauge,
                    countyPostingActive: countyHit,
                    countyStatusText: countyLine,
                    headlineCallout: headline,
                    detailExplanation: detail
                )
            }
        }

        // 3. County posting still active even after 72h clock
        if countyHit {
            return RunoffAssessment(
                state: .countyPosted,
                stormTotalInches: stormTotal,
                rain24hInches: gauge.rain24hInches,
                hoursRemaining: nil,
                estimatedClearDate: nil,
                gauge: gauge,
                countyPostingActive: true,
                countyStatusText: countyLine,
                headlineCallout: "Hold: OC Health posting still in effect",
                detailExplanation: "Past the 72h rain clock, but \(spot.name) drains \(hydro.drainName ?? "creek outlet") and OC Health lifts advisories only after passing lab samples."
            )
        }

        // 4. Clean / dry
        let headline = hydro.isCreekOrRiverOutlet
            ? "Past 72h rain window · Check county outlet status"
            : "Water clean · Under 0.20 in rain threshold"
        let detail = if let drain = hydro.drainName {
            "\(String(format: "%.2f", stormTotal)) in over 72h at \(gaugeLabel) is below the 0.20 in county rain threshold. Drains \(drain) — avoid surfing directly in front of flowing creek outlets."
        } else {
            "Clean water outlook: \(String(format: "%.2f", stormTotal)) in over 72h at \(gaugeLabel) is under OC Health's 0.20 in rain advisory threshold."
        }

        return RunoffAssessment(
            state: .clean,
            stormTotalInches: stormTotal,
            rain24hInches: gauge.rain24hInches,
            hoursRemaining: nil,
            estimatedClearDate: nil,
            gauge: gauge,
            countyPostingActive: false,
            countyStatusText: countyLine,
            headlineCallout: headline,
            detailExplanation: detail
        )
    }

    // MARK: - Civil Daylight Best Window & Morning Glass Window

    static func bestWindow(in dayBars: [HourlySurfPoint], minimumHourOfDay: Int) -> BestSurfWindow? {
        // Restrict strictly to civil daylight (6 AM .. 7 PM) and hours >= minimumHourOfDay
        let eligible = dayBars.filter { pt in
            let hr = pt.hourIndex % 24
            return pt.isDaylight && hr >= max(6, minimumHourOfDay) && hr <= 19
        }
        guard eligible.count >= 3 else {
            guard let top = eligible.max(by: { $0.effectiveScore < $1.effectiveScore }) else { return nil }
            let h = top.hourIndex % 24
            return BestSurfWindow(startHour: h, endHour: h + 1, averageScore: Double(top.effectiveScore), isCleanWindow: top.effectiveScore >= 45)
        }

        var bestIdx = 0
        var bestAvg = -1.0
        for i in 0..<(eligible.count - 2) {
            let h0 = eligible[i].hourIndex % 24
            let h2 = eligible[i + 2].hourIndex % 24
            guard h2 - h0 == 2 else { continue }
            let avg = Double(eligible[i].effectiveScore + eligible[i + 1].effectiveScore + eligible[i + 2].effectiveScore) / 3.0
            if avg > bestAvg {
                bestAvg = avg
                bestIdx = i
            }
        }
        let start = eligible[bestIdx].hourIndex % 24
        return BestSurfWindow(startHour: start, endHour: start + 3, averageScore: bestAvg, isCleanWindow: bestAvg >= 45.0)
    }

    static func morningGlassWindow(todayBars: [HourlySurfPoint]) -> GlassWindowSummary? {
        let morning = todayBars.filter {
            let h = $0.hourIndex % 24
            return h >= 6 && h <= 15
        }
        guard !morning.isEmpty else { return nil }

        var lastGlassyHour: Int?
        for pt in morning {
            let h = pt.hourIndex % 24
            if let w = pt.wind, (w.quality == .light || w.quality == .offshore || w.mph <= 7.0) {
                lastGlassyHour = h
            } else if lastGlassyHour != nil {
                return GlassWindowSummary(
                    closesAtHour: h,
                    summaryText: "Glass window holds until \(formatHour(h)), then \(Int(round(pt.wind?.mph ?? 10))) mph \(pt.wind?.compass ?? "SW") breeze."
                )
            }
        }

        if let last = lastGlassyHour {
            if last >= 14 {
                return GlassWindowSummary(closesAtHour: nil, summaryText: "Glassy / light winds expected through the afternoon.")
            }
            return GlassWindowSummary(closesAtHour: last + 1, summaryText: "Clean morning window through \(formatHour(last + 1)).")
        }

        return GlassWindowSummary(closesAtHour: nil, summaryText: "Breezy from dawn — seek kelp or jetty wind shelter.")
    }

    static func formatHour(_ hour24: Int) -> String {
        let h = ((hour24 % 24) + 24) % 24
        let twelve = ((h + 11) % 12) + 1
        let ampm = h < 12 ? "AM" : "PM"
        return "\(twelve) \(ampm)"
    }
}
