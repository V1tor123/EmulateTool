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
