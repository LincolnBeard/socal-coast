import Foundation
import CoreGraphics

/// High-frequency 9x6 coastal swell & wind vector field matching SoCal Coast's offshore box,
/// pre-unpacked into flat contiguous arrays for zero-allocation 60-120fps Canvas rendering.
struct OceanGrid: Sendable {
    static let lon0: Double = -118.62
    static let lon1: Double = -117.34 // 8 intervals * 0.16 = 1.28 -> -118.62 .. -117.34
    static let lat0: Double = 33.12
    static let lat1: Double = 33.82   // 5 intervals * 0.14 = 0.70 -> 33.12 .. 33.82
    static let dLon: Double = 0.16
    static let dLat: Double = 0.14
    static let nx: Int = 9
    static let ny: Int = 6
    static let cellCount: Int = nx * ny

    // Coastline polyline from surf.js for ocean/land masking and wave-front shoreline fade
    static let coastlineLonLat: [(lon: Double, lat: Double)] = [
        (-118.45, 33.78), (-118.20, 33.74), (-118.08, 33.70), (-118.02, 33.66),
        (-117.97, 33.63), (-117.92, 33.60), (-117.87, 33.57), (-117.83, 33.53),
        (-117.79, 33.50), (-117.74, 33.47), (-117.69, 33.44), (-117.64, 33.41),
        (-117.59, 33.38), (-117.53, 33.34), (-117.46, 33.30)
    ]

    struct Sample: Sendable {
        let swellHeightFt: Double
        let swellPeriodSec: Double
        /// Direction vector of wave propagation (pointing where swell travels: +lon east, +lat north)
        let swellDx: Double
        let swellDy: Double
        let windSpeedMph: Double
        /// Direction vector of air flow (pointing where wind blows: +lon east, +lat north)
        let windDx: Double
        let windDy: Double
    }

    let hourCount: Int
    // Indexed by [cellIndex * hourCount + hourIdx]
    private let swellHeightFt: [Double]
    private let swellPeriodSec: [Double]
    private let swellDirDeg: [Double]
    private let windSpeedMph: [Double]
    private let windDirDeg: [Double]

    init(
        hourCount: Int,
        swellHeightFt: [Double],
        swellPeriodSec: [Double],
        swellDirDeg: [Double],
        windSpeedMph: [Double],
        windDirDeg: [Double]
    ) {
        self.hourCount = hourCount
        self.swellHeightFt = swellHeightFt
        self.swellPeriodSec = swellPeriodSec
        self.swellDirDeg = swellDirDeg
        self.windSpeedMph = windSpeedMph
        self.windDirDeg = windDirDeg
    }

    static func coastGeometry(lon: Double, lat: Double) -> (distance: Double, cross: Double) {
        var bestD2 = 1e12
        var bestCross = 0.0
        for i in 0..<(coastlineLonLat.count - 1) {
            let ax = coastlineLonLat[i].lon
            let ay = coastlineLonLat[i].lat
            let dx = coastlineLonLat[i + 1].lon - ax
            let dy = coastlineLonLat[i + 1].lat - ay
            let denom = dx * dx + dy * dy
            let t = denom > 0 ? min(1.0, max(0.0, ((lon - ax) * dx + (lat - ay) * dy) / denom)) : 0
            let px = ax + dx * t
            let py = ay + dy * t
            let d2 = (lon - px) * (lon - px) + (lat - py) * (lat - py)
            if d2 < bestD2 {
                bestD2 = d2
                bestCross = dx * (lat - ay) - dy * (lon - ax)
            }
        }
        return (sqrt(bestD2), bestCross)
    }

    static func isWater(lon: Double, lat: Double) -> Bool {
        coastGeometry(lon: lon, lat: lat).cross < 0
    }

    static func coastDistance(lon: Double, lat: Double) -> Double {
        coastGeometry(lon: lon, lat: lat).distance
    }

    func sample(lon: Double, lat: Double, hourIndex: Int) -> Sample? {
        guard hourCount > 0 else { return nil }
        let idx = min(max(0, hourIndex), hourCount - 1)

        let fx = min(Double(Self.nx) - 1.001, max(0.0, (lon - Self.lon0) / Self.dLon))
        let fy = min(Double(Self.ny) - 1.001, max(0.0, (lat - Self.lat0) / Self.dLat))
        let x0 = Int(floor(fx))
        let y0 = Int(floor(fy))
        let tx = fx - Double(x0)
        let ty = fy - Double(y0)

        let c00 = (y0 * Self.nx + x0) * hourCount + idx
        let c10 = (y0 * Self.nx + (x0 + 1)) * hourCount + idx
        let c01 = ((y0 + 1) * Self.nx + x0) * hourCount + idx
        let c11 = ((y0 + 1) * Self.nx + (x0 + 1)) * hourCount + idx

        guard c11 < swellHeightFt.count else { return nil }

        func bilerp(_ arr: [Double]) -> Double? {
            let v00 = arr[c00], v10 = arr[c10], v01 = arr[c01], v11 = arr[c11]
            if v00.isNaN || v10.isNaN || v01.isNaN || v11.isNaN { return nil }
            return (v00 * (1.0 - tx) + v10 * tx) * (1.0 - ty) + (v01 * (1.0 - tx) + v11 * tx) * ty
        }

        func bilerpVector(_ degArr: [Double]) -> (dx: Double, dy: Double)? {
            let d00 = degArr[c00], d10 = degArr[c10], d01 = degArr[c01], d11 = degArr[c11]
            if d00.isNaN || d10.isNaN || d01.isNaN || d11.isNaN { return nil }
            // Meteorological/wave "from" bearing -> "+180°" propagation direction
            func sx(_ deg: Double) -> Double { sin((deg + 180.0) * .pi / 180.0) }
            func sy(_ deg: Double) -> Double { cos((deg + 180.0) * .pi / 180.0) }
            let x = (sx(d00) * (1.0 - tx) + sx(d10) * tx) * (1.0 - ty) + (sx(d01) * (1.0 - tx) + sx(d11) * tx) * ty
            let y = (sy(d00) * (1.0 - tx) + sy(d10) * tx) * (1.0 - ty) + (sy(d01) * (1.0 - tx) + sy(d11) * tx) * ty
            let mag = max(1e-6, hypot(x, y))
            return (x / mag, y / mag)
        }

        guard let swH = bilerp(swellHeightFt),
              let swVec = bilerpVector(swellDirDeg) else {
            return nil
        }

        let swP = bilerp(swellPeriodSec) ?? 11.0
        let wS = bilerp(windSpeedMph) ?? 5.0
        let wVec = bilerpVector(windDirDeg) ?? (dx: 0.7, dy: 0.7)

        return Sample(
            swellHeightFt: swH,
            swellPeriodSec: swP,
            swellDx: swVec.dx,
            swellDy: swVec.dy,
            windSpeedMph: wS,
            windDx: wVec.dx,
            windDy: wVec.dy
        )
    }

    /// Synthesizes a realistic fallback SoCal WSW + WNW combo grid so animations run immediately on cold boot or offline
    static func fallbackSoCalGrid() -> OceanGrid {
        let hours = 144
        let total = cellCount * hours
        var swH = Array(repeating: 0.0, count: total)
        var swP = Array(repeating: 0.0, count: total)
        var swD = Array(repeating: 0.0, count: total)
        var wS = Array(repeating: 0.0, count: total)
        var wD = Array(repeating: 0.0, count: total)

        for y in 0..<ny {
            for x in 0..<nx {
                let cell = y * nx + x
                let offshoreFactor = 1.0 - Double(x) * 0.045
                for h in 0..<hours {
                    let i = cell * hours + h
                    let hourOfDay = Double(h % 24)
                    let pulse = 2.6 + 1.4 * sin(Double(h) / 18.0)
                    swH[i] = max(1.1, pulse * offshoreFactor)
                    swP[i] = 12.0 + 2.0 * cos(Double(h) / 24.0)
                    swD[i] = 255.0 + Double(y) * 3.2 // WSW / W wrap
                    // Classic OC diurnal wind: light/offshore dawn, sea breeze afternoon
                    let isMorning = hourOfDay >= 5 && hourOfDay <= 10
                    wS[i] = isMorning ? 3.5 : (hourOfDay > 11 && hourOfDay < 19 ? 11.5 : 5.0)
                    wD[i] = isMorning ? 68.0 : 235.0
                }
            }
        }
        return OceanGrid(hourCount: hours, swellHeightFt: swH, swellPeriodSec: swP, swellDirDeg: swD, windSpeedMph: wS, windDirDeg: wD)
    }
}
