"""Emulate Tool: what the Navaran says, and when. No UI here (emulate_ui shows the lines).

The lines live in emulate_falas.json (one list per personality and situation). A emulate_falas.json next to the exe
ADDS lines / personalities, so friends can write their own without touching the code.

Only what the tool really sees is used: the game window in front or not, nobody touching the keyboard / mouse, and the
tool's own messages (hotbar found, profile changed, macro saved, errors). Nothing is read from the game itself.
"""
import json
import os
import random

SITUACOES = ("aleatorio", "jogo_fora", "hotbar", "config", "erro", "ocioso", "perfil", "macro")
PADRAO = "navaran"
OCIOSO_SEG = 300.0          # nobody touched the keyboard / mouse for this long: "ocioso"
JOGO_MIN = 20.0             # the game was in front at least this long before "jogo_fora" (not on every Alt+Tab)
FACELESS_CHANCE = 0.4       # a Faceless profile hears the Faceless lines this often

_RESERVA = {"personalidades": {PADRAO: {"nome": "Navaran", "falas": {"aleatorio": ["Gaia está particularmente silenciosa hoje."]}}}}


def _ler(path):
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) and isinstance(d.get("personalidades"), dict) else None
    except (OSError, ValueError):
        return None


def carregar(extra_dir=None):
    """The lines that come with the tool + the ones in extra_dir/emulate_falas.json (added, never replacing)."""
    here = os.path.dirname(os.path.abspath(__file__))
    base = _ler(os.path.join(here, "emulate_falas.json")) or json.loads(json.dumps(_RESERVA))
    extra = _ler(os.path.join(extra_dir, "emulate_falas.json")) if extra_dir and os.path.abspath(extra_dir) != here else None
    if extra:
        for key, p in extra["personalidades"].items():
            if not isinstance(p, dict) or not isinstance(p.get("falas"), dict):
                continue
            mine = base["personalidades"].setdefault(str(key), {"nome": str(p.get("nome") or key).strip() or str(key), "falas": {}})
            for cat, lines in p["falas"].items():
                if isinstance(lines, list):
                    have = mine["falas"].setdefault(str(cat), [])
                    have.extend(str(x) for x in lines if isinstance(x, str) and x.strip() and x not in have)
    return base


class Falas:
    """Picks the lines: by personality and situation, never the same line twice in a row, a cooldown between ANY two
    lines, and the random ones only now and then."""

    def __init__(self, data=None, rnd=random):
        self.data = data or carregar()
        self.rnd = rnd
        self.ultima, self.ultima_vez = None, -1e9
        self.proxima, self.intervalo = 0.0, (90.0, 240.0)

    def personalidades(self):
        return [(k, str(p.get("nome") or k)) for k, p in self.data["personalidades"].items()]

    def _falas(self, pers):
        p = self.data["personalidades"].get(pers) or self.data["personalidades"].get(PADRAO) \
            or next(iter(self.data["personalidades"].values()))
        return p.get("falas", {})

    def linha(self, pers, cat, perfil=""):
        f = self._falas(pers)
        pool = f.get(cat) or f.get("aleatorio") or ["..."]
        if cat == "aleatorio" and f.get("faceless") and "faceless" in str(perfil).lower() and self.rnd.random() < FACELESS_CHANCE:
            pool = f["faceless"]
        escolha = [x for x in pool if x != self.ultima] or pool
        self.ultima = self.rnd.choice(escolha)
        return self.ultima

    def _falou(self, now):
        self.ultima_vez = now
        a, b = self.intervalo
        self.proxima = now + self.rnd.uniform(a, b)       # (a situation line also pushes the next random one back)

    def evento(self, cat, now, pers, cooldown=30.0, perfil=""):
        """A line for something that just happened, or None (too soon after the last line)."""
        if now - self.ultima_vez < float(cooldown):
            return None
        line = self.linha(pers, cat, perfil)
        self._falou(now)
        return line

    def devida(self, now, pers, intervalo=(90.0, 240.0), cooldown=30.0, perfil=""):
        """A random line when it is time for one (every intervalo[0]..intervalo[1] seconds), else None."""
        try:
            a, b = sorted(max(5.0, float(x)) for x in intervalo)
        except (TypeError, ValueError):
            a, b = 90.0, 240.0
        self.intervalo = (a, b)
        if not self.proxima:
            self.proxima = now + self.rnd.uniform(a, b)
            return None
        if now < self.proxima or now - self.ultima_vez < float(cooldown):
            return None
        line = self.linha(pers, "aleatorio", perfil)
        self._falou(now)
        return line

    def testar(self, pers, now, perfil=""):
        """Settings > "Testar fala" / a click on the Navaran: a random line right now (no cooldown)."""
        line = self.linha(pers, "aleatorio", perfil)
        self._falou(now)
        return line


class Observador:
    """Turns what the tool sees into situations: the game left the front ("jogo_fora", after real play, once) and
    nobody touching the keyboard / mouse for a while ("ocioso", once per quiet spell)."""

    def __init__(self):
        self.jogo_desde, self.ocioso_dito = None, False

    def feed(self, now, game_front, idle):
        out = None
        if game_front:
            if self.jogo_desde is None:
                self.jogo_desde = now
        else:
            if self.jogo_desde is not None and now - self.jogo_desde >= JOGO_MIN:
                out = "jogo_fora"
            self.jogo_desde = None
        if idle >= OCIOSO_SEG:
            if not self.ocioso_dito and out is None:
                self.ocioso_dito, out = True, "ocioso"
        elif idle < 5:
            self.ocioso_dito = False
        return out


_ERRO_CAPS = {"Read failed", "Hotbar not seen", "Nothing imported", "No sound detection"}


def situacao_da_mensagem(msg, cap=None):
    """A message of the tool (its own English text, before it is translated) -> a situation, or None."""
    m, c = str(msg or ""), str(cap or "")
    if "ERROR" in m or c in _ERRO_CAPS:
        return "erro"
    if c == "Hotbar found" or m.startswith(("Hotbar found", "Mana bar found")):
        return "hotbar"
    if m.startswith("Ready - tracking") or c in ("Mana imported", "Config imported"):
        return "config"
    if c.startswith("Profile: ") or c == "Profile created":
        return "perfil"
    if c in ("Macro saved", "Macros added"):
        return "macro"
    return None


def ocioso_seg():
    """Seconds since the last key press / mouse move anywhere (Windows), 0 when it can't be told."""
    try:
        import ctypes

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
        li = LASTINPUTINFO()
        li.cbSize = ctypes.sizeof(li)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
            return 0.0
        return max(0.0, ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0)
    except Exception:
        return 0.0
