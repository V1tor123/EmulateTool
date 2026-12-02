"""Lists the English texts the tool shows (for emulate_i18n): fixed texts, and the templates of f-strings ({} = a value).
Run:  python tools/ui_strings.py  -> prints JSON {"fixed": [...], "templates": [...]}"""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALLS = {"label", "PixBtn", "check_row", "entry_row", "panel", "say", "upd_set", "show_notice", "Label", "Button", "Checkbutton",
         "create_text", "title", "append_log", "hook_row", "set_bar", "back_button", "small_btn", "add_row", "section", "head",
         "heading", "hint", "note", "tab_button", "big_btn", "pix_label", "_msg", "wm_title", "ask", "confirm", "set_status",
         "toast", "status", "show_msg", "warn", "notice"}
WORD = re.compile(r"[A-Za-z]{2}")


def fold(n):
    """A constant / "a" + "b" / f-string -> (kind, text); kind = fixed | template. None when it isn't text."""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return ("fixed", n.value)
    if isinstance(n, ast.JoinedStr):
        out = []
        for v in n.values:
            if isinstance(v, ast.Constant):
                out.append(str(v.value).replace("{", "{{").replace("}", "}}"))
            else:
                out.append("{}")
        return ("template", "".join(out))
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = fold(n.left), fold(n.right)
        if a and b:
            kind = "template" if "template" in (a[0], b[0]) else "fixed"
            ta = a[1] if a[0] == "template" or kind == "fixed" else a[1].replace("{", "{{").replace("}", "}}")
            tb = b[1] if b[0] == "template" or kind == "fixed" else b[1].replace("{", "{{").replace("}", "}}")
            return (kind, ta + tb)
        if a or b:
            x = a or b
            t = x[1] if x[0] == "template" else x[1].replace("{", "{{").replace("}", "}}")
            return ("template", (t + "{}") if a else ("{}" + t))
    return None


def texts(node):
    """Every text inside an argument (also both sides of `x if c else y`, items of lists / tuples)."""
    f = fold(node)
    if f:
        yield f
        return
    if isinstance(node, ast.IfExp):
        yield from texts(node.body)
        yield from texts(node.orelse)
    elif isinstance(node, (ast.List, ast.Tuple)):
        for e in node.elts:
            yield from texts(e)
    elif isinstance(node, ast.BoolOp):
        for e in node.values:
            yield from texts(e)


def scan(path):
    t = ast.parse(open(path, encoding="utf-8").read())
    fixed, tmpl = set(), set()

    def add(k, s):
        if not WORD.search(s.replace("{}", "")):
            return
        (fixed if k == "fixed" else tmpl).add(s)
    for n in ast.walk(t):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
            if name in CALLS:
                for a in n.args:
                    for k, s in texts(a):
                        add(k, s)
            for kw in n.keywords:
                if kw.arg in ("text", "title", "sub", "lines", "button", "cap", "msg") or (name in CALLS and kw.arg):
                    for k, s in texts(kw.value):
                        add(k, s)
        elif isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id in ("TABS", "EXTRA_TABS", "KINDS") for x in n.targets):
            for k, s in texts(n.value):
                add(k, s)
    return fixed, tmpl


if __name__ == "__main__":
    F, T = set(), set()
    for p in sys.argv[1:] or ["CooldownIndicator.py", "emulate_ui.py"]:
        a, b = scan(os.path.join(ROOT, p))
        F |= a
        T |= b
    json.dump({"fixed": sorted(F), "templates": sorted(T)}, sys.stdout, ensure_ascii=False, indent=0)
