import CooldownIndicator as CI


def make(loaded_after=None, never=False, timeout=90.0):
    log = []
    state = {"polls": 0}

    def loaded(since):
        state["polls"] += 1
        log.append(("look", state["polls"]))
        return (not never) and state["polls"] > loaded_after

    f = CI.DayFarmer(waits=lambda: (1.0, 0.5, 110.0, 15.0), center_fn=lambda: (500, 400), allowed=lambda: True,
                     key_fn=lambda k, up=False: log.append(("key", k, up)), click_fn=lambda up=False: log.append(("click", up)),
                     move_fn=lambda x, y: log.append(("move", x, y)), sleep=lambda s: log.append(("wait", s)),
                     delays=lambda: (0.15, 0.25, 1.5, 0.05, 0.06),
                     loaded_fn=None if loaded_after is None and not never else loaded, load_timeout=timeout)
    stopped = {}
    f.on_count = lambda n: f.stop("one round done")
    f.on_stop = lambda n, why: stopped.update(n=n, why=why)
    f.recipe = {"play": (100, 200), "chair": "3"}
    f.running = True
    return f, log, stopped


def test_chair_waits_until_the_game_has_loaded():
    f, log, stopped = make(loaded_after=5)
    f._run()
    chair = log.index(("key", "3", False))
    looks = [i for i, e in enumerate(log) if e[0] == "look"]
    assert len(looks) == 6 and looks[-1] < chair                     # 5 "not yet", then loaded, then the chair
    assert ("wait", 1.0) in log[looks[-1]:chair]                     # and the "Wait after Play" still comes after it loaded
    assert stopped["why"] == "one round done"


def test_game_never_loads_stops_with_a_reason():
    f, log, stopped = make(never=True, timeout=10.0)
    f._run()
    assert ("key", "3", False) not in log
    assert "didn't load" in stopped["why"]


def test_without_a_load_check_it_works_like_before():
    f, log, stopped = make()
    f._run()
    play_click = log.index(("click", False))
    chair = log.index(("key", "3", False))
    assert ("wait", 1.0) in log[play_click:chair]


def test_chair_click_does_not_move_the_mouse_when_it_is_already_on_the_game():
    # moving the cursor while the game holds the mouse (camera) swung the camera: a "ghost" mouse move
    f, log, stopped = make()
    f.cursor_in_game_fn = lambda: True
    f._run()
    chair = log.index(("key", "3", False))
    assert not [e for e in log[chair:] if e[0] == "move"]
    assert ("click", False) in log[chair:]
    f, log, stopped = make()
    f.cursor_in_game_fn = lambda: False                           # the cursor is somewhere else: it goes to the game first
    f._run()
    chair = log.index(("key", "3", False))
    assert ("move", 500, 400) in log[chair:]


def test_play_is_clicked_again_when_the_game_did_not_load():
    f, log, stopped = make(loaded_after=130, timeout=90.0)    # ~32 s of "not yet": the first click didn't take
    f._run()
    plays = [i for i, e in enumerate(log) if e == ("move", 100, 200)]
    assert len(plays) == 2 and stopped["why"] == "one round done"


def test_menu_keys_again_while_still_in_the_game_then_waits_for_the_menu():
    f, log, stopped = make()
    looks = {"n": 0}

    def in_game():
        looks["n"] += 1
        return looks["n"] <= 40                                   # still in the game for ~10 s after the first \ Enter \
    f.in_game_fn = in_game
    f._run()
    backslashes = [e for e in log if e == ("key", "\\", False)]
    assert len(backslashes) == 4                                  # (\ Enter \) twice
    assert stopped["why"] == "one round done"


def test_never_gets_to_the_menu_stops_with_a_reason():
    f, log, stopped = make()
    f.in_game_fn = lambda: True
    f._run()
    assert len([e for e in log if e == ("key", "\\", False)]) == 6   # 3 tries
    assert "menu" in stopped["why"]
