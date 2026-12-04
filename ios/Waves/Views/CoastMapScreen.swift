import SwiftUI
import MapKit
import UIKit

struct CoastMapScreen: View {
    @Bindable var store: CoastStore
    @Bindable var geofenceManager: BeachGeofenceManager

    // Frame initial camera directly on Seal Beach -> Trestles coastline
    @State private var cameraPosition: MapCameraPosition = .region(
        MKCoordinateRegion(
            center: CLLocationCoordinate2D(latitude: 33.555, longitude: -117.855),
            span: MKCoordinateSpan(latitudeDelta: 0.44, longitudeDelta: 0.52)
        )
    )
    // Isolated projection box so continuous MapKit pans never re-render the 35 SwiftUI pins or HUD controls
    @State private var viewport = OceanViewportProjection()
    @State private var showPinTitlesOnZoom: Bool = false

    @State private var customSpotDraftName: String = ""
    @State private var showCustomSpotAlert: Bool = false

    private let gridNW = CLLocationCoordinate2D(latitude: OceanGrid.lat1, longitude: OceanGrid.lon0)
    private let gridSE = CLLocationCoordinate2D(latitude: OceanGrid.lat0, longitude: OceanGrid.lon1)

    var body: some View {
        ZStack {
            MapReader { proxy in
                ZStack {
                    Map(position: $cameraPosition, interactionModes: [.pan, .zoom]) {
                        if store.showSpotPins {
                            ForEach(store.allSpots) { spot in
                                Annotation(spot.name, coordinate: spot.coordinate, anchor: .center) {
                                    SpotMapPinButton(
                                        spot: spot,
                                        evaluation: store.evaluationsByName[spot.name],
                                        selectedHourIndex: store.selectedHourIndex,
                                        isFavorite: store.favoriteNames.contains(spot.name),
                                        isZoomedIn: showPinTitlesOnZoom
                                    ) {
                                        handlePinTap(spot: spot, proxy: proxy)
                                    }
                                }
                                .annotationTitles(.hidden)
                            }
                        }

                        if let userCoord = geofenceManager.userCoordinate {
                            Annotation("You", coordinate: userCoord) {
                                Circle()
                                    .fill(WavesTheme.oceanAccent)
                                    .frame(width: 12, height: 12)
                                    .overlay(Circle().stroke(Color.white, lineWidth: 2.2))
                                    .shadow(color: WavesTheme.oceanAccent.opacity(0.7), radius: 6)
                            }
                            .annotationTitles(.hidden)
                        }
                    }
                    .mapStyle(.standard(elevation: .flat, emphasis: .muted, pointsOfInterest: .excludingAll, showsTraffic: false))
                    .onMapCameraChange(frequency: .continuous) { context in
                        viewport.latitudeSpan = context.region.span.latitudeDelta
                        viewport.centerCoordinate = context.region.center
                        if let tl = proxy.convert(gridNW, to: .local),
                           let br = proxy.convert(gridSE, to: .local) {
                            viewport.boxTopLeft = tl
                            viewport.boxBottomRight = br
                        }
                    }
                    .onMapCameraChange(frequency: .onEnd) { context in
                        let zoomed = context.region.span.latitudeDelta < 0.22
                        if zoomed != showPinTitlesOnZoom {
                            showPinTitlesOnZoom = zoomed
                        }
                    }

                    // Batched Ocean Flow & Wave Fronts Canvas Overlay
                    OceanFlowOverlayView(store: store, viewport: viewport)
                }
            }
            .ignoresSafeArea()

            // Non-interactive top & bottom coastal edge vignettes
            VStack(spacing: 0) {
                LinearGradient(
                    colors: [Color.black.opacity(store.prefersDarkMap ? 0.50 : 0.16), .clear],
                    startPoint: .top,
                    endPoint: .bottom
                )
                .frame(height: 120)
                Spacer()
                LinearGradient(
                    colors: [.clear, Color.black.opacity(store.prefersDarkMap ? 0.58 : 0.18)],
                    startPoint: .top,
                    endPoint: .bottom
                )
                .frame(height: 190)
            }
            .allowsHitTesting(false)
            .ignoresSafeArea()

            // Floating HUD Chrome
            VStack(spacing: 10) {
                topChromeBar

                if let headline = store.headlineSpotEvaluation {
                    HeadlineSpotChip(
                        evaluation: headline,
                        selectedHour: store.selectedHourIndex,
                        isFavorite: store.favoriteNames.contains(headline.spot.name)
                    ) {
                        flyToSpot(headline.spot)
                        store.openSpot(headline.spot)
                    }
                    .transition(.opacity.combined(with: .move(edge: .top)))
                }

                if let pendingSpotName = geofenceManager.pendingGeofenceSpotName,
                   let matchedSpot = store.allSpots.first(where: { $0.name == pendingSpotName }) {
                    GeofenceCheckInBanner(spotName: pendingSpotName) {
                        geofenceManager.pendingGeofenceSpotName = nil
                        store.checkInTriggeredByGeofence = true
                        store.checkInTargetSpot = matchedSpot
                    } onDismiss: {
                        geofenceManager.pendingGeofenceSpotName = nil
                    }
                } else if let dueFollowUp = store.dueHealthFollowUps.first {
                    Health48hBanner(checkIn: dueFollowUp) { outcome in
                        store.recordHealthFollowUp(checkInID: dueFollowUp.id, outcome: outcome)
                    }
                }

                HStack(alignment: .top) {
                    activeFlowLegend
                    Spacer()
                    rightMapControls
                }

                Spacer(minLength: 0)

                if !store.clusterCandidateSpots.isEmpty {
                    ClusterSpotPickerCard(
                        spots: store.clusterCandidateSpots,
                        evaluations: store.evaluationsByName,
                        selectedHour: store.selectedHourIndex
                    ) { picked in
                        store.clusterCandidateSpots = []
                        flyToSpot(picked)
                        store.openSpot(picked)
                    } onCancel: {
                        store.clusterCandidateSpots = []
                    }
                    .padding(.horizontal, 14)
                }

                ForecastScrubberDock(store: store, viewport: viewport)
                    .padding(.horizontal, 12)
                    .padding(.bottom, 6)
            }
            .padding(.top, 6)

            if store.showSearchOverlay {
                SpotSearchOverlayView(store: store) { chosenSpot in
                    store.showSearchOverlay = false
                    flyToSpot(chosenSpot)
                    store.openSpot(chosenSpot)
                }
                .transition(.opacity)
                .zIndex(20)
            }
        }
        .preferredColorScheme(store.prefersDarkMap ? .dark : .light)
        .alert("Add Custom Surf Break at Map Center", isPresented: $showCustomSpotAlert) {
            TextField("Spot name", text: $customSpotDraftName)
            Button("Save Break") {
                let c = viewport.centerCoordinate
                store.addAndOpenCustomSpot(name: customSpotDraftName, latitude: c.latitude, longitude: c.longitude)
            }
            Button("Cancel", role: .cancel) {}
        } message: {
            let c = viewport.centerCoordinate
            Text(String(format: "%.4f° N, %.4f° W · Live offshore swell, tide & nearest rain gauge will score this point.", c.latitude, abs(c.longitude)))
        }
    }

    // MARK: - Subviews & Helpers

    private var topChromeBar: some View {
        HStack(spacing: 8) {
            HStack(spacing: 8) {
                HStack(spacing: 5) {
                    Image(systemName: "water.waves")
                        .font(.system(size: 14, weight: .bold))
                        .foregroundStyle(WavesTheme.swellCyan)
                    Text("Waves")
                        .font(.system(size: 16, weight: .bold, design: .rounded))
                        .lineLimit(1)
                    Text("SoCal")
                        .font(.system(size: 11.5, weight: .semibold, design: .rounded))
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }

                Divider().frame(height: 15)

                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    store.showSearchOverlay = true
                } label: {
                    HStack(spacing: 4) {
                        Image(systemName: "magnifyingglass")
                            .font(.system(size: 12.5, weight: .semibold))
                        Text("Breaks")
                            .font(.system(size: 13, weight: .semibold))
                            .lineLimit(1)
                    }
                    .padding(.vertical, 2)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Find a surf break")
            }
            .fixedSize(horizontal: true, vertical: false)
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .liquidGlassCapsule()

            Spacer(minLength: 6)

            HStack(spacing: 10) {
                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    store.showScoreboardSheet = true
                } label: {
                    Image(systemName: "checkmark.shield.fill")
                        .font(.system(size: 15, weight: .semibold))
                        .foregroundStyle(WavesTheme.verdictGood)
                        .frame(width: 24, height: 26)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Forecast Verification & Receipts")

                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    withAnimation(.easeInOut(duration: 0.25)) {
                        store.prefersDarkMap.toggle()
                    }
                } label: {
                    Image(systemName: store.prefersDarkMap ? "circle.lefthalf.filled" : "sun.max.fill")
                        .font(.system(size: 15, weight: .semibold))
                        .frame(width: 24, height: 26)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Toggle dark or light map")

                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    store.showLayersDrawer = true
                } label: {
                    Image(systemName: "slider.horizontal.3")
                        .font(.system(size: 15, weight: .semibold))
                        .frame(width: 24, height: 26)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Layers and Surfline Moat controls")
            }
            .fixedSize(horizontal: true, vertical: false)
            .padding(.horizontal, 11)
            .padding(.vertical, 7)
            .liquidGlassCapsule()
        }
        .padding(.horizontal, 12)
    }

    @ViewBuilder
    private var activeFlowLegend: some View {
        if store.showSwellFlow || store.showWaveFronts || store.showWindFlow || store.showRainDrops {
            VStack(alignment: .leading, spacing: 5) {
                if store.showWaveFronts {
                    HStack(spacing: 6) {
                        Capsule()
                            .stroke(WavesTheme.swellCyan, lineWidth: 2)
                            .frame(width: 14, height: 6)
                        Text("Wave fronts")
                            .font(.system(size: 12, weight: .semibold))
                        Text("period = spacing")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                    }
                } else if store.showSwellFlow {
                    HStack(spacing: 6) {
                        Capsule()
                            .fill(WavesTheme.oceanAccent)
                            .frame(width: 14, height: 4)
                        Text("Swell")
                            .font(.system(size: 12, weight: .semibold))
                        Text("color = height")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                    }
                }

                if store.showWindFlow {
                    HStack(spacing: 6) {
                        Capsule()
                            .fill(Color.white.opacity(0.88))
                            .frame(width: 14, height: 2)
                        Text("Wind")
                            .font(.system(size: 12, weight: .semibold))
                        Text("longer = stronger")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                    }
                }

                if store.showRainDrops {
                    HStack(spacing: 6) {
                        Image(systemName: "cloud.heavyrain.fill")
                            .font(.system(size: 11))
                            .foregroundStyle(WavesTheme.swellCyan)
                        Text("Rain active")
                            .font(.system(size: 12, weight: .semibold))
                        Text("runoff clock armed")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                    }
                }
            }
            .padding(.horizontal, 11)
            .padding(.vertical, 8)
            .liquidGlassCard(cornerRadius: 14)
            .allowsHitTesting(false)
            .padding(.leading, 12)
        }
    }

    private var rightMapControls: some View {
        VStack(spacing: 8) {
            Button {
                UIImpactFeedbackGenerator(style: .light).impactOccurred()
                geofenceManager.requestBeachPermissions()
                if let userCoord = geofenceManager.userCoordinate {
                    withAnimation(.easeInOut(duration: 0.45)) {
                        cameraPosition = .region(MKCoordinateRegion(
                            center: userCoord,
                            span: MKCoordinateSpan(latitudeDelta: 0.16, longitudeDelta: 0.20)
                        ))
                    }
                } else {
                    withAnimation(.easeInOut(duration: 0.45)) {
                        cameraPosition = .region(MKCoordinateRegion(
                            center: CLLocationCoordinate2D(latitude: 33.555, longitude: -117.855),
                            span: MKCoordinateSpan(latitudeDelta: 0.44, longitudeDelta: 0.52)
                        ))
                    }
                }
            } label: {
                Image(systemName: "location.fill")
                    .font(.system(size: 14, weight: .semibold))
                    .frame(width: 40, height: 40)
            }
            .buttonStyle(.plain)
            .liquidGlassCard(cornerRadius: 12)
            .accessibilityLabel("Center on coast or current location")

            Button {
                UIImpactFeedbackGenerator(style: .light).impactOccurred()
                customSpotDraftName = "My Secret Sandbar"
                showCustomSpotAlert = true
            } label: {
                Image(systemName: "plus.viewfinder")
                    .font(.system(size: 15, weight: .semibold))
                    .frame(width: 40, height: 40)
            }
            .buttonStyle(.plain)
            .liquidGlassCard(cornerRadius: 12)
            .accessibilityLabel("Add custom spot at map center")

            Button {
                UIImpactFeedbackGenerator(style: .medium).impactOccurred()
                let target = store.selectedSpotForSheet
                    ?? store.headlineSpotEvaluation?.spot
                    ?? SpotCatalog.allBuiltInSpots[11]
                store.checkInTriggeredByGeofence = false
                store.checkInTargetSpot = target
            } label: {
                VStack(spacing: 2) {
                    Image(systemName: "figure.surfing")
                        .font(.system(size: 15, weight: .bold))
                        .foregroundStyle(WavesTheme.swellCyan)
                    Text("Check-In")
                        .font(.system(size: 9, weight: .bold))
                }
                .frame(width: 48, height: 46)
            }
            .buttonStyle(.plain)
            .liquidGlassCard(cornerRadius: 13)
            .accessibilityLabel("Log 3-second post-session check-in")
        }
        .padding(.trailing, 12)
    }

    private func handlePinTap(spot: SurfSpot, proxy: MapProxy) {
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
        guard let tappedPt = proxy.convert(spot.coordinate, to: .local) else {
            store.openSpot(spot)
            return
        }

        let nearby = store.allSpots.filter { candidate in
            guard let pt = proxy.convert(candidate.coordinate, to: .local) else { return false }
            return hypot(pt.x - tappedPt.x, pt.y - tappedPt.y) <= 22.0
        }

        if nearby.count > 1 && viewport.latitudeSpan > 0.08 {
            withAnimation(.spring(duration: 0.25)) {
                store.clusterCandidateSpots = nearby
            }
        } else {
            store.clusterCandidateSpots = []
            flyToSpot(spot)
            store.openSpot(spot)
        }
    }

    private func flyToSpot(_ spot: SurfSpot) {
        withAnimation(.easeInOut(duration: 0.55)) {
            cameraPosition = .region(
                MKCoordinateRegion(
                    center: CLLocationCoordinate2D(latitude: spot.latitude - 0.015, longitude: spot.longitude),
                    span: MKCoordinateSpan(latitudeDelta: min(viewport.latitudeSpan, 0.16), longitudeDelta: min(viewport.latitudeSpan * 1.15, 0.20))
                )
            )
        }
    }
}

// MARK: - Map Pin & HUD Components

struct SpotMapPinButton: View {
    let spot: SurfSpot
    let evaluation: SpotEvaluation?
    let selectedHourIndex: Int?
    let isFavorite: Bool
    let isZoomedIn: Bool
    let action: () -> Void

    private var snapshot: DisplayedSpotSnapshot? {
        evaluation?.snapshot(forHourIndex: selectedHourIndex)
    }

    private var pinColor: Color {
        guard let verdict = snapshot?.verdict else {
            return Color.white.opacity(0.28)
        }
        switch verdict {
        case .good: return WavesTheme.verdictGood
        case .window: return WavesTheme.verdictWindow
        case .skip: return WavesTheme.verdictSkip
        case .dirtyHold: return WavesTheme.waterHazard
        case .noData: return Color.gray
        }
    }

    private var isProminent: Bool {
        isFavorite || spot.isCoreBuoySpot || spot.isCustom || (snapshot?.score ?? 0) >= 60
    }

    var body: some View {
        Button(action: action) {
            HStack(spacing: 4) {
                ZStack {
                    Circle()
                        .fill(isProminent ? pinColor : Color.black.opacity(0.72))
                        .frame(width: isProminent ? 18 : 11, height: isProminent ? 18 : 11)
                        .overlay(
                            Circle()
                                .strokeBorder(
                                    isFavorite ? WavesTheme.favoriteGold : Color.white.opacity(0.92),
                                    lineWidth: isFavorite ? 2.2 : 1.5
                                )
                        )
                        .shadow(color: .black.opacity(0.45), radius: 4, x: 0, y: 2)

                    if isFavorite {
                        Image(systemName: "star.fill")
                            .font(.system(size: 8, weight: .black))
                            .foregroundStyle(WavesTheme.favoriteGold)
                    }
                }

                if isZoomedIn && isProminent {
                    Text(spot.name)
                        .font(.system(size: 11, weight: .semibold, design: .rounded))
                        .lineLimit(1)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(.ultraThinMaterial, in: Capsule())
                }
            }
            .padding(8)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel("\(spot.name), \(snapshot?.verdict.rawValue ?? "tap for live surf conditions")")
    }
}

struct HeadlineSpotChip: View {
    let evaluation: SpotEvaluation
    let selectedHour: Int?
    let isFavorite: Bool
    let action: () -> Void

    var body: some View {
        let snap = evaluation.snapshot(forHourIndex: selectedHour)
        Button(action: action) {
            HStack(spacing: 8) {
                Circle()
                    .fill(verdictColor(snap.verdict))
                    .frame(width: 8, height: 8)

                if isFavorite {
                    Image(systemName: "star.fill")
                        .font(.system(size: 10))
                        .foregroundStyle(WavesTheme.favoriteGold)
                }

                Text(evaluation.spot.name)
                    .font(.system(size: 13, weight: .semibold))
                    .lineLimit(1)

                Text("·")
                    .foregroundStyle(.secondary)

                Text(snap.swellFt.map { String(format: "%.1f ft", $0) } ?? "—")
                    .font(.system(size: 13, weight: .bold, design: .rounded))
                    .foregroundStyle(WavesTheme.swellCyan)

                Text("· \(snap.verdict.rawValue)")
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(.secondary)

                Image(systemName: "chevron.up")
                    .font(.system(size: 10, weight: .bold))
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 9)
            .liquidGlassCapsule()
        }
        .buttonStyle(.plain)
    }

    private func verdictColor(_ v: SurfVerdictKind) -> Color {
        switch v {
        case .good: return WavesTheme.verdictGood
        case .window: return WavesTheme.verdictWindow
        case .skip: return WavesTheme.verdictSkip
        case .dirtyHold: return WavesTheme.waterHazard
        case .noData: return .gray
        }
    }
}

struct GeofenceCheckInBanner: View {
    let spotName: String
    let onOpen: () -> Void
    let onDismiss: () -> Void

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: "location.magnifyingglass")
                .font(.system(size: 16, weight: .bold))
                .foregroundStyle(WavesTheme.verdictGood)

            VStack(alignment: .leading, spacing: 2) {
                Text("Just surfed \(spotName)?")
                    .font(.system(size: 13, weight: .bold))
                Text("1-tap size, crowd & water check keeps local ground-truth honest.")
                    .font(.system(size: 11))
                    .foregroundStyle(.secondary)
            }

            Spacer()

            Button("Log", action: onOpen)
                .font(.system(size: 12, weight: .bold))
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(WavesTheme.oceanAccent, in: Capsule())
                .foregroundStyle(.white)

            Button(action: onDismiss) {
                Image(systemName: "xmark")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(.secondary)
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .liquidGlassCard(cornerRadius: 16)
        .padding(.horizontal, 12)
    }
}

struct Health48hBanner: View {
    let checkIn: SessionCheckIn
    let onReport: (PostSessionHealthOutcome) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "drop.triangle.fill")
                    .foregroundStyle(WavesTheme.waterHazard)
                Text("48h Runoff Health Check · \(checkIn.spotName)")
                    .font(.system(size: 13, weight: .bold))
                Spacer()
            }
            Text("Anonymous citizen-science check after your runoff-window session:")
                .font(.system(size: 11))
                .foregroundStyle(.secondary)
            HStack(spacing: 6) {
                ForEach([PostSessionHealthOutcome.feltFine, .earSinus, .giStomach], id: \.self) { opt in
                    Button(opt.rawValue) {
                        onReport(opt)
                    }
                    .font(.system(size: 11, weight: .semibold))
                    .padding(.horizontal, 10)
                    .padding(.vertical, 6)
                    .background(Color.white.opacity(0.12), in: Capsule())
                }
            }
        }
        .padding(12)
        .liquidGlassCard(cornerRadius: 16)
        .padding(.horizontal, 12)
    }
}

struct ClusterSpotPickerCard: View {
    let spots: [SurfSpot]
    let evaluations: [String: SpotEvaluation]
    let selectedHour: Int?
    let onSelect: (SurfSpot) -> Void
    let onCancel: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("Select break in this zone")
                    .font(.system(size: 12, weight: .bold))
                    .foregroundStyle(.secondary)
                Spacer()
                Button(action: onCancel) {
                    Image(systemName: "xmark.circle.fill")
                        .foregroundStyle(.secondary)
                }
            }
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(spots) { sp in
                        let snap = evaluations[sp.name]?.snapshot(forHourIndex: selectedHour)
                        Button {
                            onSelect(sp)
                        } label: {
                            HStack(spacing: 6) {
                                Text(sp.name)
                                    .font(.system(size: 13, weight: .semibold))
                                if let sw = snap?.swellFt {
                                    Text(String(format: "%.1fft", sw))
                                        .font(.system(size: 12, weight: .bold))
                                        .foregroundStyle(WavesTheme.swellCyan)
                                }
                            }
                            .padding(.horizontal, 12)
                            .padding(.vertical, 8)
                            .background(Color.white.opacity(0.12), in: Capsule())
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
        }
        .padding(12)
        .liquidGlassCard(cornerRadius: 18)
    }
}

// MARK: - Bottom 6-Day Forecast Scrubber + Tide Gauge + Swell Scale Dock

struct ForecastScrubberDock: View {
    @Bindable var store: CoastStore
    let viewport: OceanViewportProjection

    private var sliderBinding: Binding<Double> {
        Binding<Double>(
            get: { Double(store.currentEffectiveHourIndex) },
            set: { newVal in
                let newInt = Int(round(newVal))
                if newInt / 24 != store.currentEffectiveHourIndex / 24 {
                    UISelectionFeedbackGenerator().selectionChanged()
                }
                store.stopForecastPlayback()
                store.selectedHourIndex = newInt
            }
        )
    }

    private var centerSwellFt: Double? {
        let idx = store.currentEffectiveHourIndex
        let c = viewport.centerCoordinate
        let offsets: [(Double, Double)] = [(0, 0), (-0.15, -0.15), (-0.30, -0.15), (-0.15, -0.30)]
        for (dx, dy) in offsets {
            let lon = c.longitude + dx
            let lat = c.latitude + dy
            if OceanGrid.isWater(lon: lon, lat: lat),
               let s = store.oceanGrid.sample(lon: lon, lat: lat, hourIndex: idx) {
                return s.swellHeightFt
            }
        }
        return store.headlineSpotEvaluation?.snapshot(forHourIndex: store.selectedHourIndex).swellFt
    }

    var body: some View {
        VStack(spacing: 10) {
            HStack(spacing: 12) {
                Button {
                    UIImpactFeedbackGenerator(style: .medium).impactOccurred()
                    store.toggleForecastPlayback()
                } label: {
                    Circle()
                        .fill(WavesTheme.oceanAccent)
                        .frame(width: 40, height: 40)
                        .overlay(
                            Image(systemName: store.isPlayingForecast ? "pause.fill" : "play.fill")
                                .font(.system(size: 15, weight: .bold))
                                .foregroundStyle(.white)
                                .offset(x: store.isPlayingForecast ? 0 : 1)
                        )
                        .shadow(color: WavesTheme.oceanAccent.opacity(0.45), radius: 8, y: 3)
                }
                .buttonStyle(.plain)

                VStack(alignment: .leading, spacing: 2) {
                    Text(store.selectedHourIndex == nil ? "Surf right now" : "Surf forecast · \(store.scrubberTimestampLabel)")
                        .font(.system(size: 15, weight: .bold, design: .rounded))
                    Text(store.selectedHourIndex == nil ? "Live NDBC buoys + offshore model" : "6-day hourly ocean & wind field")
                        .font(.system(size: 12))
                        .foregroundStyle(.secondary)
                }

                Spacer()

                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    store.snapToNow()
                } label: {
                    Text("Now")
                        .font(.system(size: 13, weight: .bold))
                        .padding(.horizontal, 13)
                        .padding(.vertical, 7)
                        .background(
                            store.selectedHourIndex == nil
                                ? WavesTheme.oceanAccent.opacity(0.26)
                                : Color.white.opacity(0.12),
                            in: Capsule()
                        )
                        .overlay(
                            Capsule().strokeBorder(
                                store.selectedHourIndex == nil ? WavesTheme.oceanAccent : Color.white.opacity(0.18),
                                lineWidth: 1
                            )
                        )
                }
                .buttonStyle(.plain)
            }

            VStack(spacing: 5) {
                Slider(value: sliderBinding, in: 0...143, step: 1)
                    .tint(WavesTheme.oceanAccent)

                HStack(spacing: 4) {
                    ForEach(0..<6, id: \.self) { dayIdx in
                        let label = dayLabel(for: dayIdx)
                        let isActiveDay = (store.currentEffectiveHourIndex / 24) == dayIdx
                        Button {
                            UISelectionFeedbackGenerator().selectionChanged()
                            store.jumpToDayMorning(dayIndex: dayIdx)
                        } label: {
                            Text(label)
                                .font(.system(size: 12, weight: isActiveDay ? .bold : .medium, design: .rounded))
                                .foregroundStyle(isActiveDay ? WavesTheme.swellCyan : .secondary)
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 5)
                                .background(isActiveDay ? WavesTheme.oceanAccent.opacity(0.15) : .clear, in: Capsule())
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel("Jump to \(label) 6 AM dawn patrol")
                    }
                }
            }

            Divider().opacity(0.25)

            HStack(spacing: 14) {
                HStack(spacing: 8) {
                    ZStack(alignment: .bottom) {
                        Capsule()
                            .fill(Color.white.opacity(0.12))
                            .frame(width: 9, height: 36)

                        if let tide = store.currentTideSnapshot {
                            Capsule()
                                .fill(WavesTheme.oceanAccent)
                                .frame(width: 9, height: max(6, 36 * tide.gaugeProgress))

                            Circle()
                                .fill(Color.white)
                                .frame(width: 7, height: 7)
                                .offset(y: -max(2, min(29, 36 * tide.gaugeProgress - 3.5)))
                        }
                    }

                    VStack(alignment: .leading, spacing: 2) {
                        Text("TIDE · NEWPORT")
                            .font(.system(size: 10, weight: .bold))
                            .foregroundStyle(.secondary)
                        if let tide = store.currentTideSnapshot {
                            Text(String(format: "%.1f ft, %@", tide.currentHeightFt, tide.isRising ? "rising" : "falling"))
                                .font(.system(size: 12, weight: .semibold, design: .rounded))
                            if let nx = tide.nextExtrema, store.selectedHourIndex == nil {
                                Text("\(nx.kindLabel) \(String(format: "%.1f ft", nx.heightFt)) · \(nx.time.formatted(date: .omitted, time: .shortened))")
                                    .font(.system(size: 10))
                                    .foregroundStyle(.secondary)
                            }
                        } else {
                            Text("Loading NOAA…")
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)

                VStack(alignment: .leading, spacing: 4) {
                    HStack {
                        Text("SWELL SIZE")
                            .font(.system(size: 10, weight: .bold))
                            .foregroundStyle(.secondary)
                        Spacer()
                        if let h = centerSwellFt {
                            Text(String(format: "%.1f ft", h))
                                .font(.system(size: 11, weight: .bold, design: .rounded))
                                .foregroundStyle(WavesTheme.swellCyan)
                        }
                    }

                    GeometryReader { geo in
                        ZStack(alignment: .leading) {
                            WavesTheme.swellScaleGradient
                                .clipShape(Capsule())
                                .frame(height: 7)

                            if let h = centerSwellFt {
                                let ratio = min(1.0, max(0.0, h / 8.0))
                                RoundedRectangle(cornerRadius: 1.5)
                                    .fill(Color.white)
                                    .frame(width: 3, height: 13)
                                    .shadow(color: .black.opacity(0.6), radius: 2)
                                    .offset(x: max(0, min(geo.size.width - 3, geo.size.width * ratio - 1.5)))
                            }
                        }
                    }
                    .frame(height: 13)

                    HStack {
                        Text("<1½")
                        Spacer()
                        Text("1½–3")
                        Spacer()
                        Text("3–4½")
                        Spacer()
                        Text("4½–6½")
                        Spacer()
                        Text("6½+")
                    }
                    .font(.system(size: 9, weight: .medium))
                    .foregroundStyle(.secondary)
                }
                .frame(maxWidth: .infinity)
            }
        }
        .padding(14)
        .liquidGlassCard(cornerRadius: 24)
    }

    private func dayLabel(for dayIdx: Int) -> String {
        if dayIdx == 0 { return "Today" }
        let d = Calendar.current.date(byAdding: .day, value: dayIdx, to: Date()) ?? Date()
        let fmt = DateFormatter()
        fmt.dateFormat = "EEE"
        return fmt.string(from: d)
    }
}
