import SwiftUI

@main
struct WavesApp: App {
    @State private var store = CoastStore()
    @State private var geofenceManager = BeachGeofenceManager()

    var body: some Scene {
        WindowGroup {
            CoastMapScreen(store: store, geofenceManager: geofenceManager)
                .sheet(item: $store.selectedSpotForSheet) { spot in
                    SpotDetailSheet(spot: spot, store: store, geofenceManager: geofenceManager)
                }
                .sheet(isPresented: $store.showLayersDrawer) {
                    LayersAndMoatDrawer(store: store, geofenceManager: geofenceManager)
                }
                .sheet(item: $store.checkInTargetSpot) { spot in
                    PostSessionCheckInSheet(
                        spot: spot,
                        triggeredByGeofence: store.checkInTriggeredByGeofence,
                        store: store,
                        geofenceManager: geofenceManager
                    )
                }
                .sheet(isPresented: $store.showScoreboardSheet) {
                    AccuracyScoreboardSheet(store: store)
                }
                .sheet(item: $store.shareCardSpot) { eval in
                    SafetyPassSheet(evaluation: eval, tide: store.currentTideSnapshot)
                }
                .task {
                    await store.refreshAll(geofenceManager: geofenceManager)
                    if ProcessInfo.processInfo.arguments.contains("--open-doheny") {
                        if let doho = store.allSpots.first(where: { $0.name == "Doheny State Beach" }) {
                            store.openSpot(doho)
                        }
                    }
                }
        }
    }
}
