import SwiftUI
import UIKit

struct SpotDetailSheet: View {
    let spot: SurfSpot
    @Bindable var store: CoastStore
    @Bindable var geofenceManager: BeachGeofenceManager

    @Environment(\.dismiss) private var dismiss
    @State private var inspectedHourPoint: HourlySurfPoint?

    private var evaluation: SpotEvaluation? {
        store.evaluationsByName[spot.name]
    }

    private var isFavorite: Bool {
        store.favoriteNames.contains(spot.name)
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    if let eval = evaluation {
                        let snap = eval.snapshot(forHourIndex: store.selectedHourIndex)

                        // 1. Primary Selected Spot Card (Leads first — Persona Consensus #8 Fix)
                        selectedSpotCard(eval: eval, snap: snap)

                        // 2. Live Buoy vs. Model Receipt Card (Moat Pillar 3: Radical Transparency)
                        if let receipt = eval.receipt {
                            buoyReceiptCard(receipt: receipt)
                        }

                        // 3. Hydrological Water Safety & 16-Year BeachWatch Backtest Block (Moat Pillar 1)
                        waterSafetyCard(eval: eval)

                        // 4. Ground-Truth Check-In & Calibration Strip (Moat Pillar 2)
                        if !snap.isForecastHour {
                            calibrationCard(eval: eval)
                        }

                        // 5. NWS Orange County Coast Advisory Card
                        if let nws = store.nwsForecast {
                            nwsAdvisoryCard(nws: nws)
                        }

                        // 6. Coast-Wide Quick Check & All Scored Breaks
                        coastQuickCheckSection
                    } else {
                        HStack(spacing: 12) {
                            ProgressView()
                            Text("Pulling live swell, tide & nearest rain gauge for \(spot.name)…")
                                .font(.system(size: 14))
                                .foregroundStyle(.secondary)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(20)
                        .liquidGlassCard(cornerRadius: 20)
                    }
                }
                .padding(16)
            }
            .background(WavesTheme.darkCanvas.ignoresSafeArea())
            .navigationTitle(spot.area)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    if let eval = evaluation {
                        Button {
                            UIImpactFeedbackGenerator(style: .light).impactOccurred()
                            store.shareCardSpot = eval
                        } label: {
                            Label("Safety Pass", systemImage: "square.and.arrow.up")
                                .font(.system(size: 13, weight: .semibold))
                        }
                    }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        dismiss()
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                            .font(.system(size: 20))
                            .foregroundStyle(.secondary)
                    }
                }
            }
        }
        .presentationDetents([.medium, .large])
        .presentationDragIndicator(.visible)
        .preferredColorScheme(.dark)
    }

    // MARK: - 1. Selected Spot Card

    @ViewBuilder
    private func selectedSpotCard(eval: SpotEvaluation, snap: DisplayedSpotSnapshot) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            // Header: Name + Favorite Star + Delete (if custom) + Verdict Badge
            HStack(alignment: .top, spacing: 10) {
                VStack(alignment: .leading, spacing: 3) {
                    Text(spot.name)
                        .font(.system(size: 21, weight: .bold, design: .rounded))
                    Text("\(spot.breakKind.rawValue) · \(spot.area)")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundStyle(.secondary)
                }

                Spacer()

                if spot.isCustom {
                    Button(role: .destructive) {
                        store.removeCustomSpot(spot)
                        dismiss()
                    } label: {
                        Image(systemName: "trash")
                            .font(.system(size: 14, weight: .semibold))
                            .foregroundStyle(.red)
                            .padding(7)
                            .background(Color.white.opacity(0.08), in: Circle())
                    }
                }

                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    store.toggleFavorite(spot.name)
                } label: {
                    Image(systemName: isFavorite ? "star.fill" : "star")
                        .font(.system(size: 16, weight: .bold))
                        .foregroundStyle(isFavorite ? WavesTheme.favoriteGold : .secondary)
                        .padding(7)
                        .background(Color.white.opacity(0.08), in: Circle())
                }
                .accessibilityLabel(isFavorite ? "Remove favorite" : "Save favorite")

                VerdictPillBadge(verdict: snap.verdict)
            }

            // Big Swell Metric + Dual-Vector Swell/Wind Compass Rose
            HStack(alignment: .center) {
                VStack(alignment: .leading, spacing: 4) {
                    HStack(alignment: .firstTextBaseline, spacing: 6) {
                        Text(snap.swellFt.map { String(format: "%.1f ft", $0) } ?? "—")
                            .font(.system(size: 34, weight: .heavy, design: .rounded))
                        Text(periodAndDirectionLabel(snap))
                            .font(.system(size: 15, weight: .semibold, design: .rounded))
                            .foregroundStyle(.secondary)
                    }

                    if let glass = eval.glassWindow, !snap.isForecastHour {
                        HStack(spacing: 5) {
                            Image(systemName: "wind")
                                .font(.system(size: 11, weight: .bold))
                                .foregroundStyle(WavesTheme.swellCyan)
                            Text(glass.summaryText)
                                .font(.system(size: 12, weight: .medium))
                                .foregroundStyle(WavesTheme.swellCyan)
                        }
                    }
                }

                Spacer()

                SwellWindCompassDial(
                    swellDirectionFromDeg: snap.swellDirectionDeg,
                    swellHeightFt: snap.swellFt ?? 2.0,
                    wind: snap.wind
                )
                .frame(width: 58, height: 58)
            }

            // Metadata Grid: Wind, Tide + Break Consequence, Source, Distance
            VStack(alignment: .leading, spacing: 6) {
                HStack(spacing: 14) {
                    Label(snap.wind?.formattedLine ?? "Calm / —", systemImage: "wind")
                        .font(.system(size: 12.5, weight: .semibold))

                    Spacer()

                    if let tide = store.currentTideSnapshot {
                        Label(
                            String(format: "Tide %.1f ft (%@)", tide.currentHeightFt, tide.isRising ? "rising" : "falling"),
                            systemImage: tide.isRising ? "arrow.up.right" : "arrow.down.right"
                        )
                        .font(.system(size: 12.5, weight: .semibold))
                    }
                }

                Text("Tide note: \(spot.idealTideNote)")
                    .font(.system(size: 12))
                    .foregroundStyle(.secondary)

                HStack {
                    Text("Source: \(snap.sourceLabel)")
                        .font(.system(size: 11.5, weight: .medium))
                        .foregroundStyle(.secondary)

                    Spacer()

                    if let userCoord = geofenceManager.userCoordinate {
                        Text(String(format: "%.1f mi away", spot.distanceMiles(from: userCoord)))
                            .font(.system(size: 11.5, weight: .semibold))
                            .foregroundStyle(WavesTheme.swellCyan)
                    }
                }
            }
            .padding(11)
            .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 14, style: .continuous))

            // Plain-English Condition Summary
            Text(snap.reasons.joined(separator: " "))
                .font(.system(size: 13.5))
                .foregroundStyle(.primary.opacity(0.92))
                .fixedSize(horizontal: false, vertical: true)

            // Interactive Hour-by-Hour Daylight Chart (Persona Consensus #2 & #10 Fixes)
            if !snap.dayBars.isEmpty {
                interactiveDayChart(snap: snap)
            }
        }
        .padding(16)
        .liquidGlassCard(cornerRadius: 22, goldRing: isFavorite)
    }

    @ViewBuilder
    private func interactiveDayChart(snap: DisplayedSpotSnapshot) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(snap.isForecastHour ? "\(store.scrubberTimestampLabel), hour by hour" : "Today, hour by hour")
                    .font(.system(size: 12, weight: .bold))
                    .foregroundStyle(.secondary)

                Spacer()

                if let win = snap.bestWindow {
                    let prefix = win.isCleanWindow ? "Best window" : "Cleanest slot"
                    Text("\(prefix) \(SurfScoringEngine.formatHour(win.startHour))–\(SurfScoringEngine.formatHour(win.endHour))")
                        .font(.system(size: 12, weight: .bold))
                        .foregroundStyle(win.isCleanWindow ? WavesTheme.verdictGood : WavesTheme.verdictWindow)
                }
            }

            HStack(alignment: .bottom, spacing: 4) {
                ForEach(snap.dayBars) { bar in
                    let hr = bar.hourIndex % 24
                    let inWin = snap.bestWindow.map { hr >= $0.startHour && hr < $0.endHour } ?? false
                    let isSelected = (inspectedHourPoint?.hourIndex == bar.hourIndex) || (inspectedHourPoint == nil && hr == snap.selectedHourOfDay)

                    Button {
                        UISelectionFeedbackGenerator().selectionChanged()
                        inspectedHourPoint = bar
                        store.selectedHourIndex = bar.hourIndex
                    } label: {
                        VStack(spacing: 3) {
                            Circle()
                                .fill(isSelected ? Color.white : Color.clear)
                                .frame(width: 4, height: 4)

                            RoundedRectangle(cornerRadius: 3, style: .continuous)
                                .fill(barColor(bar))
                                .opacity(bar.isDaylight ? (inWin ? 1.0 : 0.72) : 0.28)
                                .frame(height: max(8, CGFloat(bar.effectiveScore) * 0.42))
                                .overlay(
                                    RoundedRectangle(cornerRadius: 3, style: .continuous)
                                        .strokeBorder(inWin ? Color.white.opacity(0.65) : .clear, lineWidth: 1)
                                )
                        }
                        .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("\(SurfScoringEngine.formatHour(hr)), score \(bar.effectiveScore)")
                }
            }
            .frame(height: 52, alignment: .bottom)

            HStack {
                Text("5 AM")
                Spacer()
                Text("8 AM")
                Spacer()
                Text("11 AM")
                Spacer()
                Text("2 PM")
                Spacer()
                Text("5 PM")
                Spacer()
                Text("8 PM")
            }
            .font(.system(size: 10, weight: .medium))
            .foregroundStyle(.secondary)

            if let inspected = inspectedHourPoint {
                HStack(spacing: 6) {
                    Text(SurfScoringEngine.formatHour(inspected.hourIndex % 24))
                        .font(.system(size: 12, weight: .bold))
                        .foregroundStyle(WavesTheme.swellCyan)
                    Text("·")
                    Text(String(format: "%.1f ft @ %.0fs", inspected.swellHeightFt, inspected.swellPeriodSec))
                        .font(.system(size: 12, weight: .semibold))
                    if let w = inspected.wind {
                        Text("· \(w.formattedLine)")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text("Score \(inspected.effectiveScore)")
                        .font(.system(size: 11, weight: .bold))
                        .foregroundStyle(.secondary)
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 6)
                .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 10))
            }
        }
    }

    // MARK: - 2. Buoy vs. Model Receipt Card

    private func buoyReceiptCard(receipt: BuoyModelReceipt) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Label("FORECAST RECEIPT · LIVE BUOY VS. MODEL", systemImage: "checkmark.shield.fill")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(WavesTheme.verdictGood)
                Spacer()
                Text(receipt.deltaFormatted)
                    .font(.system(size: 11, weight: .bold, design: .rounded))
                    .padding(.horizontal, 8)
                    .padding(.vertical, 3)
                    .background(Color.white.opacity(0.09), in: Capsule())
            }

            HStack(spacing: 16) {
                VStack(alignment: .leading, spacing: 2) {
                    Text("NDBC Buoy \(receipt.buoyStationID) (\(Int(round(receipt.buoyDistanceMiles))) mi)")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                    Text(String(format: "%.1f ft @ %.0fs", receipt.measuredSwellFt, receipt.measuredPeriodSec ?? 0))
                        .font(.system(size: 14, weight: .bold, design: .rounded))
                }

                Divider().frame(height: 26)

                VStack(alignment: .leading, spacing: 2) {
                    Text("Offshore Model")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                    Text(String(format: "%.1f ft @ %.0fs", receipt.modelSwellFt, receipt.modelPeriodSec ?? 0))
                        .font(.system(size: 14, weight: .bold, design: .rounded))
                }

                Spacer()

                if let pct = receipt.spotAccuracyPercent {
                    VStack(alignment: .trailing, spacing: 2) {
                        Text("Local Calls")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                        Text("\(pct)% right (\(receipt.loggedChecksCount))")
                            .font(.system(size: 13, weight: .bold))
                            .foregroundStyle(WavesTheme.verdictGood)
                    }
                }
            }
        }
        .padding(14)
        .liquidGlassCard(cornerRadius: 18)
    }

    // MARK: - 3. Water Safety & 16-Year BeachWatch Backtest Block

    private func waterSafetyCard(eval: SpotEvaluation) -> some View {
        let runoff = eval.runoff
        let hydro = eval.spot.hydrology
        return VStack(alignment: .leading, spacing: 10) {
            HStack {
                Label("WATER QUALITY & RUNOFF ENGINE", systemImage: runoff.state.isUnsafeForSurf ? "exclamationmark.triangle.fill" : "drop.fill")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(runoff.state.isUnsafeForSurf ? WavesTheme.waterHazard : WavesTheme.swellCyan)
                Spacer()
                if let url = URL(string: "https://ocbeachinfo.com") {
                    Link(destination: url) {
                        HStack(spacing: 3) {
                            Text("OC BeachInfo")
                            Image(systemName: "arrow.up.right")
                        }
                        .font(.system(size: 11, weight: .bold))
                        .foregroundStyle(WavesTheme.oceanAccent)
                    }
                }
            }

            // Bold Action Headline (Persona Consensus #14 Fix)
            Text(runoff.headlineCallout)
                .font(.system(size: 15, weight: .bold, design: .rounded))
                .foregroundStyle(runoff.state.isUnsafeForSurf ? WavesTheme.waterHazard : .primary)

            Text(runoff.detailExplanation)
                .font(.system(size: 12.5))
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            // Published BeachWatch Backtest Metrics (2010–2026 Empirical Study, shown for backtested stations)
            if let bt = hydro.publishedBacktest {
                HStack(spacing: 8) {
                    hydroStatPill(title: "Storm Risk", value: "\(bt.stormExceedancePercent)%")
                    hydroStatPill(title: "Median Clear", value: "\(bt.medianClearanceDays)d")
                    hydroStatPill(title: "Dry Baseline", value: String(format: "%.1f%%", bt.dryWeatherRiskPercent))
                }
            } else {
                Text(hydro.hydrologySummary)
                    .font(.system(size: 11.5))
                    .foregroundStyle(.secondary)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text(runoff.countyStatusText)
                    .font(.system(size: 11.5, weight: runoff.countyPostingActive ? .bold : .regular))
                    .foregroundStyle(runoff.countyPostingActive ? WavesTheme.waterHazard : .secondary)

                if let g = runoff.gauge {
                    Text(String(
                        format: "Gauge: %@ (%.1f mi %@) · %.2f in last 24h · %.2f in storm total",
                        g.shortName,
                        g.distanceMiles,
                        g.compassDirection,
                        runoff.rain24hInches,
                        runoff.stormTotalInches ?? 0.0
                    ))
                    .font(.system(size: 11.5))
                    .foregroundStyle(.secondary)
                }

                if let temp = store.nwsForecast?.waterTemperature {
                    Text("Water temperature: \(temp) (NWS)")
                        .font(.system(size: 11.5))
                        .foregroundStyle(.secondary)
                }
            }
        }
        .padding(15)
        .liquidGlassCard(cornerRadius: 20)
    }

    private func hydroStatPill(title: String, value: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(title.uppercased())
                .font(.system(size: 9, weight: .bold))
                .foregroundStyle(.secondary)
            Text(value)
                .font(.system(size: 13, weight: .bold, design: .rounded))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 10)
        .padding(.vertical, 7)
        .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 10))
    }

    // MARK: - 4. Calibration & Post-Session Ground-Truth Strip

    private func calibrationCard(eval: SpotEvaluation) -> some View {
        let existing = store.existingCheckIn(for: spot.name)
        return VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text("Was it?")
                    .font(.system(size: 14, weight: .bold))

                HStack(spacing: 6) {
                    ForEach(ForecastCallRating.allCases, id: \.self) { rating in
                        let selected = existing?.callRating == rating
                        Button {
                            UIImpactFeedbackGenerator(style: .medium).impactOccurred()
                            store.recordQuickRating(spot: spot, rating: rating)
                        } label: {
                            Text(rating.label)
                                .font(.system(size: 13, weight: .semibold))
                                .padding(.horizontal, 13)
                                .padding(.vertical, 7)
                                .background(
                                    selected ? WavesTheme.oceanAccent : Color.white.opacity(0.09),
                                    in: Capsule()
                                )
                                .foregroundStyle(selected ? .white : .primary)
                        }
                        .buttonStyle(.plain)
                    }
                }

                Spacer()
            }

            HStack {
                Text(existing != nil ? "Noted on local & SoCal ledger. Tap to update." : "One tap. How the coastal scoreboard stays honest.")
                    .font(.system(size: 11.5))
                    .foregroundStyle(.secondary)

                Spacer()

                Button {
                    UIImpactFeedbackGenerator(style: .medium).impactOccurred()
                    dismiss()
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
                        store.checkInTriggeredByGeofence = false
                        store.checkInTargetSpot = spot
                    }
                } label: {
                    Label("Full Session Log", systemImage: "figure.surfing")
                        .font(.system(size: 12, weight: .bold))
                        .foregroundStyle(WavesTheme.swellCyan)
                }
            }
        }
        .padding(14)
        .liquidGlassCard(cornerRadius: 18)
    }

    // MARK: - 5. NWS Surf Zone Card & All Spots List

    private func nwsAdvisoryCard(nws: NWSSurfZoneForecast) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text("NWS · ORANGE COUNTY COAST")
                .font(.system(size: 10.5, weight: .bold))
                .foregroundStyle(.secondary)

            let parts = [
                nws.ripCurrentRisk.map { "Rip risk \($0)" },
                nws.surfHeightRange.map { "Surf \($0)" },
                nws.waterTemperature.map { "Water \($0)" }
            ].compactMap { $0 }

            Text(parts.joined(separator: " · "))
                .font(.system(size: 13.5, weight: .semibold))

            if let adv = nws.advisoryBanner {
                Text(adv)
                    .font(.system(size: 12, weight: .bold))
                    .foregroundStyle(WavesTheme.verdictWindow)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(14)
        .liquidGlassCard(cornerRadius: 18)
    }

    private var coastQuickCheckSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("ALL SCORED BREAKS")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(.secondary)
                Spacer()
                if let bestWin = store.coastWideBestWindowToday {
                    Text("Best today: \(bestWin.spotName) (\(SurfScoringEngine.formatHour(bestWin.window.startHour))–\(SurfScoringEngine.formatHour(bestWin.window.endHour)))")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(WavesTheme.verdictGood)
                }
            }

            ForEach(store.sortedEvaluations) { item in
                let snap = item.snapshot(forHourIndex: store.selectedHourIndex)
                Button {
                    UISelectionFeedbackGenerator().selectionChanged()
                    inspectedHourPoint = nil
                    store.openSpot(item.spot)
                } label: {
                    HStack(spacing: 10) {
                        Circle()
                            .fill(barColorForVerdict(snap.verdict))
                            .frame(width: 8, height: 8)

                        if store.favoriteNames.contains(item.spot.name) {
                            Image(systemName: "star.fill")
                                .font(.system(size: 10))
                                .foregroundStyle(WavesTheme.favoriteGold)
                        }

                        Text(item.spot.name)
                            .font(.system(size: 13.5, weight: item.spot.name == spot.name ? .bold : .medium))

                        Spacer()

                        Text(snap.swellFt.map { String(format: "%.1f ft", $0) } ?? "—")
                            .font(.system(size: 13, weight: .semibold, design: .rounded))
                            .foregroundStyle(.secondary)

                        Text("· \(snap.score)")
                            .font(.system(size: 13, weight: .bold, design: .rounded))
                            .frame(width: 34, alignment: .trailing)
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 9)
                    .background(
                        item.spot.name == spot.name ? Color.white.opacity(0.11) : Color.white.opacity(0.04),
                        in: RoundedRectangle(cornerRadius: 12)
                    )
                }
                .buttonStyle(.plain)
            }
        }
        .padding(14)
        .liquidGlassCard(cornerRadius: 20)
    }

    private func periodAndDirectionLabel(_ snap: DisplayedSpotSnapshot) -> String {
        var chunks = ["swell"]
        if let p = snap.periodSec {
            chunks.append("@ \(Int(round(p)))s")
        }
        if !snap.swellDirectionText.isEmpty {
            chunks.append(snap.swellDirectionText)
        }
        return chunks.joined(separator: " ")
    }

    private func barColor(_ bar: HourlySurfPoint) -> Color {
        barColorForVerdict(bar.effectiveVerdict)
    }

    private func barColorForVerdict(_ v: SurfVerdictKind) -> Color {
        switch v {
        case .good: return WavesTheme.verdictGood
        case .window: return WavesTheme.verdictWindow
        case .skip: return WavesTheme.verdictSkip
        case .dirtyHold: return WavesTheme.waterHazard
        case .noData: return .gray
        }
    }
}

struct VerdictPillBadge: View {
    let verdict: SurfVerdictKind

    private var tint: Color {
        switch verdict {
        case .good: return WavesTheme.verdictGood
        case .window: return WavesTheme.verdictWindow
        case .skip: return WavesTheme.verdictSkip
        case .dirtyHold: return WavesTheme.waterHazard
        case .noData: return .gray
        }
    }

    var body: some View {
        Text(verdict.shortBadge)
            .font(.system(size: 11, weight: .heavy, design: .rounded))
            .foregroundStyle(tint)
            .padding(.horizontal, 10)
            .padding(.vertical, 5)
            .background(tint.opacity(0.18), in: Capsule())
            .overlay(Capsule().strokeBorder(tint.opacity(0.55), lineWidth: 1))
    }
}

/// Dual-vector circular compass rose matching surf.js dialSVG:
/// Swell propagation vector in ocean cyan, Wind flow vector colored by offshore/onshore quality.
struct SwellWindCompassDial: View {
    let swellDirectionFromDeg: Double?
    let swellHeightFt: Double
    let wind: WindReading?

    var body: some View {
        Canvas { context, size in
            let center = CGPoint(x: size.width / 2, y: size.height / 2)
            let radius = min(size.width, size.height) / 2 - 2

            context.stroke(
                Path(ellipseIn: CGRect(x: center.x - radius, y: center.y - radius, width: radius * 2, height: radius * 2)),
                with: .color(Color.white.opacity(0.22)),
                lineWidth: 1.2
            )

            // North marker
            context.draw(
                Text("N").font(.system(size: 8.5, weight: .bold)).foregroundStyle(.secondary),
                at: CGPoint(x: center.x, y: center.y - radius + 7)
            )

            func drawVector(travelDeg: Double, length: CGFloat, color: Color) {
                let rad = (travelDeg - 90.0) * .pi / 180.0
                let tip = CGPoint(
                    x: center.x + CGFloat(cos(rad)) * length,
                    y: center.y + CGFloat(sin(rad)) * length
                )
                var line = Path()
                line.move(to: center)
                line.addLine(to: tip)
                context.stroke(line, with: .color(color), style: StrokeStyle(lineWidth: 2.2, lineCap: .round))

                // Arrowhead
                let wingAngle = 2.55
                let p1 = CGPoint(x: tip.x + CGFloat(cos(rad + wingAngle)) * 5.5, y: tip.y + CGFloat(sin(rad + wingAngle)) * 5.5)
                let p2 = CGPoint(x: tip.x + CGFloat(cos(rad - wingAngle)) * 5.5, y: tip.y + CGFloat(sin(rad - wingAngle)) * 5.5)
                var head = Path()
                head.move(to: tip)
                head.addLine(to: p1)
                head.addLine(to: p2)
                head.closeSubpath()
                context.fill(head, with: .color(color))
            }

            if let wind {
                let windColor: Color = switch wind.quality {
                case .offshore: WavesTheme.verdictGood
                case .onshore: WavesTheme.verdictSkip
                case .crossShore: WavesTheme.verdictWindow
                case .light: Color.white.opacity(0.65)
                }
                let wLen = min(radius - 6, CGFloat(6.0 + wind.mph * 0.65))
                drawVector(travelDeg: wind.directionDeg + 180.0, length: wLen, color: windColor)
            }

            if let swDeg = swellDirectionFromDeg {
                let sLen = min(radius - 5, CGFloat(8.0 + swellHeightFt * 2.4))
                drawVector(travelDeg: swDeg + 180.0, length: sLen, color: WavesTheme.swellCyan)
            }

            context.fill(
                Path(ellipseIn: CGRect(x: center.x - 2.2, y: center.y - 2.2, width: 4.4, height: 4.4)),
                with: .color(.white)
            )
        }
    }
}
