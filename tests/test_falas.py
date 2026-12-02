import json
import os
import random

import emulate_falas as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def falas(seed=1):
    return F.Falas(F.carregar(), random.Random(seed))


def test_all_four_personalities_with_every_situation():
    f = falas()
    assert [k for k, _ in f.personalidades()][:4] == ["navaran", "debochado", "caotico", "tryhard"]
    for k, _ in f.personalidades():
        for cat in F.SITUACOES:
            assert f.data["personalidades"][k]["falas"].get(cat), (k, cat)


def test_the_users_lines_and_the_spec_lines_are_there():
    d = F.carregar()["personalidades"]
    assert "Se eu quisesse paz, não teria escolhido Gaia." in d["navaran"]["falas"]["aleatorio"]
    assert "Faceless detectado. Chance de sobreviver: inexistente." in d["navaran"]["falas"]["faceless"]
    assert "Você chama isso de combate?" in d["debochado"]["falas"]["aleatorio"]
    assert "GAIA ESTÁ ME CHAMANDO!" in d["caotico"]["falas"]["aleatorio"]
    assert "Cada segundo importa." in d["tryhard"]["falas"]["aleatorio"]
    assert "Agora sim, estamos preparados." in d["navaran"]["falas"]["hotbar"]
    assert "Gaia está particularmente silenciosa hoje." in d["tryhard"]["falas"]["ocioso"]


def test_lines_fit_the_bubble():
    for p in F.carregar()["personalidades"].values():
        for lst in p["falas"].values():
            for line in lst:
                assert len(line) <= 80, line


def test_never_the_same_line_twice_in_a_row():
    f = falas()
    last = None
    for _ in range(300):
        line = f.linha("navaran", "hotbar")
        assert line != last
        last = line


def test_situation_lines_come_from_that_situation():
    f = falas()
    for _ in range(20):
        assert f.linha("tryhard", "erro") in f.data["personalidades"]["tryhard"]["falas"]["erro"]


def test_unknown_personality_or_situation_falls_back():
    f = falas()
    assert f.linha("nao_existe", "nao_existe") in f.data["personalidades"]["navaran"]["falas"]["aleatorio"]


def test_faceless_profile_hears_faceless_lines_more():
    f = falas(3)
    fl = set(f.data["personalidades"]["navaran"]["falas"]["faceless"])
    n = sum(f.linha("navaran", "aleatorio", perfil="Faceless One") in fl for _ in range(400))
    assert n > 100                                     # ~40 % (plus the odd normal pick)
    n = sum(f.linha("navaran", "aleatorio", perfil="Lannis") in fl for _ in range(400))
    assert n == 0


def test_cooldown_between_any_two_lines():
    f = falas()
    assert f.evento("hotbar", 100.0, "navaran", cooldown=30) is not None
    assert f.evento("erro", 110.0, "navaran", cooldown=30) is None        # too soon
    assert f.evento("erro", 131.0, "navaran", cooldown=30) is not None


def test_random_lines_come_now_and_then():
    f = falas()
    said = [t for t in range(0, 3600) if f.devida(float(t), "navaran", (90, 240), 30)]
    assert 12 <= len(said) <= 42                       # one every 90..240 s over an hour
    gaps = [b - a for a, b in zip(said, said[1:])]
    assert min(gaps) >= 90


def test_a_situation_line_pushes_the_next_random_one_back():
    f = falas()
    f.devida(0.0, "navaran", (90, 90), 30)           # (arms the timer: first random line at 90)
    assert f.evento("hotbar", 80.0, "navaran", 30)
    assert f.devida(90.0, "navaran", (90, 90), 30) is None
    assert f.devida(171.0, "navaran", (90, 90), 30) is not None


def test_try_a_line_ignores_the_cooldown():
    f = falas()
    f.evento("hotbar", 100.0, "navaran", 30)
    assert f.testar("caotico", 101.0) in f.data["personalidades"]["caotico"]["falas"]["aleatorio"]


def test_extra_file_next_to_the_exe_adds_lines_and_personalities(tmp_path):
    (tmp_path / "emulate_falas.json").write_text(json.dumps({"personalidades": {
        "navaran": {"falas": {"aleatorio": ["Fala nova do amigo."]}},
        "sabio": {"nome": "Sábio", "falas": {"aleatorio": ["Calma, jovem."]}}}}), encoding="utf-8")
    d = F.carregar(str(tmp_path))
    assert "Fala nova do amigo." in d["personalidades"]["navaran"]["falas"]["aleatorio"]
    assert "Se eu quisesse paz, não teria escolhido Gaia." in d["personalidades"]["navaran"]["falas"]["aleatorio"]
    f = F.Falas(d, random.Random(1))
    assert ("sabio", "Sábio") in f.personalidades()
    assert f.linha("sabio", "hotbar") == "Calma, jovem."   # (no hotbar lines of its own: its random ones)


def test_broken_extra_file_is_ignored(tmp_path):
    (tmp_path / "emulate_falas.json").write_text("{ isso não é json", encoding="utf-8")
    assert F.carregar(str(tmp_path))["personalidades"]["navaran"]["falas"]["aleatorio"]


def test_watcher_game_left_and_idle():
    w = F.Observador()
    assert w.feed(0.0, game_front=True, idle=0) is None
    assert w.feed(5.0, game_front=False, idle=0) is None             # only a few seconds of play: no line
    w.feed(10.0, game_front=True, idle=0)
    assert w.feed(40.0, game_front=True, idle=0) is None
    assert w.feed(41.0, game_front=False, idle=0) == "jogo_fora"
    assert w.feed(42.0, game_front=False, idle=0) is None             # once
    assert w.feed(400.0, game_front=False, idle=F.OCIOSO_SEG + 1) == "ocioso"
    assert w.feed(500.0, game_front=False, idle=F.OCIOSO_SEG + 100) is None   # once per quiet spell
    w.feed(501.0, game_front=False, idle=1)
    assert w.feed(900.0, game_front=False, idle=F.OCIOSO_SEG + 1) == "ocioso"


def test_tool_messages_to_situations():
    c = F.situacao_da_mensagem
    assert c("Hotbar found", "Hotbar found") == "hotbar"
    assert c("Mana bar found - the picture now sits on it.", "Mana bar") == "hotbar"
    assert c("Ready - tracking is always on. Profile: Lannis.", None) == "config"
    assert c("Profile: Lannis", "Profile: Lannis") == "perfil"
    assert c("Macro 'x' saved", "Macro saved") == "macro"
    assert c("3 macro(s) added to Lannis", "Macros added") == "macro"
    assert c("OVERLAY ERROR:\nTraceback ...", None) == "erro"
    assert c("Tesseract couldn't read the hotbar (x).", "Read failed") == "erro"
    assert c("Mark added: press its Key button", "Mark added") is None


def test_build_puts_the_lines_in_the_exe():
    bat = open(os.path.join(ROOT, "build_exe.bat"), encoding="utf-8").read()
    assert "--include-data-files=emulate_falas.json=emulate_falas.json" in bat


def test_lines_exist_before_the_ui_is_built():
    """Settings shows the personality: App.falas must exist before build_ui() (1.0.0 crashed on start without it)."""
    import os
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CooldownIndicator.py"), encoding="utf-8").read()
    init = src[src.index("    def __init__(self):\n        self.cfg = load_cfg()"):]
    assert init.index("self.falas = emulate_falas.Falas(") < init.index("        self.build_ui()\n")
