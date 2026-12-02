"""Writes version.txt for a release: version, checksum of the exe and its download link.

usage: python tools/make_version_txt.py "what changed" [--exe "dist/Emulate Tool.exe"] [--out version.txt]
"""
import argparse
import hashlib
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_RELEASES = "https://github.com/V1tor123/EmulateTool/releases/latest/download/"


def source_value(name):
    src = open(os.path.join(ROOT, "CooldownIndicator.py"), encoding="utf-8").read()
    m = re.search(r'^%s\s*=\s*"([^"]+)"' % name, src, re.M)
    if not m:
        raise SystemExit("%s not found in CooldownIndicator.py" % name)
    return m.group(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("notes")
    ap.add_argument("--exe", default=os.path.join(ROOT, "dist", "Emulate Tool.exe"))
    ap.add_argument("--out", default=os.path.join(ROOT, "version.txt"))
    a = ap.parse_args()
    with open(a.exe, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    notes = a.notes.replace("\n", " ").strip()
    lines = ["version=" + source_value("APP_VERSION"), "notes=" + notes, "note=" + notes, "exe_sha256=" + sha,
             "exe_url=" + REPO_RELEASES + source_value("UPDATE_EXE_NAME")]
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(a.out)


if __name__ == "__main__":
    main()
