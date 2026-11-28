import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


class FakePlatform:
    def __init__(self, running=False, focus_result=True, launch_error=None,
                 running_error=None, focus_error=None, foreground_results=(True,),
                 foreground_error=None):
        self.running = running
        self.focus_result = focus_result
        self.launch_error = launch_error
        self.running_error = running_error
        self.focus_error = focus_error
        self.foreground_results = list(foreground_results)
        self.foreground_error = foreground_error
        self.calls = []

    def is_running(self, process):
        self.calls.append(("is_running", process))
        if self.running_error is not None:
            raise self.running_error
        return self.running

    def focus(self, process):
        self.calls.append(("focus", process))
        if self.focus_error is not None:
            raise self.focus_error
        return self.focus_result

    def foreground_is(self, process):
        self.calls.append(("foreground_is", process))
        if self.foreground_error is not None:
            raise self.foreground_error
        if len(self.foreground_results) > 1:
            return self.foreground_results.pop(0)
        return self.foreground_results[0] if self.foreground_results else False

    def launch(self, target, window):
        self.calls.append(("launch", target, window))
        if self.launch_error is not None:
            raise self.launch_error


def make_button(**extra):
    item = {"id": "app", "name": "App", "target": "C:\\app.exe", "process": "app.exe",
            "window": "normal", "ifRunning": "focus"}
    item.update(extra)
    return item


LAUNCHED = {"ok": True, "action": "launched", "message": "Launched App"}
FOCUSED = {"ok": True, "action": "focused", "message": "Focused App"}
SKIPPED = {"ok": True, "action": "skipped", "message": "App is already running"}


class PressButtonTest(unittest.TestCase):
    def test_not_running_launches(self):
        for mode in server.IF_RUNNING:
            platform = FakePlatform(running=False)
            result = server.press_button(make_button(ifRunning=mode, window="maximized"), platform)
            self.assertEqual(result, LAUNCHED, mode)
            self.assertEqual(platform.calls, [("is_running", "app.exe"),
                                              ("launch", "C:\\app.exe", "maximized")], mode)

    def test_running_focus_succeeds(self):
        platform = FakePlatform(running=True, focus_result=True)
        result = server.press_button(make_button(ifRunning="focus"), platform)
        self.assertEqual(result, FOCUSED)
        self.assertEqual(platform.calls, [("is_running", "app.exe"), ("focus", "app.exe")])

    def test_running_focus_fails_falls_back_to_launch(self):
        platform = FakePlatform(running=True, focus_result=False)
        result = server.press_button(make_button(ifRunning="focus", window="minimized"), platform)
        self.assertEqual(result, LAUNCHED)
        self.assertEqual(platform.calls, [("is_running", "app.exe"), ("focus", "app.exe"),
                                          ("launch", "C:\\app.exe", "minimized")])

    def test_running_new_launches_without_focus(self):
        for focus_result in (True, False):
            platform = FakePlatform(running=True, focus_result=focus_result)
            result = server.press_button(make_button(ifRunning="new"), platform)
            self.assertEqual(result, LAUNCHED)
            self.assertEqual(platform.calls, [("is_running", "app.exe"),
                                              ("launch", "C:\\app.exe", "normal")])

    def test_running_nothing_skips(self):
        for focus_result in (True, False):
            platform = FakePlatform(running=True, focus_result=focus_result)
            result = server.press_button(make_button(ifRunning="nothing"), platform)
            self.assertEqual(result, SKIPPED)
            self.assertEqual(platform.calls, [("is_running", "app.exe")])

    def test_empty_target_is_error(self):
        for target in ("", None):
            platform = FakePlatform(running=True)
            result = server.press_button(make_button(target=target), platform)
            self.assertEqual(result, {"ok": False, "action": "error",
                                      "message": "App is not configured"})
            self.assertEqual(platform.calls, [])

    def test_empty_process_launches_regardless_of_running(self):
        for mode in server.IF_RUNNING:
            platform = FakePlatform(running=True)
            result = server.press_button(make_button(process="", ifRunning=mode), platform)
            self.assertEqual(result, LAUNCHED, mode)
            self.assertNotIn(("focus", ""), platform.calls)
            self.assertEqual(platform.calls[-1], ("launch", "C:\\app.exe", "normal"), mode)

    def test_launch_oserror_is_error_result(self):
        platform = FakePlatform(launch_error=OSError("file not found"))
        result = server.press_button(make_button(), platform)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not start App: file not found"})

    def test_launch_oserror_on_focus_fallback(self):
        platform = FakePlatform(running=True, focus_result=False,
                                launch_error=FileNotFoundError("gone"))
        result = server.press_button(make_button(ifRunning="focus"), platform)
        self.assertFalse(result["ok"])
        self.assertEqual(result["action"], "error")
        self.assertEqual(result["message"], "Could not start App: gone")

    def test_is_running_oserror_is_error_result(self):
        platform = FakePlatform(running_error=OSError("tasklist missing"))
        result = server.press_button(make_button(), platform)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not check App: tasklist missing"})
        self.assertEqual(platform.calls, [("is_running", "app.exe")])

    def test_focus_oserror_is_error_result(self):
        platform = FakePlatform(running=True, focus_error=OSError("access denied"))
        result = server.press_button(make_button(ifRunning="focus"), platform)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not check App: access denied"})
        self.assertEqual(platform.calls, [("is_running", "app.exe"), ("focus", "app.exe")])

    def test_uri_target_passed_through(self):
        platform = FakePlatform()
        server.press_button(make_button(target="steam://open/main", process="steam.exe"), platform)
        self.assertEqual(platform.calls[-1], ("launch", "steam://open/main", "normal"))


class FailingCombo(server.DryRunInput):
    def combo(self, vks):
        raise OSError("blocked")


def make_keys_button(**extra):
    item = make_button(action="keys", keys="win+shift+left", target="", process="Game.exe")
    item.update(extra)
    return item


class PressKeysTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(server, "FOREGROUND_POLL_INTERVAL", 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_not_running_is_skipped_without_input(self):
        platform = FakePlatform(running=False)
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertEqual(result, {"ok": True, "action": "skipped",
                                  "message": "Game.exe is not running"})
        self.assertEqual(platform.calls, [("is_running", "Game.exe")])
        self.assertEqual(backend.events, [])

    def test_running_focuses_and_sends_combo(self):
        platform = FakePlatform(running=True, focus_result=True, foreground_results=(True,))
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertEqual(result, {"ok": True, "action": "keys",
                                  "message": "Sent Win+Shift+Left to Game.exe"})
        self.assertEqual(platform.calls, [("is_running", "Game.exe"), ("focus", "Game.exe"),
                                          ("foreground_is", "Game.exe")])
        self.assertEqual(backend.events, [("combo", [0x5B, 0x10, 0x25])])

    def test_foreground_polled_until_true(self):
        platform = FakePlatform(running=True, foreground_results=(False, False, True))
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertTrue(result["ok"])
        self.assertEqual(platform.calls.count(("foreground_is", "Game.exe")), 3)
        self.assertEqual(len(backend.events), 1)

    def test_focus_false_is_error_without_input(self):
        platform = FakePlatform(running=True, focus_result=False)
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "No window found for Game.exe"})
        self.assertEqual(backend.events, [])

    def test_foreground_never_true_is_error_without_input(self):
        platform = FakePlatform(running=True, foreground_results=(False,))
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not bring Game.exe to the front"})
        self.assertEqual(platform.calls.count(("foreground_is", "Game.exe")),
                         server.FOREGROUND_POLLS)
        self.assertEqual(backend.events, [])

    def test_is_running_oserror_is_error(self):
        platform = FakePlatform(running_error=OSError("tasklist missing"))
        backend = server.DryRunInput()
        result = server.press_button(make_keys_button(), platform, backend)
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not send keys to App: tasklist missing"})
        self.assertEqual(backend.events, [])

    def test_focus_and_foreground_oserror_are_errors(self):
        for kwargs in ({"focus_error": OSError("denied")},
                       {"foreground_error": OSError("denied")}):
            platform = FakePlatform(running=True, **kwargs)
            backend = server.DryRunInput()
            result = server.press_button(make_keys_button(), platform, backend)
            self.assertEqual(result, {"ok": False, "action": "error",
                                      "message": "Could not send keys to App: denied"})
            self.assertEqual(backend.events, [])

    def test_combo_oserror_is_error(self):
        platform = FakePlatform(running=True)
        result = server.press_button(make_keys_button(), platform, FailingCombo())
        self.assertEqual(result, {"ok": False, "action": "error",
                                  "message": "Could not send keys to App: blocked"})

    def test_corrupt_keys_is_error_without_input(self):
        for keys in ("", "win+", None, 5):
            platform = FakePlatform(running=True)
            backend = server.DryRunInput()
            result = server.press_button(make_keys_button(keys=keys), platform, backend)
            self.assertEqual(result, {"ok": False, "action": "error",
                                      "message": "App: keys must be like win+shift+left"})
            self.assertEqual(backend.events, [])

    def test_launch_buttons_unaffected_by_input_backend(self):
        platform = FakePlatform(running=False)
        backend = server.DryRunInput()
        result = server.press_button(make_button(), platform, backend)
        self.assertEqual(result, LAUNCHED)
        self.assertEqual(platform.calls, [("is_running", "app.exe"),
                                          ("launch", "C:\\app.exe", "normal")])
        self.assertEqual(backend.events, [])
        platform = FakePlatform(running=True)
        self.assertEqual(server.press_button(make_button(action="launch"), platform, backend),
                         FOCUSED)
        self.assertEqual(backend.events, [])


class HelpersTest(unittest.TestCase):
    def test_parse_keys_normalises(self):
        self.assertEqual(server.parse_keys("Win + Shift + Left"),
                         ("win+shift+left", [0x5B, 0x10, 0x25]))
        self.assertEqual(server.parse_keys("Ctrl + Alt + F1"), ("ctrl+alt+f1", [0x11, 0x12, 0x70]))
        self.assertEqual(server.parse_keys(" shift+alt+a "), ("shift+alt+a", [0x10, 0x12, 0x41]))

    def test_parse_keys_single_keys(self):
        for token, vk in (("left", 0x25), ("up", 0x26), ("right", 0x27), ("down", 0x28),
                          ("enter", 0x0D), ("tab", 0x09), ("esc", 0x1B), ("space", 0x20),
                          ("a", 0x41), ("z", 0x5A), ("0", 0x30), ("9", 0x39),
                          ("f1", 0x70), ("f12", 0x7B)):
            self.assertEqual(server.parse_keys(token.upper()), (token, [vk]), token)

    def test_parse_keys_modifiers(self):
        self.assertEqual(server.parse_keys("ctrl+shift+alt+win+x")[1],
                         [0x11, 0x10, 0x12, 0x5B, 0x58])

    def test_parse_keys_invalid(self):
        for combo in ("", "   ", "+", "win+", "+a", "win+shift", "left+win", "win+win+left",
                      "win+foo", "a+b", "f13", "ctrl++a", None, 5):
            with self.assertRaises(server.ValidationError, msg=repr(combo)) as ctx:
                server.parse_keys(combo)
            self.assertEqual(str(ctx.exception), "keys must be like win+shift+left")

    def test_pretty_keys(self):
        self.assertEqual(server.pretty_keys("win+shift+left"), "Win+Shift+Left")
        self.assertEqual(server.pretty_keys("ctrl+alt+f1"), "Ctrl+Alt+F1")
        self.assertEqual(server.pretty_keys("ctrl+a"), "Ctrl+A")
        self.assertEqual(server.pretty_keys("5"), "5")
        self.assertEqual(server.pretty_keys("esc"), "Esc")

    def test_is_uri(self):
        self.assertTrue(server.is_uri("steam://open/main"))
        self.assertTrue(server.is_uri("discord://"))
        self.assertFalse(server.is_uri("C:\\x\\a.exe"))
        self.assertFalse(server.is_uri("/a/b"))
        self.assertFalse(server.is_uri(""))

    def test_show_command(self):
        self.assertEqual(server.show_command("normal"), 1)
        self.assertEqual(server.show_command("minimized"), 2)
        self.assertEqual(server.show_command("maximized"), 3)


class PlatformTest(unittest.TestCase):
    def test_dry_run_platform(self):
        platform = server.DryRunPlatform()
        self.assertFalse(platform.is_running("anything.exe"))
        self.assertFalse(platform.focus("anything.exe"))
        self.assertFalse(platform.foreground_is("anything.exe"))
        self.assertEqual(platform.launched, [])
        self.assertIsNone(platform.launch("a.exe", "maximized"))
        self.assertIsNone(platform.launch("steam://x", "normal"))
        self.assertEqual(platform.launched, [("a.exe", "maximized"), ("steam://x", "normal")])

    def test_default_platform_on_this_system(self):
        if sys.platform == "win32":
            self.assertIsInstance(server.default_platform(), server.WindowsPlatform)
        else:
            self.assertIsInstance(server.default_platform(), server.DryRunPlatform)

    def test_windows_platform_importable(self):
        self.assertTrue(hasattr(server.WindowsPlatform(), "launch"))


class PressHttpTest(unittest.TestCase):
    def start(self, platform, buttons):
        base_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, base_dir, True)
        with open(os.path.join(base_dir, "buttons.json"), "w", encoding="utf-8") as f:
            json.dump({"port": 8765, "buttons": buttons}, f)
        httpd = server.create_server(base_dir, platform=platform,
                                     process_source=server.DryRunProcessSource(),
                                     input_backend=server.DryRunInput(),
                                     extractor=server.NullExtractor())
        thread = threading.Thread(target=httpd.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(self.stop, httpd, thread)
        self.port = httpd.server_address[1]
        return httpd

    @staticmethod
    def stop(httpd, thread):
        httpd.shutdown()
        httpd.server_close()
        thread.join(5)

    def post(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("POST", path)
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read().decode("utf-8"))
        finally:
            conn.close()

    def test_platform_attribute(self):
        platform = FakePlatform()
        self.assertIs(self.start(platform, [make_button()]).platform, platform)

    def test_launched(self):
        platform = FakePlatform(running=False)
        self.start(platform, [make_button()])
        self.assertEqual(self.post("/Stream_Deck/api/press/app"), (200, LAUNCHED))
        self.assertEqual(platform.calls[-1], ("launch", "C:\\app.exe", "normal"))

    def test_focused(self):
        platform = FakePlatform(running=True, focus_result=True)
        self.start(platform, [make_button()])
        self.assertEqual(self.post("/Stream_Deck/api/press/app"), (200, FOCUSED))

    def test_skipped(self):
        platform = FakePlatform(running=True)
        self.start(platform, [make_button(ifRunning="nothing")])
        self.assertEqual(self.post("/Stream_Deck/api/press/app"), (200, SKIPPED))

    def test_error_results_are_http_200(self):
        platform = FakePlatform(launch_error=OSError("boom"))
        self.start(platform, [make_button(), make_button(id="empty", target="")])
        self.assertEqual(self.post("/Stream_Deck/api/press/app"), (200, {
            "ok": False, "action": "error", "message": "Could not start App: boom"}))
        self.assertEqual(self.post("/Stream_Deck/api/press/empty"), (200, {
            "ok": False, "action": "error", "message": "App is not configured"}))

    def test_running_check_oserror_is_http_200(self):
        platform = FakePlatform(running_error=OSError("boom"))
        self.start(platform, [make_button()])
        self.assertEqual(self.post("/Stream_Deck/api/press/app"), (200, {
            "ok": False, "action": "error", "message": "Could not check App: boom"}))

    def test_unknown_id_is_404(self):
        platform = FakePlatform()
        self.start(platform, [make_button()])
        self.assertEqual(self.post("/Stream_Deck/api/press/nope"), (404, {
            "ok": False, "action": "error", "message": "unknown button"}))
        self.assertEqual(platform.calls, [])


if __name__ == "__main__":
    unittest.main()
