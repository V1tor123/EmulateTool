import types

import CooldownIndicator as CI

SRC = open(CI.__file__, encoding="utf-8").read()


def fake_app(on, song=True, focused=True):
    return types.SimpleNamespace(cfg={"settings": {"auto_bard": on}},
                                 tracker=types.SimpleNamespace(song_active=lambda: song), game_focused=lambda: focused)


def test_auto_bard_is_off_by_default():
    assert CI.DEFAULT_SETTINGS["auto_bard"] is False


def test_auto_bard_only_runs_when_turned_on():
    ab = CI.AutoBard.__new__(CI.AutoBard)
    ab.app = fake_app(False)
    assert not ab.want()                     # a song plays and the game is in front, but it is off
    ab.app = fake_app(True)
    assert ab.want()
    ab.app = fake_app(True, song=False)
    assert not ab.want()


def test_badge_text_is_kept():
    assert CI.BARD_TEXT == "Auto Bard is Active."


def test_badge_follows_bard_on():
    shown = []
    app = types.SimpleNamespace(bard_on=True, num_family="x", append_log=print, bard_spot=lambda now: (1, 2, 1.0),
                                bard_badge=types.SimpleNamespace(show=lambda *a: shown.append("show"), hide=lambda: shown.append("hide"),
                                                                 raise_top=lambda: None))
    CI.App._bard_tick(app, 100.0)
    app.bard_on = False
    CI.App._bard_tick(app, 101.0)
    assert shown == ["show", "hide"]


def test_settings_warn_that_moderation_forbids_it():
    assert "the game's moderation does NOT allow Auto Bard any more" in SRC
