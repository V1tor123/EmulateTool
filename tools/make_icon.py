"""Makes EmulateTool.ico (the Navaran head) for the exe.   usage: python tools/make_icon.py [out.ico]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import emulate_theme  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                        "EmulateTool.ico")
emulate_theme.head_image(256).save(out, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
print(out)
