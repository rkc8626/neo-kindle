# Apple Reminders sync

A read-only EventKit helper exports incomplete reminders from every visible Mac list. A Python login service pushes that snapshot to Kindle Priorities every 15 minutes. The Mac must be awake, logged in, and on the same LAN as the Kindle. iPhone edits first synchronize to the Mac through the account, usually iCloud.

## Install on a new Mac

Requires macOS 14+, Xcode command-line tools, Python 3.9+, and the existing private `KindleDeskSync/config.json` used by calendar sync. No Apple password or app-specific password is needed.

```sh
python3 macos/calendar-sync/build_reminders_bridge.py "$HOME/Applications/Kindle Reminders Bridge.app"
open "$HOME/Applications/Kindle Reminders Bridge.app" --args --authorize
```

Allow access in the macOS prompt. If previously denied, enable **Kindle Reminders Bridge** in System Settings → Privacy & Security → Reminders. Rebuilding the unsigned local helper can require granting permission again. The app uses Apple's [EventKit reminders access API](https://developer.apple.com/documentation/eventkit/accessing-the-event-store); its source never saves, removes, or completes Apple reminders.

After a successful export:

```sh
python3 macos/calendar-sync/install_reminders_sync.py
```

This copies `sync.py` and `reminders_sync.py` into `~/Library/Application Support/KindleDeskSync/` and installs the login service `local.kindle-desk.reminders-sync`. It preserves the private connection configuration and the separate calendar service.

## Behavior

- Only incomplete reminders are imported. Completing or deleting one removes it from Kindle; reopening it imports it again. Recurring reminders follow the next occurrence reported by Apple Reminders.
- Titles, notes, list names, Apple priority (1 highest, 0 unspecified), and due date/time are mapped. Titles/notes/list names are limited to 100/200/80 characters by the dashboard. Reminder due components retain the date/time shown in the source.
- Tasks are sorted by priority, then due date/time, title, and stable ID. The home view shows three; the full list is available under Priorities.
- Imported tasks have arrows instead of editable checkboxes. Edit and complete them in Apple Reminders. Existing Kindle-local tasks remain editable.
- No remote data or token is stored in Git. Snapshot/status files stay in the private Application Support folder. Logs contain only counts and error classes.
- Empty authorized snapshots clear imported reminders only. Failed exports, denied permissions, malformed snapshots, older timestamps, and offline connections preserve previously synced data.
- Unchanged exports keep their source timestamp so successful polling does not repeatedly write the Kindle store or refresh its screen.

## Check or restart

```sh
cat "$HOME/Library/Application Support/KindleDeskSync/reminders-status.json"
cat "$HOME/Library/Application Support/KindleDeskSync/reminders-export-status.json"
launchctl kickstart "gui/$(id -u)/local.kindle-desk.reminders-sync"
```

`reminders-status.json` with `ok: true` confirms an actual Kindle sync. `reminders-export-status.json` confirms the separate local EventKit export. A sleeping Mac cannot export or send changes; the next login-service interval retries after it wakes. Kindle sleep that disables Wi-Fi delays delivery until the Kindle wakes too.

To pause the service:

```sh
launchctl bootout "gui/$(id -u)/local.kindle-desk.reminders-sync"
```

## Interface and validation

`GET /<token>/reminders-sync.json` returns revision and sync metadata. `POST /<token>/reminders-sync` checks the pairing path, CSRF, same-origin headers, revision, and snapshot validation before replacing only `source=apple-reminders` tasks. Calendar events and local tasks remain unchanged.

Tests cover rename, completion/deletion by snapshot removal, unchanged snapshots, malformed/stale data, authentication, local preservation, and read-only imported controls:

```sh
python3 -m unittest discover -s tests -p 'test_reminders_sync.py' -q
python3 -m unittest discover -s macos/calendar-sync -q
```

## Manual refresh and 15-minute background sync

After installing both bridges, run:

```sh
python3 macos/calendar-sync/install_refresh.py
```

This updates both login services to `StartInterval=900` and installs `local.kindle-desk.refresh`. The listener waits on LAN TCP port 8767 without periodic polling. It accepts only authenticated refresh requests using the existing private pairing token; browser-origin requests are rejected. The next successful calendar/reminders upload advertises this service to the Kindle using the Mac's observed LAN source address.

Tap the bottom refresh arrow to update weather and trigger both Mac sync jobs immediately. The Mac must be awake; macOS firewall rules must allow the installed Python listener on your LAN. If the Mac is unreachable or a job fails, the Kindle shows an unavailable/incomplete message and preserves cached tasks. Clock display still advances each minute; network sync is every 15 minutes. A larger battery percentage above Countdown shows `+` when charging.

Check the listener with `launchctl print "gui/$(id -u)/local.kindle-desk.refresh"`. Updating Mac scripts requires rerunning the installer; Kindle wireless updates do not update these Mac files.
