import base64
import json
import zlib

import CooldownIndicator as CI
import macro_engine as M

GOOD = {"name": "f C", "trigger": "c", "pass": False, "on": True, "steps": [["tap", "3"], ["wait", 200], ["click"]],
        "source": "f.ahk"}


def _cfg_file(tmp_path, monkeypatch, macros):
    f = tmp_path / "cfg.json"
    f.write_text(json.dumps({"macros": macros}), encoding="utf-8")
    monkeypatch.setattr(CI, "CONFIG_FILE", str(f))
    return CI.load_cfg()


def test_macros_survive_load(tmp_path, monkeypatch):
    base = CI.load_cfg.__globals__["DEFAULT_PROFILE"]
    bad = dict(GOOD, name="bad", steps=[["explode"]])
    cfg = _cfg_file(tmp_path, monkeypatch, {base: [GOOD, bad], "Nobody": [GOOD]})
    assert cfg["macros"] == {base: [GOOD]}


def test_macros_default_empty(tmp_path, monkeypatch):
    assert _cfg_file(tmp_path, monkeypatch, None)["macros"] == {}


def test_find_macro_uses_active_profile_and_on():
    cfg = {"active": "A", "macros": {"A": [dict(GOOD, on=False), dict(GOOD, name="x", trigger="x")], "B": [GOOD]}}
    assert CI.find_macro(cfg, "c") is None
    assert CI.find_macro(cfg, "x")["name"] == "x"
    cfg["active"] = "B"
    assert CI.find_macro(cfg, "c")["name"] == "f C"


def test_share_code_has_no_macros(tmp_path, monkeypatch):
    base = CI.load_cfg.__globals__["DEFAULT_PROFILE"]
    cfg = _cfg_file(tmp_path, monkeypatch, {base: [GOOD]})
    code = CI.make_share_code(cfg, [base])
    body = code[len(CI.SHARE_PREFIX):]
    raw = zlib.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).decode("utf-8")
    assert "steps" not in raw and "macros" not in raw and "f.ahk" not in raw


def test_mouse_key_labels():
    assert CI.hotkey_label("m4") == "MOUSE 4" and CI.hotkey_label("m5") == "MOUSE 5" and CI.hotkey_label("m3") == "MOUSE 3"
    assert CI.hotkey_label("[") == "["
    assert CI.is_mouse_key("m4") and not CI.is_mouse_key("m")


def test_vk_triggers():
    assert M.VK_TRIGGER[0x43] == "c" and M.VK_TRIGGER[0x14] == "capslock" and M.VK_TRIGGER[0x33] == "3"
    assert M.KEY_VK["space"] == 0x20 and M.KEY_VK["f1"] == 0x70 and M.KEY_VK["="] == 0xBB


class FakeApp:
    def __init__(self, macros, imenu="[", in_game=True, chat=False):
        self.cfg = {"active": "A", "macros": {"A": macros}, "settings": {"key_imenu": imenu}}
        self.chat_open, self._in_game = chat, in_game
        self.started, self.q = [], []
        self.macro_runner = type("R", (), {"run": lambda _s, m: self.started.append(m["name"]) or True})()
        self.q = type("Q", (), {"put": lambda _s, item: self.started.append(item)})()

    def train_allowed(self):
        return self._in_game


def trig(app, name, down=True):
    return CI.App.input_trigger(app, name, down)


def test_trigger_starts_macro_and_takes_key():
    app = FakeApp([GOOD])
    assert trig(app, "c") is True and app.started == ["f C"]
    assert trig(app, "c", False) is True and app.started == ["f C"]       # the release is taken too, nothing new starts


def test_pass_through_macro_lets_key_through():
    app = FakeApp([dict(GOOD, trigger="x", **{"pass": True})])
    assert trig(app, "x") is False and app.started == ["f C"]


def test_no_trigger_in_chat_or_outside_game():
    for app in (FakeApp([GOOD], chat=True), FakeApp([GOOD], in_game=False)):
        assert trig(app, "c") is False and app.started == []


def test_mouse_button_instant_menu():
    app = FakeApp([], imenu="m4")
    assert trig(app, "m4") is True and app.started == [("imenu",)]
    assert trig(app, "m5") is False


def test_navigation_triggers_kept():
    assert M.VK_TRIGGER[0x23] == "end" and M.VK_TRIGGER[0x24] == "home" and M.VK_TRIGGER[0x2E] == "delete"
    assert CI.clean_macros({"A": [dict(GOOD, trigger="end")]}, {"A": []})["A"][0]["trigger"] == "end"


SRC = open(CI.__file__, encoding="utf-8").read()


def test_macro_input_is_marked_like_autohotkey():
    """The cooldown tracker counts AutoHotkey's keys / clicks (and keybinds leave them alone): macro input carries its mark."""
    assert CI.is_ahk_extra(CI.MACRO_TAG) and CI.MACRO_TAG != CI.TRAIN_TAG


def test_senders_take_a_tag():
    import inspect
    for fn in (CI.send_key, CI.send_click, CI.send_rclick):
        assert inspect.signature(fn).parameters["tag"].default == CI.TRAIN_TAG


def test_macro_runner_sends_with_the_macro_tag():
    assert "send_click(up, MACRO_TAG)" in SRC and "send_rclick(up, MACRO_TAG)" in SRC
    assert "send_key(name, up, MACRO_TAG)" in SRC and "tag=MACRO_TAG" in SRC


def test_only_real_keys_start_macros():
    assert "if real and self.kb_capture is None:  # EMULATE: macro triggers" in SRC
