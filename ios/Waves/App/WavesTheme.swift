import SwiftUI

enum WavesTheme {
    // Deep ocean dark & bright coastal light tokens matching SoCal Coast Liquid Glass
    static let darkCanvas = Color(red: 0.047, green: 0.055, blue: 0.075)
    static let lightCanvas = Color(red: 0.949, green: 0.953, blue: 0.941)

    static let oceanAccent = Color(red: 0.231, green: 0.620, blue: 1.0)     // #3b9eff
    static let swellCyan = Color(red: 0.302, green: 0.698, blue: 1.0)       // #4db2ff
    static let favoriteGold = Color(red: 0.961, green: 0.769, blue: 0.318)  // #f5c451

    // Verdict palette
    static let verdictGood = Color(red: 0.239, green: 0.863, blue: 0.408)   // #3ddc68
    static let verdictWindow = Color(red: 1.0, green: 0.702, blue: 0.251)   // #ffb340
    static let verdictSkip = Color(red: 0.898, green: 0.325, blue: 0.294)   // #e5534b
    static let waterHazard = Color(red: 0.855, green: 0.365, blue: 0.965)   // Runoff / bio-hazard callout

    // 6-stop swell height ramp from surf.js:
    // [[0, [38, 92, 178, 0.30]], [1.5, [33, 116, 214, 0.48]], [3, [28, 148, 226, 0.62]],
    //  [4.5, [36, 182, 232, 0.76]], [6.5, [120, 214, 242, 0.88]], [8, [214, 244, 255, 0.96]]]
    struct SwellStop: Sendable {
        let heightFt: Double
        let r: Double
        let g: Double
        let b: Double
        let a: Double
    }

    static let swellStops: [SwellStop] = [
        SwellStop(heightFt: 0.0, r: 38 / 255, g: 92 / 255, b: 178 / 255, a: 0.34),
        SwellStop(heightFt: 1.5, r: 33 / 255, g: 116 / 255, b: 214 / 255, a: 0.52),
        SwellStop(heightFt: 3.0, r: 28 / 255, g: 148 / 255, b: 226 / 255, a: 0.66),
        SwellStop(heightFt: 4.5, r: 36 / 255, g: 182 / 255, b: 232 / 255, a: 0.80),
        SwellStop(heightFt: 6.5, r: 120 / 255, g: 214 / 255, b: 242 / 255, a: 0.90),
        SwellStop(heightFt: 8.0, r: 214 / 255, g: 244 / 255, b: 255 / 255, a: 0.98)
    ]

    static func swellColor(heightFt: Double, opacityMultiplier: Double = 1.0) -> Color {
        let rgba = swellRGBA(heightFt: heightFt, opacityMultiplier: opacityMultiplier)
        return Color(.sRGB, red: rgba.r, green: rgba.g, blue: rgba.b, opacity: rgba.a)
    }

    static func swellRGBA(heightFt: Double, opacityMultiplier: Double = 1.0) -> (r: Double, g: Double, b: Double, a: Double) {
        let h = max(0, heightFt)
        var lower = swellStops[0]
        var upper = swellStops[swellStops.count - 1]

        if h >= 8.0 {
            lower = upper
        } else {
            for idx in 0..<(swellStops.count - 1) {
                if h >= swellStops[idx].heightFt && h <= swellStops[idx + 1].heightFt {
                    lower = swellStops[idx]
                    upper = swellStops[idx + 1]
                    break
                }
            }
        }

        let span = upper.heightFt - lower.heightFt
        let t = span <= 0 ? 0 : (h - lower.heightFt) / span
        let r = lower.r + (upper.r - lower.r) * t
        let g = lower.g + (upper.g - lower.g) * t
        let b = lower.b + (upper.b - lower.b) * t
        let a = min(1.0, max(0.0, (lower.a + (upper.a - lower.a) * t) * opacityMultiplier))
        return (r, g, b, a)
    }

    static var swellScaleGradient: LinearGradient {
        LinearGradient(
            colors: [
                Color(red: 38 / 255, green: 92 / 255, blue: 178 / 255),
                Color(red: 33 / 255, green: 116 / 255, blue: 214 / 255),
                Color(red: 28 / 255, green: 148 / 255, blue: 226 / 255),
                Color(red: 36 / 255, green: 182 / 255, blue: 232 / 255),
                Color(red: 120 / 255, green: 214 / 255, blue: 242 / 255),
                Color(red: 214 / 255, green: 244 / 255, blue: 255 / 255)
            ],
            startPoint: .leading,
            endPoint: .trailing
        )
    }
}

struct LiquidGlassCard: ViewModifier {
    var cornerRadius: CGFloat = 22
    var isHighlightedGold: Bool = false

    func body(content: Content) -> some View {
        content
            .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .strokeBorder(
                        isHighlightedGold
                            ? WavesTheme.favoriteGold.opacity(0.78)
                            : Color.white.opacity(0.16),
                        lineWidth: isHighlightedGold ? 1.4 : 0.8
                    )
            )
            .shadow(color: .black.opacity(0.32), radius: 18, x: 0, y: 8)
    }
}

struct LiquidGlassCapsule: ViewModifier {
    var isActive: Bool = false

    func body(content: Content) -> some View {
        content
            .background(.ultraThinMaterial, in: Capsule())
            .overlay(
                Capsule()
                    .strokeBorder(
                        isActive ? WavesTheme.oceanAccent.opacity(0.85) : Color.white.opacity(0.18),
                        lineWidth: isActive ? 1.2 : 0.8
                    )
            )
            .shadow(color: .black.opacity(0.28), radius: 12, x: 0, y: 5)
    }
}

extension View {
    func liquidGlassCard(cornerRadius: CGFloat = 22, goldRing: Bool = false) -> some View {
        modifier(LiquidGlassCard(cornerRadius: cornerRadius, isHighlightedGold: goldRing))
    }

    func liquidGlassCapsule(active: Bool = false) -> some View {
        modifier(LiquidGlassCapsule(isActive: active))
    }
}
