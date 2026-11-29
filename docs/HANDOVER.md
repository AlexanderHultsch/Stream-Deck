# Handover

Branch: `claude/awesome-mendel-yz99wt` (no PR opened). Spec: `SPEC.md`. Setup and Windows checklist: `../README.md`.

## What it is
A phone "Stream Deck" for a racing-sim PC. A stdlib-only Python 3.8+ server (`app/server.py`, single file) on Windows serves a dark page to an iPhone on the same Wi-Fi. No login by design. Low PC compute is a hard requirement.

Layout: the repo root holds only `README.md`, `start.bat`, `.gitignore`, `docs/` (`SPEC.md`, `HANDOVER.md`, `mockup/` = historical design mockup) and `app/` (`server.py`, `buttons.json`, `logos/`, `cache/` git-ignored, `web/` = phone page plus PC-only editor, `tests/`). The server serves page files only from `app/web/`; a file outside `web/` or not in the whitelist is 404. `start.bat` runs `app\server.py`.

URLs (default port 8765, everything under `/Stream_Deck`, exact case; anything else including `/` and `/edit` is 404):
- Phone: `http://<PC-IP>:8765/Stream_Deck/Start`. PC: `http://localhost:8765/Stream_Deck/Start`. Editor (PC only): `http://localhost:8765/Stream_Deck/edit`.
- API and sockets: `/Stream_Deck/api/buttons` (GET; PUT localhost only), `/Stream_Deck/api/icon/<id>`, `POST /Stream_Deck/api/press/<id>`, `/Stream_Deck/ws` (trackpad), `/Stream_Deck/ws/status` (status dots).

## Built and verified
- **Deck tab:** 8 slots (`app/buttons.json`: 8 entries, `null` = empty). Tap launches, focuses or skips per button (`window`, `ifRunning`). Real logos are extracted from the exe icon and cached in `app/cache/`, with `app/logos/<id>.png` or `.svg` as an override.
- **Editor:** `/Stream_Deck/edit`, PC only (saves from other clients get 403).
- **Status dots:** green = running, amber = starting for up to 10 s after a tap. They come from `/Stream_Deck/ws/status`, pushed by a demand-driven `ProcessWatcher` (2 s base, 0.5 s for 10 s after a press, no thread and no work when nobody watches).
- **Trackpad tab:** `/Stream_Deck/ws` input socket. One finger moves, a tap is a left click, a two-finger tap is a right click, a two-finger drag scrolls. L/R icon buttons hold for drag, and a keyboard icon sends typed text, Backspace and Enter. Held buttons are released on disconnect. Cross-site Origin check on both sockets.
- **Efficiency:** the open connection equals the visible tab. The server uses an in-process Toolhelp32 process list instead of `tasklist`, sets `TCP_NODELAY`, and runs at below-normal priority (`--normal-priority` disables that).
- **Tests:** `python -m unittest discover app/tests` (325 tests, all pass on Windows). They always pass dry-run backends (`DryRunPlatform`, `DryRunProcessSource`, `DryRunInput`, `NullExtractor`) to `create_server`, so they never launch apps or send input. On this PC `python3` does not exist; use `python` or `py`. UI tests: `node app/tests/ui_smoke.js`, `ui_edit.js`, `ui_pad.js`, `ui_status.js` (need Node and Playwright with Chromium). They were updated for the new paths but NOT run (Node is not installed on this PC).

Added on 2026-11-27:
- **Layout and URLs:** moved to the `app/` + `docs/` layout and the `/Stream_Deck/...` URLs above. Startup prints three lines: PC, Phone, Editor.
- **Windows-safe tests:** dry-run backends in all unit tests (see above).
- **Keys buttons ("special commands"):** a button with `"action": "keys"` and `"keys": "<combo>"` focuses the process's window and sends the combo with `SendInput`. Process not running: skipped. No window or cannot be brought to the front: error, no keys sent. Combo grammar and editor fields are in `SPEC.md`.
- **Owner's deck:** the shipped `app/buttons.json` is 1 AC EVO (Steam URI `steam://rungameid/3058630`, process `AssettoCorsaEVO.exe`), 2 SimHub, 3 Simagic (`simdaemon.exe`), 4 Steam (exe path), 5 Discord (`C:\Users\alexa\AppData\Local\Discord\Discord.exe`, the Squirrel launcher stub; the running process is also `Discord.exe`), 6 "AC EVO left" (keys button, `AssettoCorsaEVO.exe`, `win+shift+left`), slots 7 and 8 empty. `DEFAULT_BUTTONS` in `server.py` (Steam URI, Discord URI, SimHub, SimMotion) is unchanged and used only when `buttons.json` is missing. SimMotion is no longer in the shipped deck.
- **Icons:** `AssettoCorsaEVO.exe` has no icon resource, so `app/logos/acevo.png` was made from the game's own `evo.ico` (128 px source, upscaled to 256). `app/logos/acevo-left.svg` is an original two-monitors-with-left-arrow icon. Steam, Discord, SimHub and Simagic icons are extracted from their exes.

Changed on 2026-11-29:
- AC EVO now launches through Steam (`steam://rungameid/3058630`, process still `AssettoCorsaEVO.exe`, logo `app/logos/acevo.png`). Starting the exe directly showed Steam's "user has not permission to run this product" error.
- `start.bat` now runs the server as administrator (`fltmc` check, else UAC via `Start-Process -Verb RunAs`, arguments passed on, new elevated console window; declined prompt prints "Administrator rights were not granted. The Stream Deck server was not started."). `python app/server.py` still runs without admin.
- Reason: Simagic's `simdaemon.exe` requires administrator rights; a non-elevated server got WinError 740 ("requires elevation") on the Simagic tile.
- Focus now has a child-process fallback: "If already running → Focus" (and keys buttons) first look for a visible, titled window of the watched process; if it has none, they look at the processes it started (children, grandchildren, ... from the parent PIDs in the same Toolhelp32 list) and focus the first visible window found there. Keys buttons also accept a foreground window owned by such a child. No new config field (`descendant_pids`, `window_pid_groups` in `app/server.py`).
- Reason: `simdaemon.exe` (the watched Simagic process) has no visible window; the "SimPro Manager" window belongs to `simpro3.exe`, which it starts. Before, the Simagic tile could not focus and launched `simdaemon.exe` again ("Launched Simagic").

### Verified on Windows on 2026-11-29
- With `simdaemon.exe` running, focus found no window on it, fell back to its child `simpro3.exe` and brought "SimPro Manager" to the front; the foreground check returned True. Called directly from Python, not via a tile press.
- Unit tests: 325, all pass.

### Verified on Windows on 2026-11-27
On the owner's PC with two 2560x1440 screens (the left one at x = -2560):
- The server starts with `python app/server.py`.
- The deck page at `/Stream_Deck/Start` renders with real icons for AC EVO (logo override), SimHub, Simagic, Steam, Discord and the left-screen icon.
- Steam shows the green running dot (real Toolhelp32 process list).
- The Trackpad tab connects ("Connected").
- The editor at `/Stream_Deck/edit` loads, switches the Action fields, rejects an invalid combo with "keys must be like win+shift+left", and saves keys and launch buttons (on a scratch copy).
- A keys button with `win+shift+left` moved a Notepad window from the main screen to the left screen.
- A keys button for a process that is not running returned skipped.

## NOT verified
Work through the checklist at the end of `../README.md`. Not verified on 2026-11-27:
- `start.bat` itself, the firewall, and the phone over Wi-Fi (PC network set to Private).
- Tapping launch tiles (no app was launched).
- "AC EVO left" with the real game.
- Trackpad input and keyboard, iPhone and Android, home-screen install.
- The UI tests (`ui_*.js`) were not run.
- Confirmed by the owner on 2026-11-29: `start.bat`'s elevation, the Simagic tile starting `simdaemon.exe` from the elevated server, and the AC EVO tile launching via Steam without the permission error all work. Not yet tried: a Simagic tile tap focusing "SimPro Manager" through the running server (the fallback itself was verified directly).

Older risks that are still open:
1. iPhone Safari: the keyboard opens on tap, the viewport shrinks above the keyboard, the WebSocket reconnects after screen lock, and the home-screen install.
2. Android Gboard: Backspace on an empty hidden input may send no event. The likely fix is a sentinel character in `#kbInput` (`app/web/trackpad.js`).
3. Feel and speed of the trackpad with real fingers.

## Next steps
1. Run `start.bat`, accept the admin prompt, then test the AC EVO and Simagic tiles and open the Phone URL on the iPhone. Then tick off the README checklist and fix whatever fails.
2. Try "AC EVO left" with the game in borderless mode.
3. Install Node + Playwright and change `python3` to `python` in `app/tests/ui_*.js` if the UI tests should run on Windows.
4. Decide whether "AC EVO left" should skip when the game is already on the left screen (today it wraps to the right screen).
5. Tune if needed:
   - `GAIN = 1.6` and the tap thresholds (250 ms/10 px, 350 ms/12 px) in `app/web/trackpad.js`
   - `WHEEL_STEP = 3` in `app/server.py` (scroll speed)
   - the watcher cadence (`WATCH_INTERVAL` 2 s, `WATCH_BURST_INTERVAL` 0.5 s, `WATCH_BURST_SECONDS` 10) in `app/server.py`
6. If the mouse lags while a game maxes the CPU, start with `--normal-priority` or raise the priority.

## Known limits and caveats
- Anyone on the Wi-Fi can tap, move the mouse and type. This is an accepted decision. The Origin check only blocks other websites.
- `start.bat` runs the server as administrator, so injected input reaches elevated windows (UAC's secure desktop excepted), including for keys buttons. Programs started by the deck inherit admin rights: Steam or Discord started by the deck (when not already running) run as admin, and games launched by an elevated Steam inherit it.
- Security: any device on the Wi-Fi now controls an admin-level process through the deck and trackpad, with no login by design. Keep the PC on a trusted network.
- Win+Shift+Left moves the foreground window one monitor to the left and wraps around, so pressing "AC EVO left" when the game is already on the left screen moves it to the right screen. It moves windowed and borderless windows; a game in exclusive fullscreen may not move.
- Pre-existing: `/Stream_Deck/edit.html` is in the static whitelist and is served to any client without the loopback check (only the HTML; saving is still refused for non-local clients).
- One-finger movement has no dead zone, so a tap with finger jitter can nudge the cursor a few pixels first.
- Window state applies to `.exe` targets only, not URIs. "Focus" on tray-only apps falls back to starting the target again.
- Child-process focus fallback: if only the daemon runs (the child window app, e.g. `simpro3.exe`, is closed completely), there is no window to focus and the deck starts the target again, as before. Process trees use parent PIDs; a recycled parent PID can in rare cases match an unrelated process, so descendants are searched only after the watched process itself has no window.
- Out of scope so far: pages or folders, multi-step macros (single key combinations are keys buttons), PIN, remote access.

## Working notes
- Everything was built through delegated executors, each step verified and committed separately.
- Commit trailers use the Claude co-author lines. Develop on this branch only.
