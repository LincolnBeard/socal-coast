import XCTest
@testable import Waves

final class WavesScoringAndHydrologyTests: XCTestCase {
    func testOCRainAdvisoryThresholdTriggersAtPointTwentyInches() {
        let doheny = SpotCatalog.allBuiltInSpots.first { $0.name == "Doheny State Beach" }!
        let gauge = RainGaugeReading(
            id: "sjc",
            name: "San Juan Creek",
            shortName: "San Juan Crk",
            latitude: 33.47,
            longitude: -117.67,
            windowsInches: ["1h": 0.0, "6h": 0.0, "12h": 0.0, "24h": 0.22, "72h": 0.22],
            distanceMiles: 1.2,
            compassDirection: "N"
        )

        let runoff = SurfScoringEngine.evaluateRunoff(spot: doheny, gauge: gauge, countyPostingsText: "")
        XCTAssertEqual(runoff.state, .dirty, "0.22 in exceeds OC Health's 0.20 in rain advisory threshold and must trigger dirty water.")
        XCTAssertEqual(runoff.hoursRemaining, 60, "With 12h dry window, 72 - 12 = 60 hours should remain on the floor clock.")
    }

    func testDirtyWaterCapsSurfVerdictEvenWhenWavesAreClean() {
        let cleanOffshore = SurfScoringEngine.classifyWind(directionDeg: 65, mph: 5)
        let uncapped = SurfScoringEngine.scoreConditions(
            totalHeightFt: 2.8,
            swellHeightFt: 2.8,
            periodSec: 14,
            windWaveFt: 0.5,
            wind: cleanOffshore,
            waterUnsafe: false,
            waterHazardReason: nil
        )
        XCTAssertEqual(uncapped.effectiveVerdict, .good)
        XCTAssertGreaterThanOrEqual(uncapped.effectiveScore, 90)

        let capped = SurfScoringEngine.scoreConditions(
            totalHeightFt: 2.8,
            swellHeightFt: 2.8,
            periodSec: 14,
            windWaveFt: 0.5,
            wind: cleanOffshore,
            waterUnsafe: true,
            waterHazardReason: "Stay out: active Santa Ana River runoff"
        )
        XCTAssertEqual(capped.effectiveVerdict, .dirtyHold, "Dirty runoff must cap effective verdict so surfers are never told 'Good to go' over polluted water.")
        XCTAssertLessThanOrEqual(capped.effectiveScore, 32)
    }

    func testNDBCSpecParserExtractsSwellAndWindWaveComponents() {
        let sampleSpec = """
        #YY  MM DD hh mm WVHT  SwH  SwP  WWH  WWP SwD WWD  STEEPNESS  APD MWD
        #yr  mo dy hr mn    m    m  sec    m  sec  -  degT     -      sec degT
        2026 12 03 23 30  1.1  0.9 13.3  0.5  5.2 WSW WSW    AVERAGE  7.8 252
        """
        let meta = SpotCatalog.buoys["46222"]!
        let parsed = CoastalDataService.parseNDBCSpec(text: sampleSpec, stationID: "46222", meta: meta)
        XCTAssertNotNil(parsed)
        XCTAssertEqual(parsed?.swellHeightFt ?? 0, 3.0, accuracy: 0.15)
        XCTAssertEqual(parsed?.swellPeriodSec ?? 0, 13.3, accuracy: 0.05)
        XCTAssertEqual(parsed?.swellDirectionLabel, "WSW")
        XCTAssertEqual(parsed?.windWaveHeightFt ?? 0, 1.6, accuracy: 0.15)
    }

    func testCosineTideInterpolationMidpoint() {
        let t0 = Date(timeIntervalSince1970: 1_700_000_000)
        let t1 = t0.addingTimeInterval(6 * 3600)
        let preds = [
            TideExtrema(time: t0, heightFt: 1.0, isHigh: false),
            TideExtrema(time: t1, heightFt: 5.0, isHigh: true)
        ]
        let mid = t0.addingTimeInterval(3 * 3600)
        let snap = CoastalDataService.interpolateTide(predictions: preds, at: mid)
        XCTAssertNotNil(snap)
        XCTAssertEqual(snap?.currentHeightFt ?? 0, 3.0, accuracy: 0.02)
        XCTAssertEqual(snap?.isRising, true)
    }

    func testOceanGridWaterMaskAndSpotCatalogSearch() {
        // Offshore Huntington / Catalina Channel must be water; inland Santa Ana must be land
        XCTAssertTrue(OceanGrid.isWater(lon: -118.12, lat: 33.58))
        XCTAssertFalse(OceanGrid.isWater(lon: -117.86, lat: 33.75))

        let grid = OceanGrid.fallbackSoCalGrid()
        let sample = grid.sample(lon: -118.10, lat: 33.55, hourIndex: 8)
        XCTAssertNotNil(sample)
        XCTAssertGreaterThan(sample?.swellHeightFt ?? 0, 0.5)

        XCTAssertEqual(SpotCatalog.allBuiltInSpots.count, 35)
        XCTAssertEqual(SpotCatalog.searchBuiltIn(query: "doho").first?.name, "Doheny State Beach")
        XCTAssertEqual(SpotCatalog.searchBuiltIn(query: "lowers").first?.name, "Lower Trestles")
    }
}
