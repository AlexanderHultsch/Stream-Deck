# Stream Deck

A phone "Stream Deck". A tiny Python server on your Windows PC serves a dark page to your iPhone on the same Wi-Fi. Tap a tile to launch or focus a program on the PC (the shipped deck is a racing setup: AC EVO, SimHub, Simagic, Steam, Discord).

## Requirements
- Windows PC with Python 3.8+ (standard library only, no pip installs).
- iPhone on the same Wi-Fi as the PC.

## Run
Double-click `start.bat`. It first asks Windows for administrator rights (UAC prompt), because Simagic's `simdaemon.exe` requires them; the server then starts in a new elevated console window, runs `app\server.py` and prints three URLs. If you decline the prompt, nothing is started. `python app/server.py` runs without administrator rights.

```
Stream Deck running
  PC:     http://localhost:8765/Stream_Deck/Start
  Phone:  http://<PC-IP>:8765/Stream_Deck/Start
  Editor: http://localhost:8765/Stream_Deck/edit
```

Everything lives under `/Stream_Deck` (exact case); any other path, including `/` and `/edit`, is a 404. Use `--port` to pick another port (`start.bat --port 9000`). The default port is stored in `app/buttons.json` (`"port": 8765`).

## Firewall
The first start triggers a Windows Firewall prompt. Allow it on **Private** networks. The PC's Wi-Fi network must be set to Private, otherwise the phone cannot connect.

Alternatively, run this once in an administrator command prompt:

```
netsh advfirewall firewall add rule name="Stream Deck" dir=in action=allow protocol=TCP localport=8765 profile=private
```

Change `localport` if you use another port.

## Open on the iPhone
Open the Phone URL (`http://<PC-IP>:8765/Stream_Deck/Start`) in Safari. For a full-screen app, tap Share, then Add to Home Screen.

## Trackpad and keyboard
The phone page has two tabs at the bottom (left side in landscape): **Deck** and **Trackpad**. The Trackpad tab turns the phone into a mouse and keyboard for the PC. The page remembers the last tab per phone and starts on Deck on a fresh load. The connection to the PC is only open while the Trackpad tab is shown and the page is visible. The chip at the top left shows "Connecting...", "Connected" or "Offline".

- **Move**: drag one finger on the pad.
- **Left click**: tap with one finger.
- **Right click**: tap with two fingers.
- **Scroll**: drag two fingers up or down (natural direction: fingers up scrolls down) or sideways.
- **L / R buttons** (mouse icons, left half and right half highlighted): press and hold for click-and-drag, e.g. hold L and drag a finger on the pad. They are released when you leave the tab, lock the phone or lose the connection.
- **Keyboard icon**: opens the phone's system keyboard. What you type is sent to the PC (letters, digits, umlauts, symbols, Backspace, Enter). The typed text is never shown on the phone; the chip shows "Keyboard on · N keys sent" instead. Tap the icon again to close the keyboard.

## Status dots
Tiles with a `Process` set show a small dot in the top-right corner:

- **Green**: the app is running.
- **Pulsing amber**: starting. Shown after you tap a tile that launched the app, for up to 10 seconds or until the app shows up as running.
- **No dot**: not running, or the status is unknown (for example while the connection is down).

A running tile's accessible label reads "Name, running".

## Efficiency
The server is meant to cost almost nothing on a PC that is busy with a game.

| Situation | What runs |
|---|---|
| Deck tab shown | Status stream (`/Stream_Deck/ws/status`). The server checks the process list about every 2 seconds, only while a phone shows the Deck, in-process through the Windows API (no `tasklist`). Only changes are sent. After a tap it checks every 0.5 seconds for 10 seconds. |
| Trackpad tab shown | Input socket (`/Stream_Deck/ws`). Nothing is sent while you do not touch the pad. |
| Screen off, other tab or app hidden | No connection and no work on the PC. |
| Server idle (no phone connected) | Threads are blocked waiting, no timers, no process checks. |

On Windows the server also lowers its own process priority to "Below normal" so it never competes with a game. Start with `--normal-priority` (`start.bat --normal-priority`) to keep the normal priority. Network sockets use TCP_NODELAY so trackpad input is not delayed.

## Configure buttons
Open http://localhost:8765/Stream_Deck/edit **on the PC**. The editor and saving only work from the PC itself. The deck has 8 slots, shown as "Slot 1" to "Slot 8". Empty slots appear as blank tiles on the phone. Use "Add button" on an empty slot to fill it, "Delete" to empty a slot (the other slots stay where they are), and "Move up" / "Move down" to swap a slot with its neighbour. Nothing is saved until you press Save. Fields:

- **Name**: label under the logo.
- **Action**: Launch program / Send keys to running program (see "Keys buttons").
- **Target**: an `.exe` path or a URI such as `steam://open/main` or `discord://`. For a keys button it is optional and only used for the icon.
- **Process**: image name used to check whether the app already runs. Derived automatically from an `.exe` path; set it manually for URI targets (for example `steam.exe`, `Discord.exe`). Required for keys buttons.
- **Keys**: shown for keys buttons only, for example `win+shift+left`.
- **Window**: normal / minimized / maximized. Applies to `.exe` targets only, ignored for URIs. Hidden for keys buttons.
- **If already running**: Focus window / Start another / Do nothing. Hidden for keys buttons.

The shipped `app/buttons.json` is the owner's racing deck: 1 AC EVO (`steam://rungameid/3058630`, process `AssettoCorsaEVO.exe`; launching the exe directly gives Steam's "user has not permission to run this product" error), 2 SimHub, 3 Simagic (`simdaemon.exe`), 4 Steam (`steam.exe` path), 5 Discord (`C:\Users\alexa\AppData\Local\Discord\Discord.exe`, the Squirrel launcher stub; the running process is also `Discord.exe`), 6 "AC EVO left" (a keys button), slots 7 and 8 empty. Adjust the paths if yours are different. `DEFAULT_BUTTONS` in `app/server.py` (Steam URI, Discord URI, SimHub, SimMotion) is only used when `app/buttons.json` is missing.

## Keys buttons (special commands)
A button with `"action": "keys"` and `"keys": "<combo>"` sends a key combination to a running program instead of launching it. "AC EVO left" is the example: process `AssettoCorsaEVO.exe`, keys `win+shift+left`.

- If the button's process runs, the server focuses its window, waits until it is the foreground window (up to 10 x 0.05 s) and sends the combo with `SendInput`. The toast reads e.g. "Sent Win+Shift+Left to AssettoCorsaEVO.exe".
- If the process does not run, nothing happens and the result is skipped ("<process> is not running").
- If no window is found or it cannot be brought to the front, the result is an error and no keys are sent.
- Combo: modifiers `ctrl`, `shift`, `alt`, `win` (each at most once), then exactly one key: `left` `right` `up` `down`, `enter`, `tab`, `esc`, `space`, `a`-`z`, `0`-`9`, `f1`-`f12`. Case-insensitive, stored normalised like `win+shift+left`. The editor rejects anything else with "keys must be like win+shift+left".

Caveats: Win+Shift+Left moves the foreground window one monitor to the left and wraps around, so pressing "AC EVO left" when the game is already on the left screen moves it to the right screen. It moves windowed and borderless windows; a game in exclusive fullscreen may not move. Injected input does not reach elevated windows unless the server runs as administrator, which `start.bat` does (see Security).

## Logos
Logos are extracted automatically from the installed exe. URI targets are resolved through the registry handler of the URI scheme. To use another image, put `app/logos/<id>.png` or `app/logos/<id>.svg` in place; the id is shown in the editor. Extracted icons are cached in `app/cache/`, keyed by the target. `AssettoCorsaEVO.exe` contains no icon resource, so `app/logos/acevo.png` was made from the game's own `evo.ico` (128 px source, upscaled to 256), and `app/logos/acevo-left.svg` is an original two-monitors-with-left-arrow icon for the keys button. Steam, Discord, SimHub and Simagic icons are extracted from their exes.

## Security
There is no login, by design. Anyone on your Wi-Fi can tap the buttons, and with the trackpad **any device on the same Wi-Fi can move the mouse and type on the PC**. Keep the PC on a network you trust. The Origin check on the trackpad connection only stops other websites from reaching it; it does not stop another device that opens the page. Editing and saving are refused for any non-local client.

`start.bat` runs the server as administrator, so **any device on the Wi-Fi now controls an admin-level process** through the deck and the trackpad, still with no login. Programs the deck starts inherit administrator rights: Simagic needs it, but Steam or Discord started by the deck (when they are not already running) also run as admin, and games launched by an elevated Steam inherit it. Injected mouse and keyboard input now also reaches elevated windows; the UAC secure desktop is still out of reach.

## How "focus" works and its limits
If the app's process is running, the server looks for its visible window and brings it to the front (restoring it if minimized). Steam and Discord are tray apps and often have no visible window; if none is found, the target is started again, which raises the app.

If the watched process itself has no visible, titled window, the server then looks at the processes it started (children, grandchildren, ...) and focuses the first visible window found there. Example: Simagic's `simdaemon.exe` has no window; the "SimPro Manager" window belongs to `simpro3.exe`, which the daemon starts, so the Simagic tile focuses it. Keys buttons also accept a foreground window owned by such a child. Limits: if only the daemon runs (the window app is closed completely), there is no window to focus and the target is started again. Process trees come from parent PIDs; a recycled parent PID can rarely match an unrelated process, which is why descendants are searched only after the watched process has no window.

## Tests
```
python -m unittest discover app/tests
node app/tests/ui_smoke.js
node app/tests/ui_edit.js
node app/tests/ui_pad.js
node app/tests/ui_status.js
```

The unit tests (325, all pass on Windows) always use dry-run backends, so they never launch apps or send input. On this PC `python3` does not exist; use `python` or `py`. The four `.js` tests need Node and the `playwright` package with Chromium. They run a server on a free port; `ui_edit.js` works on a temp copy. They were updated for the new paths but not run yet, and they spawn `python3`; `ui_smoke.js`, `ui_edit.js` and `ui_pad.js` start the real `server.py`, which on Windows uses the real launcher and input backends.

## File layout
```
start.bat        Windows launcher (runs app\server.py)
docs/            SPEC.md, HANDOVER.md, mockup/ (historical design mockup)
app/
  server.py      server (standard library only)
  buttons.json   port and buttons
  logos/         logo overrides (acevo.png, acevo-left.svg)
  cache/         extracted icons (git-ignored)
  web/           index.html  app.js  trackpad.js  status.js  style.css  manifest.webmanifest   phone page
                 edit.html  edit.js                                    PC-only editor
  tests/         unit tests, ui_smoke.js, ui_edit.js, ui_pad.js, ui_status.js (+ ui_status_server.py)
```
The server serves page files only from `app/web/`; a file outside `web/` or not in the whitelist is a 404.

## Windows verification checklist (partly verified 2026-11-27)
Verified on 2026-11-27 on the owner's PC (two 2560x1440 screens): the server starts with `python app/server.py`, the deck page renders with real icons, Steam shows the green running dot, the Trackpad tab connects, the editor loads and saves, and a keys button moved a Notepad window to the left screen. Ticked items are verified; the rest has not been run.

- [x] `start.bat` asks for administrator rights, then starts the server and prints the PC, Phone and Editor URLs
- [ ] The iPhone can open the Phone URL (firewall)
- [x] AC EVO tile starts the game through Steam without a permission error
- [x] Simagic tile starts simdaemon.exe (server running as administrator)
- [ ] Steam tile starts/raises Steam
- [ ] Discord tile starts/raises Discord (tray fallback)
- [ ] SimHub tile starts SimHub, a second tap focuses/restores it, including when minimized
- [ ] Window = minimized/maximized is honoured for an `.exe` target
- [x] Icons are real logos and not the coloured fallback squares for AC EVO (logo override), SimHub, Simagic, Steam, Discord; check edges for dark halos/transparency
- [x] A keys button (win+shift+left) moves a test window from the main screen to the left screen
- [ ] AC EVO left moves the running game to the left screen (windowed/borderless)
- [ ] Status dots turn green within about 2 seconds of an app starting and disappear after it quits (and after a tap within about a second)
- [ ] Task Manager shows the server at about 0% CPU when idle and "Below normal" priority (Details tab)
- [ ] The Python process CPU stays low while the Trackpad is used
- [ ] The mouse still responds when a game maxes the CPU (if not, start with `--normal-priority`)
- [ ] Editor saves and the phone page shows the change after reopening
- [ ] Add to Home Screen launches full screen with the deck icon
- [ ] Trackpad: the pointer moves with a sensible speed (tunable with `GAIN` in `trackpad.js`)
- [ ] Trackpad: one-finger tap clicks, two-finger tap right-clicks
- [ ] Trackpad: two-finger scroll goes in the right direction at a sensible speed (tunable with `WHEEL_STEP` in `server.py`)
- [ ] Trackpad: hold L and drag a finger selects text or drags a window
- [ ] Keyboard: letters, digits, umlauts and symbols arrive correctly in Notepad
- [ ] Keyboard: Backspace and Enter work, also on an empty field
- [ ] Keyboard: the system keyboard opens and closes with the keyboard icon on the iPhone and on an Android phone
- [ ] Buttons held on the phone are released on the PC when the phone disconnects (lock the phone or switch to the Deck tab while holding L)
- [ ] Input into an elevated (administrator) window only works when the server runs as administrator
