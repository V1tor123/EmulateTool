import base64
import colorsys
import io
import os
import sys
import types

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import emulate_theme as T  # noqa: E402
import scroom_assets  # noqa: E402


def _decode(png):
    s = "".join(png) if isinstance(png, (tuple, list)) else png
    return Image.open(io.BytesIO(base64.b64decode(s)))


def _hsv(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360.0, s, v


def _lum(hexc):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _namespace():
    ns = {"OKGREEN": "#4f8a2b", "VIR_BOX": "#8ec8ff", "GREEN_BOX": "#a3d484",
          "PARCH": "#d7cbbf", "GREYT": "#b1a79d", "BROWN": "#423529", "TAN": "#d8bca1", "TAN_HI": "#e8d2bb",
          "TAN_DN": "#c4a688", "ORANGE": "#e8ad72", "CREAM": "#ffdda2", "DIM": "#8d8379"}
    return ns


def _art():
    return types.SimpleNamespace(**{k: getattr(scroom_assets, k) for k in dir(scroom_assets) if not k.startswith("_")})


def test_key_color_pixels_untouched():
    src = _decode(scroom_assets.BG_PNG).convert("RGB")
    out = T.recolor_image(src).convert("RGB")
    key = np.array(T.KEY)
    a = np.all(np.asarray(src) == key, axis=-1)
    b = np.all(np.asarray(out) == key, axis=-1)
    assert a.any()
    assert np.array_equal(a, b)


def test_paper_turns_green():
    h, s, v = _hsv(T.recolor_hex("#d7cbbf"))
    assert 75 <= h <= 95
    assert abs(v - _hsv("#d7cbbf")[2]) <= 0.01


def test_gem_turns_emerald():
    h, _, _ = _hsv(T.recolor_hex("#790000"))
    assert 130 <= h <= 150


def test_wood_turns_moss():
    h, _, v = _hsv(T.recolor_hex("#e8ad72"))
    assert 50 <= h <= 60
    assert v < 0.6


def test_text_contrast():
    text = T.recolor_hex("#423529")
    assert _contrast(text, T.recolor_hex("#d7cbbf")) >= 4.5
    assert _contrast(text, T.recolor_hex("#d8bca1")) >= 4.5


def test_semantic_colors_untouched():
    ns, art = _namespace(), _art()
    before = dict(ns)
    red_before = art.RED_PNG
    T.apply(art, ns)
    for k in ("OKGREEN", "VIR_BOX", "GREEN_BOX"):
        assert ns[k] == before[k]
    for k in T.THEMED_NAMES:
        assert ns[k] != before[k], k
    assert art.RED_PNG == red_before


def test_recolor_any_size():
    rng = np.random.default_rng(1)
    for w, h in ((1, 1), (7, 3), (400, 1100)):
        img = Image.fromarray(rng.integers(0, 256, (h, w, 3), dtype=np.uint8), "RGB")
        out = T.recolor_image(img)
        assert out.size == (w, h) and out.mode == "RGB"
    rgba = Image.new("RGBA", (5, 4), (200, 150, 100, 128))
    out = T.recolor_image(rgba)
    assert out.mode == "RGBA" and out.getpixel((0, 0))[3] == 128


def test_apply_sets_bg_png():
    ns, art = _namespace(), _art()
    T.apply(art, ns)
    assert isinstance(art.BG_PNG, str)
    assert _decode(art.BG_PNG).size == tuple(art.BG_SIZE)


def test_head_image():
    im = T.head_image(74)
    assert im.mode == "RGBA" and im.size == (74, 74)
    assert im.getpixel((0, 0))[3] == 0
    c = im.getpixel((37, 37))
    assert c[3] == 255 and c[:3] in ((0xb8, 0x91, 0x5c), (0x0d, 0x0d, 0x0b))


def test_macros_icon():
    im = T.macros_icon(56)
    assert im.mode == "RGBA" and im.size == (56, 56)
    assert im.getpixel((0, 0))[3] == 0 and im.getpixel((28, 28))[3] >= 240


def test_macros_icon_is_used_in_the_menu_and_page():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CooldownIndicator.py"),
               encoding="utf-8").read()
    assert 'self.extra_icons["macros"] = ui_img(emulate_theme.macros_icon(56))' in src
    assert '("macros", "Macros", "macros")' in src
    assert "emulate_theme.macros_icon(40)" in src
