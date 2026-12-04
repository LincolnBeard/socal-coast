import Foundation
import MapKit

actor CoastalDataService {
    static let shared = CoastalDataService()

    private let metersToFeet = 3.28084
    private let socalAPIBase = "https://socal-coast-api.vercel.app"
    private let laRainAPIBase = "https://api.larain.info"

    private let session: URLSession = {
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 18
        config.timeoutIntervalForResource = 30
        config.urlCache = URLCache(memoryCapacity: 16 * 1024 * 1024, diskCapacity: 64 * 1024 * 1024)
        return URLSession(configuration: config)
    }()

    // MARK: - 1. Offshore 9x6 Ocean Grid (Swell + Wind Flow Field)

    func fetchOceanGrid() async -> OceanGrid {
        // Primary: shared edge-cached 9x6 grid from Kevin's socal-coast-api
        if let url = URL(string: "\(socalAPIBase)/api/grid"),
           let data = try? await fetchData(url),
           let parsed = Self.parseGridPayload(data: data, metersToFeet: metersToFeet) {
            return parsed
        }

        // Fallback: direct 54-point multi-coordinate Open-Meteo Marine + Forecast query
        var lats: [String] = []
        var lons: [String] = []
        for y in 0..<OceanGrid.ny {
            for x in 0..<OceanGrid.nx {
                lats.append(String(format: "%.4f", OceanGrid.lat0 + Double(y) * OceanGrid.dLat))
                lons.append(String(format: "%.4f", OceanGrid.lon0 + Double(x) * OceanGrid.dLon))
            }
        }
        let qs = "latitude=\(lats.joined(separator: ","))&longitude=\(lons.joined(separator: ","))"
        let marURL = URL(string: "https://marine-api.open-meteo.com/v1/marine?\(qs)&hourly=swell_wave_height,swell_wave_period,swell_wave_direction&forecast_days=6&timezone=America%2FLos_Angeles")
        let wxURL = URL(string: "https://api.open-meteo.com/v1/forecast?\(qs)&hourly=wind_speed_10m,wind_direction_10m&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph")

        if let marURL, let wxURL {
            async let marData = try? fetchData(marURL)
            async let wxData = try? fetchData(wxURL)
            if let m = await marData, let w = await wxData,
               let grid = Self.parseSeparateGridPayloads(marData: m, wxData: w, metersToFeet: metersToFeet) {
                return grid
            }
        }

        return OceanGrid.fallbackSoCalGrid()
    }

    private struct GridEnvelope: Decodable {
        let mar: [MarineGridCell]
        let wx: [WindGridCell]
    }

    private struct MarineGridCell: Decodable {
        struct Hourly: Decodable {
            let swell_wave_height: [Double?]?
            let swell_wave_period: [Double?]?
            let swell_wave_direction: [Double?]?
        }
        let hourly: Hourly?
    }

    private struct WindGridCell: Decodable {
        struct Hourly: Decodable {
            let wind_speed_10m: [Double?]?
            let wind_direction_10m: [Double?]?
        }
        let hourly: Hourly?
    }

    private static func parseGridPayload(data: Data, metersToFeet: Double) -> OceanGrid? {
        guard let env = try? JSONDecoder().decode(GridEnvelope.self, from: data) else { return nil }
        return buildGrid(marCells: env.mar, wxCells: env.wx, metersToFeet: metersToFeet)
    }

    private static func parseSeparateGridPayloads(marData: Data, wxData: Data, metersToFeet: Double) -> OceanGrid? {
        guard let marCells = try? JSONDecoder().decode([MarineGridCell].self, from: marData),
              let wxCells = try? JSONDecoder().decode([WindGridCell].self, from: wxData) else {
            return nil
        }
        return buildGrid(marCells: marCells, wxCells: wxCells, metersToFeet: metersToFeet)
    }

    private static func buildGrid(marCells: [MarineGridCell], wxCells: [WindGridCell], metersToFeet: Double) -> OceanGrid? {
        guard marCells.count >= OceanGrid.cellCount, wxCells.count >= OceanGrid.cellCount else { return nil }
        let hours = min(
            marCells.first?.hourly?.swell_wave_height?.count ?? 0,
            wxCells.first?.hourly?.wind_speed_10m?.count ?? 0
        )
        guard hours > 0 else { return nil }

        let total = OceanGrid.cellCount * hours
        var swH = Array(repeating: Double.nan, count: total)
        var swP = Array(repeating: Double.nan, count: total)
        var swD = Array(repeating: Double.nan, count: total)
        var wS = Array(repeating: Double.nan, count: total)
        var wD = Array(repeating: Double.nan, count: total)

        for cell in 0..<OceanGrid.cellCount {
            let mh = marCells[cell].hourly
            let wh = wxCells[cell].hourly
            for h in 0..<hours {
                let idx = cell * hours + h
                if let val = mh?.swell_wave_height?[safe: h] ?? nil { swH[idx] = val * metersToFeet }
                if let val = mh?.swell_wave_period?[safe: h] ?? nil { swP[idx] = val }
                if let val = mh?.swell_wave_direction?[safe: h] ?? nil { swD[idx] = val }
                if let val = wh?.wind_speed_10m?[safe: h] ?? nil { wS[idx] = val }
                if let val = wh?.wind_direction_10m?[safe: h] ?? nil { wD[idx] = val }
            }
        }
        return OceanGrid(hourCount: hours, swellHeightFt: swH, swellPeriodSec: swP, swellDirDeg: swD, windSpeedMph: wS, windDirDeg: wD)
    }

    // MARK: - 2. Direct NDBC Spectral Buoys (.spec feeds: 46222, 46224, 46086)

    func fetchBuoys() async -> [String: BuoyReading] {
        var results: [String: BuoyReading] = [:]
        await withTaskGroup(of: (String, BuoyReading?).self) { group in
            for (stationID, meta) in SpotCatalog.buoys {
                group.addTask {
                    let reading = await self.fetchSingleBuoy(stationID: stationID, meta: meta)
                    return (stationID, reading)
                }
            }
            for await (id, reading) in group {
                if let reading { results[id] = reading }
            }
        }
        return results
    }

    private func fetchSingleBuoy(stationID: String, meta: SpotCatalog.BuoyMeta) async -> BuoyReading? {
        guard let url = URL(string: "https://www.ndbc.noaa.gov/data/realtime2/\(stationID).spec"),
              let data = try? await fetchData(url),
              let text = String(data: data, encoding: .utf8) else {
            return nil
        }
        return Self.parseNDBCSpec(text: text, stationID: stationID, meta: meta, metersToFeet: metersToFeet)
    }

    nonisolated static func parseNDBCSpec(
        text: String,
        stationID: String,
        meta: SpotCatalog.BuoyMeta,
        metersToFeet: Double = 3.28084
    ) -> BuoyReading? {
        for rawLine in text.split(whereSeparator: \.isNewline) {
            let line = rawLine.trimmingCharacters(in: .whitespaces)
            if line.isEmpty || line.hasPrefix("#") { continue }
            let parts = line.split(whereSeparator: \.isWhitespace).map(String.init)
            guard parts.count >= 15 else { continue }

            func doubleAt(_ index: Int) -> Double? {
                guard index < parts.count, parts[index] != "MM", parts[index] != "99.0" else { return nil }
                return Double(parts[index])
            }

            // Columns: YY MM DD hh mm WVHT SwH SwP WWH WWP SwD WWD STEEPNESS APD MWD
            var comps = DateComponents()
            comps.timeZone = TimeZone(secondsFromGMT: 0)
            comps.year = Int(parts[0])
            comps.month = Int(parts[1])
            comps.day = Int(parts[2])
            comps.hour = Int(parts[3])
            comps.minute = Int(parts[4])
            let date = Calendar(identifier: .gregorian).date(from: comps) ?? Date()

            let wvht = doubleAt(5).map { (round($0 * metersToFeet * 10)) / 10 }
            let swH = doubleAt(6).map { (round($0 * metersToFeet * 10)) / 10 }
            let swP = doubleAt(7)
            let wwH = doubleAt(8).map { (round($0 * metersToFeet * 10)) / 10 }
            let wwP = doubleAt(9)
            let swDir = parts[10] == "MM" ? nil : parts[10]

            return BuoyReading(
                stationID: stationID,
                stationName: meta.name,
                latitude: meta.latitude,
                longitude: meta.longitude,
                observedAt: date,
                significantHeightFt: wvht,
                swellHeightFt: swH,
                swellPeriodSec: swP,
                swellDirectionLabel: swDir,
                windWaveHeightFt: wwH,
                windWavePeriodSec: wwP
            )
        }
        return nil
    }

    // MARK: - 3. NOAA CO-OPS Tides (Station 9410580 Newport Beach, MLLW)

    func fetchTidePredictions() async -> [TideExtrema] {
        let cal = Calendar.current
        let yesterday = cal.date(byAdding: .day, value: -1, to: Date()) ?? Date()
        let fmt = DateFormatter()
        fmt.dateFormat = "yyyyMMdd"
        let beginDate = fmt.string(from: yesterday)

        let urlStr = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions&application=duganlabs-waves&begin_date=\(beginDate)&range=180&datum=MLLW&station=9410580&time_zone=lst_ldt&units=english&interval=hilo&format=json"
        guard let url = URL(string: urlStr),
              let data = try? await fetchData(url) else {
            return []
        }

        struct NOAAResponse: Decodable {
            struct Pred: Decodable {
                let t: String
                let v: String
                let type: String
            }
            let predictions: [Pred]?
        }

        guard let decoded = try? JSONDecoder().decode(NOAAResponse.self, from: data),
              let preds = decoded.predictions else {
            return []
        }

        let parseFmt = DateFormatter()
        parseFmt.dateFormat = "yyyy-MM-dd HH:mm"
        parseFmt.timeZone = TimeZone(identifier: "America/Los_Angeles")

        return preds.compactMap { p in
            guard let date = parseFmt.date(from: p.t),
                  let ft = Double(p.v) else { return nil }
            return TideExtrema(time: date, heightFt: ft, isHigh: p.type == "H")
        }
    }

    nonisolated static func interpolateTide(predictions: [TideExtrema], at date: Date) -> TideSnapshot? {
        guard predictions.count >= 2 else { return nil }
        let target = date.timeIntervalSince1970
        let minFt = predictions.map(\.heightFt).min() ?? 0.0
        let maxFt = predictions.map(\.heightFt).max() ?? 5.5
        let next = predictions.first(where: { $0.time.timeIntervalSince1970 > target })

        for i in 0..<(predictions.count - 1) {
            let t0 = predictions[i].time.timeIntervalSince1970
            let t1 = predictions[i + 1].time.timeIntervalSince1970
            if target >= t0 && target <= t1 && t1 > t0 {
                let f = (target - t0) / (t1 - t0)
                let v0 = predictions[i].heightFt
                let v1 = predictions[i + 1].heightFt
                let height = v0 + (v1 - v0) * (0.5 - 0.5 * cos(.pi * f))
                return TideSnapshot(
                    currentHeightFt: height,
                    isRising: v1 > v0,
                    fiveDayMinFt: minFt,
                    fiveDayMaxFt: maxFt,
                    nextExtrema: next
                )
            }
        }
        return nil
    }

    // MARK: - 4. Rain Gauges (LA Rain ALERT Network) & OC Health County Postings

    struct RawGauge: Decodable, Sendable {
        let id: String?
        let name: String?
        let short: String?
        let lat: Double
        let lon: Double
        let `in`: [String: Double?]?
    }

    func fetchRawGauges() async -> [RawGauge] {
        struct GaugeEnvelope: Decodable {
            let gauges: [RawGauge]?
        }
        guard let url = URL(string: "\(laRainAPIBase)/api/gauges"),
              let data = try? await fetchData(url),
              let env = try? JSONDecoder().decode(GaugeEnvelope.self, from: data) else {
            return []
        }
        return env.gauges ?? []
    }

    nonisolated static func selectConservativeGauge(for spot: SurfSpot, from rawGauges: [RawGauge]) -> RainGaugeReading? {
        guard !rawGauges.isEmpty else { return nil }
        let nearestThree = rawGauges
            .sorted {
                let d0 = pow($0.lat - spot.latitude, 2) + pow($0.lon - spot.longitude, 2)
                let d1 = pow($1.lat - spot.latitude, 2) + pow($1.lon - spot.longitude, 2)
                return d0 < d1
            }
            .prefix(3)

        func cleanWindows(_ raw: [String: Double?]?) -> [String: Double] {
            guard let raw else { return [:] }
            var out: [String: Double] = [:]
            for (k, v) in raw {
                if let val = v, !val.isNaN { out[k] = val }
            }
            return out
        }

        guard let chosen = nearestThree.max(by: { a, b in
            let sa = SurfScoringEngine.stormTotalInches(windows: cleanWindows(a.in)) ?? -1
            let sb = SurfScoringEngine.stormTotalInches(windows: cleanWindows(b.in)) ?? -1
            return sa < sb
        }) else {
            return nil
        }

        let dist = GeoMath.distanceMiles(lat1: spot.latitude, lon1: spot.longitude, lat2: chosen.lat, lon2: chosen.lon)
        let dir = GeoMath.bearingCompass(fromLat: spot.latitude, fromLon: spot.longitude, toLat: chosen.lat, toLon: chosen.lon)
        let fullName = chosen.name ?? "Coastal Gauge"
        let shortName = chosen.short ?? fullName

        return RainGaugeReading(
            id: chosen.id ?? shortName,
            name: fullName,
            shortName: shortName,
            latitude: chosen.lat,
            longitude: chosen.lon,
            windowsInches: cleanWindows(chosen.in),
            distanceMiles: dist,
            compassDirection: dir
        )
    }

    nonisolated static func isRainingAlongCoast(gauges: [RawGauge]) -> Bool {
        gauges.contains { g in
            guard g.lon >= -118.55, g.lon <= -117.05, g.lat >= 33.30, g.lat <= 34.05 else { return false }
            let h1 = (g.in?["1h"] ?? nil) ?? 0
            let m15 = (g.in?["15m"] ?? nil) ?? 0
            return h1 >= 0.02 || m15 > 0
        }
    }

    func fetchCountyPostingsText() async -> String? {
        // 1. Try Kevin's cached county parser endpoint
        struct CountyResp: Decodable {
            let ok: Bool?
            let postings: String?
        }
        if let url = URL(string: "\(socalAPIBase)/api/county"),
           let data = try? await fetchData(url),
           let decoded = try? JSONDecoder().decode(CountyResp.self, from: data),
           decoded.ok == true {
            return decoded.postings ?? ""
        }

        // 2. Direct OC Health Care Agency page parse fallback
        guard let ocURL = URL(string: "https://ocbeachinfo.com/"),
              let htmlData = try? await fetchData(ocURL),
              let html = String(data: htmlData, encoding: .utf8) else {
            return nil
        }
        let stripped = html
            .replacingOccurrences(of: "<script[\\s\\S]*?</script>|<style[\\s\\S]*?</style>", with: " ", options: .regularExpression)
            .replacingOccurrences(of: "<[^>]+>", with: " ", options: .regularExpression)
            .replacingOccurrences(of: "&nbsp;", with: " ")
            .replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)

        var activeChunks: [String] = []
        let sections = [("CLOSURES", "WARNINGS"), ("WARNINGS", "ADVISORIES"), ("ADVISORIES", "The Environmental Health staff advises")]
        for (startTag, endTag) in sections {
            if let r1 = stripped.range(of: startTag),
               let r2 = stripped.range(of: endTag, range: r1.upperBound..<stripped.endIndex) {
                let seg = String(stripped[r1.upperBound..<r2.lowerBound]).trimmingCharacters(in: .whitespacesAndNewlines)
                if !seg.localizedCaseInsensitiveContains("no ocean") {
                    activeChunks.append(String(seg.prefix(1500)))
                }
            }
        }
        return activeChunks.joined(separator: " ")
    }

    // MARK: - 5. NWS San Diego Surf Zone Forecast (SGX - Orange County Coastal Areas)

    func fetchNWSSurfZoneForecast() async -> NWSSurfZoneForecast? {
        struct ProductList: Decodable {
            struct Item: Decodable { let id: String }
            let graph: [Item]?
            enum CodingKeys: String, CodingKey { case graph = "@graph" }
        }
        struct ProductDoc: Decodable {
            let productText: String?
        }

        guard let listURL = URL(string: "https://api.weather.gov/products/types/SRF/locations/SGX"),
              let listData = try? await fetchData(listURL),
              let list = try? JSONDecoder().decode(ProductList.self, from: listData),
              let latestID = list.graph?.first?.id,
              let prodURL = URL(string: "https://api.weather.gov/products/\(latestID)"),
              let prodData = try? await fetchData(prodURL),
              let prod = try? JSONDecoder().decode(ProductDoc.self, from: prodData),
              let text = prod.productText else {
            return nil
        }

        guard let ocRange = text.range(of: "Orange County Coastal Areas-") else { return nil }
        let tail = String(text[ocRange.upperBound...])
        let endIdx = tail.range(of: "\nCAZ", options: [])?.lowerBound
            ?? tail.range(of: "$$")?.lowerBound
            ?? tail.endIndex
        let zone = String(tail[..<endIdx])

        func extract(_ pattern: String) -> String? {
            guard let regex = try? NSRegularExpression(pattern: pattern, options: [.caseInsensitive]),
                  let match = regex.firstMatch(in: zone, range: NSRange(zone.startIndex..., in: zone)),
                  match.numberOfRanges > 1,
                  let range = Range(match.range(at: 1), in: zone) else {
                return nil
            }
            return zone[range].replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression).trimmingCharacters(in: .whitespacesAndNewlines)
        }

        return NWSSurfZoneForecast(
            ripCurrentRisk: extract("Rip Current Risk\\*?\\.*\\s*(Low|Moderate|High)")?.capitalized,
            surfHeightRange: extract("Surf Height\\.*\\s*([0-9]+(?:\\s*to\\s*[0-9]+)?\\s*feet)"),
            waterTemperature: extract("Water Temperature\\.*\\s*([0-9]+(?:\\s*to\\s*[0-9]+)?\\s*degrees)"),
            advisoryBanner: extract("\\.\\.\\.([A-Z][A-Z ]+?ADVISORY[^.]*)\\.\\.\\.")?.capitalized,
            remarks: extract("Remarks\\.*\\s*(.+)")
        )
    }

    // MARK: - 6. Full Spot Forecast Evaluation (Open-Meteo Marine + Wind + Buoy + Runoff + Receipt)

    func evaluateSpot(
        spot: SurfSpot,
        buoys: [String: BuoyReading],
        rawGauges: [RawGauge],
        countyPostings: String?,
        spotChecks: [SessionCheckIn]
    ) async -> SpotEvaluation {
        let marURL = URL(string: "https://marine-api.open-meteo.com/v1/marine?latitude=\(spot.latitude)&longitude=\(spot.longitude)&current=wave_height,wave_direction,wave_period&hourly=swell_wave_height,swell_wave_period,swell_wave_direction,wind_wave_height&forecast_days=6&timezone=America%2FLos_Angeles")
        let wxURL = URL(string: "https://api.open-meteo.com/v1/forecast?latitude=\(spot.latitude)&longitude=\(spot.longitude)&current=wind_speed_10m,wind_direction_10m&hourly=wind_speed_10m,wind_direction_10m&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph")

        struct PointMarine: Decodable {
            struct Current: Decodable {
                let wave_height: Double?
                let wave_direction: Double?
                let wave_period: Double?
            }
            struct Hourly: Decodable {
                let swell_wave_height: [Double?]?
                let swell_wave_period: [Double?]?
                let swell_wave_direction: [Double?]?
                let wind_wave_height: [Double?]?
            }
            let current: Current?
            let hourly: Hourly?
        }

        struct PointWind: Decodable {
            struct Current: Decodable {
                let wind_speed_10m: Double?
                let wind_direction_10m: Double?
            }
            struct Hourly: Decodable {
                let wind_speed_10m: [Double?]?
                let wind_direction_10m: [Double?]?
            }
            let current: Current?
            let hourly: Hourly?
        }

        async let marFetch: PointMarine? = {
            guard let u = marURL, let d = try? await self.fetchData(u) else { return nil }
            return try? JSONDecoder().decode(PointMarine.self, from: d)
        }()
        async let wxFetch: PointWind? = {
            guard let u = wxURL, let d = try? await self.fetchData(u) else { return nil }
            return try? JSONDecoder().decode(PointWind.self, from: d)
        }()

        let marine = await marFetch
        let wx = await wxFetch

        let gauge = Self.selectConservativeGauge(for: spot, from: rawGauges)
        let runoff = SurfScoringEngine.evaluateRunoff(spot: spot, gauge: gauge, countyPostingsText: countyPostings)

        let now = Date()
        let cal = Calendar.current
        let nowHour = cal.component(.hour, from: now)
        let midnight = cal.startOfDay(for: now)

        var modelSwellFt: Double?
        var modelPeriodSec: Double?
        var modelSwellDirDeg: Double?
        var modelWindWaveFt: Double?

        if let h = marine?.hourly {
            let swArr = h.swell_wave_height ?? []
            if !swArr.isEmpty {
                let idx = min(nowHour, swArr.count - 1)
                modelSwellFt = (swArr[idx]).map { $0 * metersToFeet }
                modelPeriodSec = h.swell_wave_period?[safe: idx] ?? nil
                modelSwellDirDeg = h.swell_wave_direction?[safe: idx] ?? nil
                modelWindWaveFt = (h.wind_wave_height?[safe: idx] ?? nil).map { $0 * metersToFeet }
            }
        }

        var liveSwellFt = modelSwellFt
        var livePeriodSec = modelPeriodSec
        let liveSwellDirDeg = modelSwellDirDeg
        var liveSwellDirLabel: String?
        var liveTotalSizeFt = (marine?.current?.wave_height).map { $0 * metersToFeet } ?? modelSwellFt
        var liveWindWaveFt = modelWindWaveFt
        var sourceLabel = "Offshore model"

        var receipt: BuoyModelReceipt?
        if let buoy = buoys[spot.buoyStationID], let buoySwell = buoy.swellHeightFt {
            let buoyDist = GeoMath.distanceMiles(lat1: spot.latitude, lon1: spot.longitude, lat2: buoy.latitude, lon2: buoy.longitude)
            let rightCount = spotChecks.filter { $0.callRating == .right }.count
            let accuracyPct = spotChecks.isEmpty ? nil : Int(round((Double(rightCount) / Double(spotChecks.count)) * 100.0))

            if let mSwell = modelSwellFt {
                receipt = BuoyModelReceipt(
                    buoyStationID: buoy.stationID,
                    buoyName: buoy.stationName,
                    buoyDistanceMiles: buoyDist,
                    measuredSwellFt: buoySwell,
                    measuredPeriodSec: buoy.swellPeriodSec,
                    modelSwellFt: mSwell,
                    modelPeriodSec: modelPeriodSec,
                    spotAccuracyPercent: accuracyPct,
                    loggedChecksCount: spotChecks.count
                )
            }

            if spot.isCoreBuoySpot || buoyDist <= 28.0 {
                liveSwellFt = buoySwell
                livePeriodSec = buoy.swellPeriodSec ?? modelPeriodSec
                liveSwellDirLabel = buoy.swellDirectionLabel
                liveTotalSizeFt = buoy.significantHeightFt ?? buoySwell
                liveWindWaveFt = buoy.windWaveHeightFt ?? modelWindWaveFt
                sourceLabel = String(format: "Buoy %@ · %@ (%.0f mi)", buoy.stationID, buoy.stationName, buoyDist)
            }
        }

        let liveWind = SurfScoringEngine.classifyWind(
            directionDeg: wx?.current?.wind_direction_10m,
            mph: wx?.current?.wind_speed_10m
        )

        let waterHazardReason = runoff.state.isUnsafeForSurf ? runoff.headlineCallout : nil
        let liveScored = SurfScoringEngine.scoreConditions(
            totalHeightFt: liveTotalSizeFt,
            swellHeightFt: liveSwellFt,
            periodSec: livePeriodSec,
            windWaveFt: liveWindWaveFt,
            wind: liveWind,
            waterUnsafe: runoff.state.isUnsafeForSurf,
            waterHazardReason: waterHazardReason
        )

        // Build 144-hour series
        var series: [HourlySurfPoint] = []
        let swArr = marine?.hourly?.swell_wave_height ?? []
        let wArr = wx?.hourly?.wind_speed_10m ?? []
        let count = min(swArr.count, wArr.count)

        let runoffRemainingHours = runoff.hoursRemaining ?? (runoff.countyPostingActive ? 24 : 0)

        for i in 0..<count {
            guard let rawSw = swArr[i] else { continue }
            let swFt = rawSw * metersToFeet
            let per = (marine?.hourly?.swell_wave_period?[safe: i] ?? nil) ?? 10.0
            let sd = marine?.hourly?.swell_wave_direction?[safe: i] ?? nil
            let wwFt = (marine?.hourly?.wind_wave_height?[safe: i] ?? nil).map { $0 * metersToFeet }
            let totalFt = wwFt.map { hypot(swFt, $0) } ?? swFt
            let wind = SurfScoringEngine.classifyWind(
                directionDeg: wx?.hourly?.wind_direction_10m?[safe: i] ?? nil,
                mph: wArr[i]
            )
            let hourDate = midnight.addingTimeInterval(Double(i) * 3600.0)
            let hourOfDay = i % 24
            let isDaylight = hourOfDay >= 6 && hourOfDay <= 19
            let hourStillDirty = runoff.state.isUnsafeForSurf && (i - nowHour) < runoffRemainingHours && i >= 0

            let hourScored = SurfScoringEngine.scoreConditions(
                totalHeightFt: totalFt,
                swellHeightFt: swFt,
                periodSec: per,
                windWaveFt: wwFt,
                wind: wind,
                waterUnsafe: hourStillDirty,
                waterHazardReason: hourStillDirty ? runoff.headlineCallout : nil
            )

            series.append(HourlySurfPoint(
                hourIndex: i,
                date: hourDate,
                swellHeightFt: swFt,
                swellPeriodSec: per,
                swellDirectionDeg: sd,
                windWaveHeightFt: wwFt,
                wind: wind,
                rawSurfScore: hourScored.rawScore,
                effectiveScore: hourScored.effectiveScore,
                rawVerdict: hourScored.rawVerdict,
                effectiveVerdict: hourScored.effectiveVerdict,
                reasons: hourScored.reasons,
                isDaylight: isDaylight
            ))
        }

        let todaySlice = series.filter { ($0.hourIndex / 24) == 0 && ($0.hourIndex % 24) >= 5 && ($0.hourIndex % 24) <= 20 }
        let bestWin = SurfScoringEngine.bestWindow(in: todaySlice, minimumHourOfDay: nowHour)
        let glassWin = SurfScoringEngine.morningGlassWindow(todayBars: todaySlice)

        return SpotEvaluation(
            spot: spot,
            liveSwellFt: liveSwellFt,
            livePeriodSec: livePeriodSec,
            liveSwellDirectionDeg: liveSwellDirDeg,
            liveSwellDirectionLabel: liveSwellDirLabel,
            liveWindWaveFt: liveWindWaveFt,
            liveWind: liveWind,
            sourceLabel: sourceLabel,
            rawScore: liveScored.rawScore,
            effectiveScore: liveScored.effectiveScore,
            rawVerdict: liveScored.rawVerdict,
            effectiveVerdict: liveScored.effectiveVerdict,
            reasons: liveScored.reasons,
            hourlySeries: series,
            todayBestWindow: bestWin,
            glassWindow: glassWin,
            runoff: runoff,
            receipt: receipt
        )
    }

    // MARK: - 7. Anonymous Feedback Sync (/api/feedback) & SoCal-Bounded Geocoder

    func postFeedbackToServer(checkIn: SessionCheckIn, anonymousDeviceID: String) async {
        guard let url = URL(string: "\(socalAPIBase)/api/feedback") else { return }
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let payload: [String: Any?] = [
            "v": 1,
            "ts": ISO8601DateFormatter().string(from: checkIn.timestamp),
            "device": anonymousDeviceID,
            "spot": checkIn.spotName,
            "bucket": checkIn.hourBucketISO,
            "rating": checkIn.callRating.rawValue,
            "verdict": checkIn.forecastedVerdict,
            "swell_ft": checkIn.forecastedSwellFt,
            "period_s": checkIn.forecastedPeriodSec,
            "runoff": checkIn.runoffStateRaw
        ]
        let compact = payload.compactMapValues { $0 }
        guard let body = try? JSONSerialization.data(withJSONObject: compact) else { return }
        req.httpBody = body
        _ = try? await session.data(for: req)
    }

    struct GeocodedPlace: Identifiable, Sendable {
        let id = UUID()
        let title: String
        let subtitle: String
        let latitude: Double
        let longitude: Double
    }

    /// Persona Consensus #9 Fix: Strictly bound geocoding to Southern California coast so searches never return Tehran or Colorado.
    func searchSoCalCoastPlaces(query: String) async -> [GeocodedPlace] {
        let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard trimmed.count >= 2 else { return [] }

        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = trimmed
        request.region = MKCoordinateRegion(
            center: CLLocationCoordinate2D(latitude: 33.58, longitude: -117.85),
            span: MKCoordinateSpan(latitudeDelta: 1.35, longitudeDelta: 1.65)
        )

        guard let response = try? await MKLocalSearch(request: request).start() else { return [] }
        return response.mapItems
            .filter { item in
                let c = item.placemark.coordinate
                return c.latitude >= 32.50 && c.latitude <= 34.55 && c.longitude >= -119.35 && c.longitude <= -117.05
            }
            .prefix(6)
            .map { item in
                GeocodedPlace(
                    title: item.name ?? trimmed,
                    subtitle: [item.placemark.locality, item.placemark.administrativeArea]
                        .compactMap { $0 }
                        .joined(separator: ", "),
                    latitude: item.placemark.coordinate.latitude,
                    longitude: item.placemark.coordinate.longitude
                )
            }
    }

    private func fetchData(_ url: URL) async throws -> Data {
        var req = URLRequest(url: url)
        req.setValue("Waves-iOS/1.0 (DuganLabs; github.com/DuganLabs/Waves)", forHTTPHeaderField: "User-Agent")
        let (data, response) = try await session.data(for: req)
        if let http = response as? HTTPURLResponse, !(200..<300).contains(http.statusCode) {
            throw URLError(.badServerResponse)
        }
        return data
    }
}

private extension Array {
    subscript(safe index: Int) -> Element? {
        indices.contains(index) ? self[index] : nil
    }
}
