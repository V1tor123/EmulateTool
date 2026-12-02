"""Emulate Tool: the "Pure White Navaran" theme (white and light grey everywhere, a white Navaran face).

Applied at start-up on top of the upstream art (scroom_assets) and colour constants, so a new upstream picture gets the
theme too. Only the frame art and the UI colours change; the on/off colours (OKGREEN, red/green icons) stay as they are.
(It was the green "Pantano" theme up to 1.3.7.5.)
"""
import base64
import io

import numpy as np
from PIL import Image

KEY = (0xFE, 0x00, 0xFE)            # the see-through colour of the window art: never touched
THEMED_NAMES = ("PARCH", "GREYT", "BROWN", "TAN", "TAN_HI", "TAN_DN", "ORANGE", "CREAM", "DIM")

# The Lesser Navaran's head (16x16), after the wiki picture Lnav_new.png. '.' = see-through.
HEAD_PALETTE = {"K": (0x7d, 0x7d, 0x7d), "S": (0xf4, 0xf4, 0xf4), "L": (0xff, 0xff, 0xff), "D": (0xdc, 0xdc, 0xdc),
                "R": (0xe8, 0xe8, 0xe8), "E": (0x1e, 0x1e, 0x1e), "M": (0x6a, 0x6a, 0x6a)}     # a white, neutral face
NOTICE_DARK = "#5c5c5c"             # the "What's New?" panel (white text on it): neutral grey instead of brown
HEAD_ROWS = (
    "................",
    ".KKKKKKKKKKKKKK.",
    ".KLLLLLLLLLLLLK.",
    ".KLLLLLLLLLLLLK.",
    ".KSSSSSSSSSSRRK.",
    ".KSSSSSSSSSSRRK.",
    ".KSSSEESSEESRRK.",
    ".KSSSEESSEESRRK.",
    ".KSSSSSSSSSSRRK.",
    ".KSSSSSSSSSSRRK.",
    ".KSSSSSMMSSSRRK.",
    ".KSSSSSSSSSSRRK.",
    ".KDDDDDDDDDDDDK.",
    ".KDDDDDDDDDDDDK.",
    ".KKKKKKKKKKKKKK.",
    "................",
)


def _rgb_to_hsv(rgb):
    """float array (..., 3) in 0..1 -> h in degrees, s, v."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(axis=-1), rgb.min(axis=-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.where(mx > 0, mx, 1), 0.0)
    dd = np.where(d > 0, d, 1)
    h = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60.0
    h = np.where(d > 0, h, 0.0)
    return h, s, mx


def _hsv_to_rgb(h, s, v):
    c = v * s
    hp = (h % 360.0) / 60.0
    x = c * (1 - np.abs(hp % 2 - 1))
    z = np.zeros_like(h)
    i = np.floor(hp).astype(int) % 6
    r = np.choose(i, [c, x, z, z, x, c])
    g = np.choose(i, [x, c, c, x, z, z])
    b = np.choose(i, [z, z, x, c, c, x])
    m = v - c
    return np.stack([r + m, g + m, b + m], axis=-1)


def _recolor_array(rgb8):
    """uint8 array (..., 3) -> the white theme: every colour becomes a grey (first match wins).
    red (the gem) -> pearl white; dark (outlines) -> a soft grey; anything else -> white / light grey by brightness. (The text colour
    BROWN is set on its own in apply: it stays dark.)"""
    rgb = rgb8.astype(np.float64) / 255.0
    h, s, v = _rgb_to_hsv(rgb)
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    keep = np.all(rgb8 == np.array(KEY, dtype=np.uint8), axis=-1)
    red = ~keep & ((h < 15) | (h > 345)) & (s > 0.5)
    dark = ~keep & ~red & (v < 0.35)
    grey = 0.62 + 0.38 * np.power(np.clip(lum, 0.0, 1.0), 0.8)
    grey = np.where(red, 0.75 + 0.25 * v, np.where(dark, 0.36 + v * 0.6, grey))      # outlines: soft grey, not black
    g8 = np.clip(np.rint(grey * 255.0), 0, 255).astype(np.uint8)
    out = np.stack([g8, g8, g8], axis=-1)
    out[keep] = rgb8[keep]
    return out


def recolor_image(img):
    """A picture in the Pantano colours: same size and mode (RGB or RGBA; alpha kept)."""
    rgba = img.mode == "RGBA"
    arr = np.asarray(img.convert("RGBA" if rgba else "RGB")).copy()
    arr[..., :3] = _recolor_array(arr[..., :3])
    return Image.fromarray(arr, "RGBA" if rgba else "RGB")


def recolor_hex(color):
    """'#rrggbb' -> the same colour in the Pantano theme."""
    c = str(color).lstrip("#")
    px = np.array([[[int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)]]], dtype=np.uint8)
    r, g, b = _recolor_array(px)[0, 0]
    return "#%02x%02x%02x" % (r, g, b)


HEAD_MOODS = {                       # rows that change for each face (the rest is HEAD_ROWS)
    "open": {},
    "blink": {6: ".KSSSSSSSSSSRRK.", 7: ".KSSSEESSEESRRK."},          # eyes half shut: one row
    "sleep": {6: ".KSSSSSSSSSSRRK.", 7: ".KSSEEESEEESRRK.", 10: ".KSSSSSMMSSSRRK."},   # closed eyes, a wider line
}


def head_image(size, mood="open"):
    """The Navaran head as an RGBA picture of size x size (pixel art, scaled without smoothing). mood: open / blink / sleep."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rows = list(HEAD_ROWS)
    for i, r in HEAD_MOODS.get(mood, {}).items():
        rows[i] = r
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), HEAD_PALETTE[ch] + (255,))
    return im.resize((int(size), int(size)), Image.NEAREST)


def apply(art_module, namespace):
    """Theme the window art (art_module.BG_PNG) and the colour constants named in THEMED_NAMES."""
    raw = art_module.BG_PNG
    raw = "".join(raw) if isinstance(raw, (tuple, list)) else raw
    bg = recolor_image(Image.open(io.BytesIO(base64.b64decode(raw))).convert("RGB"))
    buf = io.BytesIO()
    bg.save(buf, "PNG")
    art_module.BG_PNG = base64.b64encode(buf.getvalue()).decode("ascii")
    for name in THEMED_NAMES:
        if name in namespace:
            namespace[name] = recolor_hex(namespace[name])
    if "PARCH" in namespace:                                  # tabs / buttons: a little darker than the page, so they stand out
        p = int(namespace["PARCH"][1:3], 16)
        g = lambda d: "#%02x%02x%02x" % ((max(0, min(255, p + d)),) * 3)
        for name, d in (("TAN", -18), ("TAN_HI", 8), ("TAN_DN", -33)):
            if name in namespace:
                namespace[name] = g(d)
    for name, col in (("CREAM", "#ffffff"), ("DIM", "#696969"), ("GREYT", "#9a9a9a"), ("BROWN", "#3c3c3c")):   # (BROWN = the text)
        if name in namespace:
            namespace[name] = col
    if "MASCOT_PNG" in namespace:                             # the little figure shown while the window is hidden: the Navaran head
        buf = io.BytesIO()
        head_image(48).save(buf, "PNG")                       # (16 x 16 pixel art, 3x: shown at its own size, so it stays sharp)
        namespace["MASCOT_PNG"] = base64.b64encode(buf.getvalue()).decode("ascii")
        namespace["MASCOT_SCALE"] = 1.0


# The Macros icon (Extras > Automation > Macros): the user's "Emblema Neon de Automação Orbital", 112 x 112.
MACROS_ICON_PNG = (
    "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"
)


def macros_icon(size):
    """The Macros icon as an RGBA picture of size x size."""
    im = Image.open(io.BytesIO(base64.b64decode("".join(MACROS_ICON_PNG)))).convert("RGBA")
    return im if im.size == (size, size) else im.resize((int(size), int(size)), Image.LANCZOS)
