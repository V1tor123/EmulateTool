import threading
import time

import macro_engine as M


class Rec:
    def __init__(self, allowed=True):
        self.calls, self.allowed, self.lock = [], allowed, threading.Lock()

    def key(self, name, up=False):
        with self.lock:
            self.calls.append(("up" if up else "down", name))

    def click(self, up=False):
        with self.lock:
            self.calls.append(("cup" if up else "cdown",))

    def rclick(self, up=False):
        with self.lock:
            self.calls.append(("rup" if up else "rdown",))

    def sleep(self, sec):
        with self.lock:
            self.calls.append(("sleep", round(sec, 4)))
        time.sleep(sec)

    def ok(self):
        return self.allowed if not callable(self.allowed) else self.allowed()


def runner(r):
    return M.MacroRunner(r.key, r.click, r.rclick, r.sleep, r.ok)


def test_steps_in_order():
    r = Rec()
    out = runner(r).run_sync({"name": "a", "steps": [["tap", "3"], ["down", "4"], ["up", "4"], ["click"], ["rclick"]]})
    assert out == ""
    seq = [c for c in r.calls if c[0] != "sleep"]
    assert seq == [("down", "3"), ("up", "3"), ("down", "4"), ("up", "4"), ("cdown",), ("cup",), ("rdown",), ("rup",)]


def test_wait_uses_sleep_ms():
    r = Rec()
    runner(r).run_sync({"name": "a", "steps": [["wait", 242]]})
    assert ("sleep", 0.242) in r.calls


def test_autoclick_clicks_until_off():
    r = Rec()
    runner(r).run_sync({"name": "a", "steps": [["auto", "on", 2], ["wait", 40], ["auto", "off"], ["tap", "1"]]})
    i_tap = r.calls.index(("down", "1"))
    clicks_before = sum(1 for c in r.calls[:i_tap] if c == ("cdown",))
    assert clicks_before >= 2
    assert ("cdown",) not in r.calls[i_tap:]


def test_autoclick_stops_on_error():
    r = Rec()

    def boom(name, up=False):
        raise RuntimeError("no keyboard")
    mr = M.MacroRunner(boom, r.click, r.rclick, r.sleep, r.ok)
    out = mr.run_sync({"name": "a", "steps": [["auto", "on", 2], ["wait", 10], ["tap", "1"]]})
    assert "no keyboard" in out
    n = sum(1 for c in r.calls if c == ("cdown",))
    time.sleep(0.05)
    assert sum(1 for c in r.calls if c == ("cdown",)) == n          # nothing clicks after the end


def test_stops_when_not_allowed():
    state = {"n": 0}

    def allowed():
        state["n"] += 1
        return state["n"] <= 2                                          # the chat opens after the first step
    r = Rec(allowed)
    out = runner(r).run_sync({"name": "a", "steps": [["tap", "1"], ["tap", "2"], ["tap", "3"]]})
    assert out == "not allowed"
    assert ("down", "1") in r.calls and ("down", "3") not in r.calls


def test_retrigger_ignored():
    r = Rec()
    mr = runner(r)
    macro = {"name": "a", "steps": [["wait", 80], ["tap", "1"]]}
    assert mr.run(macro) is True
    assert mr.running("a")
    assert mr.run(macro) is False
    for _ in range(100):
        if not mr.running("a"):
            break
        time.sleep(0.01)
    assert not mr.running("a")
    assert sum(1 for c in r.calls if c == ("down", "1")) == 1


def test_run_refused_when_not_allowed():
    r = Rec(False)
    assert runner(r).run({"name": "a", "steps": [["tap", "1"]]}) is False
    assert r.calls == []
