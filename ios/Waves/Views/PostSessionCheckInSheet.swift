import SwiftUI
import UIKit

struct PostSessionCheckInSheet: View {
    let spot: SurfSpot
    let triggeredByGeofence: Bool
    @Bindable var store: CoastStore
    @Bindable var geofenceManager: BeachGeofenceManager

    @Environment(\.dismiss) private var dismiss

    @State private var rating: ForecastCallRating = .right
    @State private var actualSize: ActualSurfSizeBucket = .ankleKnee
    @State private var crowd: LineupCrowdBucket = .workable
    @State private var waterSensory: WaterSensoryReport = .clean
    @State private var optIn48hHealth: Bool = false

    private var runoffUnsafe: Bool {
        store.evaluationsByName[spot.name]?.runoff.state.isUnsafeForSurf ?? false
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    // Header Context
                    HStack(spacing: 12) {
                        ZStack {
                            Circle()
                                .fill(WavesTheme.oceanAccent.opacity(0.22))
                                .frame(width: 44, height: 44)
                            Image(systemName: triggeredByGeofence ? "location.viewfinder" : "figure.surfing")
                                .font(.system(size: 20, weight: .bold))
                                .foregroundStyle(WavesTheme.swellCyan)
                        }

                        VStack(alignment: .leading, spacing: 3) {
                            Text(triggeredByGeofence ? "Beach Exit Detected · \(spot.name)" : "Post-Session Ground Truth · \(spot.name)")
                                .font(.system(size: 16, weight: .bold, design: .rounded))
                            Text("Anonymous, zero GPS trace stored. Compounds spot accuracy Surfline cams can't see.")
                                .font(.system(size: 12))
                                .foregroundStyle(.secondary)
                        }
                    }

                    // 1. Forecast Honesty
                    sectionGroup(title: "1. HOW WAS OUR CALL?") {
                        HStack(spacing: 8) {
                            ForEach(ForecastCallRating.allCases, id: \.self) { opt in
                                selectablePill(title: opt.label, isSelected: rating == opt) {
                                    rating = opt
                                }
                            }
                        }
                    }

                    // 2. Actual Wave Size
                    sectionGroup(title: "2. ACTUAL LINEUP SIZE") {
                        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                            ForEach(ActualSurfSizeBucket.allCases, id: \.self) { bucket in
                                selectablePill(title: bucket.rawValue, isSelected: actualSize == bucket) {
                                    actualSize = bucket
                                }
                            }
                        }
                    }

                    // 3. Crowd Factor
                    sectionGroup(title: "3. CROWD VIBE") {
                        HStack(spacing: 8) {
                            ForEach(LineupCrowdBucket.allCases, id: \.self) { c in
                                selectablePill(title: c.rawValue, isSelected: crowd == c) {
                                    crowd = c
                                }
                            }
                        }
                    }

                    // 4. Water Clarity & Smell (Unscrapable Moat Signal)
                    sectionGroup(title: "4. WATER CLARITY & RUNOFF") {
                        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                            ForEach(WaterSensoryReport.allCases, id: \.self) { w in
                                selectablePill(title: w.rawValue, isSelected: waterSensory == w) {
                                    waterSensory = w
                                    if w == .runoffSmell || w == .debris {
                                        optIn48hHealth = true
                                    }
                                }
                            }
                        }
                    }

                    // 5. Opt-in 48h Citizen-Science Health Check (SCCWRP Surfer Health Study Protocol)
                    Toggle(isOn: $optIn48hHealth) {
                        VStack(alignment: .leading, spacing: 3) {
                            Text("48-Hour Water Health Check-In")
                                .font(.system(size: 14, weight: .bold))
                            Text("Ping me in 48h to ask if I stayed 100% healthy or caught ear/sinus/GI symptoms. Stored anonymously by spot + hour only.")
                                .font(.system(size: 11.5))
                                .foregroundStyle(.secondary)
                        }
                    }
                    .tint(WavesTheme.oceanAccent)
                    .padding(14)
                    .liquidGlassCard(cornerRadius: 16)

                    Button {
                        UINotificationFeedbackGenerator().notificationOccurred(.success)
                        store.submitFullSessionCheckIn(
                            spot: spot,
                            rating: rating,
                            actualSize: actualSize,
                            crowd: crowd,
                            waterSensory: waterSensory,
                            optIn48hHealthCheck: optIn48hHealth,
                            triggeredByGeofence: triggeredByGeofence,
                            geofenceManager: geofenceManager
                        )
                        dismiss()
                    } label: {
                        Text("Save Ground-Truth Check-In")
                            .font(.system(size: 16, weight: .bold, design: .rounded))
                            .foregroundStyle(.white)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 14)
                            .background(WavesTheme.oceanAccent, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
                    }
                }
                .padding(18)
            }
            .background(WavesTheme.darkCanvas.ignoresSafeArea())
            .navigationTitle("3-Sec Session Check")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Close") { dismiss() }
                }
            }
            .onAppear {
                if runoffUnsafe {
                    optIn48hHealth = true
                }
            }
        }
        .presentationDetents([.large])
        .preferredColorScheme(.dark)
    }

    private func sectionGroup<Content: View>(title: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title)
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(.secondary)
            content()
        }
    }

    private func selectablePill(title: String, isSelected: Bool, action: @escaping () -> Void) -> some View {
        Button {
            UISelectionFeedbackGenerator().selectionChanged()
            action()
        } label: {
            Text(title)
                .font(.system(size: 13.5, weight: .semibold))
                .frame(maxWidth: .infinity)
                .padding(.vertical, 11)
                .background(
                    isSelected ? WavesTheme.oceanAccent : Color.white.opacity(0.08),
                    in: RoundedRectangle(cornerRadius: 12, style: .continuous)
                )
                .overlay(
                    RoundedRectangle(cornerRadius: 12, style: .continuous)
                        .strokeBorder(isSelected ? WavesTheme.swellCyan : Color.white.opacity(0.14), lineWidth: 1)
                )
                .foregroundStyle(isSelected ? .white : .primary)
        }
        .buttonStyle(.plain)
    }
}
