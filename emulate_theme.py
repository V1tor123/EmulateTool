"""Emulate Tool: the Navaran "Pantano" (swamp) theme.

Applied at start-up on top of the upstream art (scroom_assets) and colour constants, so a new upstream picture gets the
theme too. Only the frame art and the UI colours change; the on/off colours (OKGREEN, red/green icons) stay as they are.
"""
import base64
import io

import numpy as np
from PIL import Image

KEY = (0xFE, 0x00, 0xFE)            # the see-through colour of the window art: never touched
THEMED_NAMES = ("PARCH", "GREYT", "BROWN", "TAN", "TAN_HI", "TAN_DN", "ORANGE", "CREAM", "DIM")

# The Lesser Navaran's head (16x16), after the wiki picture Lnav_new.png. '.' = see-through.
HEAD_PALETTE = {"K": (0x1c, 0x19, 0x0e), "S": (0xb8, 0x91, 0x5c), "L": (0xc9, 0xa3, 0x6c), "D": (0x9c, 0x7a, 0x47),
                "R": (0xa8, 0x84, 0x4f), "E": (0x0d, 0x0d, 0x0b), "M": (0x30, 0x24, 0x0d)}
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
    """uint8 array (..., 3) -> recoloured uint8 array (rules first-match-wins, see the design doc)."""
    rgb = rgb8.astype(np.float64) / 255.0
    h, s, v = _rgb_to_hsv(rgb)
    nh, ns, nv = h.copy(), s.copy(), v.copy()
    keep = np.all(rgb8 == np.array(KEY, dtype=np.uint8), axis=-1)
    done = keep.copy()

    red = ~done & ((h < 15) | (h > 345)) & (s > 0.5)
    nh[red] = 140.0
    done |= red

    dark = ~done & (v < 0.35)
    nh[dark] = 70.0
    done |= dark

    paper = ~done & ((s < 0.32) | ((v > 0.8) & (s < 0.45)))
    nh[paper] = 85.0
    ns[paper] = np.minimum(0.35, s[paper] * 0.8 + 0.1)        # keeps the paper / tab / button difference
    nv[paper] = np.minimum(v[paper], 0.9)
    done |= paper

    wood = ~done & (h >= 20) & (h <= 50)
    nh[wood] = 55.0
    ns[wood] = s[wood] * 0.8
    nv[wood] = v[wood] * 0.62

    out = np.clip(np.rint(_hsv_to_rgb(nh, ns, nv) * 255.0), 0, 255).astype(np.uint8)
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


def head_image(size):
    """The Navaran head as an RGBA picture of size x size (pixel art, scaled without smoothing)."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(HEAD_ROWS):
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
