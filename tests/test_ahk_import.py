import os

import ahk_import as A

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ahk")


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return A.parse_ahk(f.read(), name)


def by_trigger(macros):
    return {m["trigger"]: m for m in macros}


def T(k):
    return ["tap", k]


def W(ms):
    return ["wait", ms]


def test_faceless_caps_exact():
    macros, warns = load("faceless_caps.ahk")
    m = by_trigger(macros)
    assert set(m) == {"capslock"}
    assert m["capslock"]["steps"] == [T("3"), T("3"), W(242), T("4"), W(91), T("7"), W(71), T("3"), W(71), T("="), W(385),
                                      T("2")]
    assert m["capslock"]["pass"] is False
    assert warns == []


def test_faceless_c_exact():
    macros, warns = load("faceless_macro.ahk")
    c = by_trigger(macros)["c"]
    assert c["steps"] == [T("3"), T("6"), ["auto", "on", 2], ["click"], W(200), T("3"), W(30), T("5"), W(100), T("2"), W(20),
                          ["click"], W(370), ["auto", "off"], T("1"), T("1"), T("1")]
    assert warns == []


def test_faceless_x_pass():
    x = by_trigger(load("faceless_macro.ahk")[0])["x"]
    assert x["pass"] is True
    assert x["steps"] == [T("8"), W(20), ["click"], W(20), T("9"), W(20), ["click"]]


def test_faceless_z_starts_autoclick():
    z = by_trigger(load("faceless_macro.ahk")[0])["z"]
    assert z["steps"][:5] == [["auto", "on", 2], T("3"), T("3"), W(10), ["click"]]
    assert z["steps"][-6:] == [["auto", "off"], T("1"), T("1"), T("1"), T("1"), T("1")]


def test_dsage_two_macros():
    macros, warns = load("dsage.ahk")
    m = by_trigger(macros)
    assert set(m) == {"c", "x"}
    assert m["c"]["steps"][:4] == [T("5"), T("5"), W(10), ["click"]]
    assert warns == []


def test_suspend_lines_ignored():
    macros, warns = A.parse_ahk("~/::Suspend on\n~Enter::Suspend off\n~Esc::Suspend off\n~LButton::Suspend off\n")
    assert macros == [] and warns == []


def test_unknown_line_warns():
    macros, warns = A.parse_ahk("q::\nsend 1\nPixelSearch, x, y, 0, 0, 10, 10, 0xFFFFFF\nreturn\n")
    assert [m["trigger"] for m in macros] == ["q"]
    assert warns == ["line 3: PixelSearch, x, y, 0, 0, 10, 10, 0xFFFFFF"]


def test_xbutton_trigger():
    macros, _ = A.parse_ahk("XButton2::\nsend {Space}\nreturn\nXButton1::\nclick right\nreturn\nMButton::\nsend {F1}\nreturn")
    m = by_trigger(macros)
    assert m["m5"]["steps"] == [T("space")]
    assert m["m4"]["steps"] == [["rclick"]]
    assert m["m3"]["steps"] == [T("f1")]


def test_down_up_kept_when_apart():
    macros, _ = A.parse_ahk("q::\nsend {3 down}\nsleep 50\nsend {3 up}\nreturn")
    assert macros[0]["steps"] == [["down", "3"], W(50), ["up", "3"]]


def test_unknown_special_key_warns():
    macros, warns = A.parse_ahk("q::\nsend {Numpad7}\nreturn")
    assert warns == ["line 2: send {Numpad7}"]


def test_navigation_keys_as_triggers():
    macros, warns = A.parse_ahk("End::\nsend 1\nreturn\nHome::\nsend 2\nreturn\nPgDn::\nsend 3\nreturn")
    assert [m["trigger"] for m in macros] == ["end", "home", "pagedown"] and warns == []
