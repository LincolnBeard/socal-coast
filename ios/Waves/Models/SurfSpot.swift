import Foundation
import CoreLocation

enum BreakKind: String, Codable, Sendable {
    case beachbreak = "Beachbreak"
    case pierSandbar = "Pier & Sandbar"
    case jettyWedge = "Jetty / Wedge"
    case reefCove = "Reef & Cove"
    case cobblestonePoint = "Cobblestone Point"
}

struct PublishedBacktestStats: Codable, Hashable, Sendable {
    let stationLabel: String
    let stormExceedancePercent: Int
    let medianClearanceDays: Int
    let dryWeatherRiskPercent: Double
}

struct HydrologyProfile: Codable, Hashable, Sendable {
    let drainName: String?
    let countyMatchTokens: [String]
    /// Present only for stations published in research/beachwatch-backtest.md (Crystal Cove, Santa Ana River, Doheny)
    let publishedBacktest: PublishedBacktestStats?
    let hydrologySummary: String

    var isCreekOrRiverOutlet: Bool {
        drainName != nil
    }
}

struct SurfSpot: Identifiable, Codable, Hashable, Sendable {
    var id: String { name }
    let name: String
    let area: String
    let latitude: Double
    let longitude: Double
    let isCoreBuoySpot: Bool
    let isCustom: Bool
    let aliases: [String]
    let buoyStationID: String
    let breakKind: BreakKind
    let idealTideNote: String
    let hydrology: HydrologyProfile

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }

    func distanceMiles(from location: CLLocationCoordinate2D) -> Double {
        GeoMath.distanceMiles(
            lat1: location.latitude,
            lon1: location.longitude,
            lat2: latitude,
            lon2: longitude
        )
    }
}

enum GeoMath {
    static func distanceMiles(lat1: Double, lon1: Double, lat2: Double, lon2: Double) -> Double {
        let earthRadiusMi = 3958.8
        let dLat = (lat2 - lat1) * .pi / 180.0
        let dLon = (lon2 - lon1) * .pi / 180.0
        let a = pow(sin(dLat / 2), 2)
            + cos(lat1 * .pi / 180.0) * cos(lat2 * .pi / 180.0) * pow(sin(dLon / 2), 2)
        return 2.0 * earthRadiusMi * asin(min(1.0, sqrt(a)))
    }

    static func compass8(degrees: Double) -> String {
        let dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        let normalized = ((degrees.truncatingRemainder(dividingBy: 360)) + 360).truncatingRemainder(dividingBy: 360)
        let idx = Int(round(normalized / 45.0)) % 8
        return dirs[idx]
    }

    static func bearingCompass(fromLat: Double, fromLon: Double, toLat: Double, toLon: Double) -> String {
        let dLon = (toLon - fromLon) * .pi / 180.0
        let lat1 = fromLat * .pi / 180.0
        let lat2 = toLat * .pi / 180.0
        let y = sin(dLon) * cos(lat2)
        let x = cos(lat1) * sin(lat2) - sin(lat1) * cos(lat2) * cos(dLon)
        let deg = atan2(y, x) * 180.0 / .pi
        return compass8(degrees: deg)
    }
}

enum SpotCatalog {
    struct BuoyMeta: Sendable {
        let id: String
        let name: String
        let latitude: Double
        let longitude: Double
    }

    static let buoys: [String: BuoyMeta] = [
        "46222": BuoyMeta(id: "46222", name: "San Pedro Channel", latitude: 33.618, longitude: -118.317),
        "46224": BuoyMeta(id: "46224", name: "Oceanside Offshore", latitude: 33.178, longitude: -117.472),
        "46086": BuoyMeta(id: "46086", name: "San Clemente Basin", latitude: 32.499, longitude: -118.052)
    ]

    // Hydrology profiles aligned strictly with docs/surf.js OUTLETS and published research/beachwatch-backtest.md stations
    private static let crystalCoveBacktested = HydrologyProfile(
        drainName: nil,
        countyMatchTokens: [],
        publishedBacktest: PublishedBacktestStats(stationLabel: "Crystal Cove (39S)", stormExceedancePercent: 6, medianClearanceDays: 3, dryWeatherRiskPercent: 0.4),
        hydrologySummary: "BeachWatch 2010–2026 (144 storms): 6% storm exceedance, 3-day median clearance, 0.4% dry-weather exceedance."
    )

    private static let openBluffClean = HydrologyProfile(
        drainName: nil,
        countyMatchTokens: [],
        publishedBacktest: nil,
        hydrologySummary: "Bluff-backed open coast away from major storm channels; check OC Health beach status after rain."
    )

    private static let openSandbarStandard = HydrologyProfile(
        drainName: nil,
        countyMatchTokens: [],
        publishedBacktest: nil,
        hydrologySummary: "Open sandbar break away from named creek outlets; standard 72h post-rain guidance applies."
    )

    private static let sealBeachSanGabriel = HydrologyProfile(
        drainName: "the San Gabriel River",
        countyMatchTokens: ["seal beach", "san gabriel"],
        publishedBacktest: nil,
        hydrologySummary: "Adjacent to the San Gabriel River mouth; county lifts advisories on passing samples rather than the 72h clock."
    )

    private static let santaAnaRiverProfile = HydrologyProfile(
        drainName: "the Santa Ana River",
        countyMatchTokens: ["santa ana river", "huntington state beach"],
        publishedBacktest: PublishedBacktestStats(stationLabel: "Santa Ana River mouth (Stn 0)", stormExceedancePercent: 32, medianClearanceDays: 6, dryWeatherRiskPercent: 1.7),
        hydrologySummary: "BeachWatch 2010–2026 (144 storms): 32% storm exceedance with 6-day median clearance — flat 72h rule clears early."
    )

    private static let alisoCreekProfile = HydrologyProfile(
        drainName: "Aliso Creek",
        countyMatchTokens: ["aliso"],
        publishedBacktest: nil,
        hydrologySummary: "Drains Aliso Creek; county postings lift on passing water samples, so treat the 72h clock as a floor."
    )

    private static let saltCreekProfile = HydrologyProfile(
        drainName: "Salt Creek",
        countyMatchTokens: ["salt creek"],
        publishedBacktest: nil,
        hydrologySummary: "Drains Salt Creek outlet; check live OC Health status above before calling post-storm water clean."
    )

    private static let dohenySanJuanProfile = HydrologyProfile(
        drainName: "San Juan Creek",
        countyMatchTokens: ["doheny", "san juan creek"],
        publishedBacktest: PublishedBacktestStats(stationLabel: "Doheny State Beach (S-0)", stormExceedancePercent: 43, medianClearanceDays: 10, dryWeatherRiskPercent: 9.8),
        hydrologySummary: "BeachWatch 2010–2026 (157 storms): 43% storm exceedance, 10-day median clearance, and 9.8% dry-weather exceedance."
    )

    private static let pocheCreekProfile = HydrologyProfile(
        drainName: "Poche Creek",
        countyMatchTokens: ["poche"],
        publishedBacktest: nil,
        hydrologySummary: "Drains Poche Creek right on the beach; county lifts postings on passing lab samples, not on the 72h clock."
    )

    private static let sanOnofreCreekProfile = HydrologyProfile(
        drainName: "San Onofre Creek",
        countyMatchTokens: ["san onofre"],
        publishedBacktest: nil,
        hydrologySummary: "Drains seasonal San Onofre Creek; check county beach postings after heavy rain."
    )

    private static let sanMateoTrestlesProfile = HydrologyProfile(
        drainName: "San Mateo Creek",
        countyMatchTokens: ["san mateo", "trestles"],
        publishedBacktest: nil,
        hydrologySummary: "Drains San Mateo Creek lagoon; treat the 72h countdown as guidance and check county status after storms."
    )

    // Core 5 primary ranked breaks + full 35-break Orange County library (Seal Beach -> Church)
    static let allBuiltInSpots: [SurfSpot] = [
        SurfSpot(name: "Seal Beach Pier", area: "Seal Beach", latitude: 33.7396, longitude: -118.1065, isCoreBuoySpot: false, isCustom: false, aliases: ["ray bay", "seal"], buoyStationID: "46222", breakKind: .pierSandbar, idealTideNote: "Best on medium-rising tide; walled on low.", hydrology: sealBeachSanGabriel),
        SurfSpot(name: "Bolsa Chica", area: "Huntington Beach", latitude: 33.6985, longitude: -118.0510, isCoreBuoySpot: false, isCustom: false, aliases: ["bolsa", "tin can"], buoyStationID: "46222", breakKind: .beachbreak, idealTideNote: "Mellow sandbars; prefers mid-to-high tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "Huntington Cliffs", area: "Huntington Beach", latitude: 33.6855, longitude: -118.0195, isCoreBuoySpot: false, isCustom: false, aliases: ["dog beach", "goldenwest"], buoyStationID: "46222", breakKind: .beachbreak, idealTideNote: "Punchier on incoming mid tide; swamps at extreme high.", hydrology: openSandbarStandard),
        SurfSpot(name: "Huntington Pier", area: "Huntington Beach", latitude: 33.6550, longitude: -118.0030, isCoreBuoySpot: true, isCustom: false, aliases: ["hb pier", "surf city", "northside", "southside"], buoyStationID: "46222", breakKind: .pierSandbar, idealTideNote: "Consistent all tides; low-to-mid sharpens pier bowl.", hydrology: openSandbarStandard),
        SurfSpot(name: "Magnolia Street", area: "Huntington Beach", latitude: 33.6408, longitude: -117.9658, isCoreBuoySpot: false, isCustom: false, aliases: ["state beach", "magnolia"], buoyStationID: "46222", breakKind: .beachbreak, idealTideNote: "Peaky beachbreak; prefers low-to-medium rising tide.", hydrology: santaAnaRiverProfile),
        SurfSpot(name: "River Jetties", area: "Newport Beach", latitude: 33.6295, longitude: -117.9565, isCoreBuoySpot: false, isCustom: false, aliases: ["river mouth", "santa ana river"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Shifty jetty sandbars; medium tide holds best shape.", hydrology: santaAnaRiverProfile),
        SurfSpot(name: "56th Street", area: "Newport Beach", latitude: 33.6239, longitude: -117.9459, isCoreBuoySpot: false, isCustom: false, aliases: ["56th"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Hollow jetty corners; drains hard and fast on low tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "54th Street", area: "Newport Beach", latitude: 33.6237, longitude: -117.9445, isCoreBuoySpot: false, isCustom: false, aliases: ["54th"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Quick A-frames on low-to-mid; slows above 4 ft tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "Newport, low 30s", area: "Newport Beach", latitude: 33.6180, longitude: -117.9450, isCoreBuoySpot: true, isCustom: false, aliases: ["32nd", "36th", "echo beach"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Classic jetty peaks; best on medium incoming push.", hydrology: openSandbarStandard),
        SurfSpot(name: "40th Street", area: "Newport Beach", latitude: 33.6197, longitude: -117.9345, isCoreBuoySpot: false, isCustom: false, aliases: ["40th"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Punchy beach/jetty peak; prefers mid tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "36th Street", area: "Newport Beach", latitude: 33.6170, longitude: -117.9341, isCoreBuoySpot: false, isCustom: false, aliases: ["36th"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Steep takeoff on low-mid; backs off near high tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "Blackies / Newport Pier", area: "Newport Beach", latitude: 33.6070, longitude: -117.9290, isCoreBuoySpot: true, isCustom: false, aliases: ["blackies", "blackie's", "newport pier", "20th"], buoyStationID: "46222", breakKind: .pierSandbar, idealTideNote: "Shines on winter WNW; high tide slows it down.", hydrology: openSandbarStandard),
        SurfSpot(name: "15th Street", area: "Newport Beach", latitude: 33.6072, longitude: -117.9206, isCoreBuoySpot: false, isCustom: false, aliases: ["15th"], buoyStationID: "46222", breakKind: .beachbreak, idealTideNote: "South-swell magnet; closes out on drained minus tides.", hydrology: openSandbarStandard),
        SurfSpot(name: "The Wedge", area: "Newport Beach", latitude: 33.5932, longitude: -117.8825, isCoreBuoySpot: false, isCustom: false, aliases: ["wedge", "balboa"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Mutant side-wave refraction; blackball hours in summer.", hydrology: openSandbarStandard),
        SurfSpot(name: "Corona del Mar", area: "Newport Beach", latitude: 33.5939, longitude: -117.8765, isCoreBuoySpot: false, isCustom: false, aliases: ["big corona", "cdm"], buoyStationID: "46222", breakKind: .jettyWedge, idealTideNote: "Needs sizable S swell to wrap inside harbor jetty.", hydrology: openBluffClean),
        SurfSpot(name: "Crystal Cove", area: "Newport Beach", latitude: 33.5750, longitude: -117.8420, isCoreBuoySpot: true, isCustom: false, aliases: ["cove", "reef point"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Clean reef/sand corners; mid tide connects sections.", hydrology: crystalCoveBacktested),
        SurfSpot(name: "Crescent Bay", area: "Laguna Beach", latitude: 33.5456, longitude: -117.8023, isCoreBuoySpot: false, isCustom: false, aliases: ["crescent"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Heavy shorebreak/reef; prefers medium-high tide.", hydrology: openBluffClean),
        SurfSpot(name: "Rockpile", area: "Laguna Beach", latitude: 33.5438, longitude: -117.7905, isCoreBuoySpot: false, isCustom: false, aliases: ["heisler"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Shallow boil reef on S swells; mid-to-high safer over rocks.", hydrology: openBluffClean),
        SurfSpot(name: "Thalia Street", area: "Laguna Beach", latitude: 33.5362, longitude: -117.7779, isCoreBuoySpot: false, isCustom: false, aliases: ["thalia"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Rolling S-swell cove; softer and friendlier on mid tide.", hydrology: openBluffClean),
        SurfSpot(name: "Agate Street", area: "Laguna Beach", latitude: 33.5291, longitude: -117.7726, isCoreBuoySpot: false, isCustom: false, aliases: ["agate"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Punchy cove beachbreak; prefers mid-high tide.", hydrology: openBluffClean),
        SurfSpot(name: "Brooks Street", area: "Laguna Beach", latitude: 33.5091, longitude: -117.7490, isCoreBuoySpot: false, isCustom: false, aliases: ["brooks"], buoyStationID: "46222", breakKind: .reefCove, idealTideNote: "Firing left reef on solid S/SW; mid tide lines up inside.", hydrology: openBluffClean),
        SurfSpot(name: "Aliso Beach", area: "Laguna Beach", latitude: 33.5083, longitude: -117.7518, isCoreBuoySpot: false, isCustom: false, aliases: ["aliso creek", "aliso"], buoyStationID: "46222", breakKind: .beachbreak, idealTideNote: "Steep sandbar skim/shorebreak; needs mid-rising tide.", hydrology: alisoCreekProfile),
        SurfSpot(name: "Salt Creek", area: "Dana Point", latitude: 33.4788, longitude: -117.7237, isCoreBuoySpot: false, isCustom: false, aliases: ["gravels", "point", "middles salt creek"], buoyStationID: "46224", breakKind: .reefCove, idealTideNote: "Kelp-sheltered point & Gravels beachbreak; good most tides.", hydrology: saltCreekProfile),
        SurfSpot(name: "Doheny State Beach", area: "Dana Point", latitude: 33.4602, longitude: -117.6768, isCoreBuoySpot: false, isCustom: false, aliases: ["doho", "boneyard"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Long gentle cobble rollers; submerges on extreme high tide.", hydrology: dohenySanJuanProfile),
        SurfSpot(name: "Poche Beach", area: "Capistrano Beach", latitude: 33.4469, longitude: -117.6539, isCoreBuoySpot: false, isCustom: false, aliases: ["poche"], buoyStationID: "46224", breakKind: .reefCove, idealTideNote: "Needs mid tide over cobble/reef shelf.", hydrology: pocheCreekProfile),
        SurfSpot(name: "204s", area: "San Clemente", latitude: 33.4249, longitude: -117.6141, isCoreBuoySpot: false, isCustom: false, aliases: ["204", "north beach"], buoyStationID: "46224", breakKind: .beachbreak, idealTideNote: "Peaky sandbars; best on low-to-medium incoming tide.", hydrology: openSandbarStandard),
        SurfSpot(name: "San Clemente Pier", area: "San Clemente", latitude: 33.4180, longitude: -117.6220, isCoreBuoySpot: true, isCustom: false, aliases: ["sc pier", "pier bowl"], buoyStationID: "46224", breakKind: .pierSandbar, idealTideNote: "Reliable sandbars north & south of pier; mid tide sweet spot.", hydrology: openSandbarStandard),
        SurfSpot(name: "T-Street", area: "San Clemente", latitude: 33.4162, longitude: -117.6176, isCoreBuoySpot: false, isCustom: false, aliases: ["t street", "trafalgar"], buoyStationID: "46224", breakKind: .reefCove, idealTideNote: "Reef peak thrives on mid-to-high tide; blackball rules summer.", hydrology: openBluffClean),
        SurfSpot(name: "San Clemente State Beach", area: "San Clemente", latitude: 33.4039, longitude: -117.6017, isCoreBuoySpot: false, isCustom: false, aliases: ["calafia", "state park"], buoyStationID: "46224", breakKind: .beachbreak, idealTideNote: "Punchy sand/cobble corners; prefers incoming mid tide.", hydrology: openBluffClean),
        SurfSpot(name: "San Onofre", area: "San Onofre", latitude: 33.3730, longitude: -117.5660, isCoreBuoySpot: false, isCustom: false, aliases: ["old man's", "old mans", "san o", "the point", "dog patch"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Forgiving cobble reefs; works across almost any tide.", hydrology: sanOnofreCreekProfile),
        SurfSpot(name: "Cottons", area: "Trestles", latitude: 33.3935, longitude: -117.5995, isCoreBuoySpot: false, isCustom: false, aliases: ["cotton's point"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Heavy long lefts on S/SW; likes medium tide.", hydrology: sanMateoTrestlesProfile),
        SurfSpot(name: "Upper Trestles", area: "Trestles", latitude: 33.3895, longitude: -117.5970, isCoreBuoySpot: false, isCustom: false, aliases: ["uppers"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Fast cobblestone walls; mid tide keeps sections rippable.", hydrology: sanMateoTrestlesProfile),
        SurfSpot(name: "Middles", area: "Trestles", latitude: 33.3873, longitude: -117.5953, isCoreBuoySpot: false, isCustom: false, aliases: ["middle trestles"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Uncrowded A-frames; handles lower tide well.", hydrology: sanMateoTrestlesProfile),
        SurfSpot(name: "Lower Trestles", area: "Trestles", latitude: 33.3853, longitude: -117.5937, isCoreBuoySpot: false, isCustom: false, aliases: ["lowers"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "World-class cobble A-frame; medium-rising tide is magic.", hydrology: sanMateoTrestlesProfile),
        SurfSpot(name: "Church", area: "Trestles", latitude: 33.3800, longitude: -117.5900, isCoreBuoySpot: false, isCustom: false, aliases: ["churches"], buoyStationID: "46224", breakKind: .cobblestonePoint, idealTideNote: "Long tapered point; lower-to-mid tide gives cleanest wall.", hydrology: sanMateoTrestlesProfile)
    ]

    static func customSpot(name: String, area: String = "Custom Break", latitude: Double, longitude: Double) -> SurfSpot {
        let station = latitude >= 33.49 ? "46222" : "46224"
        return SurfSpot(
            name: name,
            area: area,
            latitude: latitude,
            longitude: longitude,
            isCoreBuoySpot: false,
            isCustom: true,
            aliases: [],
            buoyStationID: station,
            breakKind: .beachbreak,
            idealTideNote: "Check incoming mid-tide push for local sandbars.",
            hydrology: openSandbarStandard
        )
    }

    static func searchBuiltIn(query: String) -> [SurfSpot] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard q.count >= 2 else { return [] }
        return allBuiltInSpots.filter { spot in
            spot.name.lowercased().contains(q)
                || spot.area.lowercased().contains(q)
                || spot.aliases.contains(where: { $0.contains(q) || q.contains($0) })
        }
    }
}
