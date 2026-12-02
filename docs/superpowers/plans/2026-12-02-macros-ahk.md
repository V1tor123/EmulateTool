# Macros (AHK import) + Instant Menu on a mouse button — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Import AutoHotkey combo scripts as per-profile Emulate Tool macros that run inside the tool (no AutoHotkey), and allow
the Instant Menu key to be a mouse button.

**Architecture:** Two new modules with no tkinter/Windows dependencies: `ahk_import.py` (text → macros + warnings) and
`macro_engine.py` (runs steps through injected functions). `CooldownIndicator.py` stores the macros in `cfg["macros"]`, triggers
them from its existing keyboard/mouse hooks, and shows an Extras > Macros page. Every edit there is marked `# EMULATE`.

**Tech Stack:** Python 3.12, pytest, the existing `send_key` / `send_click` / `send_rclick` (TRAIN_TAG-marked input),
`precise_sleep`, `timer_resolution`, hooks `_kb` / `_ms`.

**Spec:** `docs/superpowers/specs/2026-12-02-macros-ahk-design.md`

## Global Constraints
- Macros run only when `train_allowed()` (Roblox in front) and `chat_open is not True`; they stop if that changes mid-run.
- Macros are per profile in `cfg["macros"][profile]`, never in `make_share_code` output.
- A line the importer doesn't understand is a warning with its line number, never skipped silently.
- Sent input carries `TRAIN_TAG` (the tool's own hooks ignore it).
- UI text in English (like the rest of the RLAT UI).

## Review Focus
1. A trigger key typed in the chat (`chat_open`) must not fire → `test_stops_when_not_allowed` + hook check.
2. Re-pressing the trigger while the macro runs must not start a second copy → `test_retrigger_ignored`.
3. Autoclick must always stop when the macro ends, even on an exception → `test_autoclick_stops_on_error`.
4. `send 36` = two taps, `{3 down}` = down only → `test_faceless_c_exact`.
5. A share code made with macros present must not contain them → `test_share_code_has_no_macros`.

---

### Task 1: `ahk_import.py`
**Files:** Create `ahk_import.py`; Test `tests/test_ahk_import.py`, fixtures `tests/ahk/faceless_caps.ahk`,
`tests/ahk/faceless_macro.ahk`, `tests/ahk/dsage.ahk` (copies of the user's 3 Rogue Lineage scripts).

**Interfaces — Produces:**
- `parse_ahk(text: str, source: str = "") -> tuple[list[dict], list[str]]`: macros
  `{"name", "trigger", "pass", "on": True, "steps", "source"}` and warnings `"line N: <text>"`.
- Steps: `["tap", key]`, `["down", key]`, `["up", key]`, `["click"]`, `["rclick"]`, `["wait", ms]`, `["auto", "on", ms]`, `["auto", "off"]`.
- Key names: the tool's `send_key` names (`"1".."0"`, `"-"`, `"="`, letters, `"space"`, `"enter"`, `"tab"`, `"shift"`, `"ctrl"`, `"f1".."f12"`, `"\\"`, `"["`, `"]"`, `";"`, `"'"`, `","`, `"."`, `"/"`).
- Triggers: lower-case key names, `"capslock"`, `"m3"` (MButton), `"m4"` (XButton1), `"m5"` (XButton2). `pass` = the `~` prefix.

- [ ] Tests:
  - `test_faceless_caps_exact`: CAPSLOCK → `tap 3, tap 3, wait 242, tap 4, wait 91, tap 7, wait 71, tap 3, wait 71, tap =, wait 385, tap 2` (down+up pairs collapse to `tap`).
  - `test_faceless_c_exact`: c → `tap 3, tap 6, auto on 2, click, wait 200, tap 3, wait 30, tap 5, wait 100, tap 2, wait 20, click, wait 370, auto off, tap 1, tap 1, tap 1`.
  - `test_faceless_x_pass`: `~*X::` → trigger `x`, pass True.
  - `test_dsage_two_macros`: triggers `c` and `x`; the first steps of c are `tap 5, tap 5, wait 10, click`.
  - `test_suspend_lines_ignored`: no macros for `/`, `Enter`, `Esc` or `LButton`, and no warnings.
  - `test_unknown_line_warns`: `PixelSearch, ...` inside a hotkey gives the warning `"line N: PixelSearch..."` and the macro is still returned.
  - `test_xbutton_trigger`: `XButton2::` → `m5`.
- [ ] Run → FAIL (no module). Implement. Run → PASS. Commit "Importador de AHK".

### Task 2: `macro_engine.py`
**Files:** Create `macro_engine.py`; Test `tests/test_macro_engine.py`.

**Interfaces — Produces:**
- `class MacroRunner(key_fn, click_fn, rclick_fn, sleep_fn, allowed_fn)`
  - `run(macro: dict) -> bool`: runs in a new thread; False if that macro is already running or not allowed.
  - `run_sync(macro: dict) -> str`: runs on the calling thread; returns `""` or the stop reason (`"not allowed"`, or the exception text).
  - `running(name) -> bool`, `stop_all()`.
- Autoclick: a thread clicking every `ms` (min 2) between `auto on` and `auto off` or the end; always off at the end (`finally`).
- `allowed_fn()` is checked before every step. False → stop with reason `"not allowed"`.

- [ ] Tests (fake functions that record the calls): `test_steps_in_order`, `test_wait_uses_sleep_ms`, `test_autoclick_clicks_until_off`, `test_autoclick_stops_on_error`, `test_stops_when_not_allowed`, `test_retrigger_ignored`.
- [ ] Run → FAIL. Implement. Run → PASS. Commit "Motor de macro".

### Task 3: Store, trigger and Instant Menu on the mouse (CooldownIndicator.py)
**Files:** Modify `CooldownIndicator.py` (load_cfg / save, keyboard hook `_kb`, mouse hook `_ms`, `finish_capture`, Instant
Menu); Test `tests/test_macros_cfg.py`.

**Interfaces — Consumes:** `parse_ahk`, `MacroRunner`. **Produces:** `clean_macros(d, profiles) -> dict`,
`App.macro_runner`, `App.macro_for_trigger(trigger) -> dict | None`.

- [ ] Tests:
  - `test_macros_survive_load`: a cfg file with macros for an existing profile keeps them; an unknown profile and bad steps are dropped.
  - `test_share_code_has_no_macros`: the decoded payload of `make_share_code` for a cfg with macros has no "macros" and no steps.
  - `test_imenu_accepts_mouse_buttons`: the capture validation accepts `"m4"`, and `key_name` shows `MOUSE 4`.
- [ ] Run → FAIL. Implement:
  - `cfg["macros"]` defaults to `{}`; `clean_macros` runs in load_cfg.
  - Keyboard hook: a physical key down whose name is the trigger of an `on` macro of the active profile calls `macro_runner.run`; the key is swallowed unless `pass`.
  - Mouse hook: `m3/m4/m5` down runs the macro, or the Instant Menu when `key_imenu` is that button.
  - The Instant Menu capture also accepts a mouse button (through `kb_capture`).
- [ ] Run → PASS. Commit "Macros por perfil + Instant Menu no mouse".

### Task 4: Extras > Macros page
**Files:** Modify `CooldownIndicator.py` (Extras page list, new page builder).

- [ ] The page has:
  - "Import .ahk": file picker → `parse_ahk` → a review window listing each macro's steps and the warnings, with "Add" / "Cancel".
  - The list of the active profile's macros: name, trigger button "Change key", on/off, "Remove".
  - A one-line warning that automation can get the account banned.
- [ ] Manual check: run from source, import `tests/ahk/faceless_macro.ahk`, check that the 3 macros have the right steps, then toggle, change key and remove. Restart and check they are still there. Commit "Página de macros".

### Task 5: Release 1.3.7.4
- [ ] Bump `APP_VERSION` (tests first), build, `make_version_txt`, push, `gh release create v1.3.7.4`, verify the updater.
