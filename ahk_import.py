"""Emulate Tool: turn an AutoHotkey combo script into Emulate Tool macros.

Only the commands combo scripts use are understood (Send / SendInput, {key down} / {key up}, Click, Sleep / HyperSleep, the
autoclick toggle of SetTimer). Everything else inside a hotkey is reported as a warning with its line number - never dropped
silently. Helper functions (precise sleeps, the autoclick timer) and directives are understood and left out: the macro engine
does that itself.
"""
import os
import re

SPECIAL = {"space": "space", "enter": "enter", "return": "enter", "tab": "tab", "shift": "shift", "lshift": "shift",
           "ctrl": "ctrl", "control": "ctrl", "lctrl": "ctrl", "esc": "esc", "escape": "esc", "backspace": "backspace",
           "bs": "backspace", "alt": "alt"}
SPECIAL.update({"f%d" % i: "f%d" % i for i in range(1, 13)})
PLAIN = set("abcdefghijklmnopqrstuvwxyz0123456789-=[];',./\\`")
CLICK_KEYS = {"lbutton": "click", "click": "click", "rbutton": "rclick"}
MOUSE_TRIGGERS = {"xbutton1": "m4", "xbutton2": "m5", "mbutton": "m3", "pgdn": "pagedown", "pgup": "pageup", "ins": "insert",
                  "del": "delete"}
IGNORED_TRIGGERS = {"lbutton", "rbutton"}
IGNORED_LINE = re.compile(r"^(#|setbatchlines\b|setkeydelay\b|setmousedelay\b|sendmode\b|global\b|settitlematchmode\b|"
                          r"setworkingdir\b|setcapslockstate\b|process\s*,?\s*priority|coordmode\b|;)", re.I)
HOTKEY = re.compile(r"^([~*$!^+#<>]*)([A-Za-z0-9]+|[^\s:A-Za-z0-9])::(.*)$")
FUNC_DEF = re.compile(r"^[A-Za-z_]\w*\s*\([^)]*\)\s*(\{.*)?$")
SETTIMER = re.compile(r"^settimer\s*,?\s*(\w+)\s*,\s*(\d+)", re.I)
SLEEP = re.compile(r"^(?:hyper)?sleep\s*(?:,\s*|\(\s*|\s+)(\d+(?:\.\d+)?)\s*\)?\s*$", re.I)
SEND = re.compile(r"^send(?:input|event|play|raw)?\b\s*,?\s*(.*)$", re.I)
CLICK = re.compile(r"^(?:mouse)?click\b\s*,?\s*(.*)$", re.I)
ASSIGN = re.compile(r"^(\w+)\s*:=\s*(true|false|1|0)\s*$", re.I)


def _trigger(key):
    k = key.lower()
    if k in IGNORED_TRIGGERS:
        return None
    return MOUSE_TRIGGERS.get(k, k)


def _send_steps(arg):
    """The keys of a Send argument -> steps, or None when a key isn't known."""
    out, i = [], 0
    while i < len(arg):
        ch = arg[i]
        if ch == "{":
            j = arg.find("}", i + 1)
            if j < 0:
                return None
            parts = arg[i + 1:j].split()
            i = j + 1
            name = parts[0].lower() if parts else ""
            mod = parts[1].lower() if len(parts) > 1 else ""
            if name in CLICK_KEYS and not mod:
                out.append([CLICK_KEYS[name]])
                continue
            key = SPECIAL.get(name) or (name if len(name) == 1 and name in PLAIN else None)
            if key is None or mod not in ("", "down", "up"):
                return None
            out.append(["down" if mod == "down" else "up" if mod == "up" else "tap", key])
            continue
        i += 1
        if ch.isspace():
            continue
        if ch.lower() in PLAIN:
            out.append(["tap", ch.lower()])
        else:
            return None
    return out


def _collapse(steps):
    """{3 down}{3 up} next to each other = one tap of 3."""
    out = []
    for s in steps:
        if s[0] == "up" and out and out[-1] == ["down", s[1]]:
            out[-1] = ["tap", s[1]]
        else:
            out.append(s)
    return out


def _autoclick_timer(lines):
    """(toggle variable, interval ms) of a 'SetTimer f, N' whose function clicks while a variable is on; else (None, None)."""
    timers = {}
    for ln in lines:
        m = SETTIMER.match(ln.strip())
        if m:
            timers[m.group(1).lower()] = int(m.group(2))
    for name, ms in timers.items():
        for i, ln in enumerate(lines):
            if re.match(r"^%s\s*\(" % re.escape(name), ln.strip(), re.I):
                body = " ".join(x.strip() for x in lines[i:i + 8])
                v = re.search(r"if\s*\(?\s*(\w+)\s*\)?", body, re.I)
                if v and re.search(r"\b(mouse)?click\b", body, re.I):
                    return v.group(1).lower(), max(2, ms)
    return None, None


def _skip_block(lines, k):
    """k = a line that opens a block (a function definition): the index right after its closing brace."""
    n = len(lines)
    depth = lines[k].count("{") - lines[k].count("}")
    if depth <= 0 and k + 1 < n and lines[k + 1].strip().startswith("{"):
        k += 1
        depth = lines[k].count("{") - lines[k].count("}")
    while depth > 0 and k + 1 < n:
        k += 1
        depth += lines[k].count("{") - lines[k].count("}")
    return k + 1


def parse_ahk(text, source=""):
    """AutoHotkey script text -> (macros, warnings). A macro: {"name", "trigger", "pass", "on", "steps", "source"}."""
    lines = str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    toggle, auto_ms = _autoclick_timer(lines)
    stem = os.path.splitext(os.path.basename(source))[0] if source else "macro"
    macros, warns = [], []
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i].strip()
        if not ln or IGNORED_LINE.match(ln) or SETTIMER.match(ln) or ln in ("{", "}"):
            i += 1
            continue
        hk = HOTKEY.match(ln)
        if hk:
            prefix, trig, rest = hk.group(1), _trigger(hk.group(2)), hk.group(3).strip()
            if rest:                                                  # a one-line hotkey (Suspend on / off ...)
                if trig and not re.match(r"^suspend\b", rest, re.I):
                    steps, bad = _commands([(i + 1, rest)], toggle, auto_ms)
                    warns += bad
                    if steps:
                        macros.append(_macro(stem, trig, prefix, steps, source))
                i += 1
                continue
            body, k, depth = [], i + 1, 0
            while k < n:
                t = lines[k].strip()
                if HOTKEY.match(t) and depth <= 0:
                    k -= 1
                    break
                depth += t.count("{") - t.count("}")
                if re.match(r"^return\b", t, re.I):
                    while depth > 0 and k + 1 < n and lines[k + 1].strip() == "}":
                        k += 1
                        depth -= 1
                    break
                if t not in ("{", "}"):
                    body.append((k + 1, t))
                k += 1
            steps, bad = _commands(body, toggle, auto_ms)
            warns += bad
            if trig and steps:
                macros.append(_macro(stem, trig, prefix, steps, source))
            i = k + 1
            continue
        if FUNC_DEF.match(ln):
            i = _skip_block(lines, i)
            continue
        warns.append("line %d: %s" % (i + 1, ln))
        i += 1
    return macros, warns


def _macro(stem, trig, prefix, steps, source):
    return {"name": "%s %s" % (stem, trig.upper()), "trigger": trig, "pass": "~" in prefix, "on": True,
            "steps": _collapse(steps), "source": os.path.basename(source) if source else ""}


def _commands(body, toggle, auto_ms):
    steps, warns = [], []
    for no, t in body:
        if not t or IGNORED_LINE.match(t):
            continue
        m = SLEEP.match(t)
        if m:
            steps.append(["wait", int(round(float(m.group(1))))])
            continue
        m = SEND.match(t)
        if m:
            s = _send_steps(m.group(1).strip())
            if s is None:
                warns.append("line %d: %s" % (no, t))
            else:
                steps += s
            continue
        m = CLICK.match(t)
        if m:
            steps.append(["rclick"] if "right" in m.group(1).lower() else ["click"])
            continue
        m = ASSIGN.match(t)
        if m and toggle and m.group(1).lower() == toggle:
            steps.append(["auto", "on", auto_ms] if m.group(2).lower() in ("true", "1") else ["auto", "off"])
            continue
        warns.append("line %d: %s" % (no, t))
    return steps, warns
