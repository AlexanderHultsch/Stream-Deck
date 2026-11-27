# Handover

Branch: `claude/awesome-mendel-yz99wt` (no PR opened). Spec: `SPEC.md`. Setup and Windows checklist: `README.md`.

## What it is
A phone "Stream Deck" for a racing-sim PC. A stdlib-only Python 3.8+ server (`server.py`, single file) on Windows serves a dark page to an iPhone on the same Wi-Fi. No login by design. Low PC compute is a hard requirement.

## Built and verified (Linux only)
- **Deck tab:** 8 slots (`buttons.json`: 8 entries, `null` = empty). Tap launches, focuses or skips per button (`window`, `ifRunning`). Real logos are extracted from the exe icon and cached, with `logos/<id>.png` as an override.
- **Editor:** `http://localhost:8765/edit`, PC only (saves from other clients get 403).
- **Status dots:** green = running, amber = starting for up to 10 s after a tap. They come from `/ws/status`, pushed by a demand-driven `ProcessWatcher` (2 s base, 0.5 s for 10 s after a press, no thread and no work when nobody watches).
- **Trackpad tab:** `/ws` input socket. One finger moves, a tap is a left click, a two-finger tap is a right click, a two-finger drag scrolls. L/R icon buttons hold for drag, and a keyboard icon sends typed text, Backspace and Enter. Held buttons are released on disconnect. Cross-site Origin check on both sockets.
- **Efficiency:** the open connection equals the visible tab. The server uses an in-process Toolhelp32 process list instead of `tasklist`, sets `TCP_NODELAY`, and runs at below-normal priority (`--normal-priority` disables that).
- **Tests:** `python3 -m unittest discover tests` (278 tests), plus `node tests/ui_smoke.js`, `ui_edit.js`, `ui_pad.js` and `ui_status.js` (they need Node and Playwright with Chromium). All pass.
- `mockup/` holds the approved design mockup and screenshots (historical).

## NOT verified: never run on Windows or a real phone
Work through the checklist at the end of `README.md`. The riskiest parts are:
1. Win32 code via ctypes: `WindowsPlatform` focus and launch, icon extraction (`PrivateExtractIconsW`), `WindowsProcessSource`, `WindowsInput` (`SendInput`), and `SetPriorityClass`. The struct sizes are unit-tested on Linux, but nothing else has run.
2. `start.bat`, the firewall rule, and the PC network set to Private.
3. iPhone Safari: the keyboard opens on tap, the viewport shrinks above the keyboard, the WebSocket reconnects after screen lock, and the home-screen install.
4. Android Gboard: Backspace on an empty hidden input may send no event. The likely fix is a sentinel character in `#kbInput` (`trackpad.js`).
5. Feel and speed with real fingers.

## Next steps
1. Run `start.bat` on the PC and open the Phone URL. Then tick off the README checklist and fix whatever fails.
2. Set the exe paths in the editor: SimMotion is empty, and the SimHub default is a guess (`C:\Program Files (x86)\SimHub\SimHubWPF.exe`). The `process` name must match the real exe name, otherwise the dot never turns green.
3. Check that Discord's logo is right. The registry handler may point to `Update.exe`, so drop `logos/discord.png` in if the icon is wrong.
4. Tune if needed:
   - `GAIN = 1.6` and the tap thresholds (250 ms/10 px, 350 ms/12 px) in `trackpad.js`
   - `WHEEL_STEP = 3` in `server.py` (scroll speed)
   - the watcher cadence (`WATCH_INTERVAL` 2 s, `WATCH_BURST_INTERVAL` 0.5 s, `WATCH_BURST_SECONDS` 10) in `server.py`
5. If the mouse lags while a game maxes the CPU, start with `--normal-priority` or raise the priority.

## Known limits and caveats
- Anyone on the Wi-Fi can tap, move the mouse and type. This is an accepted decision. The Origin check only blocks other websites.
- Windows ignores injected input for elevated/admin windows unless the server runs as administrator.
- One-finger movement has no dead zone, so a tap with finger jitter can nudge the cursor a few pixels first.
- Window state applies to `.exe` targets only, not URIs. "Focus" on tray-only apps falls back to starting the target again.
- Out of scope so far: pages or folders, hotkey and macro buttons, PIN, remote access.

## Working notes
- Everything was built through delegated executors, each step verified and committed separately.
- Commit trailers use the Claude co-author lines. Develop on this branch only.
