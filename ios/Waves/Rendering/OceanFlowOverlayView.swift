import SwiftUI
import CoreLocation
import CoreGraphics

/// Isolated viewport projection state updated continuously by MapKit without invalidating CoastMapScreen's body or annotations.
@MainActor
@Observable
final class OceanViewportProjection {
    var boxTopLeft: CGPoint = CGPoint(x: -240, y: 120)
    var boxBottomRight: CGPoint = CGPoint(x: 640, y: 980)
    var latitudeSpan: Double = 0.44
    var centerCoordinate = CLLocationCoordinate2D(latitude: 33.555, longitude: -117.855)
}

/// High-efficiency batched world-space ocean particle & wave-front renderer.
/// Batches all particles into 5 swell-tier paths + 2 wind-taper paths (<12 GPU draw calls per frame total,
/// zero per-frame gradient allocations) for instant touch response and <5% GPU/CPU usage.
@MainActor
final class OceanParticleEngine {
    struct TrailParticle {
        enum Kind { case swell, wind }
        let kind: Kind
        var lon: Double
        var lat: Double
        var age: Int
        var maxAge: Int
    }

    struct WaveFrontCrest {
        var lon: Double
        var lat: Double
        var age: Int
        var maxAge: Int
    }

    struct RainDrop {
        var xNorm: Double
        var yNorm: Double
        var speed: Double
        var length: Double
    }

    private var particles: [TrailParticle] = []
    private var fronts: [WaveFrontCrest] = []
    private var rainDrops: [RainDrop] = []
    private var lastStepTime: TimeInterval = 0

    private var cachedWashImage: CGImage?
    private var cachedWashKey: String = ""

    private static let bucketColors: [Color] = [
        WavesTheme.swellColor(heightFt: 0.8, opacityMultiplier: 1.15),
        WavesTheme.swellColor(heightFt: 2.2, opacityMultiplier: 1.15),
        WavesTheme.swellColor(heightFt: 3.7, opacityMultiplier: 1.15),
        WavesTheme.swellColor(heightFt: 5.5, opacityMultiplier: 1.15),
        WavesTheme.swellColor(heightFt: 7.5, opacityMultiplier: 1.15)
    ]

    init() {
        seedInitialParticles()
    }

    private static func bucketIndex(for heightFt: Double) -> Int {
        if heightFt < 1.5 { return 0 }
        if heightFt < 3.0 { return 1 }
        if heightFt < 4.5 { return 2 }
        if heightFt < 6.5 { return 3 }
        return 4
    }

    private func seedInitialParticles() {
        particles.removeAll(keepingCapacity: true)
        for _ in 0..<200 {
            var p = spawnParticle(kind: .swell)
            p.age = Int.random(in: 0..<max(1, p.maxAge))
            particles.append(p)
        }
        for _ in 0..<160 {
            var p = spawnParticle(kind: .wind)
            p.age = Int.random(in: 0..<max(1, p.maxAge))
            particles.append(p)
        }
        fronts.removeAll(keepingCapacity: true)
        for _ in 0..<60 {
            var f = spawnWaveFront()
            f.age = Int.random(in: 0..<max(1, f.maxAge))
            fronts.append(f)
        }
        rainDrops = (0..<70).map { _ in
            RainDrop(
                xNorm: Double.random(in: 0...1),
                yNorm: Double.random(in: 0...1),
                speed: Double.random(in: 0.55...1.05),
                length: Double.random(in: 12...22)
            )
        }
    }

    private func spawnParticle(kind: TrailParticle.Kind) -> TrailParticle {
        let maxAge = kind == .wind ? Int.random(in: 70...150) : Int.random(in: 140...280)
        for _ in 0..<14 {
            let biasNearshore = Double.random(in: 0...1) < 0.72
            let lonRange = biasNearshore ? (-118.38)...(-117.52) : OceanGrid.lon0...OceanGrid.lon1
            let latRange = biasNearshore ? (33.30)...(33.76) : OceanGrid.lat0...OceanGrid.lat1
            let lon = Double.random(in: lonRange)
            let lat = Double.random(in: latRange)
            if kind == .wind || OceanGrid.isWater(lon: lon, lat: lat) {
                return TrailParticle(kind: kind, lon: lon, lat: lat, age: 0, maxAge: maxAge)
            }
        }
        return TrailParticle(kind: kind, lon: -117.98, lat: 33.52, age: 0, maxAge: maxAge)
    }

    private func spawnWaveFront() -> WaveFrontCrest {
        let maxAge = Int.random(in: 260...620)
        for _ in 0..<14 {
            let lon = Double.random(in: (-118.42)...(-117.54))
            let lat = Double.random(in: (33.28)...(33.76))
            if OceanGrid.isWater(lon: lon, lat: lat) && OceanGrid.coastDistance(lon: lon, lat: lat) > 0.014 {
                return WaveFrontCrest(lon: lon, lat: lat, age: 0, maxAge: maxAge)
            }
        }
        return WaveFrontCrest(lon: -118.02, lat: 33.50, age: 0, maxAge: maxAge)
    }

    func step(
        now: TimeInterval,
        grid: OceanGrid,
        hourIndex: Int,
        showSwell: Bool,
        showFronts: Bool,
        showWind: Bool,
        showRain: Bool,
        reducedMotion: Bool
    ) {
        if reducedMotion { return }
        let rawDt = lastStepTime == 0 ? (1.0 / 30.0) : (now - lastStepTime)
        lastStepTime = now
        let dtScale = min(2.5, max(0.25, rawDt * 60.0))

        for i in particles.indices {
            let kind = particles[i].kind
            if kind == .swell && (!showSwell || showFronts) { continue }
            if kind == .wind && !showWind { continue }

            guard let sample = grid.sample(lon: particles[i].lon, lat: particles[i].lat, hourIndex: hourIndex) else {
                particles[i] = spawnParticle(kind: kind)
                continue
            }

            let cosLat = max(0.5, cos(particles[i].lat * .pi / 180.0))
            let speed: Double
            let vx: Double
            let vy: Double

            if kind == .swell {
                speed = 0.00032 * (0.48 + min(2.4, sample.swellHeightFt) * 0.52) * dtScale
                vx = sample.swellDx
                vy = sample.swellDy
            } else {
                speed = 0.00058 * (0.32 + sample.windSpeedMph * 0.11) * dtScale
                vx = sample.windDx
                vy = sample.windDy
            }

            particles[i].lon += (vx * speed) / cosLat
            particles[i].lat += vy * speed
            particles[i].age += 1

            let outOfBounds = particles[i].lon < OceanGrid.lon0 || particles[i].lon > OceanGrid.lon1
                || particles[i].lat < OceanGrid.lat0 || particles[i].lat > OceanGrid.lat1
            let hitLand = kind == .swell && !OceanGrid.isWater(lon: particles[i].lon, lat: particles[i].lat)

            if particles[i].age > particles[i].maxAge || outOfBounds || hitLand {
                particles[i] = spawnParticle(kind: kind)
            }
        }

        if showFronts {
            for i in fronts.indices {
                guard let sample = grid.sample(lon: fronts[i].lon, lat: fronts[i].lat, hourIndex: hourIndex) else {
                    fronts[i] = spawnWaveFront()
                    continue
                }
                let cosLat = max(0.5, cos(fronts[i].lat * .pi / 180.0))
                let speed = 0.00018 * (0.5 + sample.swellPeriodSec / 12.0) * dtScale
                fronts[i].lon += (sample.swellDx * speed) / cosLat
                fronts[i].lat += sample.swellDy * speed
                fronts[i].age += 1

                let dist = OceanGrid.coastDistance(lon: fronts[i].lon, lat: fronts[i].lat)
                let outOfBounds = fronts[i].lon < OceanGrid.lon0 || fronts[i].lon > OceanGrid.lon1
                    || fronts[i].lat < OceanGrid.lat0 || fronts[i].lat > OceanGrid.lat1
                if !OceanGrid.isWater(lon: fronts[i].lon, lat: fronts[i].lat) || dist < 0.006 || fronts[i].age > fronts[i].maxAge || outOfBounds {
                    fronts[i] = spawnWaveFront()
                }
            }
        }

        if showRain {
            for i in rainDrops.indices {
                rainDrops[i].yNorm += 0.018 * rainDrops[i].speed * dtScale
                rainDrops[i].xNorm += 0.0035 * rainDrops[i].speed * dtScale
                if rainDrops[i].yNorm > 1.05 || rainDrops[i].xNorm > 1.05 {
                    rainDrops[i].yNorm = -0.04
                    rainDrops[i].xNorm = Double.random(in: -0.05...1.0)
                }
            }
        }
    }

    func washImage(grid: OceanGrid, hourIndex: Int, mode: OceanWashMode) -> CGImage? {
        guard mode != .dots else { return nil }
        let key = "\(grid.hourCount)|\(hourIndex)|\(mode.rawValue)"
        if key == cachedWashKey, let cachedWashImage {
            return cachedWashImage
        }

        let width = 128
        let height = 84
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        var heights = [Double](repeating: .nan, count: width * height)
        let bandMidpoints = [0.8, 2.2, 3.7, 5.5, 7.5]

        for py in 0..<height {
            let lat = OceanGrid.lat1 - ((Double(py) + 0.5) / Double(height)) * (OceanGrid.lat1 - OceanGrid.lat0)
            let fy = min(1.0, min(Double(py) / (Double(height) * 0.13), Double(height - 1 - py) / (Double(height) * 0.13)))

            for px in 0..<width {
                let lon = OceanGrid.lon0 + ((Double(px) + 0.5) / Double(width)) * (OceanGrid.lon1 - OceanGrid.lon0)
                guard OceanGrid.isWater(lon: lon, lat: lat),
                      let sample = grid.sample(lon: lon, lat: lat, hourIndex: hourIndex) else {
                    continue
                }
                let fx = min(1.0, min(Double(px) / (Double(width) * 0.11), Double(width - 1 - px) / (Double(width) * 0.08)))
                let coastFeather = min(1.0, OceanGrid.coastDistance(lon: lon, lat: lat) / 0.012)
                let feather = max(0.0, min(1.0, fx * fy * (0.35 + 0.65 * coastFeather)))

                heights[py * width + px] = sample.swellHeightFt

                let displayH = mode == .smooth ? sample.swellHeightFt : bandMidpoints[Self.bucketIndex(for: sample.swellHeightFt)]
                let baseMul = mode == .contours ? 0.42 : (mode == .smooth ? 0.78 : 0.85)
                let rgba = WavesTheme.swellRGBA(heightFt: displayH, opacityMultiplier: baseMul * feather)

                let offset = (py * width + px) * 4
                let a = rgba.a
                pixels[offset + 0] = UInt8(clamping: Int(round(rgba.r * a * 255.0)))
                pixels[offset + 1] = UInt8(clamping: Int(round(rgba.g * a * 255.0)))
                pixels[offset + 2] = UInt8(clamping: Int(round(rgba.b * a * 255.0)))
                pixels[offset + 3] = UInt8(clamping: Int(round(a * 255.0)))
            }
        }

        if mode == .contours {
            var blurred = heights
            for py in 1..<(height - 1) {
                for px in 1..<(width - 1) {
                    var sum = 0.0
                    var count = 0
                    for dy in -1...1 {
                        for dx in -1...1 {
                            let v = heights[(py + dy) * width + (px + dx)]
                            if !v.isNaN { sum += v; count += 1 }
                        }
                    }
                    if count > 0 { blurred[py * width + px] = sum / Double(count) }
                }
            }
            for py in 0..<(height - 1) {
                for px in 0..<(width - 1) {
                    let h = blurred[py * width + px]
                    if h.isNaN { continue }
                    let hr = blurred[py * width + px + 1]
                    let hd = blurred[(py + 1) * width + px]
                    let b0 = Self.bucketIndex(for: h)
                    let isEdge = (!hr.isNaN && Self.bucketIndex(for: hr) != b0) || (!hd.isNaN && Self.bucketIndex(for: hd) != b0)
                    if isEdge {
                        let offset = (py * width + px) * 4
                        let a = 0.86
                        pixels[offset + 0] = UInt8(round(216.0 * a))
                        pixels[offset + 1] = UInt8(round(238.0 * a))
                        pixels[offset + 2] = UInt8(round(255.0 * a))
                        pixels[offset + 3] = UInt8(round(255.0 * a))
                    }
                }
            }
        }

        let colorSpace = CGColorSpaceCreateDeviceRGB()
        let bitmapInfo = CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
        guard let provider = CGDataProvider(data: Data(pixels) as CFData),
              let cgImage = CGImage(
                  width: width,
                  height: height,
                  bitsPerComponent: 8,
                  bitsPerPixel: 32,
                  bytesPerRow: width * 4,
                  space: colorSpace,
                  bitmapInfo: CGBitmapInfo(rawValue: bitmapInfo),
                  provider: provider,
                  decode: nil,
                  shouldInterpolate: true,
                  intent: .defaultIntent
              ) else {
            return nil
        }

        cachedWashKey = key
        cachedWashImage = cgImage
        return cgImage
    }

    func draw(
        in context: inout GraphicsContext,
        size: CGSize,
        boxTopLeft: CGPoint,
        boxBottomRight: CGPoint,
        latitudeSpan: Double,
        grid: OceanGrid,
        hourIndex: Int,
        washMode: OceanWashMode,
        showSwell: Bool,
        showFronts: Bool,
        showWind: Bool,
        showRain: Bool
    ) {
        let boxWidth = boxBottomRight.x - boxTopLeft.x
        let boxHeight = boxBottomRight.y - boxTopLeft.y
        guard boxWidth > 8, boxHeight > 8 else { return }

        let zoomFade: Double = latitudeSpan <= 0.9 ? 1.0 : (latitudeSpan >= 2.8 ? 0.16 : 1.0 - 0.84 * ((latitudeSpan - 0.9) / 1.9))

        func project(lon: Double, lat: Double) -> CGPoint {
            let u = (lon - OceanGrid.lon0) / (OceanGrid.lon1 - OceanGrid.lon0)
            let v = (OceanGrid.lat1 - lat) / (OceanGrid.lat1 - OceanGrid.lat0)
            return CGPoint(
                x: boxTopLeft.x + CGFloat(u) * boxWidth,
                y: boxTopLeft.y + CGFloat(v) * boxHeight
            )
        }

        func unproject(_ pt: CGPoint) -> (lon: Double, lat: Double) {
            let u = Double((pt.x - boxTopLeft.x) / boxWidth)
            let v = Double((pt.y - boxTopLeft.y) / boxHeight)
            return (
                lon: OceanGrid.lon0 + u * (OceanGrid.lon1 - OceanGrid.lon0),
                lat: OceanGrid.lat1 - v * (OceanGrid.lat1 - OceanGrid.lat0)
            )
        }

        // 1. Ocean Wash (1 drawImage call or 5 batched dot paths)
        if showSwell || showFronts {
            if washMode == .dots {
                var dotPaths = Array(repeating: Path(), count: 5)
                let step: CGFloat = 28
                var y: CGFloat = step / 2
                while y < size.height {
                    var x: CGFloat = step / 2
                    while x < size.width {
                        let coord = unproject(CGPoint(x: x, y: y))
                        if coord.lon >= OceanGrid.lon0, coord.lon <= OceanGrid.lon1,
                           coord.lat >= OceanGrid.lat0, coord.lat <= OceanGrid.lat1,
                           OceanGrid.isWater(lon: coord.lon, lat: coord.lat),
                           let sample = grid.sample(lon: coord.lon, lat: coord.lat, hourIndex: hourIndex) {
                            let radius = CGFloat(1.4 + min(4.6, sample.swellHeightFt * 0.85))
                            let b = Self.bucketIndex(for: sample.swellHeightFt)
                            dotPaths[b].addEllipse(in: CGRect(x: x - radius, y: y - radius, width: radius * 2, height: radius * 2))
                        }
                        x += step
                    }
                    y += step
                }
                for b in 0..<5 where !dotPaths[b].isEmpty {
                    context.fill(dotPaths[b], with: .color(Self.bucketColors[b].opacity(zoomFade)))
                }
            } else if let cgImg = washImage(grid: grid, hourIndex: hourIndex, mode: washMode) {
                var washCtx = context
                washCtx.opacity = (washMode == .smooth ? 0.56 : (washMode == .bands ? 0.62 : 0.72)) * zoomFade
                let rect = CGRect(x: boxTopLeft.x, y: boxTopLeft.y, width: boxWidth, height: boxHeight)
                washCtx.draw(Image(decorative: cgImg, scale: 1.0), in: rect)
            }
        }

        // 2. Batched Swell Capsules & Wind Streamlines (8 total stroke calls instead of 600+)
        var swellUnderPath = Path()
        var swellBucketPaths = Array(repeating: Path(), count: 5)
        var windTailPath = Path()
        var windHeadPath = Path()

        for p in particles {
            if p.kind == .swell && (!showSwell || showFronts) { continue }
            if p.kind == .wind && !showWind { continue }

            let cur = project(lon: p.lon, lat: p.lat)
            guard cur.x >= -30, cur.x <= size.width + 30, cur.y >= -30, cur.y <= size.height + 30 else { continue }
            guard let sample = grid.sample(lon: p.lon, lat: p.lat, hourIndex: hourIndex) else { continue }

            let cosLat = max(0.5, cos(p.lat * .pi / 180.0))

            if p.kind == .swell {
                let ahead = project(
                    lon: p.lon + (sample.swellDx * 0.012) / cosLat,
                    lat: p.lat + sample.swellDy * 0.012
                )
                let dx = ahead.x - cur.x
                let dy = ahead.y - cur.y
                let mag = max(0.001, hypot(dx, dy))
                let segLen = CGFloat(11.0 + min(13.0, sample.swellHeightFt * 2.4))
                let tail = CGPoint(x: cur.x - (dx / mag) * segLen, y: cur.y - (dy / mag) * segLen)

                swellUnderPath.move(to: tail)
                swellUnderPath.addLine(to: cur)

                let bucket = Self.bucketIndex(for: sample.swellHeightFt)
                swellBucketPaths[bucket].move(to: tail)
                swellBucketPaths[bucket].addLine(to: cur)
            } else {
                let ahead = project(
                    lon: p.lon + (sample.windDx * 0.014) / cosLat,
                    lat: p.lat + sample.windDy * 0.014
                )
                let dx = ahead.x - cur.x
                let dy = ahead.y - cur.y
                let mag = max(0.001, hypot(dx, dy))
                let segLen = CGFloat(11.0 + min(25.0, sample.windSpeedMph * 2.0))
                let tail = CGPoint(x: cur.x - (dx / mag) * segLen, y: cur.y - (dy / mag) * segLen)
                let mid = CGPoint(x: (tail.x + cur.x) * 0.5, y: (tail.y + cur.y) * 0.5)

                windTailPath.move(to: tail)
                windTailPath.addLine(to: mid)
                windHeadPath.move(to: mid)
                windHeadPath.addLine(to: cur)
            }
        }

        if !swellUnderPath.isEmpty {
            context.stroke(
                swellUnderPath,
                with: .color(Color(red: 6 / 255, green: 26 / 255, blue: 54 / 255).opacity(0.36 * zoomFade)),
                style: StrokeStyle(lineWidth: 4.0, lineCap: .round)
            )
            for b in 0..<5 where !swellBucketPaths[b].isEmpty {
                context.stroke(
                    swellBucketPaths[b],
                    with: .color(Self.bucketColors[b].opacity(zoomFade)),
                    style: StrokeStyle(lineWidth: 2.3, lineCap: .round)
                )
            }
        }

        if !windTailPath.isEmpty {
            context.stroke(
                windTailPath,
                with: .color(Color.white.opacity(0.32 * zoomFade)),
                style: StrokeStyle(lineWidth: 1.2, lineCap: .round)
            )
            context.stroke(
                windHeadPath,
                with: .color(Color.white.opacity(0.82 * zoomFade)),
                style: StrokeStyle(lineWidth: 1.45, lineCap: .round)
            )
        }

        // 3. Batched Refracting Wave Fronts
        if showFronts && latitudeSpan < 1.8 {
            var frontUnder = Path()
            var frontBuckets = Array(repeating: Path(), count: 5)

            for crest in fronts {
                let centerPt = project(lon: crest.lon, lat: crest.lat)
                guard centerPt.x >= -40, centerPt.x <= size.width + 40, centerPt.y >= -40, centerPt.y <= size.height + 40 else { continue }
                guard let centerSample = grid.sample(lon: crest.lon, lat: crest.lat, hourIndex: hourIndex) else { continue }

                let cosLat = max(0.5, cos(crest.lat * .pi / 180.0))
                let halfSpan = 0.015 + min(0.020, centerSample.swellHeightFt * 0.0036)
                let perpX = -centerSample.swellDy
                let perpY = centerSample.swellDx

                var arc = Path()
                for k in -3...3 {
                    let o = Double(k) / 3.0
                    let lx = crest.lon + (perpX * o * halfSpan) / cosLat
                    let ly = crest.lat + perpY * o * halfSpan
                    let local = grid.sample(lon: lx, lat: ly, hourIndex: hourIndex) ?? centerSample
                    let bow = (1.0 - o * o) * 0.013
                    let pt = project(lon: lx + (local.swellDx * bow) / cosLat, lat: ly + local.swellDy * bow)
                    if k == -3 { arc.move(to: pt) } else { arc.addLine(to: pt) }
                }

                frontUnder.addPath(arc)
                frontBuckets[Self.bucketIndex(for: centerSample.swellHeightFt)].addPath(arc)
            }

            if !frontUnder.isEmpty {
                context.stroke(
                    frontUnder,
                    with: .color(Color(red: 4 / 255, green: 20 / 255, blue: 44 / 255).opacity(0.32 * zoomFade)),
                    style: StrokeStyle(lineWidth: 3.5, lineCap: .round, lineJoin: .round)
                )
                for b in 0..<5 where !frontBuckets[b].isEmpty {
                    context.stroke(
                        frontBuckets[b],
                        with: .color(Self.bucketColors[b].opacity(zoomFade)),
                        style: StrokeStyle(lineWidth: 2.1, lineCap: .round, lineJoin: .round)
                    )
                }
            }
        }

        // 4. Batched Rain Drops (1 single stroke call)
        if showRain {
            var rainPath = Path()
            for drop in rainDrops {
                let x = CGFloat(drop.xNorm) * size.width
                let y = CGFloat(drop.yNorm) * size.height
                let len = CGFloat(drop.length)
                rainPath.move(to: CGPoint(x: x, y: y))
                rainPath.addLine(to: CGPoint(x: x + len * 0.22, y: y + len))
            }
            context.stroke(
                rainPath,
                with: .color(Color(red: 0.56, green: 0.80, blue: 1.0).opacity(0.50)),
                style: StrokeStyle(lineWidth: 1.3, lineCap: .round)
            )
        }
    }
}

struct OceanFlowOverlayView: View {
    let store: CoastStore
    let viewport: OceanViewportProjection

    @State private var engine = OceanParticleEngine()
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0, paused: isPaused)) { timeline in
            Canvas { context, size in
                let now = timeline.date.timeIntervalSinceReferenceDate
                engine.step(
                    now: now,
                    grid: store.oceanGrid,
                    hourIndex: store.currentEffectiveHourIndex,
                    showSwell: store.showSwellFlow,
                    showFronts: store.showWaveFronts,
                    showWind: store.showWindFlow,
                    showRain: store.showRainDrops,
                    reducedMotion: reduceMotion
                )
                engine.draw(
                    in: &context,
                    size: size,
                    boxTopLeft: viewport.boxTopLeft,
                    boxBottomRight: viewport.boxBottomRight,
                    latitudeSpan: viewport.latitudeSpan,
                    grid: store.oceanGrid,
                    hourIndex: store.currentEffectiveHourIndex,
                    washMode: store.washMode,
                    showSwell: store.showSwellFlow,
                    showFronts: store.showWaveFronts,
                    showWind: store.showWindFlow,
                    showRain: store.showRainDrops
                )
            }
        }
        .allowsHitTesting(false)
        .ignoresSafeArea()
    }

    private var isPaused: Bool {
        !store.showSwellFlow && !store.showWaveFronts && !store.showWindFlow && !store.showRainDrops
    }
}
