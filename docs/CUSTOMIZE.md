# Configuration and customization

## Settings

Tap the phone icon on the Kindle, then scan the QR code or open its address on a Mac on the same Wi-Fi. Settings are stored in the device's `kindle-standalone/data/agenda.json`. The QR URL contains a credential; keep it private.

| Setting | Field | Values |
| --- | --- | --- |
| Home layout | `settings.dashboard_layout` | `today` meetings / weather / priorities; `classic` optional news layout |
| Weather city | top-level `city` | City name, e.g. `Nanjing`; blank uses IP location |
| Temperature unit | `settings.temperature_unit` | `C`, `F`; also switch in the forecast footer |
| Time format | `settings.time_format` | `12`, `24`; applies to world clocks too |
| Idle standby minutes | `settings.idle_minutes` | 0, 5, 15, 30, 60 |
| Standby Wi-Fi | `settings.standby_wifi` | true / false; sync waits for connectivity if off |
| Weather refresh minutes | `settings.weather_interval` | 15, 30, 60 |
| Full refresh after frame changes | `settings.full_refresh` | 5, 10, 20, 50 |
| Optional module | `settings.panel_module` | `finance`, `news`, `weibo`, `usage`, `photo` |
| Module refresh minutes | `settings.module_interval` | 15, 30, 60 |
| Standby page | `settings.sleep_display` | `calendar`, `photo` |
| News sources | `settings.news_wallstreetcn` / `news_eastmoney` | true / false |

Upload and select images in the web manager. Changing `store.py` defaults only affects missing settings; existing choices are preserved. Never copy empty desktop preview data onto the device.

## Frontlight

On PW3, Settings → Light controls `com.lab126.powerd.flIntensity` (0–24). Tap the bar or ±; Turn off sets zero and Turn on restores the last positive level (8 if none was recorded). The app reads the system brightness and never overrides it on startup. The previous level is stored in `data/frontlight.json`. This controls light only, not display contrast or color temperature.

The phone manager exposes the same controls under Settings → Frontlight, using authenticated CSRF-protected forms. Desktop preview and unsupported devices show an unavailable message. The phone requires the same LAN and an awake Kindle; local light controls need no network or Mac.

## Layout and interactions

All drawing and touch targets use a 600 × 800 logical canvas before scaling to PW3's 1072 × 1448 panel.

- `renderer.py: dashboard_header()` is the compact shared header: date → calendar, time → world clocks, Countdown → timer. Shared `HEADER_*` bounds keep drawing and touch aligned. The larger battery percentage uses a leading `+` while charging.
- `render_today()` shows four meetings and three priorities. Shared `TODAY_*` constants control positions and row sizes. `render_classic()` retains the optional classic layout.
- `today_events()` selects today's events and favors timed, upcoming meetings. Gray past-start meetings do not necessarily mean the meeting has ended.
- `render_world_clock()` uses bundled IANA TZif records via Python `zoneinfo`, including automatic daylight saving. The screen refreshes each minute. Update the records with `scripts/build_world_timezones.py`; see the third-party notices for provenance.
- `weather_in_unit()` converts a display copy of current, feels-like, and daily temperatures; the API/cache remain Celsius.
- Countdown retains the existing internal `pomodoro` keys to preserve timer state. Its interface uses Countdown throughout.
- `MAIN_REFRESH`, `MAIN_PHONE`, `MAIN_SETTINGS`, and `MAIN_EXIT` define the four aligned footer controls. The refresh action requests an immediate Mac sync and weather update.
- `app.py: tap_action()` controls navigation. Keep its bounds aligned with renderer constants.
- `native_input.py` defaults to the English keyboard, with optional Chinese input still available.
- `phone.py` and `pages.py` render the phone / Mac manager; `modules.py` provides optional modules.

Existing configurations default to the classic layout when `dashboard_layout` is missing. Select Today in settings to save it. Interface text is English; user content and external source text are preserved.

## Screen size and calendar timezone

`start.sh` exports `KINDLE_DESK_WIDTH=1072` and `KINDLE_DESK_HEIGHT=1448`. Scaling occurs in `app.py: Device.display()`. The startup script is not included in wireless updates; use USB when changing it.

Home date/time and calendar dates use China time. The four world clocks do not change the calendar timezone. Changing the primary timezone requires coordinated changes to renderer, weather requests, `start.sh`, store timestamps, and Mac sync, plus all-day, cross-midnight, and DST checks.

## Calendar bridge

`macos/calendar-sync/sync.py: convert()` maps titles, notes, multi-day occurrences, and the window from 40 days before to 100 days after today. It reads all visible Mac calendars. To filter calendars, add a configuration option and filter the source `cal` field before conversion.

The [configuration template](../macos/calendar-sync/config.example.json) has no credentials. The installed private configuration is at `~/Library/Application Support/KindleDeskSync/config.json`.

Edit imported events in Apple Calendar. Generic web edit controls do not provide two-way sync; local edits can be replaced by the next sync or create a local copy.

## Apple Reminders

[The reminder bridge](../macos/calendar-sync/REMINDERS.md) imports incomplete tasks every 15 minutes. Change `reminders_sync.py: convert_reminders()` for source mapping and `store.py: sync_reminders()` for validation and ordering. `renderer.py: reminder_label()` formats list, priority, and due-date metadata. Keep imported tasks read-only unless a separately designed write-back mechanism is added.

## Trace changes

```sh
git diff deployed-pw3-2026-12-09 -- kindle-standalone macos/calendar-sync
git log --oneline --all --decorate
```

Update `app.py`'s `BUILD`, run the relevant checks, and commit before deploying. Tag only after successful device verification. Keep device `data/`, pairing credentials, and Mac `config.json` out of the repository.
