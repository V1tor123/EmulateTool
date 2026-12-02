import hashlib
import os
import subprocess
import sys

from PIL import Image

import CooldownIndicator as CI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_find_tcl_output():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "find_tcl.py")], capture_output=True, text=True,
                         check=True).stdout.strip().splitlines()
    assert len(out) == 2
    assert os.path.isfile(os.path.join(out[0], "init.tcl"))
    assert os.path.isfile(os.path.join(out[1], "tk.tcl"))


def test_icon(tmp_path):
    ico = tmp_path / "EmulateTool.ico"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_icon.py"), str(ico)], check=True, cwd=ROOT)
    sizes = Image.open(ico).info["sizes"]
    assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= set(sizes)


def test_make_version_txt(tmp_path):
    exe = tmp_path / "Emulate Tool.exe"
    data = b"MZ" + bytes(2_000_000)
    exe.write_bytes(data)
    out = tmp_path / "version.txt"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_version_txt.py"), "Primeira versao",
                    "--exe", str(exe), "--out", str(out)], check=True, cwd=ROOT)
    info = CI.parse_update_info(out.read_text(encoding="utf-8"))
    assert info["version"] == "1.3.7.11"
    assert info["exe_sha256"] == hashlib.sha256(data).hexdigest()
    assert info["exe_url"] == "https://github.com/V1tor123/EmulateTool/releases/latest/download/Emulate.Tool.exe"
    assert info["notes"] == "Primeira versao"
