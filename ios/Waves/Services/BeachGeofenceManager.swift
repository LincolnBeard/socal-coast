import Foundation
import CoreLocation
import UserNotifications

/// Native iOS Hardware Moat:
/// Monitors circular geofences around active SoCal surf breaks (350m radius).
/// When a surfer exits a break after a session, triggers a 3-second post-session check-in
/// ("Was it Better/Right/Worse? Actual size? Crowd? Water smell?") and optionally schedules
/// a privacy-safe 48-hour health symptom check when surfed during an active runoff window.
/// Zero GPS tracks or home locations are ever persisted.
@MainActor
@Observable
final class BeachGeofenceManager: NSObject, @preconcurrency CLLocationManagerDelegate {
    var userCoordinate: CLLocationCoordinate2D?
    var authorizationStatus: CLAuthorizationStatus = .notDetermined
    var pendingGeofenceSpotName: String?
    var activeMonitoredBreaksCount: Int = 0

    private let locationManager = CLLocationManager()
    private var entryTimestamps: [String: Date] = [:]
    private let minimumSessionSeconds: TimeInterval = 15 * 60 // 15 min at beach counts as a session

    override init() {
        super.init()
        locationManager.delegate = self
        locationManager.desiredAccuracy = kCLLocationAccuracyHundredMeters
        authorizationStatus = locationManager.authorizationStatus
    }

    func requestBeachPermissions() {
        if locationManager.authorizationStatus == .notDetermined {
            locationManager.requestWhenInUseAuthorization()
        } else {
            locationManager.requestLocation()
        }

        Task {
            _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge])
        }
    }

    func syncMonitoredBreaks(spots: [SurfSpot]) {
        guard CLLocationManager.isMonitoringAvailable(for: CLCircularRegion.self) else { return }
        for region in locationManager.monitoredRegions {
            locationManager.stopMonitoring(for: region)
        }
        // CoreLocation allows up to 20 regions per app: prioritize favorites & core breaks
        let prioritized = spots.prefix(18)
        for spot in prioritized {
            let region = CLCircularRegion(
                center: spot.coordinate,
                radius: 350,
                identifier: "waves.break.\(spot.name)"
            )
            region.notifyOnEntry = true
            region.notifyOnExit = true
            locationManager.startMonitoring(for: region)
        }
        activeMonitoredBreaksCount = prioritized.count
    }

    /// Lets Dugan & Kevin test the exact geofence beach-exit UX immediately on iPhone or Simulator
    func simulateBeachExit(spotName: String) {
        pendingGeofenceSpotName = spotName
        scheduleLocalCheckInNotification(spotName: spotName)
    }

    func schedule48HourRunoffHealthCheck(spotName: String, checkInID: UUID) {
        let content = UNMutableNotificationContent()
        content.title = "48h Water Check · \(spotName)"
        content.body = "You surfed \(spotName) during a runoff window 2 days ago. Feeling 100% healthy or any ear/sinus/stomach symptoms? One anonymous tap helps OC surfers."
        content.sound = .default
        content.userInfo = ["checkInID": checkInID.uuidString, "spotName": spotName]

        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: 48 * 3600, repeats: false)
        let req = UNNotificationRequest(identifier: "waves.health48h.\(checkInID.uuidString)", content: content, trigger: trigger)
        UNUserNotificationCenter.current().add(req)
    }

    private func scheduleLocalCheckInNotification(spotName: String) {
        let content = UNMutableNotificationContent()
        content.title = "How was \(spotName)?"
        content.body = "3-second ground-truth check: Actual size, crowd & water clarity. Keeps the SoCal scoreboard honest."
        content.sound = .default

        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: 1, repeats: false)
        let req = UNNotificationRequest(identifier: "waves.exit.\(UUID().uuidString)", content: content, trigger: trigger)
        UNUserNotificationCenter.current().add(req)
    }

    // MARK: - CLLocationManagerDelegate

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        authorizationStatus = manager.authorizationStatus
        if authorizationStatus == .authorizedWhenInUse || authorizationStatus == .authorizedAlways {
            manager.requestLocation()
        }
    }

    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard let latest = locations.last else { return }
        // Coarsen in-memory position strictly for distance badges; never persisted to disk
        userCoordinate = latest.coordinate
    }

    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        // Non-fatal in Simulator when location isn't simulated
    }

    func locationManager(_ manager: CLLocationManager, didEnterRegion region: CLRegion) {
        guard region.identifier.hasPrefix("waves.break.") else { return }
        let spotName = String(region.identifier.dropFirst("waves.break.".count))
        entryTimestamps[spotName] = Date()
    }

    func locationManager(_ manager: CLLocationManager, didExitRegion region: CLRegion) {
        guard region.identifier.hasPrefix("waves.break.") else { return }
        let spotName = String(region.identifier.dropFirst("waves.break.".count))
        let entered = entryTimestamps[spotName]
        entryTimestamps.removeValue(forKey: spotName)

        if let entered, Date().timeIntervalSince(entered) >= minimumSessionSeconds {
            pendingGeofenceSpotName = spotName
            scheduleLocalCheckInNotification(spotName: spotName)
        } else if entered == nil {
            pendingGeofenceSpotName = spotName
            scheduleLocalCheckInNotification(spotName: spotName)
        }
    }
}
