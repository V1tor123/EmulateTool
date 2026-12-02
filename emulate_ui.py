"""Emulate Tool: the pixel-art look on top of the RLAT interface (the P3 design: cut corners, a living Navaran).

- chamfer(): cut corners on boxes and buttons (classic pixel art)
- the banner Navaran is alive: blinks now and then, sleeps while the game isn't in front, talks in a speech bubble
- first_window_height(): the window fits the person's screen the first time it opens
- MacroEditor: edit a macro step by step (list of steps: key / wait / click / autoclick)
"""
import os
import random
import tempfile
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
        self.meme, self.meme_until, self.next_meme, self.now = "", 0.0, 0.0, 0.0
        cv.tag_bind(head_item, "<Button-1>", lambda e: self.say_now(), add="+")      # click the Navaran: he says something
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
        """The caption the tool wants to show -> what the Navaran says. A real message (Armed, Running ...) always wins."""
        if cap == "Tracking" and lines_on(getattr(self, "app", None)) and getattr(self, "now", 0.0) < getattr(self, "meme_until", 0.0) and getattr(self, "meme", ""):
            return self.meme
        if self.mood == "sleep" and cap == "Tracking":
            return "Zzz... (game not in front)"
        return cap

    def profile(self):
        try:
            return self.app.cfg.get("active", "")
        except Exception:
            return ""

    def say_now(self, now=None):
        import time as _t
        now = _t.time() if now is None else now
        if not lines_on(getattr(self, "app", None)):                       # the lines are switched off (Settings)
            self.meme, self.meme_until = "", 0.0
            return
        self.meme, self.meme_until = pick_line(self.profile()), now + MEME_SHOW
        self.next_meme = now + random.uniform(*MEME_EVERY)

    @staticmethod
    def awake(app):
        """Awake while the game OR the Emulate Tool window is in front (you are looking at it); asleep otherwise."""
        for name in ("game_focused", "tool_focused"):
            try:
                if getattr(app, name)():
                    return True
            except Exception:
                pass
        return False

    def tick(self, now):
        self.now = now
        if not self.next_meme:
            self.next_meme = now + random.uniform(*MEME_EVERY)
        if now >= self.next_meme:
            self.say_now(now)
        awake = self.awake(self.app)
        if not self.next_blink:
            self.next_blink = now + random.uniform(2.0, 5.0)
        if awake and now >= self.next_blink:
            self.blinks = [(now, now + 0.16)]
            if random.random() < 0.25:                                     # sometimes a double blink
                self.blinks.append((now + 0.30, now + 0.44))
            self.next_blink = now + random.uniform(2.0, 5.0)
        shut = any(a <= now < b for a, b in getattr(self, "blinks", ()))
        mood = "sleep" if not awake else ("blink" if shut else "open")
        if mood != self.mood:
            self.mood = mood
            self.cv.itemconfigure(self.head_item, image=self.faces[mood])


def tool_focused(root):
    try:
        return root.focus_displayof() is not None
    except Exception:
        return False


# ---------- the loading window while the program updates itself ----------
STAGES = {"check": (0.05, "Checking for the newest version..."), "download": (0.10, "Downloading..."),
          "verify": (0.90, "Checking the file (checksum)..."), "install": (0.95, "Installing..."),
          "restart": (1.0, "Restarting with the new version..."), "done": (1.0, "Updated! Restart to use it.")}


def update_text(stage, done=0, total=0):
    if stage == "download" and total:
        return "Downloading %.1f / %.1f MB (%d%%)" % (done / 1e6, total / 1e6, int(round(100.0 * done / total)))
    return STAGES.get(stage, (0, str(stage)))[1]


def update_fraction(stage, done=0, total=0):
    if stage == "download":
        return 0.10 + 0.78 * (done / float(total) if total else 0.0)
    return STAGES.get(stage, (0.0, ""))[0]


class UpdateWindow:
    """A small pixel-art window over the tool while it updates: the Navaran, a block progress bar and what it is doing."""
    W, H, BLOCKS = 320, 150, 20

    def __init__(self, app, colors, fonts, ui_img):
        self.app = app
        self.page, self.text, self.line, self.box = colors
        self.f, self.fs = fonts
        root = app.root
        top = self.top = tk.Toplevel(root)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg=self.line)
        try:
            x = root.winfo_rootx() + (root.winfo_width() - self.W) // 2
            y = root.winfo_rooty() + 220
        except Exception:
            x, y = 200, 200
        top.geometry(f"{self.W}x{self.H}+{max(0, x)}+{max(0, y)}")
        body = tk.Frame(top, bg=self.page)
        body.pack(fill="both", expand=True, padx=3, pady=3)
        chamfer(top, self.page, 5)
        self.faces = {m: ui_img(emulate_theme.head_image(48, m)) for m in ("open", "blink")}
        row = tk.Frame(body, bg=self.page)
        row.pack(fill="x", padx=12, pady=(12, 4))
        self.face = tk.Label(row, image=self.faces["open"], bg=self.page, bd=0)
        self.face.pack(side="left")
        tk.Label(row, text="UPDATING", font=(self.f[0], -16, "bold"), bg=self.page, fg=self.text).pack(side="left", padx=12)
        self.bar = tk.Canvas(body, width=self.W - 30, height=18, bg=self.page, highlightthickness=0, bd=0)
        self.bar.pack(padx=12, pady=(6, 4))
        self.msg = tk.Label(body, text="", font=self.fs, bg=self.page, fg=self.text)
        self.msg.pack(padx=12)
        self.closed = False
        self.set("check")
        self._blink()

    def _blink(self):
        if self.closed:
            return
        self.face.config(image=self.faces["blink"])
        self.top.after(160, lambda: (not self.closed) and self.face.config(image=self.faces["open"]))
        self.top.after(random.randint(1800, 4000), self._blink)

    def set(self, stage, done=0, total=0):
        if self.closed:
            return
        frac = max(0.0, min(1.0, update_fraction(stage, done, total)))
        cv, n = self.bar, self.BLOCKS
        cv.delete("all")
        w = (self.W - 30) / float(n)
        cv.create_rectangle(1, 1, self.W - 31, 17, outline=self.line, width=2)
        for i in range(int(round(frac * n))):                      # pixel blocks fill the bar
            x0 = 4 + i * w
            cv.create_rectangle(x0, 4, x0 + w - 3, 14, fill=self.text, outline="")
        self.msg.config(text=update_text(stage, done, total), fg=self.text)

    def fail(self, err):
        if self.closed:
            return
        self.msg.config(text=str(err)[:60], fg="#a03030")
        self.top.after(5000, self.close)

    def close(self):
        if not self.closed:
            self.closed = True
            try:
                self.top.destroy()
            except Exception:
                pass



# ---------- what the Navaran says (the user's lines) ----------
MEME_LINES = {
    "encontra": ["Calma, eu só vim copiar sua build. Sua dignidade fica por sua conta.",
                 "Bonita classe. Seria uma pena se alguém... aprendesse ela.",
                 "Você parece experiente. Vou usar você como material de estudo.",
                 "Não é skill issue, é falta de compatibilidade com meu Navaran.",
                 "Eu não tenho main. Eu tenho problemas de identidade."],
    "gank": ["GG! Pode mandar o próximo currículo.",
             "Isso foi um gank ou um pedido de ajuda?",
             "Volta quando terminar o tutorial.",
             "Eu nem precisei usar o cérebro nessa luta.",
             "Mais um dia trabalhando como problema público de Gaia."],
    "morre": ["LAG. Claramente. Não aceito outras explicações.",
              "Meu personagem não morreu, ele está em manutenção.",
              "Foi tudo parte do plano. Um plano muito ruim.",
              "O servidor simplesmente não suporta meu potencial.",
              "Eu estava testando o dano que você causava. Parabéns."],
    "faceless": ["Olha, um homem sem rosto e com mais personalidade que eu.",
                 "Faceless detectado. Chance de sobreviver: inexistente.",
                 "Esse aí não tem rosto porque perdeu a vergonha faz tempo."],
    "freshie": ["Relaxa, pequeno. Gaia não vai te machucar. Eu vou.",
                "Primeiro dia em Gaia? Que coincidência, último também.",
                "Eu poderia te ensinar o jogo. Mas hoje estou ocupado sendo um problema."],
    "aleatorio": ["Navaran não tem identidade, tem DLC de personalidade.",
                  "Minha build é baseada em copiar os outros e decepcionar a mim mesmo.",
                  "Eu não tenho trauma de wipe. Eu tenho assinatura mensal.",
                  "Rogue Lineage não é um jogo, é um teste psicológico.",
                  "Meu maior inimigo é o botão de sair.",
                  "Meu personagem tem mais wipes que eu tenho horas de sono.",
                  "Se eu quisesse paz, não teria escolhido Gaia."],
}
MEME_EVERY = (40.0, 90.0)          # seconds between lines on their own
MEME_SHOW = 7.0                    # how long a line stays in the bubble


def lines_on(app):
    """Settings > "Falas do Navaran": off = no line anywhere (banner, little Navaran, game screen)."""
    try:
        return bool(app.cfg["settings"].get("memes_on", True))
    except Exception:
        return True


def pick_line(profile="", rnd=random):
    """A line for the Navaran to say. A Faceless profile hears the Faceless lines more often."""
    if "faceless" in str(profile).lower() and rnd.random() < 0.4:
        return rnd.choice(MEME_LINES["faceless"])
    return rnd.choice([l for v in MEME_LINES.values() for l in v])


class QuietBubble:
    """A speech-bubble window that NEVER takes the focus. It is made once and then only shown / hidden with its text
    changed: making a new Tk window for every line activated it for a moment, so Roblox lost the focus (fullscreen
    left, the taskbar showed, automations that need the game in front broke). Same trick as the tool's own overlays:
    the window gets 'no-activate' before it is ever shown to the game, and Windows shows it with SWP_NOACTIVATE."""

    def __init__(self, root, colors, font, face=None, wrap=240, through=True):
        page, text, line = colors
        self.through = through
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        w.configure(bg=line)
        w.attributes("-topmost", True)
        try:
            w.attributes("-alpha", 0.97)                    # (a layered window is only drawn with an alpha set)
        except tk.TclError:
            pass
        body = tk.Frame(w, bg=page)
        body.pack(padx=2, pady=2)
        if face is not None:
            tk.Label(body, image=face, bg=page, bd=0).pack(side="left", padx=(6, 2), pady=6)
        self.label = tk.Label(body, text="", font=font, bg=page, fg=text, wraplength=wrap, justify="left", padx=6, pady=6)
        self.label.pack(side="left")
        chamfer(w, line, 3)
        w.geometry("1x1+-3000+-3000")                         # made off screen, at startup (the tool is in front then)
        w.update_idletasks()
        self._quiet()
        self._win32_show(False)
        self.shown, self.until = False, 0.0

    def _hwnd(self):
        return _u32().GetParent(self.win.winfo_id()) or self.win.winfo_id()

    def _quiet(self):
        if self.through:
            click_through(self.win)
        else:
            no_activate(self.win)

    def _win32_show(self, on, x=0, y=0, w=0, h=0):
        """Show / hide through Windows itself: never activates. (Tk keeps thinking the window is up: it never maps it
        again, so it never gets a chance to activate it either.)"""
        try:
            u = _u32()
            hwnd = self._hwnd()
            if on:
                u.SetWindowPos(hwnd, -1, int(x), int(y), int(w), int(h), 0x10 | 0x40)   # HWND_TOPMOST, NOACTIVATE | SHOWWINDOW
            else:
                u.ShowWindow(hwnd, 0)                         # SW_HIDE
            return True
        except Exception:
            if on:
                self.win.deiconify()
            else:
                self.win.withdraw()
            return False

    def show(self, text, place, now, secs=None):
        """place(width, height) -> (x, y) on the screen."""
        self.label.config(text=text)
        self.win.update_idletasks()
        bw, bh = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        x, y = place(bw, bh)
        self.win.geometry(f"{bw}x{bh}+{int(x)}+{int(y)}")
        self.win.update_idletasks()
        self._quiet()                                         # (cheap) still no-activate before it shows
        self._win32_show(True, x, y, bw, bh)
        self.shown, self.until = True, now + (MEME_SHOW if secs is None else secs)

    def hide(self):
        if self.shown:
            self._win32_show(False)
            self.shown = False


class MascotBubble:
    """A small speech bubble next to the little Navaran in the corner of the screen (while the tool is hidden)."""

    def __init__(self, root, colors, font):
        self.bubble = QuietBubble(root, colors, font, wrap=220, through=False)
        self.until = 0.0
        self.next = 0.0

    def tick(self, now, shown, pos, size, profile=""):
        if not shown:
            self.hide()
            self.next = 0.0
            return
        if not self.next:
            self.next = now + random.uniform(*MEME_EVERY)
        if getattr(self, "bubble", None) is not None and self.bubble.shown and now >= self.bubble.until:
            self.hide()
        if now >= self.next:
            self.next = now + random.uniform(*MEME_EVERY)
            self.say(pick_line(profile), pos, size, now)

    def say(self, text, pos, size, now):
        def place(bw, bh):
            return max(0, int(pos[0]) - bw - 6), max(0, int(pos[1]) + max(0, (size[1] - bh) // 2))
        self.bubble.show(text, place, now)
        self.until = self.bubble.until

    def hide(self):
        if getattr(self, "bubble", None) is not None:
            self.bubble.hide()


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
    """The macro's steps, one per line, in the pixel-art look: a coloured tag per kind, the value in a small box, ^ v x.
    A long combo scrolls inside the window instead of making it taller than the screen."""
    TAG = {"tap": ("KEY", "#3c3c3c", "#ffffff"), "down": ("HOLD", "#3c3c3c", "#ffffff"), "up": ("LET GO", "#3c3c3c", "#ffffff"),
           "wait": ("WAIT", "#d6d6d6", "#3c3c3c"), "click": ("CLICK", "#cfe3ff", "#24406a"), "rclick": ("R-CLICK", "#cfe3ff", "#24406a"),
           "auto_on": ("AUTOCLICK", "#d7f0cf", "#2f5a1e"), "auto_off": ("AUTO OFF", "#d7f0cf", "#2f5a1e")}
    UNIT = {"wait": "ms", "auto_on": "ms"}
    W, LIST_H = 400, 430

    def __init__(self, app, macro, on_save, colors, btn, fonts=None):
        self.app, self.macro, self.on_save, self.btn = app, macro, on_save, btn
        self.page, self.text, self.dim, self.box, self.dark = colors
        self.f, self.fs = fonts or (("Consolas", -12, "bold"), ("Consolas", -11, "bold"))
        self.rows = to_rows(macro["steps"])
        top = self.top = tk.Toplevel(app.root)
        top.title("Edit macro")
        top.configure(bg=self.dim)
        top.attributes("-topmost", True)
        top.resizable(False, True)
        body = tk.Frame(top, bg=self.page)                    # (a 2 px grey frame around everything)
        body.pack(fill="both", expand=True, padx=2, pady=2)
        head = tk.Frame(body, bg=self.page)
        head.pack(fill="x", padx=10, pady=(10, 2))
        tk.Label(head, text="MACRO", font=self.f, bg=self.page, fg=self.dim).pack(side="left")
        self.name = tk.Entry(head, width=22, font=self.f, relief="flat", bg=self.box, fg=self.text,
                             highlightthickness=2, highlightbackground=self.dim, highlightcolor=self.text)
        self.name.insert(0, macro["name"])
        self.name.pack(side="left", padx=6, ipady=2)
        tk.Label(head, text=" " + macro["trigger"].upper() + " ", font=self.f, bg=self.dark, fg="#ffffff").pack(side="right")
        tk.Label(head, text="KEY", font=self.fs, bg=self.page, fg=self.dim).pack(side="right", padx=(0, 4))
        dashed_line(body, self.page, self.dim).pack(fill="x", padx=10, pady=(6, 4))
        wrap = tk.Frame(body, bg=self.page)
        wrap.pack(fill="both", expand=True, padx=10)
        self.cv = tk.Canvas(wrap, bg=self.page, highlightthickness=0, bd=0, width=self.W - 34, height=self.LIST_H)
        self.cv.pack(side="left", fill="both", expand=True)
        self.bar = tk.Frame(wrap, bg=self.page, width=6)
        self.bar.pack(side="right", fill="y")
        self.thumb = tk.Frame(self.bar, bg=self.dim)
        self.list = tk.Frame(self.cv, bg=self.page)
        self.win = self.cv.create_window(0, 0, window=self.list, anchor="nw", width=self.W - 34)
        self.list.bind("<Configure>", lambda e: self._scrolled())
        for w in (self.cv, self.list):
            w.bind("<MouseWheel>", self._wheel)
        dashed_line(body, self.page, self.dim).pack(fill="x", padx=10, pady=(6, 4))
        add = tk.Frame(body, bg=self.page)
        add.pack(fill="x", padx=10)
        tk.Label(add, text="ADD", font=self.fs, bg=self.page, fg=self.dim).pack(side="left", padx=(0, 4))
        for kind, text, w in (("tap", "KEY", 46), ("wait", "WAIT", 50), ("click", "CLICK", 56), ("auto_on", "AUTO ON", 70),
                              ("auto_off", "AUTO OFF", 76)):
            self.btn(add, text, lambda k=kind: self.add(k), w, 24).pack(side="left", padx=1)
        bot = tk.Frame(body, bg=self.page)
        bot.pack(fill="x", padx=10, pady=(8, 10))
        self.msg = tk.Label(bot, text=f"{len(self.rows)} steps", font=self.fs, bg=self.page, fg=self.dim)
        self.msg.pack(side="left")
        self.btn(bot, "Cancel", top.destroy, 74, 26).pack(side="right", padx=1)
        self.btn(bot, "Save", self.save, 74, 26).pack(side="right", padx=1)
        self.redraw()

    def _wheel(self, e):
        self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units")
        self._thumb()

    def _scrolled(self):
        self.cv.configure(scrollregion=self.cv.bbox("all"))
        self._thumb()

    def _thumb(self):
        lo, hi = self.cv.yview()
        if hi - lo >= 0.999:
            self.thumb.place_forget()
        else:
            self.thumb.place(relx=0, rely=lo, relwidth=1, relheight=hi - lo)

    def redraw(self):
        for w in self.list.winfo_children():
            w.destroy()
        for i, (kind, val) in enumerate(self.rows):
            card = tk.Frame(self.list, bg=self.dim)
            card.pack(fill="x", pady=2)
            row = tk.Frame(card, bg=self.box)
            row.pack(fill="x", padx=2, pady=2)
            chamfer(card, self.page, 3)
            tk.Label(row, text=f"{i + 1:02d}", font=self.fs, bg=self.box, fg=self.dim, width=3).pack(side="left", padx=(4, 2))
            label, bg, fg = self.TAG[kind]
            tk.Label(row, text=label, font=self.fs, bg=bg, fg=fg, width=10).pack(side="left", padx=2, pady=3)
            if kind in ("tap", "down", "up", "wait", "auto_on"):
                var = tk.StringVar(value=val)
                e = tk.Entry(row, textvariable=var, width=6, font=self.f, justify="center", relief="flat", bg=self.page, fg=self.text,
                             highlightthickness=2, highlightbackground=self.dim, highlightcolor=self.text)
                e.pack(side="left", padx=(6, 2), ipady=1)
                var.trace_add("write", lambda *a, i=i, v=var: self._set(i, v.get()))
                if kind in self.UNIT:
                    tk.Label(row, text=self.UNIT[kind], font=self.fs, bg=self.box, fg=self.dim).pack(side="left")
            for t, f in (("x", self.remove), ("v", self.down), ("^", self.up)):
                self.btn(row, t, lambda i=i, f=f: f(i), 22, 20).pack(side="right", padx=1, pady=2)
            for w in [card, row] + list(row.winfo_children()):
                w.bind("<MouseWheel>", self._wheel, add="+")
        self.msg.config(text=f"{len(self.rows)} steps", fg=self.dim)

    def _set(self, i, v):
        self.rows[i][1] = v

    def add(self, kind):
        self.rows.append([kind, {"tap": "1", "wait": "100", "auto_on": "30"}.get(kind, "")])
        self.redraw()
        self.top.after(30, lambda: (self.cv.yview_moveto(1.0), self._thumb()))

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
            self.msg.config(text=err, fg="#a03030")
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
    box(31, 243, w - 32, h - 44, 6, page, line, 2)           # the page area (the pages sit inside it: they end at h - 46)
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


# ---------- the loading screen while the exe opens (Nuitka shows it while it unpacks) ----------
def make_splash(path, w=360, h=200):
    """The splash picture: a pixel-art box with the Navaran, EMULATE TOOL and Loading..."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (w, h), (240, 240, 240))
    d = ImageDraw.Draw(im)
    c = 12
    pts = [(c, 0), (w - 1 - c, 0), (w - 1, c), (w - 1, h - 1 - c), (w - 1 - c, h - 1), (c, h - 1), (0, h - 1 - c), (0, c)]
    d.line(pts + [pts[0]], fill=(110, 110, 110), width=4)
    head = emulate_theme.head_image(80)
    im.paste(head, (28, (h - 80) // 2 - 10), head)

    def font(px):
        for name in ("consolab.ttf", "consola.ttf", "courbd.ttf", "arialbd.ttf"):
            try:
                return ImageFont.truetype(name, px)
            except Exception:
                pass
        return ImageFont.load_default()
    d.text((128, 62), "EMULATE TOOL", fill=(60, 60, 60), font=font(24))
    d.text((128, 100), "Loading...", fill=(105, 105, 105), font=font(16))
    for i in range(10):                                    # a row of pixel blocks
        x0 = 128 + i * 20
        d.rectangle((x0, 134, x0 + 14, 146), fill=(60, 60, 60) if i < 6 else (200, 200, 200))
    im.save(path)
    return path


def close_splash():
    """Tell the exe's loading screen to go away (Nuitka: delete its feedback file). True when there was one."""
    parent = os.environ.get("NUITKA_ONEFILE_PARENT")
    if not parent:
        return False
    try:
        f = os.path.join(tempfile.gettempdir(), "onefile_%d_splash_feedback.tmp" % int(parent))
    except ValueError:
        return False
    if os.path.exists(f):
        try:
            os.unlink(f)
            return True
        except OSError:
            return False
    return False


# ---------- the Navaran talks while you play: a small bubble on the game, clicks go through it ----------
GAME_MEME_EVERY = (60.0, 150.0)


def game_bubble_xy(rect, bw, bh, pos=None):
    """Where the bubble goes. pos = (fx, fy): its top-left corner as a fraction of the game window (Settings >
    "Posicionar balão"), kept inside the game. No pos: the right side, a bit below the middle (away from the hotbar)."""
    L, T, W, H = rect
    try:
        fx, fy = float(pos[0]), float(pos[1])
    except (TypeError, ValueError, IndexError):
        return int(L + W - bw - 20), int(T + H * 0.62)
    x = min(max(L + int(round(fx * W)), L), L + W - bw)
    y = min(max(T + int(round(fy * H)), T), T + H - bh)
    return int(x), int(y)


def bubble_fraction(rect, x, y):
    """The other way round: a bubble at (x, y) on the screen -> (fx, fy) on the game window, saved in the settings."""
    L, T, W, H = rect
    return (round((x - L) / float(max(1, W)), 4), round((y - T) / float(max(1, H)), 4))


class GameBubble:
    def __init__(self, root, colors, font, ui_img):
        self.colors, self.font = colors, font
        self.face = ui_img(emulate_theme.head_image(32))
        self.bubble = QuietBubble(root, colors, font, face=self.face, wrap=240, through=True)
        self.next, self.until, self.pos = 0.0, 0.0, None

    def tick(self, now, on, playing, rect, profile="", pos=None):
        self.pos = pos
        if not (on and playing) or rect is None:
            self.hide()
            if not on:
                self.next = 0.0
            return
        if not self.next:
            self.next = now + random.uniform(*GAME_MEME_EVERY)
        if getattr(self, "bubble", None) is not None and self.bubble.shown and now >= self.bubble.until:
            self.hide()
        if now >= self.next:
            self.next = now + random.uniform(*GAME_MEME_EVERY)
            self.say(pick_line(profile), rect, now)

    def say(self, text, rect, now):
        self.bubble.show(text, lambda bw, bh: game_bubble_xy(rect, bw, bh, getattr(self, "pos", None)), now)
        self.until = self.bubble.until

    def hide(self):
        if getattr(self, "bubble", None) is not None:
            self.bubble.hide()


class BubblePlacer:
    """Settings > "Posicionar balão": a sample bubble on the game window. Drag it; double-click saves, Esc / right
    click cancels. on_done((fx, fy)) gets the new place."""

    def __init__(self, root, colors, font, face, rect, pos, on_done):
        page, text, line = colors
        self.rect, self.on_done = rect, on_done
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=line)
        body = tk.Frame(w, bg=page)
        body.pack(padx=2, pady=2)
        parts = [w, body]
        if face is not None:
            f = tk.Label(body, image=face, bg=page, bd=0)
            f.pack(side="left", padx=(6, 2), pady=6)
            parts.append(f)
        lab = tk.Label(body, text="As falas aparecem aqui.\nArraste o balão. Clique duas vezes pra salvar\n(Esc ou botão direito cancela).",
                       font=font, bg=page, fg=text, justify="left", padx=6, pady=6, cursor="fleur")
        lab.pack(side="left")
        parts.append(lab)
        chamfer(w, line, 3)
        w.update_idletasks()
        x, y = game_bubble_xy(rect, w.winfo_reqwidth(), w.winfo_reqheight(), pos)
        w.geometry(f"+{x}+{y}")
        self._grab = None
        for p in parts:
            p.bind("<ButtonPress-1>", self._press)
            p.bind("<B1-Motion>", self._move)
            p.bind("<Double-Button-1>", lambda e: self.close(True))
            p.bind("<Button-3>", lambda e: self.close(False))
        w.bind("<Escape>", lambda e: self.close(False))
        try:
            w.focus_force()
        except Exception:
            pass

    def _press(self, e):
        self._grab = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y())

    def _move(self, e):
        if self._grab:
            self.win.geometry(f"+{e.x_root - self._grab[0]}+{e.y_root - self._grab[1]}")

    def close(self, save):
        try:
            x, y = self.win.winfo_x(), self.win.winfo_y()
            self.win.destroy()
        except Exception:
            return
        if save:
            fx, fy = bubble_fraction(self.rect, x, y)
            self.on_done((min(max(fx, 0.0), 1.0), min(max(fy, 0.0), 1.0)))


def _u32():
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    return u


def _add_exstyle(win, bits):
    try:
        u32 = _u32()
        hwnd = u32.GetParent(win.winfo_id()) or win.winfo_id()
        ex = u32.GetWindowLongW(hwnd, -20)
        if ex | bits != ex:                                 # (only written when something is missing)
            u32.SetWindowLongW(hwnd, -20, ex | bits)
    except Exception:
        pass


def move_now(win, x, y):
    """Move a window RIGHT NOW (Windows). Tk's geometry("+x+y") waits until Tk is idle, and while you drag the
    window the mouse events and the 33 ms tick keep it busy: the window trailed behind the cursor."""
    try:
        u32 = _u32()
        hwnd = u32.GetParent(win.winfo_id()) or win.winfo_id()
        return bool(u32.SetWindowPos(hwnd, 0, int(x), int(y), 0, 0, 0x1 | 0x4 | 0x10))   # NOSIZE | NOZORDER | NOACTIVATE
    except Exception:
        return False


def click_through(win):
    """The mouse goes through the window to the game, and the window never takes the focus from it (Windows)."""
    _add_exstyle(win, 0x80000 | 0x20 | 0x08000000 | 0x80)   # layered, transparent, no-activate, tool window


def no_activate(win):
    """Clickable, but never takes the focus and has no taskbar button."""
    _add_exstyle(win, 0x08000000 | 0x80)
