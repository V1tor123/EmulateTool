import os
import re
import subprocess
import sys

import emulate_i18n as I

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I.carregar()


def test_the_examples_of_the_request():
    assert I.tr("Game not in front") == "Jogo não encontrado na tela"
    assert I.tr("Find hotbar") == "Localizar barra"
    assert I.tr("Test") == "Testar"
    assert I.tr("Share Config") == "Compartilhar configuração"
    assert I.tr("Active profile:") == "Perfil ativo:"
    assert (I.tr("New"), I.tr("Rename"), I.tr("Delete")) == ("Novo", "Renomear", "Excluir")
    assert I.tr("Armed: Dagger") == "Equipado: Dagger"


def test_game_names_are_never_translated():
    for name in ("Navaran", "Faceless One", "Lannis", "Dagger", "Snap Gate", "Viribus", "Ignis", "Fischeran", "Whisperer"):
        assert I.tr(name) == name
    assert I.tr("Armed: Faceless One") == "Equipado: Faceless One"


def test_values_inside_texts():
    assert I.tr("Profile: Lannis") == "Perfil: Lannis"
    assert I.tr("Day Farm stopped (stopped by you) - 3 rounds done.") == "Day Farm parado (parado por você) - rodadas feitas: 3."
    assert I.tr("Armed: Dagger | Running: Ignis") == "Equipado: Dagger | Rodando: Ignis"
    assert I.tr("Version 1.0.0") == "Versão 1.0.0"


def test_ids_and_unknown_texts_stay():
    for s in ("main", "settings", "dash_cd", "#ffffff", "", "   ", "Texto que não existe"):
        assert I.tr(s) == s
    assert I.tr(None) is None and I.tr(12) == 12


def test_tabs_are_short():
    assert [I.tr_aba(t) for t in ("Main", "Mana Overlay", "Extras", "Settings", "Credit")] == \
        ["Início", "Mana", "Extras", "Config.", "Créditos"]


# every text the tool shows has a translation (the ones left out on purpose are listed here)
KEEP = {  # names of the game / of features / words players use as they are
    "Alchemy/Smith", "Appraise Sell", "Cadence", "Day Farm", "Desendra", "Dragon Sage / Faceless Dashes", "Dzin", "EMULATE TOOL",
    "Emulate Tool", "Fischeran", "Gank Ping", "Gate", "Hotbar", "Instant Menu", "KDA", "Lapidarist", "MACRO", "Macros", "Move",
    "Snap", "Snap Training", "Webhook", "Whisperer", "Wipe", "Wraith Knight", "PB cooldown", "Discord webhook", "AUTOCLICK ms",
    "3.Moves", "5.Snap spells", "6.Status", "Weapons", "Segoe UI", "Extras", "Box",  # (Box: a 24 px column)
    # our own texts, Portuguese already
    "Cooldown: segundos entre duas falas quaisquer", "Falas sozinhas: no máximo a cada (segundos)", "Testar fala",
}


def _extracted():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ui_strings.py")], capture_output=True, cwd=ROOT,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    import json
    return json.loads(out.stdout.decode("utf-8"))


def _is_text(s):
    """A text for people (not an id like 'dash_cd', a colour, a font or a cursor name)."""
    if re.fullmatch(r"[a-z0-9_]+|#[0-9a-fA-F]{6}|[a-z]+[0-9]*", s.strip()):
        return False
    return bool(re.search(r"[A-Za-z]{2}", s))


def test_every_fixed_text_is_translated():
    d = _extracted()
    missing = [s for s in d["fixed"] if _is_text(s) and s not in KEEP and I.tr(s) == s
               and not re.search(r"[ãçéêíóõúâ]", s)]           # (our own texts are Portuguese already)
    assert missing == [], missing


TPL_KEEP = {"kda_{}", "{}  -  I am {} {}", "PERF (share of one core): {} | total {}%", "Auto Bard badge: {}", "Autoclicker badge: {}",
            "Manufaktur font not found - using {}. Put Manufaktur.ttf next to this program (or install it) and restart.",
            "Saved {} pictures (bar seen: {}): {}", "Saved {} pictures ({}x{}, bar seen: {}): {}", "POTION KEY: {}",
            "Item boxes couldn't be drawn: {}: {}", "Potion effect icons couldn't be drawn: {}: {}", "Navaran speech bubbles off: {}",
            "Gank Ping: {}", "Snap Training: {}", "Status: {}"}      # (the same in Portuguese)


def test_every_text_with_values_is_translated():
    d = _extracted()
    missing = []
    for t in d["templates"]:
        if t in TPL_KEEP or not _is_text(t.replace("{}", "")):
            continue
        sample = t.replace("{{", "{").replace("}}", "}").replace("{}", "Xx1")
        if I.tr(sample) == sample:
            missing.append(t)
    assert missing == [], missing


def test_on_screen_through_tkinter():
    import tkinter as tk
    I.instalar(tk)
    try:
        r = tk.Tk()
    except tk.TclError:
        return                                          # (no screen)
    try:
        r.withdraw()
        lab = tk.Label(r, text="Settings")
        assert lab.cget("text") == "Configurações"
        lab.config(text="Armed: Dagger")
        assert lab.cget("text") == "Equipado: Dagger"
        cv = tk.Canvas(r)
        it = cv.create_text(5, 5, text="Tracking")
        assert cv.itemcget(it, "text") == "Rastreando"
        cv.itemconfigure(it, text="Lannis")
        assert cv.itemcget(it, "text") == "Lannis"
        b = tk.Label(r, text="Share Config", font=("Consolas", -11, "bold"))
        I.fit(b, ("Consolas", -11, "bold"), 90)
        assert b.cget("text") == "Compartilhar configuração"
        assert str(b.cget("font")) != "Consolas -11 bold"        # got smaller to fit 90 px
    finally:
        r.destroy()


def test_build_puts_the_dictionary_in_the_exe():
    bat = open(os.path.join(ROOT, "build_exe.bat"), encoding="utf-8").read()
    assert "--include-data-files=emulate_i18n_pt.json=emulate_i18n_pt.json" in bat


def test_english_shows_the_original_texts():
    try:
        I.definir("en")
        assert I.idioma() == "en"
        assert I.tr("Settings") == "Settings" and I.tr("Armed: Dagger") == "Armed: Dagger"
        assert I.tr_aba("Main") == "Main"
        I.definir("pt")
        assert I.tr("Settings") == "Configurações" and I.tr_aba("Main") == "Início"
    finally:
        I.definir("pt")


def test_a_text_of_several_lines_is_translated_line_by_line():
    assert I.tr("How to set this up\n\n4. Press Start/Stop") == "Como configurar\n\n4. Aperte Ligar/Parar"
    assert I.tr("first slot 54x53 at (537, 1014), step 72px\nSlots seen on the screen: none found  (10 looks/s, last 0.1s ago)") == \
        "primeiro slot 54x53 em (537, 1014), passo 72px\nSlots vistos na tela: nenhum  (10 olhadas/s, última há 0.1s)"
    assert I.tr("Lannis\nDagger") == "Lannis\nDagger"


def test_our_own_texts_are_english_in_the_code():
    """English mode = the whole tool in English: no Portuguese literal in the code the UI shows (the Navaran's lines are JSON)."""
    d = _extracted()
    pt = [s for s in d["fixed"] + d["templates"] if re.search(r"[ãçéêíóõúâáà]", s)]
    assert pt == [], pt
