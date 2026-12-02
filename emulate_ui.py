"""Emulate Tool: the pixel-art look on top of the RLAT interface (SPIKE - a first try to see how it looks).

- chamfer(): cut corners on boxes and buttons (classic pixel art)
- the banner Navaran is alive: blinks now and then, sleeps while the game isn't in front, talks in a speech bubble
- first_window_height(): the window fits the person's screen the first time it opens
- MacroEditor: edit a macro step by step (list of steps: key / wait / click / autoclick)
"""
import random
import tkinter as tk

import emulate_theme
import macro_engine


# ---------- cut corners ----------
def chamfer(widget, bg, n=3):
    """Cover the 4 corners of a widget with n x n squares of the colour behind it: a pixel-art box with cut corners."""
    for relx, rely, ax, ay in ((0, 0, 0, 0), (1, 0, -n, 0), (0, 1, 0, -n), (1, 1, -n, -n)):
        tk.Frame(widget, bg=bg, width=n, height=n, bd=0, highlightthickness=0).place(relx=relx, rely=rely, x=ax, y=ay)


def parent_bg(widget, default):
    try:
        return widget.cget("bg")
    except Exception:
        return default


# ---------- the banner: a living Navaran ----------
class Banner:
    def __init__(self, app, cv, ui_img, head_item, caption_item, colors):
        self.app, self.cv, self.head_item, self.caption_item = app, cv, head_item, caption_item
        self.faces = {m: ui_img(emulate_theme.head_image(74, m)) for m in ("open", "blink", "sleep")}
        self.mood, self.blink_until = "open", 0.0
        self.next_blink = 0.0
        line, fill = colors
        # the speech bubble next to the face (cut corners, a little tail pointing at the face)
        x0, y0, x1, y1 = HEADER["bubble"]
        c, my = 6, (HEADER["bubble"][1] + HEADER["bubble"][3]) // 2
        pts = [x0 + c, y0, x1 - c, y0, x1, y0 + c, x1, y1 - c, x1 - c, y1, x0 + c, y1, x0, y1 - c, x0, my + 7, x0 - 9, my,
               x0, my - 7, x0, y0 + c]
        self.bubble = cv.create_polygon(pts, fill=fill, outline=line, width=2, tags=("banner",))
        cv.tag_lower(self.bubble, caption_item)
        cv.itemconfigure(head_item, image=self.faces["open"])

    def caption(self, cap):
        """The caption the tool wants to show -> what the Navaran says."""
        if self.mood == "sleep" and cap == "Tracking":
            return "Zzz... (game not in front)"
        return cap

    def tick(self, now):
        try:
            awake = bool(self.app.game_focused())
        except Exception:
            awake = True
        if not self.next_blink:
            self.next_blink = now + random.uniform(2.5, 6.0)
        if awake and now >= self.next_blink:
            self.blink_until, self.next_blink = now + 0.14, now + random.uniform(2.5, 6.0)
        mood = "sleep" if not awake else ("blink" if now < self.blink_until else "open")
        if mood != self.mood:
            self.mood = mood
            self.cv.itemconfigure(self.head_item, image=self.faces[mood])


# ---------- the window fits the screen ----------
def first_window_height(screen_h, min_h, scale=1.0, frac=0.70):
    """The height (in unscaled units) of a window that never had its size set: ~70 % of the screen's height."""
    return max(int(min_h), int(round(screen_h * frac / float(scale or 1.0))))


# ---------- macro editor: a list of steps ----------
KINDS = [("tap", "KEY"), ("down", "HOLD"), ("up", "LET GO"), ("click", "CLICK"), ("rclick", "R-CLICK"), ("wait", "WAIT ms"),
         ("auto_on", "AUTOCLICK ms"), ("auto_off", "AUTOCLICK OFF")]
LABEL = dict(KINDS)


def to_rows(steps):
    rows = []
    for st in steps:
        if st[0] == "auto":
            rows.append(["auto_on", str(st[2])] if st[1] == "on" else ["auto_off", ""])
        elif st[0] in ("tap", "down", "up", "wait"):
            rows.append([st[0], str(st[1])])
        else:
            rows.append([st[0], ""])
    return rows


def to_steps(rows):
    """Editor rows -> macro steps, or (None, message) when one is wrong."""
    out = []
    for i, (kind, val) in enumerate(rows, 1):
        v = str(val).strip().lower()
        if kind in ("tap", "down", "up"):
            if v not in macro_engine.KEY_VK:
                return None, f"step {i}: '{val}' isn't a key I can press"
            out.append([kind, v])
        elif kind == "wait":
            try:
                ms = int(float(v))
            except ValueError:
                return None, f"step {i}: the wait must be a number (ms)"
            out.append(["wait", ms])
        elif kind == "auto_on":
            try:
                ms = int(float(v or 30))
            except ValueError:
                return None, f"step {i}: the autoclick speed must be a number (ms)"
            out.append(["auto", "on", max(2, min(1000, ms))])
        elif kind == "auto_off":
            out.append(["auto", "off"])
        else:
            out.append([kind])
    if macro_engine.clean_steps(out) is None:
        return None, "a step is out of range"
    return out, ""


class MacroEditor:
    """A window with the macro's steps, one per line: change the value, move it up / down, remove it, add new ones."""

    def __init__(self, app, macro, on_save, colors, btn):
        self.app, self.macro, self.on_save, self.btn = app, macro, on_save, btn
        self.page, self.text, self.dim, self.box, self.dark = colors
        self.rows = to_rows(macro["steps"])
        top = self.top = tk.Toplevel(app.root)
        top.title("Edit macro")
        top.configure(bg=self.page)
        top.attributes("-topmost", True)
        head = tk.Frame(top, bg=self.page)
        head.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(head, text="Name", bg=self.page, fg=self.text).pack(side="left")
        self.name = tk.Entry(head, width=24)
        self.name.insert(0, macro["name"])
        self.name.pack(side="left", padx=6)
        tk.Label(head, text=f"Key: {macro['trigger'].upper()}", bg=self.page, fg=self.dim).pack(side="left", padx=6)
        self.list = tk.Frame(top, bg=self.page)
        self.list.pack(fill="both", expand=True, padx=10)
        add = tk.Frame(top, bg=self.page)
        add.pack(fill="x", padx=10, pady=6)
        for kind, text in (("tap", "+ Key"), ("wait", "+ Wait"), ("click", "+ Click"), ("auto_on", "+ Autoclick"),
                           ("auto_off", "+ Autoclick off")):
            self.btn(add, text, lambda k=kind: self.add(k), 92, 24).pack(side="left", padx=2)
        bot = tk.Frame(top, bg=self.page)
        bot.pack(fill="x", padx=10, pady=(0, 10))
        self.msg = tk.Label(bot, text="", bg=self.page, fg="#a03030")
        self.msg.pack(side="left")
        self.btn(bot, "Cancel", top.destroy, 80, 26).pack(side="right", padx=2)
        self.btn(bot, "Save", self.save, 80, 26).pack(side="right", padx=2)
        self.redraw()

    def redraw(self):
        for w in self.list.winfo_children():
            w.destroy()
        for i, (kind, val) in enumerate(self.rows):
            row = tk.Frame(self.list, bg=self.box, highlightthickness=2, highlightbackground=self.dim)
            row.pack(fill="x", pady=1)
            chip_bg = {"tap": self.dark, "down": self.dark, "up": self.dark, "wait": "#d0d0d0", "click": "#cfe3ff",
                       "rclick": "#cfe3ff", "auto_on": "#d7f0cf", "auto_off": "#d7f0cf"}[kind]
            chip_fg = "#ffffff" if chip_bg == self.dark else self.text
            tk.Label(row, text=f"{i + 1:>2}", bg=self.box, fg=self.dim, width=3).pack(side="left")
            tk.Label(row, text=LABEL[kind], bg=chip_bg, fg=chip_fg, width=14).pack(side="left", padx=2, pady=2)
            if kind in ("tap", "down", "up", "wait", "auto_on"):
                var = tk.StringVar(value=val)
                e = tk.Entry(row, textvariable=var, width=8)
                e.pack(side="left", padx=4)
                var.trace_add("write", lambda *a, i=i, v=var: self._set(i, v.get()))
            for t, f in (("x", self.remove), ("v", self.down), ("^", self.up)):
                self.btn(row, t, lambda i=i, f=f: f(i), 24, 22).pack(side="right", padx=1)

    def _set(self, i, v):
        self.rows[i][1] = v

    def add(self, kind):
        self.rows.append([kind, {"tap": "1", "wait": "100", "auto_on": "30"}.get(kind, "")])
        self.redraw()

    def remove(self, i):
        del self.rows[i]
        self.redraw()

    def up(self, i):
        if i > 0:
            self.rows[i - 1], self.rows[i] = self.rows[i], self.rows[i - 1]
            self.redraw()

    def down(self, i):
        if i < len(self.rows) - 1:
            self.rows[i + 1], self.rows[i] = self.rows[i], self.rows[i + 1]
            self.redraw()

    def save(self):
        steps, err = to_steps(self.rows)
        if steps is None:
            self.msg.config(text=err)
            return
        self.macro["steps"] = steps
        self.macro["name"] = self.name.get().strip()[:60] or self.macro["name"]
        self.on_save()
        self.top.destroy()


# ---------- v2: the whole window like the P3 mockup ----------
FONT = "Consolas"                       # monospace + bold: the game-like font of the mockup (every Windows has it)


def frame_art(w, h, key, page, line, dark, cut=14):
    """The window picture: a light box with cut corners and a grey pixel border (no parchment, no gem).
    Everything outside the box is the see-through colour."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), key)
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, c, fill, outline, width):
        pts = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
        d.polygon(pts, fill=fill)
        d.line(pts + [pts[0]], fill=outline, width=width)
    box(0, 0, w - 1, h - 1, cut, page, dark, 4)               # the window
    box(6, 6, w - 7, h - 7, cut - 4, page, line, 2)           # an inner line: the classic double pixel border
    d.line((12, 204, w - 13, 204), fill=line, width=2)       # under the header
    box(31, 243, w - 32, h - 40, 6, page, line, 2)           # the page area (the pages sit inside it)
    return im


def install_frame(art, ns):
    """Replace the window picture with frame_art (same size, so every page keeps its place)."""
    import base64
    import io
    w, h = art.BG_SIZE
    im = frame_art(w, h, art.KEY_COLOR, ns["PARCH"], ns["GREYT"], "#6e6e6e")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    art.BG_PNG = base64.b64encode(buf.getvalue()).decode("ascii")


def dashed_line(parent, bg, color, width=280):
    cv = tk.Canvas(parent, bg=bg, height=3, highlightthickness=0, bd=0)
    cv.bind("<Configure>", lambda e: (cv.delete("all"), cv.create_line(0, 1, e.width, 1, fill=color, width=2, dash=(4, 3))))
    return cv


HEADER = {"title": (193, 30), "head": (82, 122), "bubble": (130, 92, 352, 152), "caption": (241, 122, 206),
          "hide": (330, 18), "close": (350, 18)}
