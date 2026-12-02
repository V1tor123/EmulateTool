import base64
import io

import numpy as np
from PIL import Image

import CooldownIndicator as CI


def ring_mask():
    return np.array(Image.open(io.BytesIO(base64.b64decode(CI.COIN_ICON_PNG["ring"]))).convert("RGBA"))[..., 3] > 0


def fresh(color):
    CI.MANA_COIN_COLOR[0] = color
    CI._coin_cache.clear()
    return np.array(CI.coin_icon("mana").convert("RGBA")).astype(int)


def test_default_mana_coin_is_still_blue():
    a = fresh("")
    ring = ring_mask() & (a[..., 3] > 0)
    r, g, b = (a[..., i][ring].mean() for i in range(3))
    assert b > r and b > g


def test_black_mana_coin_ring():
    a = fresh("#000000")
    ring = ring_mask() & (a[..., 3] > 0)
    assert a[..., :3][ring].max(axis=-1).mean() < 70              # a black ring (a little shading left so it still reads)
    inside = (~ring_mask()) & (a[..., 3] > 0)
    assert np.array_equal(a[inside], fresh("")[inside])            # the rest of the coin is untouched


def test_any_colour_mana_coin_ring():
    a = fresh("#ff0000")
    ring = ring_mask() & (a[..., 3] > 0)
    r, g, b = (a[..., i][ring].mean() for i in range(3))
    assert r > 2 * g and r > 2 * b
    fresh("")


def test_colour_is_a_saved_setting():
    assert CI.DEFAULT_SETTINGS["mana_coin_color"] == ""
