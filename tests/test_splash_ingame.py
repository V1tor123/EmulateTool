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


def _fake_app(game_front, mascot_shown, on=True, in_game=True):
    import CooldownIndicator as C
    shown = []

    class B:
        def __init__(self, name): self.name = name
        def say(self, line, *a): shown.append((self.name, line))
    app = C.App.__new__(C.App)
    app.cfg = {"settings": {"memes_on": on, "meme_in_game": in_game, "meme_pos": None}, "active": ""}
    app.game_bubble, app.mascot_bubble, app.emulate_banner = B("jogo"), B("mascote"), None
    app.mascot = type("M", (), {"shown": mascot_shown, "pos": (0, 0), "size": (48, 48)})()
    app.game_focused = lambda: game_front
    app._cl_client = lambda now: (0, 0, 1920, 1080)
    return app, shown


def test_a_line_goes_on_the_game_only_while_it_is_in_front():
    app, shown = _fake_app(game_front=True, mascot_shown=False)
    app.navaran_fala("oi", 1.0)
    assert shown == [("jogo", "oi")]
    app, shown = _fake_app(game_front=False, mascot_shown=True)
    app.navaran_fala("oi", 1.0)
    assert shown == [("mascote", "oi")]                     # the game isn't in front: next to the little Navaran
    app, shown = _fake_app(game_front=True, mascot_shown=False, in_game=False)
    app.navaran_fala("oi", 1.0)
    assert shown == []                                      # "Falas também em cima do jogo" off


def test_lines_off_means_no_situation_line():
    import emulate_falas as F
    app, shown = _fake_app(game_front=True, mascot_shown=False, on=False)
    app.falas = F.Falas()
    app.navaran_situacao("hotbar")
    assert shown == []
    app.cfg["settings"]["memes_on"] = True
    app.navaran_situacao("hotbar")
    assert len(shown) == 1 and shown[0][1] in app.falas.data["personalidades"]["navaran"]["falas"]["hotbar"]


def test_game_bubble_sits_on_the_right_of_the_game():
    x, y = U.game_bubble_xy((100, 50, 1920, 1080), 300, 60)
    assert 100 + 1920 - 300 - 40 <= x <= 100 + 1920 - 300 and 50 + 1080 * 0.5 <= y <= 50 + 1080 * 0.8


def test_bubble_goes_where_you_put_it():
    # (fx, fy) = where on the game window the bubble's top-left corner goes (0..1); it stays inside the game
    assert U.game_bubble_xy((100, 50, 1000, 800), 300, 60, (0.1, 0.2)) == (200, 210)
    assert U.game_bubble_xy((100, 50, 1000, 800), 300, 60, (0.99, 0.99)) == (100 + 1000 - 300, 50 + 800 - 60)
    assert U.game_bubble_xy((100, 50, 1000, 800), 300, 60, None) == U.game_bubble_xy((100, 50, 1000, 800), 300, 60)
    assert U.game_bubble_xy((100, 50, 1000, 800), 300, 60, "lixo") == U.game_bubble_xy((100, 50, 1000, 800), 300, 60)


def test_bubble_position_round_trip():
    rect = (100, 50, 1000, 800)
    fx, fy = U.bubble_fraction(rect, 400, 450)
    assert U.game_bubble_xy(rect, 300, 60, (fx, fy)) == (400, 450)


def test_lines_switch_off_everywhere():
    class App:
        cfg = {"settings": {"memes_on": False}, "active": ""}
    assert U.lines_on(App()) is False
    App.cfg["settings"]["memes_on"] = True
    assert U.lines_on(App()) is True
    assert U.lines_on(object()) is True                     # (no settings yet: the default, on)


def test_banner_quiet_when_lines_are_off():
    class App:
        cfg = {"settings": {"memes_on": False}, "active": ""}
        def game_focused(self): return True
    b = U.Banner.__new__(U.Banner)
    b.app, b.mood, b.meme, b.meme_until, b.next_meme, b.now, b.next_blink = App(), "open", "", 0.0, 0.0, 0.0, 0.0
    b.cv = type("C", (), {"itemconfigure": lambda *a, **k: None})()
    b.head_item, b.faces = 1, {"open": 1, "blink": 2, "sleep": 3}
    for t in range(0, 100000, 50):
        b.tick(float(t))
    b.say_now(5.0)
    assert b.meme == "" and b.caption("Tracking") == "Tracking"


def test_a_line_never_makes_a_new_window():
    # a new window for every line took the focus from Roblox (fullscreen left, the taskbar showed): one window, shown / hidden
    import inspect
    for cls in (U.GameBubble, U.MascotBubble):
        assert "Toplevel" not in inspect.getsource(cls.say) and "destroy" not in inspect.getsource(cls.hide)


def test_settings_have_the_switch_and_the_place():
    import CooldownIndicator as C
    assert C.DEFAULT_SETTINGS["memes_on"] is True and C.DEFAULT_SETTINGS["meme_pos"] is None
    src = open(C.__file__, encoding="utf-8").read()
    assert '"memes_on", wrap=230)' in src and "self.place_meme_bubble" in src and "self.reset_meme_bubble" in src


def test_window_drag_moves_at_once():
    # Tk's geometry("+x+y") only moves the window when Tk is idle: while you drag, the mouse events and the 33 ms
    # tick keep it busy, so the window trailed behind the cursor. The drag moves it through Windows right away.
    import inspect
    import CooldownIndicator as C
    src = inspect.getsource(C.App.drag_move)
    assert "emulate_ui.move_now(self.root" in src
    calls = []
    class FakeU:
        def GetParent(self, h): return 0
        def SetWindowPos(self, *a): calls.append(a); return 1
    class W:
        def winfo_id(self): return 77
    old = U._u32
    U._u32 = lambda: FakeU()
    try:
        assert U.move_now(W(), 10, 20) is True
    finally:
        U._u32 = old
    assert calls == [(77, 0, 10, 20, 0, 0, 0x1 | 0x4 | 0x10)]       # NOSIZE | NOZORDER | NOACTIVATE
