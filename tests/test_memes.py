import random
import types

import emulate_ui as U


def test_all_lines_are_there():
    total = sum(len(v) for v in U.MEME_LINES.values())
    assert total == 28
    assert "LAG. Claramente. Não aceito outras explicações." in U.MEME_LINES["morre"]
    assert "Não é skill issue, é falta de compatibilidade com meu Navaran." in U.MEME_LINES["encontra"]
    assert "Primeiro dia em Gaia? Que coincidência, último também." in U.MEME_LINES["freshie"]


def test_pick_line_comes_from_the_pool():
    rnd = random.Random(1)
    pool = {l for v in U.MEME_LINES.values() for l in v}
    assert all(U.pick_line("Solan", rnd) in pool for _ in range(50))


def test_faceless_profile_hears_faceless_lines_more():
    rnd = random.Random(2)
    n = sum(U.pick_line("Faceless", rnd) in U.MEME_LINES["faceless"] for _ in range(400))
    m = sum(U.pick_line("Solan", rnd) in U.MEME_LINES["faceless"] for _ in range(400))
    assert n > 2 * m


def test_banner_says_a_line_then_goes_back():
    b = U.Banner.__new__(U.Banner)
    b.mood, b.meme, b.meme_until, b.now = "open", "GG! Pode mandar o próximo currículo.", 10.0, 5.0
    assert b.caption("Tracking") == "GG! Pode mandar o próximo currículo."
    assert b.caption("Armed: Lethality") == "Armed: Lethality"          # what the tool is doing always wins
    b.now = 11.0
    assert b.caption("Tracking") == "Tracking"
