import csv
import json
import queue
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import belfy_remote
import numpy as np
import pytest

MODES = {"stop": "idle", "hello": "hello", "wander": "wander"}


class Her(ThreadingHTTPServer):
    """Belfy's side of the wifi. Each command does what route says: "lost", "slow" (lands when let_go is called) or "fine"."""

    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Page)
        self.mode, self.got, self.held, self.route = "idle", [], [], lambda go: "fine"
        self.extra = {}

    def let_go(self):
        while self.held:
            self.held.pop(0).set()


class Page(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        her, url = self.server, urlsplit(self.path)
        body = {"mode": her.mode, "forward_mm": 1, "angled_mm": 1, "battery_v": 0, "rssi": 0, **her.extra}
        if url.path == "/cmd":
            go = parse_qs(url.query)["go"][0]
            way = her.route(go)
            if way == "lost":
                return
            if way == "slow":
                gate = threading.Event()
                her.held.append(gate)
                gate.wait()
            her.got.append(go)
            her.mode = MODES.get(go, "manual")
            body = "ok"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())


class Window:
    """Stands in for tkinter, the mic and the clock, so a test presses belfy_remote.py's own window with no screen and no waiting."""

    def __init__(self, her):
        self.her, self.buttons, self.keys, self.later, self.now = her, {}, {}, [], 0
        self.sound, self.reading, self.sending, self.said, self.tab = queue.Queue(), False, [], [], {}
        widget = SimpleNamespace(pack=lambda **_: None, config=lambda text: self.said.append(text))
        self.tk = SimpleNamespace(Tk=lambda: self, Label=lambda *_, **__: widget, Frame=lambda *_: widget, Button=self.button)
        self.mic = SimpleNamespace(InputStream=lambda **_: self)
        self.threading = SimpleNamespace(Thread=self.thread, Lock=threading.Lock)

    def thread(self, target, **options):
        thread = threading.Thread(target=target, **options)
        if target is not belfy_remote.listen and getattr(target, "__func__", None) is not belfy_remote.Diary.write:
            self.sending.append(thread)
        return thread

    def button(self, _, text, command, **options):
        self.buttons[text], self.tab[text] = command, options.get("takefocus")
        return SimpleNamespace(pack=lambda **_: None)

    def bind(self, event, do):
        self.keys[event] = do

    def after(self, ms, do):
        self.later.append((self.now + ms, do))

    def title(self, *_):
        pass

    def protocol(self, _, do):
        self.close = do

    def destroy(self):
        pass

    def mainloop(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def read(self, count):
        if self.reading:
            self.sound.task_done()
        self.reading = True
        return np.full(count, self.sound.get()), False

    def noise(self):
        self.sound.put(0.01)
        self.sound.put(0.5)
        self.sound.join()

    def down(self, key):
        self.keys["<KeyPress>"](SimpleNamespace(keysym=key))

    def up(self, key):
        self.keys["<KeyRelease>"](SimpleNamespace(keysym=key))

    def tap(self, what):
        if what in self.buttons:
            self.buttons[what]()
        else:
            self.down(what)
            self.up(what)

    def settle(self):
        while len(busy := [t for t in self.sending if t.is_alive()]) > len(self.her.held):
            busy[-1].join(0.01)

    def run(self, seconds=5.0, until=None):
        self.settle()
        for now in range(self.now + 10, self.now + round(seconds * 1000) + 1, 10):
            if until and until():
                return
            self.now = now
            due = [job for job in self.later if job[0] <= now]
            self.later = [job for job in self.later if job not in due]
            for _, do in due:
                do()
            self.settle()
        assert not until or until(), f"never happened. She is in {self.her.mode} after {self.her.got}"


@pytest.fixture
def window(monkeypatch, tmp_path):
    monkeypatch.setattr(belfy_remote, "FLIGHTS", tmp_path / "flights")
    her = Her()
    threading.Thread(target=her.serve_forever, daemon=True).start()
    window = Window(her)
    monkeypatch.setitem(sys.modules, "tkinter", window.tk)
    monkeypatch.setattr(belfy_remote, "threading", window.threading)
    monkeypatch.setitem(sys.modules, "sounddevice", window.mic)
    monkeypatch.setattr(sys, "argv", ["belfy_remote.py", "--ip", f"127.0.0.1:{her.server_address[1]}"])
    belfy_remote.main()
    window.buttons["wander"]()
    window.run(until=lambda: her.mode == "wander")
    yield window
    her.let_go()
    her.shutdown()
    her.server_close()


def stop_in_a_stall(window, press="STOP"):
    window.her.route = lambda go: "lost"
    window.tap(press)
    window.run(0.4)
    assert window.her.mode == "wander"


def link_back(window):
    window.her.route = lambda go: "fine"


@pytest.mark.parametrize("press", ["STOP", "space"])
def test_a_stop_lost_in_a_stall_lands_once_the_link_is_back_then_the_remote_goes_quiet(window, press):
    stop_in_a_stall(window, press)
    link_back(window)
    window.run(until=lambda: window.her.mode == "idle")
    window.run(0.3)
    count = len(window.her.got)
    window.run(0.8)
    assert len(window.her.got) == count


def test_a_loud_noise_in_a_stall_cannot_make_the_remote_forget_a_stop(window, capsys):
    stop_in_a_stall(window)
    window.her.route = lambda go: "lost" if go == "stop" else "fine"
    window.noise()
    window.run(0.4)
    assert "Heard you!" in capsys.readouterr().out
    link_back(window)
    window.run(until=lambda: window.her.mode == "idle")
    window.run(0.5)
    assert window.her.mode == "idle" and "hello" not in window.her.got


@pytest.mark.parametrize("key", ["w", "a", "s", "d"])
def test_a_quick_key_tap_in_a_stall_cannot_make_the_remote_forget_a_stop(window, key):
    stop_in_a_stall(window)
    window.down(key)
    window.run(0.2)
    window.up(key)
    link_back(window)
    window.run(until=lambda: window.her.mode == "idle")


@pytest.mark.parametrize(("press", "button"), [("hello", "hello"), ("r", "wander")])
def test_a_button_pressed_after_an_unanswered_stop_lands_after_it_and_wins(window, press, button):
    stop_in_a_stall(window)
    window.tap(press)
    window.run(0.2)
    link_back(window)
    window.run(until=lambda: "stop" in window.her.got and window.her.mode == button)
    window.run(0.8)
    assert window.her.mode == button and window.her.got.count(button) == 1 + (button == "wander")


def test_stop_drops_a_button_still_waiting_its_turn(window):
    stop_in_a_stall(window)
    window.buttons["wander"]()
    window.buttons["STOP"]()
    link_back(window)
    window.run(until=lambda: window.her.mode == "idle")
    window.run(0.8)
    assert window.her.mode == "idle"


@pytest.mark.parametrize(("press", "button"), [("h", "hello"), ("wander", "wander")])
def test_an_old_slow_stop_cannot_cancel_a_newer_button(window, press, button):
    ways = iter(["slow", "slow", "fine"])
    window.her.route = lambda go: next(ways, "fine")
    window.buttons["STOP"]()
    window.run(until=lambda: window.her.mode == "idle")
    window.tap(press)
    window.run(0.2)
    window.her.let_go()
    window.run(until=lambda: window.her.mode == button)
    window.run(0.5)
    assert window.her.mode == button


def test_a_slow_wander_that_lands_after_stop_was_answered_is_stopped_again(window):
    window.her.route = lambda go: "slow" if go == "wander" else "fine"
    window.buttons["wander"]()
    window.buttons["STOP"]()
    window.run(until=lambda: window.her.mode == "idle")
    window.her.let_go()
    window.run(until=lambda: window.her.got.count("wander") == 2)
    window.run(until=lambda: window.her.mode == "idle")


def test_an_answered_stop_does_not_count_if_an_older_wander_may_have_landed_after_it():
    belfy = belfy_remote.Belfy("her")
    belfy.deliver = lambda number, cmd: None
    belfy.press("wander")
    belfy.press("stop")
    belfy.landed(1, True)
    belfy.landed(2, True)
    assert belfy.stopping
    belfy.tick()
    belfy.landed(3, True)
    assert not belfy.stopping


def test_after_an_answered_stop_her_own_web_page_can_drive_her(window):
    window.buttons["STOP"]()
    window.run(until=lambda: window.her.mode == "idle")
    window.run(0.3)
    urllib.request.urlopen(f"http://127.0.0.1:{window.her.server_address[1]}/cmd?go=wander", timeout=60).read()
    window.run(0.8)
    assert window.her.mode == "wander"


def test_a_move_pressed_after_an_unanswered_stop_waits_until_she_has_stopped(window):
    window.her.route = lambda go: "lost" if go == "stop" else "fine"
    window.buttons["STOP"]()
    window.down("w")
    count = len(window.her.got)
    window.run(0.5)
    assert window.her.got[count:] == []
    link_back(window)
    window.run(until=lambda: window.her.mode == "manual")
    assert window.her.got[count:] == ["stop", "forward"]


@pytest.mark.parametrize("press", ["STOP", "space"])
@pytest.mark.parametrize(("key", "mode"), [("w", "manual"), ("r", "wander")])
def test_a_key_still_down_after_stop_cannot_drive_her_until_it_is_pressed_fresh(window, press, key, mode):
    window.down(key)
    window.run(until=lambda: window.her.mode == mode)
    count = len(window.her.got)
    window.tap(press)
    for _ in range(20):
        window.down(key)
        window.run(0.05)
    assert set(window.her.got[count:]) == {"stop"}
    window.up(key)
    window.down(key)
    window.run(until=lambda: window.her.mode == mode)


def test_space_still_stops_her_if_its_last_let_go_was_never_seen(window):
    window.down("space")
    window.run(until=lambda: window.her.mode == "idle")
    window.tap("r")
    window.run(until=lambda: window.her.mode == "wander")
    window.down("space")
    window.run(until=lambda: window.her.mode == "idle")


def test_the_tab_key_skips_every_button_so_space_cannot_press_wander_after_stop(window):
    assert window.tab == {"hello": 0, "wander": 0, "STOP": 0}


def test_losing_the_window_lets_go_of_a_key_until_it_is_pressed_fresh(window):
    window.down("w")
    window.run(until=lambda: window.her.mode == "manual")
    count = len(window.her.got)
    window.keys["<FocusOut>"](None)
    for _ in range(10):
        window.down("w")
        window.run(0.05)
    assert window.her.got[count:] == []
    window.up("w")
    window.down("w")
    window.run(until=lambda: window.her.got[count:] == ["forward"])


@pytest.mark.parametrize(("extra", "last"), [({}, "battery: 0 V   Wi-Fi: 0 dBm"), ({"why": ""}, "battery: 0 V   Wi-Fi: 0 dBm"),
                                             ({"why": "the battery is flat", "version": "1"}, "she stopped: the battery is flat")])
def test_the_window_says_why_she_stopped_when_her_board_tells(window, extra, last):
    window.her.extra = extra
    window.run(1.5)
    assert [text for text in window.said if text.startswith("mode")][-1].splitlines()[-1] == last


def saved(window):
    window.close()
    files = list(belfy_remote.FLIGHTS.glob("*.csv"))
    assert len(files) == 1
    with files[0].open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_every_answer_and_press_is_saved_as_it_happens(window):
    window.her.extra = {"forward_mm": 812, "battery_v": 3.9, "power_left": 0.6, "why": "told, to stop"}
    window.run(1.5)
    window.noise()
    window.tap("w")
    window.tap("STOP")
    rows = saved(window)
    assert [row["event"] for row in rows if row["event"] != "numbers"] == ["wander", "heard you", "forward", "stop"]
    numbers = [row for row in rows if row["event"] == "numbers"][-1]
    assert [numbers[k] for k in ("mode", "forward_mm", "battery_v", "power_left", "why")] == ["wander", "812", "3.9", "0.6", "told, to stop"]
    assert all(row["time"] for row in rows)


def test_a_held_key_is_saved_once(window):
    for _ in range(10):
        window.down("w")
        window.run(0.05)
    assert [row["event"] for row in saved(window)].count("forward") == 1


def test_lost_wifi_is_saved_too(window, monkeypatch):
    monkeypatch.setattr(belfy_remote.Belfy, "status", lambda self: None)
    window.run(1.0)
    assert saved(window)[-1]["event"] == "no answer"


def test_a_stuck_disk_cannot_hold_up_stop_or_a_released_key(window, monkeypatch):
    stuck, waiting, let_go = threading.Event(), threading.Event(), []

    def hang(*_):
        waiting.set()
        try:
            assert stuck.wait(timeout=60)
        finally:
            let_go.append(1)

    monkeypatch.setattr(belfy_remote.Diary, "save", hang)
    window.down("w")
    window.run(until=lambda: window.her.mode == "manual")
    assert waiting.wait(timeout=60)
    window.up("w")
    count = len(window.her.got)
    window.run(0.5)
    assert window.her.got[count:] == []
    window.tap("space")
    window.run(until=lambda: window.her.mode == "idle")
    assert let_go == []
    stuck.set()


def test_a_file_open_in_excel_loses_nothing_and_is_told_once(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(belfy_remote, "FLIGHTS", tmp_path)
    monkeypatch.setattr(belfy_remote, "TRY_AGAIN_S", 0.01)
    real, tries = belfy_remote.Diary.save, []

    def locked(self, row):
        tries.append(row)
        if 1 < len(tries) < 5:
            raise PermissionError("open in Excel")
        real(self, row)

    monkeypatch.setattr(belfy_remote.Diary, "save", locked)
    diary = belfy_remote.Diary()
    for event in ("wander", "stop", "hello"):
        diary.add(event)
    diary.close(10)
    with next(tmp_path.glob("*.csv")).open(encoding="utf-8", newline="") as f:
        assert [row["event"] for row in csv.DictReader(f)] == ["wander", "stop", "hello"]
    assert capsys.readouterr().out.count("Can't save") == 1


def test_two_starts_in_the_same_second_keep_both_files(monkeypatch, tmp_path):
    monkeypatch.setattr(belfy_remote, "FLIGHTS", tmp_path)
    monkeypatch.setattr(belfy_remote.time, "strftime", lambda _: "2027-01-01_10-00-00")
    for _ in range(2):
        diary = belfy_remote.Diary()
        diary.add("stop")
        diary.close(10)
    files = list(tmp_path.glob("*.csv"))
    assert len(files) == 2 and all(len(f.read_text().splitlines()) == 2 for f in files)


@pytest.mark.parametrize("opens", [False, True])
def test_a_mic_that_wont_open_or_dies_is_not_called_on(monkeypatch, opens):
    class Broken(Exception):
        pass

    class Mic:
        def __init__(self, **_):
            if not opens:
                raise Broken("no input device")

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, _):
            raise Broken("unplugged")

    monkeypatch.setitem(sys.modules, "sounddevice", SimpleNamespace(InputStream=Mic, PortAudioError=Broken))
    said = []
    belfy_remote.listen(None, SimpleNamespace(config=lambda text: said.append(text)), None)
    assert [text.split(":")[0] for text in said] == ["Mic on"] * opens + ["Mic off"]


class Shuffled(belfy_remote.Belfy):
    """Her real sender on a made-up clock and a link that delays every message by itself and loses some stops and answers."""

    def __init__(self, rng):
        super().__init__("her")
        self.rng, self.now, self.coming, self.heard = rng, 0, [], []

    def deliver(self, number, cmd):
        there, back = (int(ms) for ms in self.rng.integers(20, 500, 2))
        lost, unanswered = cmd["go"] == "stop" and self.rng.random() < 0.3, self.rng.random() < 0.1
        if not lost:
            self.coming.append((self.now + there, lambda: self.heard.append(cmd["go"])))
        answered = not (lost or unanswered)
        self.coming.append((self.now + (there + back if answered else 1000), lambda: self.landed(number, answered)))

    def run(self, ms, held=()):
        for now in range(self.now + 10, self.now + ms + 1, 10):
            self.now = now
            due = [job for job in self.coming if job[0] <= self.now]
            self.coming = [job for job in self.coming if job not in due]
            for _, do in due:
                do()
            if self.now % 150 == 0:
                self.tick(held)


@pytest.mark.parametrize("last", ["stop", "hello", "wander"])
def test_in_any_order_her_wifi_delivers_johns_last_press_lands_last_and_then_it_goes_quiet(last):
    for seed in range(100):
        rng = np.random.default_rng(seed)
        belfy = Shuffled(rng)
        for step in rng.choice(["stop", "hello", "wander", "noise", "tap"], rng.integers(1, 6)):
            if step == "tap":
                belfy.run(200, {"w"})
            elif step != "noise":
                belfy.press(str(step))
            elif not belfy.stopping:
                belfy.send(go="hello")
            belfy.run(int(rng.integers(1, 60)) * 10)
        belfy.press(last)
        belfy.run(15_000)
        assert belfy.heard[-1] == last and not belfy.stopping and not belfy.flying, (seed, belfy.heard)
