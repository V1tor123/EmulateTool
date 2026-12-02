import inspect
import json
import os

import CooldownIndicator as CI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(ROOT, "CooldownIndicator.py"), encoding="utf-8").read()
RLAT_URL = "https://raw.githubusercontent.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool/main/"


def test_version():
    assert CI.APP_VERSION == "1.0.0"
    assert CI.parse_version(CI.APP_VERSION) == (1, 0, 0)


def test_update_link():
    assert CI.UPDATE_BASE_URL == "https://raw.githubusercontent.com/V1tor123/EmulateTool/main/"
    assert CI.UPDATE_EXE_NAME == "Emulate.Tool.exe"


def _load_with(tmp_path, monkeypatch, settings):
    f = tmp_path / "cfg.json"
    f.write_text(json.dumps({"settings": settings}), encoding="utf-8")
    monkeypatch.setattr(CI, "CONFIG_FILE", str(f))
    return CI.load_cfg()


def test_old_rlat_update_link_is_replaced(tmp_path, monkeypatch):
    cfg = _load_with(tmp_path, monkeypatch, {"update_base": RLAT_URL})
    assert cfg["settings"]["update_base"] == CI.UPDATE_BASE_URL


def test_custom_update_link_is_kept(tmp_path, monkeypatch):
    cfg = _load_with(tmp_path, monkeypatch, {"update_base": "https://example.org/x/"})
    assert cfg["settings"]["update_base"] == "https://example.org/x/"


def test_no_assist_tool_text():
    assert "Assist Tool" not in SRC


def test_footer():
    assert inspect.signature(CI.discord_embed).parameters["footer"].default == "Emulate Tool"


def test_license_keeps_original():
    lic = open(os.path.join(ROOT, "LICENSE"), encoding="utf-8").read()
    assert "Copyright (c) 2026 Super Gaian" in lic
    assert "Copyright (c) 2026 V1tor123" in lic


def test_repo_page_links_become_the_update_folder():
    want = "https://raw.githubusercontent.com/V1tor123/EmulateTool/main/"
    for link in ("https://github.com/V1tor123/EmulateTool.git", "https://github.com/V1tor123/EmulateTool",
                 "https://github.com/V1tor123/EmulateTool/", " github.com/V1tor123/EmulateTool.git "):
        assert CI.normalize_update_base(link) == want, link
    assert CI.normalize_update_base(want) == want
    assert CI.normalize_update_base("https://example.org/x/") == "https://example.org/x/"


def test_check_for_update_accepts_repo_page_link():
    asked = []

    def fake_fetch(url, limit, *a):
        asked.append(url)
        return b'{"tag_name": "v9.9.9.9", "assets": []}'
    info, newer = CI.check_for_update("https://github.com/V1tor123/EmulateTool.git", fetch=fake_fetch)
    assert asked[0] == "https://api.github.com/repos/V1tor123/EmulateTool/releases/latest"
    assert info["version"] == "9.9.9.9" and newer


def test_the_old_numbering_never_looks_newer_to_1_0_0():  # EMULATE: the port starts again at 1.0.0
    assert not CI.update_is_newer("1.3.7.16", "1.0.0")
    assert not CI.update_is_newer("v1.3.7.99", "1.0.3")
    assert CI.update_is_newer("1.0.1", "1.0.0")
    assert CI.update_is_newer("1.3.7.16", "1.3.7.15")      # (an old copy still sees the bridge)
    assert not CI.update_is_newer("1.0.0", "1.3.7.15")     # (...but not 1.0.0 itself: hence the bridge)
