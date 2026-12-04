import SwiftUI
import UIKit

struct LayersAndMoatDrawer: View {
    @Bindable var store: CoastStore
    @Bindable var geofenceManager: BeachGeofenceManager

    @Environment(\.dismiss) private var dismiss
    @State private var selectedTab: DrawerTab = .layers

    enum DrawerTab: String, CaseIterable {
        case layers = "Layers"
        case moatLab = "Moat Lab"
        case sources = "Sources"
    }

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                Picker("Section", selection: $selectedTab) {
                    ForEach(DrawerTab.allCases, id: \.self) { tab in
                        Text(tab.rawValue).tag(tab)
                    }
                }
                .pickerStyle(.segmented)
                .padding(.horizontal, 16)
                .padding(.vertical, 10)

                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        switch selectedTab {
                        case .layers:
                            layersContent
                        case .moatLab:
                            moatLabContent
                        case .sources:
                            sourcesContent
                        }
                    }
                    .padding(16)
                }
            }
            .background(WavesTheme.darkCanvas.ignoresSafeArea())
            .navigationTitle("Waves Controls")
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

    // MARK: - 1. Ocean & Map Layers

    private var layersContent: some View {
        VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 12) {
                Text("OCEAN ANIMATIONS")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(.secondary)

                Toggle(isOn: $store.showSwellFlow) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Swell Flow Capsules")
                            .font(.system(size: 15, weight: .semibold))
                        Text("Comet-tailed ocean energy sized & colored by swell height")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                }
                .tint(WavesTheme.oceanAccent)

                Toggle(isOn: $store.showWaveFronts) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Refracting Wave Fronts")
                            .font(.system(size: 15, weight: .semibold))
                        Text("Bowed crest arcs marching shoreward at wave-period speed")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                }
                .tint(WavesTheme.oceanAccent)

                Toggle(isOn: $store.showWindFlow) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Wind Streamlines")
                            .font(.system(size: 15, weight: .semibold))
                        Text("Streaming white 10m air streaks, longer when stronger")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                }
                .tint(WavesTheme.oceanAccent)

                Toggle(
                    isOn: Binding(
                        get: { store.showRainDrops },
                        set: { _ in store.toggleRainDropsManually() }
                    )
                ) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Coastal Rain Drops")
                            .font(.system(size: 15, weight: .semibold))
                        Text("Auto-activates when coastal ALERT gauges record live rainfall")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                }
                .tint(WavesTheme.oceanAccent)
            }
            .padding(16)
            .liquidGlassCard(cornerRadius: 20)

            VStack(alignment: .leading, spacing: 10) {
                Text("WAVE SIZE WASH RENDERER")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(.secondary)

                Picker("Wash Mode", selection: $store.washMode) {
                    ForEach(OceanWashMode.allCases, id: \.self) { mode in
                        Text(mode.rawValue).tag(mode)
                    }
                }
                .pickerStyle(.segmented)

                Text(washDescription(store.washMode))
                    .font(.system(size: 12))
                    .foregroundStyle(.secondary)
            }
            .padding(16)
            .liquidGlassCard(cornerRadius: 20)

            VStack(alignment: .leading, spacing: 12) {
                Text("MAP DISPLAY")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(.secondary)

                Toggle("Named Surf Break Pins (35 OC Breaks)", isOn: $store.showSpotPins)
                    .tint(WavesTheme.oceanAccent)
                    .font(.system(size: 15, weight: .semibold))

                Toggle("Dark Ocean Cartography", isOn: $store.prefersDarkMap)
                    .tint(WavesTheme.oceanAccent)
                    .font(.system(size: 15, weight: .semibold))
            }
            .padding(16)
            .liquidGlassCard(cornerRadius: 20)
        }
    }

    // MARK: - 2. Surfline Moat Lab

    private var moatLabContent: some View {
        VStack(alignment: .leading, spacing: 14) {
            VStack(alignment: .leading, spacing: 10) {
                Label("BEACH GEOFENCE GROUND-TRUTH ENGINE", systemImage: "location.magnifyingglass")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(WavesTheme.verdictGood)

                Text("CoreLocation monitors 350m beach geofences around your favorite & primary Orange County breaks (\(geofenceManager.activeMonitoredBreaksCount) armed). Exiting a session triggers a 1-tap size, crowd & runoff check.")
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)

                HStack(spacing: 10) {
                    Button {
                        geofenceManager.requestBeachPermissions()
                    } label: {
                        Label("Enable Beach Geofences", systemImage: "location.fill")
                            .font(.system(size: 13, weight: .bold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 9)
                            .background(Color.white.opacity(0.10), in: Capsule())
                    }
                    .buttonStyle(.plain)

                    Button {
                        UIImpactFeedbackGenerator(style: .medium).impactOccurred()
                        let targetName = store.headlineSpotEvaluation?.spot.name ?? "Blackies / Newport Pier"
                        dismiss()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                            geofenceManager.simulateBeachExit(spotName: targetName)
                        }
                    } label: {
                        Label("Simulate Exit", systemImage: "bell.badge.fill")
                            .font(.system(size: 13, weight: .bold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 9)
                            .background(WavesTheme.oceanAccent, in: Capsule())
                            .foregroundStyle(.white)
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(16)
            .liquidGlassCard(cornerRadius: 20)

            VStack(alignment: .leading, spacing: 10) {
                Label("COMMUNITY & SURF SCHOOL SAFETY PASS", systemImage: "person.3.sequence.fill")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(WavesTheme.swellCyan)

                Text("Free shareable Spot Status & Water-Safety Alert cards built for local surf schools, junior guard coaches, and Surfrider chapters — creating trusted coastal distribution Surfline can't buy.")
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)

                if let topEval = store.headlineSpotEvaluation {
                    Button {
                        dismiss()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                            store.shareCardSpot = topEval
                        }
                    } label: {
                        Label("Generate Safety Pass for \(topEval.spot.name)", systemImage: "square.and.arrow.up")
                            .font(.system(size: 13, weight: .bold))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 10)
                            .background(WavesTheme.oceanAccent.opacity(0.22), in: RoundedRectangle(cornerRadius: 12))
                            .overlay(RoundedRectangle(cornerRadius: 12).strokeBorder(WavesTheme.oceanAccent, lineWidth: 1))
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(16)
            .liquidGlassCard(cornerRadius: 20)
        }
    }

    // MARK: - 3. Live Telemetry Sources

    private var sourcesContent: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("LIVE PUBLIC TELEMETRY FEEDS")
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(.secondary)

            sourceRow(title: "NDBC Spectral Buoys", detail: "46222 San Pedro · 46224 Oceanside · 46086 San Clemente Basin (.spec directional wave separation)")
            sourceRow(title: "Offshore 9×6 Vector Grid", detail: "SoCal Coast API + Open-Meteo Marine & 10m Wind (6-day hourly)")
            sourceRow(title: "NOAA CO-OPS Tides", detail: "Station 9410580 Newport Beach (MLLW hi/lo + cosine interpolation)")
            sourceRow(title: "Runoff & Rain Gauges", detail: "LA/Ventura/OC ALERT gauge network + 16-yr BeachWatch 5,102-sample backtest profiles")
            sourceRow(title: "Official Beach Postings", detail: "OC Health Care Agency (ocbeachinfo.com) + NWS San Diego Surf Zone Forecast (SGX)")

            if let refreshed = store.lastRefreshedAt {
                Text("Last live sync: \(refreshed.formatted(date: .abbreviated, time: .shortened))")
                    .font(.system(size: 11.5))
                    .foregroundStyle(.secondary)
                    .padding(.top, 4)
            }

            Button {
                Task { await store.refreshAll(geofenceManager: geofenceManager) }
            } label: {
                Label("Refresh All Coastal Feeds Now", systemImage: "arrow.clockwise")
                    .font(.system(size: 13, weight: .bold))
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(Color.white.opacity(0.10), in: RoundedRectangle(cornerRadius: 12))
            }
            .buttonStyle(.plain)
        }
        .padding(16)
        .liquidGlassCard(cornerRadius: 20)
    }

    private func sourceRow(title: String, detail: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(title)
                .font(.system(size: 13.5, weight: .bold))
            Text(detail)
                .font(.system(size: 12))
                .foregroundStyle(.secondary)
        }
    }

    private func washDescription(_ mode: OceanWashMode) -> String {
        switch mode {
        case .smooth: return "Continuous bilinear ocean gradient colored by swell height."
        case .bands: return "Quantized 5-tier marine chart bands matching the swell scale."
        case .contours: return "Crisp isoline contour strokes tracing wave-height boundaries."
        case .dots: return "Discrete halftone ocean lattice sized dynamically by local swell."
        }
    }
}
