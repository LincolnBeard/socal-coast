import Foundation
import SwiftUI
import CoreLocation

@MainActor
@Observable
final class CoastStore {
    // Ocean Flow & Map Layer toggles
    var showSwellFlow: Bool = true
    var showWaveFronts: Bool = false
    var showWindFlow: Bool = true
    var showSpotPins: Bool = true
    var showRainDrops: Bool = false
    var washMode: OceanWashMode = .smooth
    var prefersDarkMap: Bool = true

    // Forecast Scrubber state (nil = Live Right Now; 0...143 = hourly forecast index)
    var selectedHourIndex: Int? = nil
    var isPlayingForecast: Bool = false

    // Coastal telemetry & evaluations
    var oceanGrid: OceanGrid = OceanGrid.fallbackSoCalGrid()
    var buoys: [String: BuoyReading] = [:]
    var tidePredictions: [TideExtrema] = []
    var rawGauges: [CoastalDataService.RawGauge] = []
    var countyPostingsText: String? = nil
    var nwsForecast: NWSSurfZoneForecast? = nil

    var evaluationsByName: [String: SpotEvaluation] = [:]
    var isLoadingInitial: Bool = true
    var lastRefreshedAt: Date? = nil

    // User persistence: Favorites, Custom Spots, Session Ground-Truth Ledger
    var favoriteNames: Set<String> = []
    var customSpots: [SurfSpot] = []
    var checkIns: [SessionCheckIn] = []

    // Active UI navigation states
    var selectedSpotForSheet: SurfSpot? = nil
    var clusterCandidateSpots: [SurfSpot] = []
    var showLayersDrawer: Bool = false
    var showSearchOverlay: Bool = false
    var checkInTargetSpot: SurfSpot? = nil
    var checkInTriggeredByGeofence: Bool = false
    var showScoreboardSheet: Bool = false
    var shareCardSpot: SpotEvaluation? = nil

    private var playTask: Task<Void, Never>?
    private var rainDropsManuallyTouched = false

    private let favoritesKey = "waves.favorites.v1"
    private let customSpotsKey = "waves.customSpots.v1"
    private let checkInsKey = "waves.checkIns.v1"
    private let deviceIDKey = "waves.anonDeviceID.v1"

    init() {
        loadPersistedState()
    }

    // MARK: - Computed Coastal Views

    var allSpots: [SurfSpot] {
        SpotCatalog.allBuiltInSpots + customSpots
    }

    var primaryScoredSpots: [SurfSpot] {
        allSpots.filter { $0.isCoreBuoySpot || $0.isCustom || favoriteNames.contains($0.name) }
    }

    var currentEffectiveHourIndex: Int {
        selectedHourIndex ?? Calendar.current.component(.hour, from: Date())
    }

    var selectedForecastDate: Date {
        guard let idx = selectedHourIndex else { return Date() }
        let midnight = Calendar.current.startOfDay(for: Date())
        return midnight.addingTimeInterval(Double(idx) * 3600.0)
    }

    var scrubberTimestampLabel: String {
        guard let idx = selectedHourIndex else { return "Now" }
        let date = selectedForecastDate
        let isToday = Calendar.current.isDateInToday(date)
        let hourLabel = SurfScoringEngine.formatHour(idx % 24)
        if isToday {
            return "Today \(hourLabel)"
        }
        let fmt = DateFormatter()
        fmt.dateFormat = "EEE"
        return "\(fmt.string(from: date)) \(hourLabel)"
    }

    var currentTideSnapshot: TideSnapshot? {
        CoastalDataService.interpolateTide(predictions: tidePredictions, at: selectedForecastDate)
    }

    var sortedEvaluations: [SpotEvaluation] {
        let hour = selectedHourIndex
        return evaluationsByName.values.sorted { a, b in
            let favA = favoriteNames.contains(a.spot.name)
            let favB = favoriteNames.contains(b.spot.name)
            if favA != favB { return favA && !favB }
            let scA = a.snapshot(forHourIndex: hour).score
            let scB = b.snapshot(forHourIndex: hour).score
            if scA != scB { return scA > scB }
            return a.spot.latitude > b.spot.latitude
        }
    }

    /// Top recommended spot right now (or user's top favorite) for the header pill — never auto-rotates jarringly
    var headlineSpotEvaluation: SpotEvaluation? {
        let hour = selectedHourIndex
        let favBest = evaluationsByName.values
            .filter { favoriteNames.contains($0.spot.name) }
            .max(by: { $0.snapshot(forHourIndex: hour).score < $1.snapshot(forHourIndex: hour).score })
        if let favBest { return favBest }
        return evaluationsByName.values
            .max(by: { $0.snapshot(forHourIndex: hour).score < $1.snapshot(forHourIndex: hour).score })
    }

    var coastWideBestWindowToday: (spotName: String, window: BestSurfWindow)? {
        evaluationsByName.values
            .compactMap { ev in ev.todayBestWindow.map { (ev.spot.name, $0) } }
            .max(by: { $0.1.averageScore < $1.1.averageScore })
    }

    var dueHealthFollowUps: [SessionCheckIn] {
        let now = Date()
        return checkIns.filter {
            $0.healthOutcome == .pending && ($0.healthFollowUpDueAt ?? .distantFuture) <= now
        }
    }

    // MARK: - Live Coastal Data Refresh

    func refreshAll(geofenceManager: BeachGeofenceManager? = nil) async {
        let service = CoastalDataService.shared

        async let gridTask = service.fetchOceanGrid()
        async let buoysTask = service.fetchBuoys()
        async let tidesTask = service.fetchTidePredictions()
        async let gaugesTask = service.fetchRawGauges()
        async let countyTask = service.fetchCountyPostingsText()
        async let nwsTask = service.fetchNWSSurfZoneForecast()

        let (grid, fetchedBuoys, tides, gauges, county, nws) = await (
            gridTask, buoysTask, tidesTask, gaugesTask, countyTask, nwsTask
        )

        self.oceanGrid = grid
        if !fetchedBuoys.isEmpty { self.buoys = fetchedBuoys }
        if !tides.isEmpty { self.tidePredictions = tides }
        if !gauges.isEmpty {
            self.rawGauges = gauges
            if !rainDropsManuallyTouched {
                self.showRainDrops = CoastalDataService.isRainingAlongCoast(gauges: gauges)
            }
        }
        self.countyPostingsText = county
        if let nws { self.nwsForecast = nws }

        // Evaluate primary + favorite + popular iconic breaks concurrently so coast pins light up immediately
        let initialTargets = allSpots.filter {
            $0.isCoreBuoySpot
                || $0.isCustom
                || favoriteNames.contains($0.name)
                || ["Salt Creek", "Lower Trestles", "Doheny State Beach", "River Jetties", "The Wedge", "San Onofre", "Aliso Beach", "Seal Beach Pier"].contains($0.name)
        }

        let currentCheckIns = self.checkIns
        await withTaskGroup(of: SpotEvaluation.self) { group in
            for spot in initialTargets {
                let spotHistory = currentCheckIns.filter { $0.spotName == spot.name }
                group.addTask {
                    await service.evaluateSpot(
                        spot: spot,
                        buoys: fetchedBuoys,
                        rawGauges: gauges,
                        countyPostings: county,
                        spotChecks: spotHistory
                    )
                }
            }
            for await eval in group {
                evaluationsByName[eval.spot.name] = eval
            }
        }

        isLoadingInitial = false
        lastRefreshedAt = Date()

        if let geofenceManager {
            let monitored = allSpots.sorted { a, b in
                let fa = favoriteNames.contains(a.name)
                let fb = favoriteNames.contains(b.name)
                if fa != fb { return fa && !fb }
                return a.isCoreBuoySpot && !b.isCoreBuoySpot
            }
            geofenceManager.syncMonitoredBreaks(spots: monitored)
        }
    }

    func openSpot(_ spot: SurfSpot) {
        selectedSpotForSheet = spot
        if evaluationsByName[spot.name] == nil {
            Task {
                let spotHistory = checkIns.filter { $0.spotName == spot.name }
                let eval = await CoastalDataService.shared.evaluateSpot(
                    spot: spot,
                    buoys: buoys,
                    rawGauges: rawGauges,
                    countyPostings: countyPostingsText,
                    spotChecks: spotHistory
                )
                evaluationsByName[spot.name] = eval
            }
        }
    }

    func addAndOpenCustomSpot(name: String, area: String = "Custom Break", latitude: Double, longitude: Double) {
        // Snap if within ~300m of an existing named break
        if let existing = allSpots.first(where: {
            abs($0.latitude - latitude) * 111.0 + abs($0.longitude - longitude) * 92.0 < 0.32
        }) {
            openSpot(existing)
            return
        }
        let cleanName = name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ? "My Break" : name.trimmingCharacters(in: .whitespacesAndNewlines)
        let spot = SpotCatalog.customSpot(name: cleanName, area: area, latitude: latitude, longitude: longitude)
        customSpots.append(spot)
        favoriteNames.insert(spot.name)
        persistState()
        openSpot(spot)
    }

    func removeCustomSpot(_ spot: SurfSpot) {
        customSpots.removeAll { $0.name == spot.name }
        favoriteNames.remove(spot.name)
        evaluationsByName.removeValue(forKey: spot.name)
        if selectedSpotForSheet?.name == spot.name {
            selectedSpotForSheet = nil
        }
        persistState()
    }

    func toggleFavorite(_ spotName: String) {
        if favoriteNames.contains(spotName) {
            favoriteNames.remove(spotName)
        } else {
            favoriteNames.insert(spotName)
        }
        persistState()
    }

    func toggleRainDropsManually() {
        rainDropsManuallyTouched = true
        showRainDrops.toggle()
    }

    // MARK: - Forecast Playback Scrubber

    func toggleForecastPlayback() {
        if isPlayingForecast {
            stopForecastPlayback()
        } else {
            startForecastPlayback()
        }
    }

    func startForecastPlayback() {
        stopForecastPlayback()
        isPlayingForecast = true
        if selectedHourIndex == nil {
            selectedHourIndex = Calendar.current.component(.hour, from: Date())
        }
        playTask = Task {
            while !Task.isCancelled {
                try? await Task.sleep(for: .milliseconds(550))
                if Task.isCancelled { break }
                let next = (selectedHourIndex ?? 0) + 1
                if next > 143 {
                    selectedHourIndex = 143
                    isPlayingForecast = false
                    break
                } else {
                    selectedHourIndex = next
                }
            }
        }
    }

    func stopForecastPlayback() {
        playTask?.cancel()
        playTask = nil
        isPlayingForecast = false
    }

    func snapToNow() {
        stopForecastPlayback()
        selectedHourIndex = nil
    }

    /// Persona Consensus #5 Fix: Tapping a day pill jumps cleanly to 6:00 AM dawn patrol on that day
    func jumpToDayMorning(dayIndex: Int) {
        stopForecastPlayback()
        if dayIndex == 0 {
            let nowHr = Calendar.current.component(.hour, from: Date())
            selectedHourIndex = nowHr < 6 ? 6 : nil
        } else {
            selectedHourIndex = min(143, dayIndex * 24 + 6)
        }
    }

    // MARK: - Ground-Truth Check-In & Feedback Loop

    func currentHourBucketISO() -> String {
        let cal = Calendar.current
        let base = selectedForecastDate
        let comps = cal.dateComponents([.year, .month, .day, .hour], from: base)
        let rounded = cal.date(from: comps) ?? base
        return ISO8601DateFormatter().string(from: rounded)
    }

    func existingCheckIn(for spotName: String, bucketISO: String? = nil) -> SessionCheckIn? {
        let bucket = bucketISO ?? currentHourBucketISO()
        return checkIns.first { $0.spotName == spotName && $0.hourBucketISO == bucket }
    }

    func recordQuickRating(spot: SurfSpot, rating: ForecastCallRating) {
        let bucket = currentHourBucketISO()
        let eval = evaluationsByName[spot.name]
        let snap = eval?.snapshot(forHourIndex: selectedHourIndex)

        let record = SessionCheckIn(
            id: UUID(),
            timestamp: Date(),
            spotName: spot.name,
            hourBucketISO: bucket,
            callRating: rating,
            actualSize: existingCheckIn(for: spot.name, bucketISO: bucket)?.actualSize,
            crowd: existingCheckIn(for: spot.name, bucketISO: bucket)?.crowd,
            waterSensory: existingCheckIn(for: spot.name, bucketISO: bucket)?.waterSensory,
            forecastedVerdict: snap?.verdict.rawValue ?? "Unknown",
            forecastedSwellFt: snap?.swellFt,
            forecastedPeriodSec: snap?.periodSec,
            runoffStateRaw: eval?.runoff.state.rawValue ?? "unknown",
            triggeredByGeofence: false,
            healthFollowUpDueAt: nil,
            healthOutcome: nil
        )
        upsertCheckIn(record, geofenceManager: nil, scheduleHealthCheck: false)
    }

    func submitFullSessionCheckIn(
        spot: SurfSpot,
        rating: ForecastCallRating,
        actualSize: ActualSurfSizeBucket,
        crowd: LineupCrowdBucket,
        waterSensory: WaterSensoryReport,
        optIn48hHealthCheck: Bool,
        triggeredByGeofence: Bool,
        geofenceManager: BeachGeofenceManager
    ) {
        let bucket = currentHourBucketISO()
        let eval = evaluationsByName[spot.name]
        let snap = eval?.snapshot(forHourIndex: nil)
        let id = UUID()
        let dueAt = optIn48hHealthCheck ? Date().addingTimeInterval(48 * 3600) : nil

        let record = SessionCheckIn(
            id: id,
            timestamp: Date(),
            spotName: spot.name,
            hourBucketISO: bucket,
            callRating: rating,
            actualSize: actualSize,
            crowd: crowd,
            waterSensory: waterSensory,
            forecastedVerdict: snap?.verdict.rawValue ?? "Unknown",
            forecastedSwellFt: snap?.swellFt,
            forecastedPeriodSec: snap?.periodSec,
            runoffStateRaw: eval?.runoff.state.rawValue ?? "unknown",
            triggeredByGeofence: triggeredByGeofence,
            healthFollowUpDueAt: dueAt,
            healthOutcome: optIn48hHealthCheck ? .pending : nil
        )
        upsertCheckIn(record, geofenceManager: geofenceManager, scheduleHealthCheck: optIn48hHealthCheck)
    }

    func recordHealthFollowUp(checkInID: UUID, outcome: PostSessionHealthOutcome) {
        guard let idx = checkIns.firstIndex(where: { $0.id == checkInID }) else { return }
        checkIns[idx].healthOutcome = outcome
        persistState()
    }

    private func upsertCheckIn(_ record: SessionCheckIn, geofenceManager: BeachGeofenceManager?, scheduleHealthCheck: Bool) {
        checkIns.removeAll { $0.spotName == record.spotName && $0.hourBucketISO == record.hourBucketISO }
        checkIns.insert(record, at: 0)
        if checkIns.count > 500 {
            checkIns = Array(checkIns.prefix(500))
        }
        persistState()

        if scheduleHealthCheck, let geofenceManager {
            geofenceManager.schedule48HourRunoffHealthCheck(spotName: record.spotName, checkInID: record.id)
        }

        let anonID = anonymousDeviceID()
        Task {
            await CoastalDataService.shared.postFeedbackToServer(checkIn: record, anonymousDeviceID: anonID)
        }
    }

    // MARK: - Local Persistence (Device-Only Privacy)

    private func anonymousDeviceID() -> String {
        if let existing = UserDefaults.standard.string(forKey: deviceIDKey) {
            return existing
        }
        let created = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        UserDefaults.standard.set(created, forKey: deviceIDKey)
        return created
    }

    private func loadPersistedState() {
        let ud = UserDefaults.standard
        if let favArr = ud.stringArray(forKey: favoritesKey) {
            favoriteNames = Set(favArr)
        }
        if let customData = ud.data(forKey: customSpotsKey),
           let decoded = try? JSONDecoder().decode([SurfSpot].self, from: customData) {
            customSpots = decoded
        }
        if let checkData = ud.data(forKey: checkInsKey),
           let decoded = try? JSONDecoder().decode([SessionCheckIn].self, from: checkData) {
            checkIns = decoded
        }
    }

    private func persistState() {
        let ud = UserDefaults.standard
        ud.set(Array(favoriteNames), forKey: favoritesKey)
        if let customData = try? JSONEncoder().encode(customSpots) {
            ud.set(customData, forKey: customSpotsKey)
        }
        if let checkData = try? JSONEncoder().encode(checkIns) {
            ud.set(checkData, forKey: checkInsKey)
        }
    }
}
