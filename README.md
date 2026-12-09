# Neo Kindle

An English desktop dashboard for Kindle Paperwhite 3: today's meetings, priorities, weather, a countdown timer, and four world clocks. Apple Calendar and Apple Reminders sync from your Mac.

Based on [fangheihei-137/kindle-desk](https://github.com/fangheihei-137/kindle-desk), preserving upstream history, MIT licensing, and third-party notices. [Upstream README](README.upstream.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Current build

`2.0.0-pw3-frontlight-1` targets the jailbroken Paperwhite 3 (7th generation), firmware 5.16.2.1.1, with Kindle Python 3.9.8 and Pillow 9. A 600 × 800 logical canvas scales to the 1072 × 1448 panel, with matching touch coordinates.

Previous deployment baselines remain available as `deployed-pw3-2026-12-09` and `deployed-today-2026-12-09`. Deployment tags identify versions confirmed running on the device.

## Home and controls

The compact header leaves more room for weather, today's meetings, and priorities. The Today layout hides news, shows up to four meetings and three tasks, and favors upcoming timed meetings. Tap the meeting heading for the full daily agenda.

- Tap the **date** to open the calendar.
- Tap the **time** for US East (New York), US West (Los Angeles), China, and Central Europe (Paris / Berlin). Bundled IANA timezone rules handle daylight saving and local dates offline.
- Tap **Countdown** to start, pause, reset, or adjust the timer.
- Tap **weather** for the forecast; the bottom-right **°C / °F** button switches units. The choice also applies to home temperatures and feels-like temperatures.
- Tap the bottom **refresh icon** to refresh weather immediately and request a calendar/reminders sync from the awake Mac. Background sync runs every 15 minutes. The footer reports whether Mac sync succeeded.
- Open **Settings → Light** for a 0–24 frontlight control, ± buttons, and an on/off toggle. Turning on restores the last brightness; local controls work offline. The phone manager also has a Frontlight card.
- Open the **phone icon** to manage the dashboard from a phone or Mac on the same Wi-Fi.

The configured device uses **Nanjing** weather. Choose a city in the phone manager's settings. All interface labels are English; personal calendar titles, notes, and tasks retain their original text.

![English home with fictional sample data](docs/images/english-home-demo.png)
![Four world clocks with fictional sample time](docs/images/world-clock-demo.png)

## Customize

See the **[configuration guide](docs/CUSTOMIZE.md)**.

| Change | Location |
| --- | --- |
| City, temperature units, time format, refresh, standby | Phone manager → Settings |
| Local events and tasks | Phone manager; edit imported events in Apple Calendar |
| Layout, fonts, row counts | `kindle-standalone/renderer.py` |
| Touch targets and navigation | `kindle-standalone/app.py`, `tap_action()` |
| Settings and persistence | `kindle-standalone/store.py` |
| Phone / Mac web interface | `kindle-standalone/phone.py`, `pages.py` |
| Weather, news, optional modules | `app.py`, `modules.py` |
| Apple Calendar mapping and sync | `macos/calendar-sync/sync.py` |

## Apple Calendar sync

```text
iPhone / Mac Apple Calendar
    → authorized Desk Buddy EventKit component on the Mac
    → local Mac cache
    → this repository's sync script (every 15 minutes)
    → Kindle Desk
```

Sync is one-way and reads accounts visible in Apple Calendar on the Mac. The Mac must be awake, logged in, and on the same LAN as the Kindle. Phone changes first sync through the calendar account to the Mac. When the Mac is off, the Kindle keeps previously synced events and can refresh weather independently.

Calendar dates use `Asia/Shanghai`. EventKit expands recurring events; all-day and multi-day events are split by day. Sync replaces only events with `source=apple-mac`, preserving local events and tasks. Edit or cancel imported meetings in Apple Calendar; the Kindle manager does not write back.

See **[Mac calendar sync](macos/calendar-sync/README.md)**. This repository does not bundle Desk Buddy, Python binaries, jailbreak tools, or device credentials.

## Apple Reminders → Priorities

Incomplete reminders from all lists visible on your Mac sync every 15 minutes. Higher Apple priorities appear first, then earlier due dates. Home shows the first three; tap Priorities to see the full list. Completing or deleting a reminder in Apple Reminders removes it on the next sync. Imported tasks are read-only on the Kindle; locally created tasks remain editable and are preserved.

The Mac must be awake, logged in, and connected to the Kindle's LAN. iPhone changes must reach the Mac through the reminder account before they can appear. Offline devices retain the last successful snapshot. The helper only reads reminders; permission or export failures never clear existing Kindle tasks.

See [reminder bridge setup](macos/calendar-sync/REMINDERS.md). The larger home clock remains tappable without a caption; Countdown uses a smaller button.

## Develop and deploy

```sh
python3 -m pip install -r requirements.txt
python3 install.py --check
python3 -m unittest discover -s tests -q
python3 -m unittest discover -s macos/calendar-sync -q
```

Desktop preview: `python3 kindle-standalone/app.py --preview`. Its local `data/` is separate from the device.

See **[deployment instructions](docs/DEPLOY.md)** for existing installations and [installation instructions](docs/INSTALL.md) for first-time setup. KT2 resolution references in upstream documentation do not describe this fork's default PW3 target.

Personal events, tasks, pairing credentials, device addresses, and logs are excluded from version control. Review `git diff --cached` before publishing.
