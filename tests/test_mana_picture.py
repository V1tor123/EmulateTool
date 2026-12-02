"""A custom mana-overlay picture whose frame is NOT the game's orange (e.g. a grey frame drawn next to a character, with a lot
of see-through space around it, like the user's old ManaOverlay PNG) must still be fitted by its frame."""
import numpy as np
from PIL import Image

import CooldownIndicator as CI


def grey_frame_picture():
    a = np.zeros((1000, 1000, 4), dtype=np.uint8)              # see-through square
    a[225:826, 407:418] = (116, 110, 109, 255)                  # left rail (grey, 11 px)
    a[225:826, 463:474] = (116, 110, 109, 255)                  # right rail
    a[300:340, 418:463] = (0, 0, 0, 191)                        # a dark half see-through block inside the bar
    a[100:900, 520:690] = (180, 150, 140, 200)                  # a "character" next to the bar (not fully opaque)
    return Image.fromarray(a, "RGBA")


def test_grey_frame_rails_found():
    r = CI.image_rails(grey_frame_picture())
    assert r is not None
    (la, lb, lya, lyb), (ra, rb, rya, ryb) = r
    assert (la, lb) == (407, 417) and (ra, rb) == (463, 473)
    assert lya == 225 and lyb == 825


def test_grey_frame_fit_scales_by_the_frame():
    game = ((100, 101, 500, 899), (130, 131, 500, 899))        # the game's two rails on the screen
    geo = CI.fit_mana(game, grey_frame_picture())
    sx = 30.0 / (463 - 407)
    assert abs(geo["w"] - 1000 * sx) < 0.01                    # the whole picture keeps its size relative to the frame
    assert abs(geo["x"] - (100 - 407 * sx)) < 0.01             # and its frame lands on the game's frame


def test_grey_frame_inner_is_between_the_rails():
    lo, hi = CI.mana_inner(grey_frame_picture())
    assert abs(lo - 419 / 1000.0) < 1e-9 and abs(hi - 462 / 1000.0) < 1e-9


def test_zone_of_picture_follows_the_frame():
    assert CI.mana_picture_zone(grey_frame_picture()) == [0.225, 0.826]


def test_zone_of_frameless_picture_is_default():
    assert CI.mana_picture_zone(Image.new("RGBA", (50, 300), (200, 200, 200, 255))) == [0.02, 0.98]


def test_orange_default_picture_unchanged():
    assert CI.image_rails(CI.default_mana_image()) == ((4, 5, 2, 341), (36, 37, 2, 341))
