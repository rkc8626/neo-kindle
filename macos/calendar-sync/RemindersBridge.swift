import AppKit
import EventKit

// Read-only EventKit bridge. It never calls save, remove, or commits a reminder.
final class Bridge: NSObject, NSApplicationDelegate {
    let store = EKEventStore()
    let folder = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/KindleDeskSync")
    let authorize = CommandLine.arguments.contains("--authorize")
    var finished = false
    func write(_ value: [String: Any], to name: String) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let url = folder.appendingPathComponent(name)
        try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]).write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
    }
    func finish(_ error: String? = nil, count: Int = 0) {
        DispatchQueue.main.async {
            guard !self.finished else { return }; self.finished = true
            var status: [String: Any] = ["ok": error == nil, "checked_at": Date().timeIntervalSince1970, "count": count]
            if let error = error { status["error"] = error }
            try? self.write(status, to: "reminders-export-status.json")
            NSApp.terminate(nil)
        }
    }
    func applicationDidFinishLaunching(_ notification: Notification) {
        DispatchQueue.main.asyncAfter(deadline: .now() + (authorize ? 180 : 25)) { self.finish("Reminders request timed out") }
        let status = EKEventStore.authorizationStatus(for: .reminder)
        if status == .fullAccess { fetch(); return }
        guard authorize, status == .notDetermined else { finish("Allow Kindle Reminders Bridge in System Settings > Privacy & Security > Reminders"); return }
        store.requestFullAccessToReminders { granted, _ in
            if granted { self.fetch() } else { self.finish("Reminders permission was not granted") }
        }
    }
    func fetch() {
        let predicate = store.predicateForIncompleteReminders(withDueDateStarting: nil, ending: nil, calendars: nil)
        store.fetchReminders(matching: predicate) { reminders in
            guard let reminders = reminders else { self.finish("Reminders fetch failed"); return }
            do {
                var rows = [[String: Any]]()
                for r in reminders where !r.isCompleted {
                    var row: [String: Any] = ["id": r.calendarItemIdentifier, "title": r.title ?? "", "note": r.notes ?? "", "list": r.calendar.title, "priority": r.priority]
                    if let due = r.dueDateComponents, let year = due.year, let month = due.month, let day = due.day {
                        row["due_date"] = String(format: "%04d-%02d-%02d", year, month, day)
                        if let hour = due.hour { row["due_time"] = String(format: "%02d:%02d", hour, due.minute ?? 0) }
                    }
                    rows.append(row)
                }
                rows.sort { ($0["id"] as! String) < ($1["id"] as! String) }
                let url = self.folder.appendingPathComponent("reminders-snapshot.json")
                var stamp = Date().timeIntervalSince1970
                if let data = try? Data(contentsOf: url), let old = try? JSONSerialization.jsonObject(with: data) as? [String: Any], let oldRows = old["reminders"] as? [[String: Any]], NSArray(array: rows).isEqual(to: oldRows), let oldStamp = old["at"] as? Double { stamp = oldStamp }
                try self.write(["at": stamp, "checked_at": Date().timeIntervalSince1970, "reminders": rows], to: "reminders-snapshot.json")
                self.finish(count: rows.count)
            } catch { self.finish("Could not save reminders snapshot") }
        }
    }
}
let application = NSApplication.shared
let bridge = Bridge()
application.delegate = bridge
application.setActivationPolicy(.accessory)
application.run()
