import SwiftUI

struct SpotSearchOverlayView: View {
    @Bindable var store: CoastStore
    let onSelectSpot: (SurfSpot) -> Void

    @State private var query: String = ""
    @State private var geocodedPlaces: [CoastalDataService.GeocodedPlace] = []
    @State private var isSearchingPlaces: Bool = false
    @FocusState private var isSearchFocused: Bool

    private var matchingBuiltIn: [SurfSpot] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        if q.isEmpty {
            return store.allSpots
        }
        return SpotCatalog.searchBuiltIn(query: q)
    }

    private var favoriteSpots: [SurfSpot] {
        store.allSpots.filter { store.favoriteNames.contains($0.name) }
    }

    var body: some View {
        ZStack {
            Color.black.opacity(0.65)
                .ignoresSafeArea()
                .onTapGesture {
                    store.showSearchOverlay = false
                }

            VStack(spacing: 12) {
                // Search Bar Capsule
                HStack(spacing: 10) {
                    Image(systemName: "magnifyingglass")
                        .foregroundStyle(WavesTheme.swellCyan)
                    TextField("Break name, beach, or street access…", text: $query)
                        .focused($isSearchFocused)
                        .textInputAutocapitalization(.words)
                        .autocorrectionDisabled()
                        .submitLabel(.search)
                        .onSubmit {
                            runPlaceSearch()
                        }
                        .onChange(of: query) { _, newValue in
                            if newValue.count >= 3 {
                                runPlaceSearch()
                            } else {
                                geocodedPlaces = []
                            }
                        }

                    if !query.isEmpty {
                        Button {
                            query = ""
                            geocodedPlaces = []
                        } label: {
                            Image(systemName: "xmark.circle.fill")
                                .foregroundStyle(.secondary)
                        }
                    }

                    Button("Cancel") {
                        store.showSearchOverlay = false
                    }
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundStyle(WavesTheme.oceanAccent)
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 12)
                .liquidGlassCapsule(active: true)

                // Results Scroll Card
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        // Favorites Resurface Immediately on Empty Search (Persona Consensus #4 Fix)
                        if query.isEmpty && !favoriteSpots.isEmpty {
                            VStack(alignment: .leading, spacing: 6) {
                                Text("SAVED FAVORITES")
                                    .font(.system(size: 11, weight: .bold))
                                    .foregroundStyle(WavesTheme.favoriteGold)

                                ForEach(favoriteSpots) { sp in
                                    spotRow(sp, isFavorite: true)
                                }
                            }
                        }

                        VStack(alignment: .leading, spacing: 6) {
                            Text(query.isEmpty ? "ORANGE COUNTY BREAKS (NORTH → SOUTH)" : "NAMED SURF BREAKS")
                                .font(.system(size: 11, weight: .bold))
                                .foregroundStyle(.secondary)

                            if matchingBuiltIn.isEmpty {
                                Text("No named break matched \"\(query)\" — tap a coastal place below to score it live.")
                                    .font(.system(size: 12.5))
                                    .foregroundStyle(.secondary)
                                    .padding(.vertical, 4)
                            } else {
                                ForEach(matchingBuiltIn) { sp in
                                    spotRow(sp, isFavorite: store.favoriteNames.contains(sp.name))
                                }
                            }
                        }

                        if isSearchingPlaces {
                            HStack(spacing: 8) {
                                ProgressView().scaleEffect(0.8)
                                Text("Searching Southern California coastline…")
                                    .font(.system(size: 12))
                                    .foregroundStyle(.secondary)
                            }
                        } else if !geocodedPlaces.isEmpty {
                            VStack(alignment: .leading, spacing: 6) {
                                Text("CUSTOM COASTAL ACCESS POINTS (SOCAL ONLY)")
                                    .font(.system(size: 11, weight: .bold))
                                    .foregroundStyle(WavesTheme.swellCyan)

                                ForEach(geocodedPlaces) { place in
                                    Button {
                                        store.addAndOpenCustomSpot(
                                            name: place.title,
                                            area: place.subtitle.isEmpty ? "Custom Coast" : place.subtitle,
                                            latitude: place.latitude,
                                            longitude: place.longitude
                                        )
                                        if let added = store.allSpots.last {
                                            onSelectSpot(added)
                                        } else {
                                            store.showSearchOverlay = false
                                        }
                                    } label: {
                                        HStack {
                                            VStack(alignment: .leading, spacing: 2) {
                                                Text(place.title)
                                                    .font(.system(size: 14, weight: .semibold))
                                                if !place.subtitle.isEmpty {
                                                    Text(place.subtitle)
                                                        .font(.system(size: 11.5))
                                                        .foregroundStyle(.secondary)
                                                }
                                            }
                                            Spacer()
                                            Text("+ Score Spot")
                                                .font(.system(size: 11.5, weight: .bold))
                                                .foregroundStyle(WavesTheme.swellCyan)
                                                .padding(.horizontal, 9)
                                                .padding(.vertical, 4)
                                                .background(WavesTheme.oceanAccent.opacity(0.18), in: Capsule())
                                        }
                                        .padding(.horizontal, 12)
                                        .padding(.vertical, 9)
                                        .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 12))
                                    }
                                    .buttonStyle(.plain)
                                }
                            }
                        }
                    }
                    .padding(14)
                }
                .frame(maxHeight: 480)
                .liquidGlassCard(cornerRadius: 22)

                Spacer()
            }
            .padding(.horizontal, 14)
            .padding(.top, 12)
        }
        .onAppear {
            isSearchFocused = true
        }
    }

    private func spotRow(_ spot: SurfSpot, isFavorite: Bool) -> some View {
        let eval = store.evaluationsByName[spot.name]
        let snap = eval?.snapshot(forHourIndex: store.selectedHourIndex)

        return Button {
            onSelectSpot(spot)
        } label: {
            HStack(spacing: 10) {
                if isFavorite {
                    Image(systemName: "star.fill")
                        .font(.system(size: 11))
                        .foregroundStyle(WavesTheme.favoriteGold)
                }

                VStack(alignment: .leading, spacing: 2) {
                    Text(spot.name)
                        .font(.system(size: 14, weight: .semibold))
                    HStack(spacing: 6) {
                        Text(spot.area)
                            .font(.system(size: 11.5))
                            .foregroundStyle(.secondary)
                        if let drain = spot.hydrology.drainName {
                            Text("· Drains \(drain)")
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                    }
                }

                Spacer()

                if let snap {
                    VStack(alignment: .trailing, spacing: 2) {
                        Text(snap.swellFt.map { String(format: "%.1f ft", $0) } ?? "—")
                            .font(.system(size: 13, weight: .bold, design: .rounded))
                            .foregroundStyle(WavesTheme.swellCyan)
                        Text(snap.verdict.shortBadge)
                            .font(.system(size: 9.5, weight: .bold))
                            .foregroundStyle(.secondary)
                    }
                } else {
                    Text("Surf spot")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(.secondary)
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 9)
            .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 12))
        }
        .buttonStyle(.plain)
    }

    private func runPlaceSearch() {
        let current = query
        isSearchingPlaces = true
        Task {
            let results = await CoastalDataService.shared.searchSoCalCoastPlaces(query: current)
            if query == current {
                geocodedPlaces = results
                isSearchingPlaces = false
            }
        }
    }
}
