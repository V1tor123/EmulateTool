import os

import CooldownIndicator as CI

SRC = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CooldownIndicator.py"),
           encoding="utf-8").read()


def test_theme_applied_on_import():
    assert CI.PARCH != "#d7cbbf"
    assert CI.TAN != "#d8bca1"
    assert CI.OKGREEN == "#4f8a2b"


def test_window_title():
    assert 'r.title("Emulate Tool")' in SRC


def test_banner_uses_head():
    assert "emulate_theme.head_image(" in SRC
    assert "cv.create_image(*_H[\"head\"], image=self.img_head" in SRC
