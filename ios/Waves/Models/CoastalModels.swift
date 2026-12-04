import Foundation

enum SurfVerdictKind: String, Codable, Sendable {
    case good = "Good to go"
    case window = "Pick your window"
    case skip = "Skip it"
    case dirtyHold = "Dirty water · Hold"
    case noData = "No data"

    var shortBadge: String {
        switch self {
        case .good: return "GOOD TO GO"
        case .window: return "PICK WINDOW"
        case .skip: return "SKIP IT"
        case .dirtyHold: return "DIRTY WATER"
        case .noData: return "LOADING"
        }
    }
}

enum WindQuality: String, Codable, Sendable {
    case light = "Light"
    case offshore = "Offshore"
    case crossShore = "Cross-shore"
    case onshore = "Onshore"

    var scoreImpact: Int {
        switch self {
        case .light, .offshore: return 1
        case .crossShore: return 0
        case .onshore: return -1
        }
    }
}

struct WindReading: Codable, Hashable, Sendable {
    let mph: Double
    let directionDeg: Double
    let quality: WindQuality
    let severeOnshore: Bool

    var compass: String {
        GeoMath.compass8(degrees: directionDeg)
    }

    var formattedLine: String {
        "\(Int(round(mph))) mph \(compass) (\(quality.rawValue.lowercased()))"
    }
}

struct BuoyReading: Codable, Hashable, Sendable {
    let stationID: String
    let stationName: String
    let latitude: Double
    let longitude: Double
    let observedAt: Date
    let significantHeightFt: Double?
    let swellHeightFt: Double?
    let swellPeriodSec: Double?
    let swellDirectionLabel: String?
    let windWaveHeightFt: Double?
    let windWavePeriodSec: Double?
}

struct TideExtrema: Codable, Hashable, Sendable, Identifiable {
    var id: TimeInterval { time.timeIntervalSince1970 }
    let time: Date
    let heightFt: Double
    let isHigh: Bool

    var kindLabel: String { isHigh ? "High" : "Low" }
}

struct TideSnapshot: Codable, Hashable, Sendable {
    let currentHeightFt: Double
    let isRising: Bool
    let fiveDayMinFt: Double
    let fiveDayMaxFt: Double
    let nextExtrema: TideExtrema?

    var gaugeProgress: Double {
        let lo = fiveDayMinFt - 0.3
        let hi = fiveDayMaxFt + 0.3
        guard hi > lo else { return 0.5 }
        return min(1.0, max(0.0, (currentHeightFt - lo) / (hi - lo)))
    }
}

struct RainGaugeReading: Codable, Hashable, Sendable {
    let id: String
    let name: String
    let shortName: String
    let latitude: Double
    let longitude: Double
    let windowsInches: [String: Double]
    let distanceMiles: Double
    let compassDirection: String

    var rain24hInches: Double {
        windowsInches["24h"] ?? 0.0
    }

    var isActivelyRaining: Bool {
        (windowsInches["1h"] ?? 0) >= 0.02 || (windowsInches["15m"] ?? 0) > 0
    }
}

enum RunoffState: String, Codable, Sendable {
    case clean
    case raining
    case dirty
    case countyPosted
    case unknown

    var isUnsafeForSurf: Bool {
        switch self {
        case .raining, .dirty, .countyPosted:
            return true
        case .clean, .unknown:
            return false
        }
    }
}

struct RunoffAssessment: Codable, Hashable, Sendable {
    let state: RunoffState
    let stormTotalInches: Double?
    let rain24hInches: Double
    let hoursRemaining: Int?
    let estimatedClearDate: Date?
    let gauge: RainGaugeReading?
    let countyPostingActive: Bool
    let countyStatusText: String
    let headlineCallout: String
    let detailExplanation: String
}

struct NWSSurfZoneForecast: Codable, Hashable, Sendable {
    let ripCurrentRisk: String?
    let surfHeightRange: String?
    let waterTemperature: String?
    let advisoryBanner: String?
    let remarks: String?
}

struct HourlySurfPoint: Codable, Hashable, Sendable, Identifiable {
    var id: Int { hourIndex }
    let hourIndex: Int
    let date: Date
    let swellHeightFt: Double
    let swellPeriodSec: Double
    let swellDirectionDeg: Double?
    let windWaveHeightFt: Double?
    let wind: WindReading?
    let rawSurfScore: Int
    let effectiveScore: Int
    let rawVerdict: SurfVerdictKind
    let effectiveVerdict: SurfVerdictKind
    let reasons: [String]
    let isDaylight: Bool

    var totalHeightFt: Double {
        guard let ww = windWaveHeightFt else { return swellHeightFt }
        return hypot(swellHeightFt, ww)
    }
}

struct BestSurfWindow: Codable, Hashable, Sendable {
    let startHour: Int
    let endHour: Int
    let averageScore: Double
    let isCleanWindow: Bool
}

struct GlassWindowSummary: Codable, Hashable, Sendable {
    let closesAtHour: Int?
    let summaryText: String
}

struct BuoyModelReceipt: Codable, Hashable, Sendable {
    let buoyStationID: String
    let buoyName: String
    let buoyDistanceMiles: Double
    let measuredSwellFt: Double
    let measuredPeriodSec: Double?
    let modelSwellFt: Double
    let modelPeriodSec: Double?
    let spotAccuracyPercent: Int?
    let loggedChecksCount: Int

    var heightDeltaFt: Double {
        modelSwellFt - measuredSwellFt
    }

    var deltaFormatted: String {
        let d = heightDeltaFt
        if abs(d) < 0.15 { return "Spot-on (Δ 0.0 ft)" }
        return String(format: "Model %@%.1f ft vs buoy", d > 0 ? "+" : "", d)
    }
}

struct SpotEvaluation: Identifiable, Sendable {
    var id: String { spot.name }
    let spot: SurfSpot
    let liveSwellFt: Double?
    let livePeriodSec: Double?
    let liveSwellDirectionDeg: Double?
    let liveSwellDirectionLabel: String?
    let liveWindWaveFt: Double?
    let liveWind: WindReading?
    let sourceLabel: String
    let rawScore: Int
    let effectiveScore: Int
    let rawVerdict: SurfVerdictKind
    let effectiveVerdict: SurfVerdictKind
    let reasons: [String]
    let hourlySeries: [HourlySurfPoint]
    let todayBestWindow: BestSurfWindow?
    let glassWindow: GlassWindowSummary?
    let runoff: RunoffAssessment
    let receipt: BuoyModelReceipt?

    func snapshot(forHourIndex selectedHour: Int?) -> DisplayedSpotSnapshot {
        if let idx = selectedHour,
           let pt = hourlySeries.first(where: { $0.hourIndex == idx }) {
            let dayIndex = idx / 24
            let daySlice = hourlySeries.filter { ($0.hourIndex / 24) == dayIndex && ($0.hourIndex % 24) >= 5 && ($0.hourIndex % 24) <= 20 }
            let win = SurfScoringEngine.bestWindow(in: daySlice, minimumHourOfDay: dayIndex == 0 ? Calendar.current.component(.hour, from: Date()) : 6)
            return DisplayedSpotSnapshot(
                swellFt: pt.swellHeightFt,
                periodSec: pt.swellPeriodSec,
                swellDirectionDeg: pt.swellDirectionDeg,
                swellDirectionText: pt.swellDirectionDeg.map { GeoMath.compass8(degrees: $0) } ?? "",
                wind: pt.wind,
                score: pt.effectiveScore,
                verdict: pt.effectiveVerdict,
                reasons: pt.reasons,
                sourceLabel: "Offshore model (forecast)",
                dayBars: daySlice,
                bestWindow: win,
                selectedHourOfDay: idx % 24,
                isForecastHour: true
            )
        }

        let todaySlice = hourlySeries.filter { ($0.hourIndex / 24) == 0 && ($0.hourIndex % 24) >= 5 && ($0.hourIndex % 24) <= 20 }
        let dirText = liveSwellDirectionLabel ?? liveSwellDirectionDeg.map { GeoMath.compass8(degrees: $0) } ?? ""
        return DisplayedSpotSnapshot(
            swellFt: liveSwellFt,
            periodSec: livePeriodSec,
            swellDirectionDeg: liveSwellDirectionDeg,
            swellDirectionText: dirText,
            wind: liveWind,
            score: effectiveScore,
            verdict: effectiveVerdict,
            reasons: reasons,
            sourceLabel: sourceLabel,
            dayBars: todaySlice,
            bestWindow: todayBestWindow,
            selectedHourOfDay: Calendar.current.component(.hour, from: Date()),
            isForecastHour: false
        )
    }
}

struct DisplayedSpotSnapshot: Sendable {
    let swellFt: Double?
    let periodSec: Double?
    let swellDirectionDeg: Double?
    let swellDirectionText: String
    let wind: WindReading?
    let score: Int
    let verdict: SurfVerdictKind
    let reasons: [String]
    let sourceLabel: String
    let dayBars: [HourlySurfPoint]
    let bestWindow: BestSurfWindow?
    let selectedHourOfDay: Int
    let isForecastHour: Bool
}

// MARK: - Ground-Truth Moat Models (Feedback + Geofence Post-Session + 48h Health Loop)

enum ForecastCallRating: String, Codable, CaseIterable, Sendable {
    case better = "better"
    case right = "right"
    case worse = "worse"

    var label: String {
        switch self {
        case .better: return "Better"
        case .right: return "Right"
        case .worse: return "Worse"
        }
    }
}

enum ActualSurfSizeBucket: String, Codable, CaseIterable, Sendable {
    case ankleKnee = "Knee–Waist"
    case chestHead = "Chest–Head"
    case overhead = "Overhead+"
    case flat = "Flat / Ankle"
}

enum LineupCrowdBucket: String, Codable, CaseIterable, Sendable {
    case empty = "Empty"
    case workable = "Workable"
    case zoo = "Packed Zoo"
}

enum WaterSensoryReport: String, Codable, CaseIterable, Sendable {
    case clean = "Crystal / Clean"
    case murky = "Murky / Foam"
    case runoffSmell = "Runoff Smell"
    case debris = "Trash / Plume"
}

enum PostSessionHealthOutcome: String, Codable, CaseIterable, Sendable {
    case pending = "Pending 48h Check"
    case feltFine = "100% Healthy"
    case earSinus = "Ear / Sinus Issue"
    case giStomach = "Stomach / GI"
    case skinEye = "Skin / Eye Irritation"
}

struct SessionCheckIn: Identifiable, Codable, Hashable, Sendable {
    let id: UUID
    let timestamp: Date
    let spotName: String
    let hourBucketISO: String
    var callRating: ForecastCallRating
    var actualSize: ActualSurfSizeBucket?
    var crowd: LineupCrowdBucket?
    var waterSensory: WaterSensoryReport?
    let forecastedVerdict: String
    let forecastedSwellFt: Double?
    let forecastedPeriodSec: Double?
    let runoffStateRaw: String
    let triggeredByGeofence: Bool
    var healthFollowUpDueAt: Date?
    var healthOutcome: PostSessionHealthOutcome?
}

enum OceanWashMode: String, CaseIterable, Codable, Sendable {
    case smooth = "Smooth"
    case bands = "Bands"
    case contours = "Contours"
    case dots = "Dots"
}
