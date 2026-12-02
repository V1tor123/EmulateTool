"""Emulate Tool in Brazilian Portuguese, translated WHEN IT IS SHOWN.

The original code keeps its English texts (so updates from the original tool still merge cleanly). Every text that goes
on screen passes through tkinter's Misc._options (labels, buttons, canvas texts, later .config(text=...)) and window
titles: instalar() puts tr() there. tr() knows:
  - fixed texts:        emulate_i18n_pt.json  "English": "Português"
  - texts with values:  emulate_i18n_pt.json  "__templates__": {"Armed: {}": "Equipado: {}"}  ({} = a value, {0} {1} to
                        reorder; a value that is itself a known text is translated too)
Anything it doesn't know (names of classes, races, moves, items: Navaran, Faceless One, Lannis, Dagger, Snap Gate ...)
is shown as it is.
"""
import json
import os
import re

_FIX, _TPL, _CACHE = {}, [], {}
ABAS = {"Main": "Início", "Mana Overlay": "Mana", "Extras": "Extras", "Settings": "Config.", "Credit": "Créditos"}
MIN_PX = 8                   # a button's text never gets smaller than this to fit
_ON = [True]                 # False = English (the original texts, nothing translated)
IDIOMAS = ("pt", "en")


def definir(lang):
    """Settings > Language: "pt" translates, "en" shows the texts as they are in the code (English)."""
    _ON[0] = str(lang or "pt").lower() != "en"
    _CACHE.clear()
    _FONTS.clear()


def idioma():
    return "pt" if _ON[0] else "en"


def carregar(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "emulate_i18n_pt.json")
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    tpl = d.pop("__templates__", {}) if isinstance(d, dict) else {}
    _FIX.clear()
    _FIX.update({k: v for k, v in d.items() if isinstance(k, str) and isinstance(v, str)})
    _TPL[:] = []
    for en, pt in (tpl or {}).items():
        parts = en.split("{}")
        rx = "^" + "(.*?)".join(re.escape(p) for p in parts) + "$"
        _TPL.append((re.compile(rx, re.S), pt, len(re.sub(r"\{\}", "", en))))
    _TPL.sort(key=lambda t: -t[2])                        # (the most fixed text first: the most specific pattern wins)
    _CACHE.clear()
    return len(_FIX), len(_TPL)


def tr(text):
    """The Portuguese of a text the tool shows (or the text itself when there is none)."""
    if not _ON[0] or not isinstance(text, str) or not text.strip():
        return text
    hit = _CACHE.get(text)
    if hit is not None:
        return hit
    out = _FIX.get(text)
    if out is None and "\n" in text:                     # a text of several lines / paragraphs: each line on its own
        lines = [tr(ln) for ln in text.split("\n")]
        if lines != text.split("\n"):
            out = "\n".join(lines)
    if out is None and " | " in text:                     # "Armed: Dagger | Running: X": every piece on its own
        out = " | ".join(tr(p) for p in text.split(" | "))
    if out is None:
        for rx, pt, _n in _TPL:
            m = rx.match(text)
            if m:
                vals = [tr(g) for g in m.groups()]
                try:
                    out = pt.format(*vals)
                except (IndexError, KeyError, ValueError):
                    out = None
                if out is not None:
                    break
    if out is None:
        out = text
    if len(_CACHE) > 4000:
        _CACHE.clear()
    _CACHE[text] = out
    return out


def tr_aba(text):
    """A tab's name: short, so all five fit on the strip."""
    return ABAS.get(text, tr(text)) if _ON[0] else text


# ---------- a button's text gets smaller (never cut) when the Portuguese is longer ----------
_FONTS = {}


def _two_lines(text):
    """The text split at the space nearest its middle (None: no space)."""
    sp = [i for i, c in enumerate(text) if c == " "]
    if "\n" in text or not sp:
        return None
    i = min(sp, key=lambda k: abs(k - len(text) / 2))
    return text[:i] + "\n" + text[i + 1:]


def _fitted(widget, text, font, width, height=0):
    """-> (font, text): the biggest font (down to MIN_PX) that fits `width`; when one line doesn't fit and the button is
    tall enough, two lines (split at the middle space) are tried first at each size."""
    try:
        import tkinter.font as tkfont
        fam, size = font[0], int(font[1])
        rest = tuple(font[2:])
    except Exception:
        return font, text
    key = (str(text), tuple(font), int(width), int(height))
    if key in _FONTS:
        return _FONTS[key]
    px, two = abs(size), _two_lines(str(text))
    best = (font, text)
    while px >= MIN_PX:
        f = (fam, -px) + rest
        m = tkfont.Font(root=widget, family=fam, size=-px, weight="bold" if "bold" in rest else "normal")
        best = (f, text)
        if max(m.measure(l) for l in str(text).split("\n")) <= width:
            break
        if two and height and 2 * m.metrics("linespace") <= height and max(m.measure(l) for l in two.split("\n")) <= width:
            best = (f, two)
            break
        px -= 1
    _FONTS[key] = best
    return best


def fit(label, font, width, height=0):
    """From now on this label's text shrinks its font (or goes on two lines) until it fits (see instalar)."""
    label._emu_fit = (tuple(font), int(width), int(height))
    try:
        label.config(text=label._emu_src if hasattr(label, "_emu_src") else label.cget("text"))
    except Exception:
        pass


def instalar(tkinter_module=None):
    """Translate every text tkinter shows (and fit the buttons' texts)."""
    import tkinter
    tk = tkinter_module or tkinter
    if getattr(tk.Misc, "_emu_i18n", False):
        return
    carregar()
    orig = tk.Misc._options

    def _options(self, cnf, kw=None):
        if kw and "text" in kw:
            kw = dict(kw)
            kw["text"] = t = tr(kw["text"])
        elif isinstance(cnf, dict) and "text" in cnf:
            cnf = dict(cnf)
            cnf["text"] = t = tr(cnf["text"])
        else:
            return orig(self, cnf, kw)
        fitw = getattr(self, "_emu_fit", None)
        if fitw and isinstance(t, str):
            self._emu_src = t
            kw = dict(kw or {})
            if isinstance(cnf, dict):
                cnf = {k: v for k, v in cnf.items() if k != "text"}
            kw["font"], kw["text"] = _fitted(self, t, fitw[0], fitw[1], fitw[2])
        return orig(self, cnf, kw)
    tk.Misc._options = _options
    orig_title = tk.Wm.wm_title

    def wm_title(self, string=None):
        return orig_title(self, tr(string) if isinstance(string, str) else string)
    tk.Wm.wm_title = tk.Wm.title = wm_title
    tk.Misc._emu_i18n = True
