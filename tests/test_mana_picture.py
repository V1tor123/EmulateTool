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


GAME = ((100, 101, 500, 899), (130, 131, 500, 899))             # the game's two rails on the screen


def _screen_y(geo, zone, pct):
    return CI.pct_to_y(dict(geo, zone=zone), pct)


def test_grey_frame_rails_centre_on_the_game_rails():
    geo = CI.fit_mana(GAME, grey_frame_picture())
    sx = geo["w"] / 1000.0
    assert abs(geo["x"] + 412 * sx - 100.5) < 0.01              # left rail centre (407..417) on the game's left rail
    assert abs(geo["x"] + 468 * sx - 130.5) < 0.01              # right rail centre (463..473) on the game's right rail


def test_grey_frame_covers_the_whole_game_frame():
    geo = CI.fit_mana(GAME, grey_frame_picture())
    ref = CI.fit_mana(GAME, CI.default_mana_image())             # where the built-in picture's frame (= the game's) goes
    sy = geo["h"] / 1000.0
    assert abs(geo["y"] + 225 * sy - ref["y"]) < 0.01           # frame top on the game frame's top
    assert abs(geo["y"] + 826 * sy - (ref["y"] + ref["h"])) < 0.01


def test_grey_frame_100_and_0_match_the_built_in_picture():
    img = CI.default_mana_image()
    geo, ref = CI.fit_mana(GAME, grey_frame_picture()), CI.fit_mana(GAME, img)
    zone = CI.mana_picture_zone(grey_frame_picture())
    for pct in (100, 50, 0):
        assert abs(_screen_y(geo, zone, pct) - _screen_y(ref, CI.DEFAULT_MANA["zone"], pct)) < 0.05, pct


def test_grey_frame_inner_is_between_the_rails():
    lo, hi = CI.mana_inner(grey_frame_picture())
    assert abs(lo - 419 / 1000.0) < 1e-9 and abs(hi - 462 / 1000.0) < 1e-9


def test_zone_of_picture_follows_the_frame():
    z0, z1 = CI.DEFAULT_MANA["zone"]
    assert CI.mana_picture_zone(grey_frame_picture()) == [round((225 + z0 * 601) / 1000.0, 4),
                                                         round((225 + z1 * 601) / 1000.0, 4)]


def test_zone_of_frameless_picture_is_default():
    assert CI.mana_picture_zone(Image.new("RGBA", (50, 300), (200, 200, 200, 255))) == [0.02, 0.98]


def test_orange_default_picture_unchanged():
    assert CI.image_rails(CI.default_mana_image()) == ((4, 5, 2, 341), (36, 37, 2, 341))


def game_screen():
    """A screen with the game's mana bar: two orange rails (x 100-101 / 130-131, y 500..899) and its caps (the ornaments
    above / below the rails, here 15 rows each, a bit wider than the rails)."""
    rgb = np.full((1100, 400, 3), (90, 120, 60), dtype=np.uint8)          # grass
    rgb[500:900, 100:102] = CI.RAIL
    rgb[500:900, 130:132] = CI.RAIL
    rgb[485:500, 97:135] = CI.RAIL
    rgb[900:915, 97:135] = CI.RAIL
    return rgb


def test_game_frame_rows_include_the_caps():
    assert CI.game_frame_rows(game_screen(), GAME[0], GAME[1]) == (485, 915)


def test_game_frame_rows_without_caps_are_the_rails():
    rgb = game_screen()
    rgb[485:500] = (90, 120, 60)
    rgb[900:915] = (90, 120, 60)
    assert CI.game_frame_rows(rgb, GAME[0], GAME[1]) == (500, 900)


def test_grey_frame_fits_the_measured_game_frame():
    geo = CI.fit_mana(GAME, grey_frame_picture(), frame=(485, 915))
    sy = geo["h"] / 1000.0
    assert abs(geo["y"] + 225 * sy - 485) < 0.01
    assert abs(geo["y"] + 826 * sy - 915) < 0.01


def test_fit_zone_puts_100_and_0_on_the_game_lines():
    img = grey_frame_picture()
    geo = CI.fit_mana(GAME, img, frame=(485, 915))
    zone = CI.mana_fit_zone(GAME, geo)
    ref = CI.fit_mana(GAME, CI.default_mana_image())
    for pct in (100, 50, 0):
        assert abs(_screen_y(geo, zone, pct) - _screen_y(ref, CI.DEFAULT_MANA["zone"], pct)) < 0.05, pct


def test_frame_fractions_of_a_grey_frame():
    assert CI.mana_frame_fractions(grey_frame_picture()) == [0.407, 0.225, 0.474]


def test_frame_fractions_of_the_built_in_picture_is_none():
    assert CI.mana_frame_fractions(CI.default_mana_image()) is None


def test_percent_sits_right_above_the_frame_not_the_picture():
    m = {"x": -200.0, "y": 600.0, "w": 600.0, "h": 760.0, "zone": [0.23, 0.82], "frame": [0.407, 0.225, 0.474]}
    x, y, w, h = CI.pct_follow_rect(m)
    centre = -200.0 + 600.0 * (0.407 + 0.474) / 2.0
    assert abs((x + w / 2.0) - centre) < 0.01
    assert abs((y + h) - (600.0 + 760.0 * 0.225 - 2.0)) < 0.01


def test_percent_without_frame_unchanged():
    m = {"x": 15.0, "y": 551.0, "w": 56.0, "h": 359.0, "zone": [0.0191, 0.9844]}
    assert CI.pct_follow_rect(m) == (15.0 + 28.0 - 25.2, 551.0 - 22.0, 50.4, 20.0)


def test_frame_survives_save_and_load(tmp_path, monkeypatch):
    import json
    f = tmp_path / "cfg.json"
    f.write_text(json.dumps({"mana": {"x": 1, "y": 2, "w": 300, "h": 400, "image": "a.png", "zone": [0.2, 0.8],
                                      "frame": [0.4, 0.2, 0.5]}}), encoding="utf-8")
    monkeypatch.setattr(CI, "CONFIG_FILE", str(f))
    assert CI.load_cfg()["mana"]["frame"] == [0.4, 0.2, 0.5]


def tapered_frame_picture():
    """Like the user's art: a narrow nub on top (rows 218-223), the frame gets wide at row 226, the same at the bottom."""
    a = np.array(grey_frame_picture())
    a[218:226, 400:480] = 0
    a[218:224, 437:443] = (116, 110, 109, 255)                 # the nub
    a[224:226, 420:460] = (116, 110, 109, 255)                 # getting wider
    a[226:230, 406:475] = (116, 110, 109, 255)                 # the wide cap
    a[820:824, 406:475] = (116, 110, 109, 255)
    a[824:832, 400:480] = 0
    a[824:832, 437:443] = (116, 110, 109, 255)
    return Image.fromarray(a, "RGBA")


def test_art_frame_rows_skip_the_nub():
    img = tapered_frame_picture()
    assert CI._frame_rows(img, CI.image_rails(img)) == (226, 824)


def test_game_frame_rows_use_the_wide_cap_row():
    rgb = game_screen()
    rgb[485:500] = (90, 120, 60)
    rgb[497, 108:124] = CI.RAIL                                 # a narrow top row ...
    rgb[498:500, 97:135] = CI.RAIL                              # ... then the wide cap
    assert CI.game_frame_rows(rgb, GAME[0], GAME[1])[0] == 498
