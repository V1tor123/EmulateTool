import os

import emulate_ui as U


def test_splash_picture(tmp_path):
    p = tmp_path / "splash.png"
    U.make_splash(str(p))
    from PIL import Image
    im = Image.open(p)
    assert im.size == (360, 200) and len(set(im.convert("RGB").getdata())) > 3


def test_close_splash_removes_the_feedback_file(tmp_path, monkeypatch):
    f = tmp_path / "onefile_4242_splash_feedback.tmp"
    f.write_text("x")
    monkeypatch.setenv("NUITKA_ONEFILE_PARENT", "4242")
    monkeypatch.setattr(U.tempfile, "gettempdir", lambda: str(tmp_path))
    assert U.close_splash() is True and not f.exists()
    assert U.close_splash() is False                       # nothing left to close (and no crash)


def test_build_shows_the_splash():
    bat = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build_exe.bat"), encoding="utf-8").read()
    assert "--onefile-windows-splash-screen-image=splash.png" in bat


def test_game_bubble_only_while_playing():
    shown = []
    b = U.GameBubble.__new__(U.GameBubble)
    b.win, b.next, b.until = None, 0.0, 0.0
    b.say = lambda text, rect, now: shown.append(text)
    b.hide = lambda: None
    b.tick(100.0, on=True, playing=False, rect=(0, 0, 1920, 1080))
    b.tick(10000.0, on=True, playing=False, rect=(0, 0, 1920, 1080))
    assert shown == []                                      # the game isn't in front: nothing on top of other windows
    b.tick(200.0, on=False, playing=True, rect=(0, 0, 1920, 1080))
    b.tick(99999.0, on=False, playing=True, rect=(0, 0, 1920, 1080))
    assert shown == []                                      # switched off
    b.next = 0.0
    b.tick(300.0, on=True, playing=True, rect=(0, 0, 1920, 1080))
    b.tick(300.0 + U.GAME_MEME_EVERY[1] + 1, on=True, playing=True, rect=(0, 0, 1920, 1080))
    assert len(shown) == 1


def test_game_bubble_sits_on_the_right_of_the_game():
    x, y = U.game_bubble_xy((100, 50, 1920, 1080), 300, 60)
    assert 100 + 1920 - 300 - 40 <= x <= 100 + 1920 - 300 and 50 + 1080 * 0.5 <= y <= 50 + 1080 * 0.8
