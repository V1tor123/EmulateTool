"""Day Farm against a pretend game: every way it can go wrong must end with the character OUT of the game (or an alert)."""
import numpy as np

import CooldownIndicator as CI


class Game:
    """A tiny Rogue Lineage: 'menu' -> Play -> 'loading' (load_s) -> 'game' -> menu keys \\ Enter \\ -> 'menu'.
    Knobs: plays_ignored (Play clicks that don't take), menu_fails (menu-key presses that don't take), leave_works,
    focus_off (list of (from, to) seconds with the game in the background), flicker (seconds where the HP bar blinks out),
    dies_at (the character dies: the bar goes away)."""

    def __init__(self, state="menu", load_s=12.0, plays_ignored=0, menu_fails=0, leave_works=True, focus_off=(), dies_at=None,
                 flicker=()):
        self.t, self.state, self.load_s = 0.0, state, load_s
        self.plays_ignored, self.menu_fails, self.leave_works = plays_ignored, menu_fails, leave_works
        self.focus_off, self.dies_at, self.flicker = list(focus_off), dies_at, list(flicker)
        self.load_until, self.keys, self.log, self.cursor = None, [], [], (0, 0)

    def focused(self):
        if self.state == "left":                      # (Roblox closed the game window)
            return False
        return not any(a <= self.t < b for a, b in self.focus_off)

    def sleep(self, sec):
        self.t += max(sec, 0.001)
        if self.state == "loading" and self.t >= self.load_until:
            self.state = "game"
        if self.dies_at is not None and self.state == "game" and self.t >= self.dies_at:
            self.state, self.dies_at = "dead", None

    def look(self):
        if not self.focused():
            return False, "?"
        if self.state == "game" and not any(a <= self.t < b for a, b in self.flicker):
            return True, "game"
        return True, "out"

    def key(self, k, up=False):
        if up or not self.focused():
            return
        self.keys.append(k)
        if self.keys[-3:] == ["\\", "enter", "\\"]:
            self.log.append(("menu keys", self.t, self.state))
            if self.state in ("game", "dead"):
                if self.menu_fails > 0:
                    self.menu_fails -= 1
                else:
                    self.state = "menu"
        if self.keys[-3:] == ["esc", "l", "enter"]:
            self.log.append(("leave", self.t, self.state))
            if self.leave_works:
                self.state = "left"

    def snap(self, pt):
        """The screen around the Play button. Like the real menu, the background MOVES (a camera flies over the town): random every
        look; only the menu has the white PLAY text on it (loading / the game don't)."""
        rng = np.random.default_rng(int(self.t * 1000) % (2 ** 32))
        img = rng.integers(0, 190, (30, 90, 3)).astype(np.uint8)
        if self.state == "menu":
            img[10:20, 20:70] = 245
        return img

    def move(self, x, y):
        self.cursor = (x, y)
        self.log.append(("move", x, y))

    def click(self, up=False):
        if up or not self.focused():
            return
        self.log.append(("click", self.cursor, self.state))
        if self.keys and self.keys[-1] == "3" and self.state == "game":
            self.keys.append("chair-click")              # (the click after the chair key: wherever the cursor is, it places the chair)
            return
        if self.cursor == (100, 200):
            if self.state in ("game", "loading"):
                self.log.append(("PLAY CLICKED IN THE GAME", self.t))
            elif self.state == "menu":
                if self.plays_ignored > 0:
                    self.plays_ignored -= 1
                else:
                    self.state, self.load_until = "loading", self.t + self.load_s


def run(g, rounds=1, farm=110.0, **kw):
    alerts, stopped = [], {}
    f = CI.DayFarmer(waits=lambda: (1.0, 0.5, farm, 15.0), center_fn=lambda: (500, 400), allowed=g.focused,
                     key_fn=g.key, click_fn=g.click, move_fn=g.move, sleep=g.sleep,
                     delays=lambda: (0.15, 0.25, 1.5, 0.05, 0.06), look_fn=g.look, load_timeout=90.0,
                     alert_fn=alerts.append, cursor_in_game_fn=lambda: True, snap_fn=kw.pop("snap_fn", g.snap),
                     window_fn=lambda: g.state != "left", **kw)
    f.on_count = lambda n: f.stop("rounds done") if n >= rounds else None
    f.on_stop = lambda n, why: stopped.update(n=n, why=why, state=g.state, t=g.t)
    f.recipe = {"play": (100, 200), "chair": "3"}
    f.running = True
    f._run()
    return f, alerts, stopped


def plays(g):
    return [e for e in g.log if e[0] == "click" and e[1] == (100, 200) and e[2] in ("menu", "loading")]


def test_a_normal_round_ends_at_the_menu():
    g = Game()
    f, alerts, st = run(g, rounds=2)
    assert st["why"] == "rounds done" and st["n"] == 2 and st["state"] == "menu"
    assert len(plays(g)) == 2 and alerts == []
    assert not [e for e in g.log if e[0] == "PLAY CLICKED IN THE GAME"]


def test_play_click_that_did_not_take_is_clicked_again():
    g = Game(plays_ignored=1)
    f, alerts, st = run(g)
    assert st["why"] == "rounds done" and len(plays(g)) == 2 and st["state"] == "menu"


def test_game_never_loads_stops_at_the_menu_with_an_alert():
    g = Game(plays_ignored=99)
    f, alerts, st = run(g)
    assert "didn't load" in st["why"] and st["state"] == "menu" and alerts


def test_slow_loading_is_waited_for_and_play_is_not_clicked_in_the_game():
    g = Game(load_s=40.0)                         # longer than one try (30 s): the 2nd try sees it loaded
    f, alerts, st = run(g)
    assert st["state"] == "menu" and st["why"] == "rounds done"
    assert not [e for e in g.log if e[0] == "PLAY CLICKED IN THE GAME"]


def test_menu_keys_that_did_not_take_are_pressed_again():
    g = Game(menu_fails=2)
    f, alerts, st = run(g)
    assert st["why"] == "rounds done" and st["state"] == "menu"
    assert len([e for e in g.log if e[0] == "menu keys"]) == 3 and alerts == []


def test_menu_keys_never_work_roblox_leave_takes_the_character_out():
    g = Game(menu_fails=99)
    f, alerts, st = run(g)
    assert st["state"] == "left" and ("safe" in st["why"] or "out of the game" in st["why"])
    assert len([e for e in g.log if e[0] == "menu keys"]) == CI.DayFarmer.MENU_TRIES
    assert alerts                                   # (and the player is told)


def test_nothing_works_rings_the_alarm():
    g = Game(menu_fails=99, leave_works=False)
    f, alerts, st = run(g)
    assert "go to the PC" in st["why"] and any("STILL IN THE GAME" in a for a in alerts)


def test_losing_the_focus_in_the_game_does_not_stop_it():
    g = Game(focus_off=[(50.0, 110.0)])          # the game in the background in the middle of the farming wait, back 60 s later
    f, alerts, st = run(g)
    assert st["why"] == "rounds done" and st["state"] == "menu"


def test_the_game_away_when_it_is_time_to_leave_waits_and_alerts_then_leaves():
    g = Game(focus_off=[(120.0, 200.0)])         # away right when the menu keys are due, for 80 s
    f, alerts, st = run(g)
    assert st["state"] == "menu" and st["why"] == "rounds done"
    assert any("waiting for the game" in a for a in alerts)
    mk = [e for e in g.log if e[0] == "menu keys"]
    assert mk and mk[0][1] >= 200.0                  # (no keys were sent while the game was in the background)


def test_the_game_is_brought_to_the_front_when_nobody_uses_the_pc():
    g = Game(focus_off=[(120.0, 10000.0)])
    brought = []

    def bring():
        brought.append(g.t)
        g.focus_off = [(120.0, g.t)]                 # (bringing it back works)
    f, alerts, st = run(g, bring_game_fn=bring, idle_fn=lambda: 60.0)
    assert brought and st["state"] == "menu" and st["why"] == "rounds done"


def test_the_game_is_not_pulled_to_the_front_while_someone_uses_the_pc():
    g = Game(focus_off=[(120.0, 260.0)])
    brought = []
    f, alerts, st = run(g, bring_game_fn=lambda: brought.append(g.t), idle_fn=lambda: 2.0)
    assert brought == [] and st["state"] == "menu"


def test_a_flickering_health_bar_is_not_taken_for_the_menu():
    g = Game(menu_fails=1, flicker=[(125.0, 126.0)])  # the bar blinks out for ~1 s while still in the game: not "at the menu"
    f, alerts, st = run(g)
    assert st["state"] == "menu" and st["why"] == "rounds done"


def test_starting_while_in_the_game_goes_to_the_menu_first():
    g = Game(state="game")
    f, alerts, st = run(g)
    assert not [e for e in g.log if e[0] == "PLAY CLICKED IN THE GAME"]
    first_menu = next(e for e in g.log if e[0] == "menu keys")
    first_play = next(e for e in g.log if e[0] == "click" and e[1] == (100, 200))
    assert g.log.index(first_menu) < g.log.index(first_play)
    assert st["state"] == "menu"


def test_dying_during_the_wait_moves_on():
    g = Game(dies_at=60.0)
    f, alerts, st = run(g, rounds=2)
    assert st["why"] == "rounds done" and st["n"] == 2 and st["state"] == "menu"


def test_never_stops_on_its_own_with_the_character_in_the_game():
    """Every knob at once, many seeds: whatever happens, when it stops the character is not standing in the game."""
    import random
    for seed in range(300):
        r = random.Random(seed)
        g = Game(load_s=r.choice((5.0, 25.0, 45.0)), plays_ignored=r.choice((0, 1, 2, 5)), menu_fails=r.choice((0, 1, 3, 6, 99)),
                 leave_works=r.random() < 0.8, dies_at=r.choice((None, 40.0, 300.0)),
                 focus_off=[(r.uniform(0, 300), r.uniform(300, 400))] if r.random() < 0.5 else [],
                 flicker=[(r.uniform(0, 400), r.uniform(0, 400) + 1.0)] if r.random() < 0.5 else [])
        f, alerts, st = run(g, rounds=3, bring_game_fn=lambda: None, idle_fn=lambda: 0.0)
        if st["state"] == "game":
            assert "go to the PC" in st["why"] and alerts, (seed, st)   # (only when even Roblox's Leave failed - and then it rang)
        assert not [e for e in g.log if e[0] == "PLAY CLICKED IN THE GAME"], seed


def test_the_chair_click_does_not_move_the_mouse_when_it_is_on_the_game():
    g = Game()
    run(g)
    assert not [e for e in g.log if e[0] == "move" and e[1:] == (500, 400)]


def test_a_finished_run_is_quiet():
    g = Game()
    f, alerts, st = run(g)
    assert alerts == []


def test_play_is_not_clicked_during_a_long_loading_screen():
    g = Game(load_s=80.0)                         # a very slow load: never a second click while it loads
    f, alerts, st = run(g)
    assert len(plays(g)) == 1 and st["why"] == "rounds done" and st["state"] == "menu"


def test_without_a_picture_of_the_menu_play_is_clicked_only_once():
    g = Game(plays_ignored=1)                     # (it can't tell the menu from the loading screen: the safe choice is one click)
    f, alerts, st = run(g, snap_fn=None)
    assert len(plays(g)) == 1 and "didn't load" in st["why"] and st["state"] == "menu" and alerts


def test_a_late_load_after_giving_up_is_taken_back_out():
    g = Game(load_s=120.0)                        # loads after the 90 s give-up: the character must not be left in the game
    f, alerts, st = run(g)
    assert st["state"] == "menu" and "too late" in st["why"] and alerts


def test_the_play_text_is_recognised_over_a_moving_background():
    g = Game()
    a = g.snap(None); g.t += 3.7; b = g.snap(None)
    assert not (a == b).all()                                  # (the background did move)
    assert CI.play_text_same(a, b)                             # ...but PLAY is still there
    g.state = "loading"; c = g.snap(None)
    assert not CI.play_text_same(a, c)


def test_the_dodge_counter_comparison_is_not_replaced():
    """Day Farm's picture check has its own name: a second same_picture replaced the dodge counter's for the whole program."""
    import inspect
    assert "dodge counter" in inspect.getsource(CI.same_picture)
