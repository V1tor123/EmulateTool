import hashlib
import json
import types

import CooldownIndicator as CI
import emulate_ui as U


class FakeResp:
    def __init__(self, data):
        self.data, self.pos = data, 0
        self.headers = {"Content-Length": str(len(data))}

    def read(self, n):
        chunk = self.data[self.pos:self.pos + n]
        self.pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_fetch_reports_progress(monkeypatch):
    data = b"x" * 300000
    monkeypatch.setattr(CI.urllib.request, "urlopen", lambda req, timeout=30: FakeResp(data))
    seen = []
    out = CI.fetch_url("https://example.org/f", 10 ** 7, progress=lambda done, total: seen.append((done, total)))
    assert out == data
    assert seen[-1] == (300000, 300000) and all(a[0] <= b[0] for a, b in zip(seen, seen[1:]))


def test_update_texts():
    assert U.update_text("download", 12_300_000, 27_400_000) == "Downloading 12.3 / 27.4 MB (45%)"
    assert U.update_text("check").startswith("Checking")
    assert U.update_text("verify").startswith("Checking the file")
    assert U.update_text("install").startswith("Installing")
    assert U.update_text("restart").startswith("Restarting")


def test_update_bar_moves_forward():
    f = [U.update_fraction("check"), U.update_fraction("download", 1, 10), U.update_fraction("download", 10, 10),
         U.update_fraction("verify"), U.update_fraction("install"), U.update_fraction("restart")]
    assert f == sorted(f) and f[0] > 0 and f[-1] == 1.0


def test_run_update_goes_through_every_stage(tmp_path):
    exe = b"MZ" + bytes(1_200_000)
    rel = {"tag_name": "v99.0.0.1", "body": "", "assets": [{"name": "Emulate.Tool.exe", "browser_download_url": "https://x/e.exe",
                                                           "digest": "sha256:" + hashlib.sha256(exe).hexdigest()}]}

    def fetch(url, limit, timeout=30, progress=None):
        if "api.github.com" in url:
            return json.dumps(rel).encode()
        if progress:
            progress(len(exe) // 2, len(exe))
            progress(len(exe), len(exe))
        return exe
    target = tmp_path / "Emulate Tool.exe"
    target.write_bytes(b"MZold")
    stages = []
    v = CI.run_update(CI.UPDATE_BASE_URL, True, str(target), fetch=fetch, progress=lambda st, d=0, t=0: stages.append(st))
    assert v == "99.0.0.1" and target.read_bytes() == exe
    assert [s for i, s in enumerate(stages) if i == 0 or stages[i - 1] != s] == ["check", "download", "verify", "install"]


def test_navaran_is_awake_while_the_tool_is_in_front():
    app = types.SimpleNamespace(game_focused=lambda: False, tool_focused=lambda: True)
    assert U.Banner.awake(app) is True
    app.tool_focused = lambda: False
    assert U.Banner.awake(app) is False
    app.game_focused = lambda: True
    assert U.Banner.awake(app) is True
