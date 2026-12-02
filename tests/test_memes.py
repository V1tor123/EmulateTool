import random
import types

import emulate_ui as U


def test_banner_says_a_line_then_goes_back():
    b = U.Banner.__new__(U.Banner)
    b.mood, b.meme, b.meme_until, b.now = "open", "GG! Pode mandar o próximo currículo.", 10.0, 5.0
    assert b.caption("Tracking") == "GG! Pode mandar o próximo currículo."
    assert b.caption("Armed: Lethality") == "Armed: Lethality"          # what the tool is doing always wins
    b.now = 11.0
    assert b.caption("Tracking") == "Tracking"
