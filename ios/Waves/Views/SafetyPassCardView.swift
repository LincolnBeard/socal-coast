import SwiftUI
import UIKit

/// Moat Pillar 5: Free Coastal Safety & Spot Status Pass for Surf Schools, Lifeguards, Junior Guards & Surfrider Chapters
struct SafetyPassSheet: View {
    let evaluation: SpotEvaluation
    let tide: TideSnapshot?

    @Environment(\.dismiss) private var dismiss
    @State private var renderedShareImage: Image?

    var body: some View {
        NavigationStack {
            VStack(spacing: 20) {
                Text("Shareable widget card for surf schools, junior guard coaches, Surfrider chapters, and dawn-patrol chats.")
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 20)

                SafetyPassRenderableCard(evaluation: evaluation, tide: tide)
                    .padding(.horizontal, 16)

                if let renderedShareImage {
                    ShareLink(
                        item: renderedShareImage,
                        preview: SharePreview(
                            "\(evaluation.spot.name) · Waves Coastal Safety Pass",
                            image: renderedShareImage
                        )
                    ) {
                        Label("Share Spot & Water-Safety Pass", systemImage: "square.and.arrow.up")
                            .font(.system(size: 16, weight: .bold, design: .rounded))
                            .foregroundStyle(.white)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 14)
                            .background(WavesTheme.oceanAccent, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
                    }
                    .padding(.horizontal, 20)
                }

                Spacer()
            }
            .padding(.top, 14)
            .background(WavesTheme.darkCanvas.ignoresSafeArea())
            .navigationTitle("Coastal Safety Pass")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                }
            }
            .onAppear {
                renderCardToImage()
            }
        }
        .presentationDetents([.large])
        .preferredColorScheme(.dark)
    }

    @MainActor
    private func renderCardToImage() {
        let renderer = ImageRenderer(
            content: SafetyPassRenderableCard(evaluation: evaluation, tide: tide)
                .frame(width: 360)
                .padding(16)
                .background(WavesTheme.darkCanvas)
        )
        renderer.scale = 3.0
        if let uiImage = renderer.uiImage {
            renderedShareImage = Image(uiImage: uiImage)
        }
    }
}

struct SafetyPassRenderableCard: View {
    let evaluation: SpotEvaluation
    let tide: TideSnapshot?

    var body: some View {
        let snap = evaluation.snapshot(forHourIndex: nil)
        let runoff = evaluation.runoff

        VStack(alignment: .leading, spacing: 14) {
            HStack {
                HStack(spacing: 6) {
                    Image(systemName: "water.waves")
                        .foregroundStyle(WavesTheme.swellCyan)
                    Text("WAVES · SOCAL COAST SAFETY PASS")
                        .font(.system(size: 10.5, weight: .black, design: .rounded))
                        .foregroundStyle(WavesTheme.swellCyan)
                }
                Spacer()
                Text(Date().formatted(date: .abbreviated, time: .shortened))
                    .font(.system(size: 10, weight: .semibold))
                    .foregroundStyle(.secondary)
            }

            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 3) {
                    Text(evaluation.spot.name)
                        .font(.system(size: 22, weight: .heavy, design: .rounded))
                        .foregroundStyle(.white)
                    Text("\(evaluation.spot.area) · \(evaluation.spot.breakKind.rawValue)")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundStyle(.white.opacity(0.68))
                }
                Spacer()
                VerdictPillBadge(verdict: snap.verdict)
            }

            HStack(spacing: 16) {
                metricBlock(
                    label: "SWELL",
                    value: snap.swellFt.map { String(format: "%.1f ft", $0) } ?? "—",
                    sub: snap.periodSec.map { "@ \(Int(round($0)))s \(snap.swellDirectionText)" } ?? ""
                )
                metricBlock(
                    label: "WIND",
                    value: snap.wind.map { "\(Int(round($0.mph))) mph \($0.compass)" } ?? "Calm",
                    sub: snap.wind?.quality.rawValue ?? ""
                )
                metricBlock(
                    label: "TIDE",
                    value: tide.map { String(format: "%.1f ft", $0.currentHeightFt) } ?? "—",
                    sub: tide.map { $0.isRising ? "Rising" : "Falling" } ?? "Newport"
                )
            }

            // Water Quality & Runoff Banner
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 6) {
                    Image(systemName: runoff.state.isUnsafeForSurf ? "exclamationmark.octagon.fill" : "checkmark.seal.fill")
                        .foregroundStyle(runoff.state.isUnsafeForSurf ? WavesTheme.waterHazard : WavesTheme.verdictGood)
                    Text("WATER SAFETY: \(runoff.headlineCallout.uppercased())")
                        .font(.system(size: 11, weight: .heavy, design: .rounded))
                        .foregroundStyle(runoff.state.isUnsafeForSurf ? WavesTheme.waterHazard : WavesTheme.verdictGood)
                }
                if let bt = evaluation.spot.hydrology.publishedBacktest {
                    Text("BeachWatch backtest (\(bt.stationLabel)): \(bt.stormExceedancePercent)% storm risk · \(bt.medianClearanceDays)d median clear")
                        .font(.system(size: 11))
                        .foregroundStyle(.white.opacity(0.74))
                } else {
                    Text(evaluation.spot.hydrology.hydrologySummary)
                        .font(.system(size: 11))
                        .foregroundStyle(.white.opacity(0.74))
                }
            }
            .padding(11)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(
                (runoff.state.isUnsafeForSurf ? WavesTheme.waterHazard : WavesTheme.verdictGood).opacity(0.14),
                in: RoundedRectangle(cornerRadius: 12)
            )

            if let receipt = evaluation.receipt {
                HStack {
                    Text("Verified against NDBC Buoy \(receipt.buoyStationID) (\(String(format: "%.1f ft", receipt.measuredSwellFt)))")
                        .font(.system(size: 10.5, weight: .semibold))
                        .foregroundStyle(.white.opacity(0.7))
                    Spacer()
                    Text("DuganLabs · Free Public Coastal Utility")
                        .font(.system(size: 10, weight: .bold))
                        .foregroundStyle(.white.opacity(0.5))
                }
            }
        }
        .padding(18)
        .background(
            LinearGradient(
                colors: [
                    Color(red: 0.07, green: 0.11, blue: 0.19),
                    Color(red: 0.04, green: 0.06, blue: 0.10)
                ],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            ),
            in: RoundedRectangle(cornerRadius: 24, style: .continuous)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 24, style: .continuous)
                .strokeBorder(Color.white.opacity(0.18), lineWidth: 1)
        )
    }

    private func metricBlock(label: String, value: String, sub: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label)
                .font(.system(size: 9.5, weight: .bold))
                .foregroundStyle(.white.opacity(0.55))
            Text(value)
                .font(.system(size: 15, weight: .bold, design: .rounded))
                .foregroundStyle(.white)
            Text(sub)
                .font(.system(size: 11, weight: .medium))
                .foregroundStyle(WavesTheme.swellCyan)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Moat Pillar 3: Forecast With a Receipt — Live Buoy Verification & Ground-Truth Ledger
struct AccuracyScoreboardSheet: View {
    @Bindable var store: CoastStore
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    // Intro
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Forecasts With a Receipt")
                            .font(.system(size: 20, weight: .bold, design: .rounded))
                        Text("Surfline never publishes its daily misses. Waves compares every offshore model forecast directly against measured NDBC spectral buoys and local post-session check-ins.")
                            .font(.system(size: 13))
                            .foregroundStyle(.secondary)
                    }

                    // Live NDBC Buoy Array Status
                    VStack(alignment: .leading, spacing: 10) {
                        Text("LIVE NDBC SPECTRAL BUOYS")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundStyle(.secondary)

                        if store.buoys.isEmpty {
                            Text("Fetching live NDBC spectral feeds (46222, 46224, 46086)…")
                                .font(.system(size: 13))
                                .foregroundStyle(.secondary)
                        } else {
                            ForEach(["46222", "46224", "46086"], id: \.self) { id in
                                if let b = store.buoys[id] {
                                    HStack {
                                        VStack(alignment: .leading, spacing: 2) {
                                            Text("Buoy \(b.stationID) · \(b.stationName)")
                                                .font(.system(size: 14, weight: .bold))
                                            Text("Swell \(String(format: "%.1f ft", b.swellHeightFt ?? 0)) @ \(Int(round(b.swellPeriodSec ?? 0)))s \(b.swellDirectionLabel ?? "") · Wind wave \(String(format: "%.1f ft", b.windWaveHeightFt ?? 0))")
                                                .font(.system(size: 12))
                                                .foregroundStyle(.secondary)
                                        }
                                        Spacer()
                                        Text(String(format: "%.1f ft sig", b.significantHeightFt ?? 0))
                                            .font(.system(size: 13, weight: .bold, design: .rounded))
                                            .foregroundStyle(WavesTheme.swellCyan)
                                    }
                                    .padding(11)
                                    .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 12))
                                }
                            }
                        }
                    }
                    .padding(16)
                    .liquidGlassCard(cornerRadius: 20)

                    // Spot-by-Spot Buoy vs Model Receipts
                    VStack(alignment: .leading, spacing: 10) {
                        Text("SPOT MODEL ERROR DELTAS RIGHT NOW")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundStyle(.secondary)

                        ForEach(store.sortedEvaluations.compactMap { ev -> (String, BuoyModelReceipt)? in
                            guard let r = ev.receipt else { return nil }
                            return (ev.spot.name, r)
                        }, id: \.0) { (spotName, receipt) in
                            HStack {
                                Text(spotName)
                                    .font(.system(size: 13.5, weight: .semibold))
                                Spacer()
                                Text(receipt.deltaFormatted)
                                    .font(.system(size: 12, weight: .bold, design: .rounded))
                                    .foregroundStyle(abs(receipt.heightDeltaFt) <= 0.6 ? WavesTheme.verdictGood : WavesTheme.verdictWindow)
                            }
                            .padding(.vertical, 4)
                        }
                    }
                    .padding(16)
                    .liquidGlassCard(cornerRadius: 20)

                    // Ground-Truth Session Ledger
                    VStack(alignment: .leading, spacing: 10) {
                        HStack {
                            Text("YOUR GROUND-TRUTH SESSION LEDGER")
                                .font(.system(size: 11, weight: .bold))
                                .foregroundStyle(.secondary)
                            Spacer()
                            Text("\(store.checkIns.count) logged")
                                .font(.system(size: 11, weight: .bold))
                                .foregroundStyle(WavesTheme.swellCyan)
                        }

                        if store.checkIns.isEmpty {
                            Text("No session check-ins yet. Tap 'Check-In' on the map or exit a monitored beach geofence to start compounding your spot accuracy record.")
                                .font(.system(size: 12.5))
                                .foregroundStyle(.secondary)
                        } else {
                            ForEach(store.checkIns.prefix(15)) { entry in
                                VStack(alignment: .leading, spacing: 4) {
                                    HStack {
                                        Text(entry.spotName)
                                            .font(.system(size: 14, weight: .bold))
                                        Spacer()
                                        Text("Call: \(entry.callRating.label)")
                                            .font(.system(size: 11.5, weight: .bold))
                                            .padding(.horizontal, 8)
                                            .padding(.vertical, 3)
                                            .background(WavesTheme.oceanAccent.opacity(0.22), in: Capsule())
                                    }
                                    let tags = [
                                        entry.actualSize?.rawValue,
                                        entry.crowd?.rawValue,
                                        entry.waterSensory?.rawValue,
                                        entry.healthOutcome?.rawValue
                                    ].compactMap { $0 }
                                    if !tags.isEmpty {
                                        Text(tags.joined(separator: " · "))
                                            .font(.system(size: 12))
                                            .foregroundStyle(.secondary)
                                    }
                                    Text(entry.timestamp.formatted(date: .abbreviated, time: .shortened))
                                        .font(.system(size: 10.5))
                                        .foregroundStyle(.secondary)
                                }
                                .padding(11)
                                .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 12))
                            }
                        }
                    }
                    .padding(16)
                    .liquidGlassCard(cornerRadius: 20)
                }
                .padding(16)
            }
            .background(WavesTheme.darkCanvas.ignoresSafeArea())
            .navigationTitle("Verification Receipts")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                        .fontWeight(.semibold)
                }
            }
        }
        .presentationDetents([.medium, .large])
        .preferredColorScheme(.dark)
    }
}
