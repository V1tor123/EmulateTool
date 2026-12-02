import types

from PIL import Image

import emulate_ui as U

STEPS = [["auto", "on", 30], ["tap", "3"], ["wait", 242], ["down", "-"], ["up", "-"], ["click"], ["rclick"], ["auto", "off"]]


def test_editor_rows_round_trip():
    steps, err = U.to_steps(U.to_rows(STEPS))
    assert err == "" and steps == STEPS


def test_editor_refuses_a_wrong_key_or_wait():
    assert U.to_steps([["tap", "nope"]])[0] is None
    assert "step 2" in U.to_steps([["tap", "1"], ["wait", "abc"]])[1]


def test_editor_limits_autoclick_speed():
    steps, _ = U.to_steps([["auto_on", "0"]])
    assert steps == [["auto", "on", 2]]


def test_first_window_height_is_70_percent_of_the_screen():
    assert U.first_window_height(1080, 680) == 756
    assert U.first_window_height(1440, 680) == 1008
    assert U.first_window_height(768, 680) == 680                 # never shorter than the window's minimum


def test_frame_is_see_through_outside_the_cut_corners():
    im = U.frame_art(387, 1034, (254, 0, 254), "#f0f0f0", "#9a9a9a", "#6e6e6e")
    assert im.size == (387, 1034)
    assert im.getpixel((1, 1)) == (254, 0, 254) and im.getpixel((385, 1032)) == (254, 0, 254)
    assert im.getpixel((193, 517)) != (254, 0, 254)


def test_sleeping_navaran_says_so():
    b = U.Banner.__new__(U.Banner)
    b.mood = "sleep"
    assert "Zzz" in b.caption("Tracking")
    assert b.caption("Armed: Lethality") == "Armed: Lethality"   # a real message still shows
    b.mood = "open"
    assert b.caption("Tracking") == "Tracking"


def test_pages_fill_the_page_box_of_the_frame():
    import CooldownIndicator as CI
    bottom = CI.PAGE_Y + CI.PAGE_H                                  # where the pages end (window at its drawn height)
    assert CI.WIN_H - 50 <= bottom <= CI.WIN_H - 40                  # down to the frame's page box, not 220 px above it
    im = U.frame_art(CI.WIN_W, CI.WIN_H, (254, 0, 254), "#f0f0f0", "#9a9a9a", "#6e6e6e")
    box_line = [y for y in range(CI.WIN_H - 80, CI.WIN_H) if im.getpixel((CI.WIN_W // 2, y)) == (0x9a, 0x9a, 0x9a)]
    assert box_line and abs(min(box_line) - bottom) <= 6             # the page box's bottom line is right under the pages
