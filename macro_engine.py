"""Emulate Tool: runs a macro's steps (made by ahk_import) through injected functions, so it can be tested without Windows.

Steps: ["tap", key] ["down", key] ["up", key] ["click"] ["rclick"] ["wait", ms] ["auto", "on", ms] ["auto", "off"].
allowed() is asked before every step (the game window in front, the chat closed): when it says no, the macro stops.
The autoclicker of a macro always stops when the macro ends, whatever happened.
"""
import threading


class MacroRunner:
    def __init__(self, key_fn, click_fn, rclick_fn, sleep_fn, allowed_fn):
        self.key_fn, self.click_fn, self.rclick_fn = key_fn, click_fn, rclick_fn
        self.sleep_fn, self.allowed_fn = sleep_fn, allowed_fn
        self._lock = threading.Lock()
        self._busy = set()
        self._stop = threading.Event()

    def running(self, name):
        with self._lock:
            return name in self._busy

    def stop_all(self):
        self._stop.set()

    def run(self, macro):
        """Start the macro on its own thread. False when it is already running or not allowed right now."""
        name = macro.get("name", "")
        if not self.allowed_fn():
            return False
        with self._lock:
            if name in self._busy:
                return False
            self._busy.add(name)
        self._stop.clear()

        def work():
            try:
                self._steps(macro)
            except Exception:
                pass
            finally:
                with self._lock:
                    self._busy.discard(name)
        threading.Thread(target=work, daemon=True).start()
        return True

    def run_sync(self, macro):
        """Run the macro here. Returns "" when it ran to the end, else why it stopped."""
        self._stop.clear()
        try:
            return self._steps(macro)
        except Exception as ex:
            return "%s: %s" % (type(ex).__name__, ex)

    def _steps(self, macro):
        auto_stop = threading.Event()
        auto = None
        try:
            for st in macro.get("steps") or ():
                if self._stop.is_set() or not self.allowed_fn():
                    return "not allowed"
                kind = st[0]
                if kind == "tap":
                    self.key_fn(st[1], False)
                    self.key_fn(st[1], True)
                elif kind == "down":
                    self.key_fn(st[1], False)
                elif kind == "up":
                    self.key_fn(st[1], True)
                elif kind == "click":
                    self.click_fn(False)
                    self.click_fn(True)
                elif kind == "rclick":
                    self.rclick_fn(False)
                    self.rclick_fn(True)
                elif kind == "wait":
                    self.sleep_fn(max(0, float(st[1])) / 1000.0)
                elif kind == "auto" and st[1] == "on":
                    if auto is None or not auto.is_alive():
                        auto_stop.clear()
                        ms = max(2, int(st[2]) if len(st) > 2 else 2)
                        auto = threading.Thread(target=self._autoclick, args=(auto_stop, ms / 1000.0), daemon=True)
                        auto.start()
                elif kind == "auto" and st[1] == "off":
                    auto_stop.set()
                    if auto is not None:
                        auto.join(1.0)
            return ""
        finally:
            auto_stop.set()
            if auto is not None:
                auto.join(1.0)

    def _autoclick(self, stop, every):
        while not stop.is_set() and not self._stop.is_set():
            self.click_fn(False)
            self.click_fn(True)
            self.sleep_fn(every)


# ---- key names <-> Windows virtual keys (US places: what Roblox reads) ----
KEY_VK = {c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}
KEY_VK.update({"-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
               "\\": 0xDC, "`": 0xC0, "space": 0x20, "enter": 0x0D, "tab": 0x09, "shift": 0xA0, "ctrl": 0xA2, "alt": 0xA4,
               "esc": 0x1B, "backspace": 0x08, "capslock": 0x14})
KEY_VK.update({"f%d" % i: 0x6F + i for i in range(1, 13)})
KEY_VK.update({"end": 0x23, "home": 0x24, "insert": 0x2D, "delete": 0x2E, "pageup": 0x21, "pagedown": 0x22})
VK_TRIGGER = {vk: name for name, vk in KEY_VK.items()}
VK_TRIGGER.update({0x10: "shift", 0xA1: "shift", 0x11: "ctrl", 0xA3: "ctrl", 0x12: "alt", 0xA5: "alt"})
MOUSE_KEYS = ("m3", "m4", "m5")
TRIGGERS = set(KEY_VK) | set(MOUSE_KEYS)


def clean_steps(steps):
    """A macro's steps from a config file -> the same list, or None when any step is broken."""
    out = []
    if not isinstance(steps, list) or not steps:
        return None
    for st in steps:
        if not isinstance(st, list) or not st:
            return None
        k = st[0]
        if k in ("tap", "down", "up") and len(st) == 2 and st[1] in KEY_VK:
            out.append([k, st[1]])
        elif k in ("click", "rclick") and len(st) == 1:
            out.append([k])
        elif k == "wait" and len(st) == 2 and isinstance(st[1], (int, float)) and 0 <= st[1] <= 60000:
            out.append(["wait", st[1]])
        elif k == "auto" and len(st) == 3 and st[1] == "on" and isinstance(st[2], int) and 2 <= st[2] <= 1000:
            out.append(["auto", "on", st[2]])
        elif k == "auto" and st[1:] == ["off"]:
            out.append(["auto", "off"])
        else:
            return None
    return out
