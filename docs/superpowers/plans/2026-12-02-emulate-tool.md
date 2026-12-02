# Emulate Tool Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fork the Rogue Lineage Assist Tool (commit `2ade9d6`, v1.3.7) into "Emulate Tool": Navaran "Pântano" theme, new name, updates from `github.com/V1tor123/EmulateTool`, a working exe build, and a GitHub release the user can test in-game at 1920x1080 and 2560x1440.

**Architecture:** A git repo at `C:\Users\USER\Documents\EmulateTool-dev` with the RLAT repo as the `upstream` remote. The theme lives in a new module `emulate_theme.py`, which recolors the upstream art (`scroom_assets.BG_PNG`) and color constants **at startup**, so upstream art changes get themed automatically. `CooldownIndicator.py` gets only a few edits, each marked `# EMULATE`, so upstream merges stay easy.

**Tech Stack:** Python 3.12 (installed), tkinter, Pillow 13, NumPy 2.5, pytest (venv), Nuitka (via `build_exe.bat`), git 2.55, GitHub CLI (`gh`, installed in Task 7).

**Spec:** `C:\Users\USER\Documents\EmulateTool-dev\docs\superpowers\specs\2026-12-02-emulate-tool-design.md`

## Global Constraints

- Every RLAT feature keeps working. The theme touches only art and color constants, never detection, timing or hooks.
- The "Auto Bard is Active." notice stays exactly as upstream.
- LICENSE keeps the original MIT copyright line and adds `Copyright (c) 2026 V1tor123`.
- Name in the UI: `Emulate Tool`. Exe: `Emulate Tool.exe`. Release asset: `Emulate.Tool.exe`.
- `APP_VERSION = "1.3.7.1"` (upstream version + our revision).
- `UPDATE_BASE_URL = "https://raw.githubusercontent.com/V1tor123/EmulateTool/main/"`. The repo is public. No token anywhere.
- The House protocol (topics `rlat1/…`, User-Agent `RLAT/…`) and the config filename `cooldown_indicator_config.json` stay unchanged.
- Each edit in `CooldownIndicator.py` carries a `# EMULATE` comment (for multi-line strings, put it on the line before).
- Code: `C:\Users\USER\Documents\EmulateTool-dev`. User-facing build: `C:\Users\USER\Desktop\EmulateTool\` with only `Emulate Tool.exe` and `COMO USAR.txt`.
- Commit messages and docs aimed at the user are in pt-BR. Code comments are in English, matching upstream.

## Review Focus

1. **A config copied from RLAT** has `settings.update_base` = the RLAT URL. It must switch to ours on load, or the exe would "update" back to RLAT and lose the theme. Pinned by `test_old_rlat_update_link_is_replaced` (Task 4).
2. **Transparent pixels:** after recoloring, every `#fe00fe` pixel must still be exactly `#fe00fe`, or the window shows a pink box. Pinned by `test_key_color_pixels_untouched` (Task 2).
3. **Readable text:** BROWN text on the new PARCH/TAN must keep a contrast ratio of at least 4.5. Pinned by `test_text_contrast` (Task 2).
4. **Semantic colors:** OKGREEN, VIR_BOX, GREEN_BOX and the red/green on-off icons must not be recolored, or the states stop being distinguishable. Pinned by `test_semantic_colors_untouched` (Task 2).
5. **Upstream ships new art:** `recolor_image` must work on any RGB image of any size, without hardcoded dimensions. Pinned by `test_recolor_any_size` (Task 2).

---

### Task 1: Repo, upstream and dev environment

**Files:**
- Create: `C:\Users\USER\Documents\EmulateTool-dev\.gitignore`
- Existing (commit as is): `docs\superpowers\specs\…`, `docs\superpowers\plans\…`

- [ ] **Step 1:** In `C:\Users\USER\Documents\EmulateTool-dev`, run `git init -b main`, then `git remote add upstream https://github.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool.git` and `git fetch upstream`.
- [ ] **Step 2:** Run `git rev-parse --short upstream/main`. Expected: `2ade9d6`. **If it differs, stop:** review `git diff 2ade9d6 upstream/main` (network, exec, file access, updater) and report to the user before continuing.
- [ ] **Step 3:** Run `git reset --soft 2ade9d6` (the docs stay untracked and nothing is overwritten). Then run `git checkout 2ade9d6 -- .` and confirm `git status` shows only `docs/` as untracked.
- [ ] **Step 4:** Create `.gitignore` with: `.venv/`, `__pycache__/`, `dist/`, `*.build/`, `*.dist/`, `*.onefile-build/`, `cooldown_indicator_config.json`, `mana_overlay_custom.png`, `decorations/`, `house_relay.json`, `.superpowers/`.
- [ ] **Step 5:** Run `python -m venv .venv` and `.venv\Scripts\python -m pip install -r requirements.txt pytest`. Expected: it finishes without errors.
- [ ] **Step 6:** Check the import: `.venv\Scripts\python -c "import CooldownIndicator"`. Expected: exit 0, no window. If importing opens a window or starts hooks, record which line does it. Then Tasks 3 and 4 test with `ast` and source text instead of importing.
- [ ] **Step 7:** Commit: `git add -A` and `git commit -m "Base: RLAT 1.3.7 (2ade9d6) + design e plano do Emulate Tool"`.

### Task 2: `emulate_theme.py`, the Pântano theme

**Files:**
- Create: `emulate_theme.py`
- Test: `tests\test_theme.py`

**Interfaces:**
- Produces:
  - `recolor_image(img: PIL.Image.Image) -> PIL.Image.Image` (same size and mode; works on RGB and RGBA)
  - `recolor_hex(color: str) -> str` (`"#rrggbb"` in and out, same rules as `recolor_image`)
  - `head_image(size: int) -> PIL.Image.Image` (RGBA, `size`x`size`, transparent outside the head, scaled NEAREST from a 16x16 grid)
  - `apply(art_module, namespace: dict) -> None` (replaces `art_module.BG_PNG` with the recolored PNG as one base64 string; replaces the `THEMED_NAMES` entries in `namespace` with `recolor_hex` of their value)
  - `THEMED_NAMES = ("PARCH", "GREYT", "BROWN", "TAN", "TAN_HI", "TAN_DN", "ORANGE", "CREAM", "DIM")`
  - `KEY = (0xFE, 0x00, 0xFE)`

**Recolor rules** (HSV; h in degrees, s and v in 0..1; first match wins; vectorize with NumPy):
1. Pixel exactly `KEY` → unchanged.
2. Red: `(h < 15 or h > 345) and s > 0.5` → `h = 140` (emerald), s and v kept.
3. Dark: `v < 0.35` → `h = 70` (olive), s and v kept.
4. Light/paper: `s < 0.25 or (v > 0.8 and s < 0.45)` → `h = 85`, `s = min(1, max(s, 0.12) + 0.08)`, v kept.
5. Wood: `20 <= h <= 50` → `h = 55`, `s = s * 0.8`, `v = v * 0.62`.
6. Anything else → unchanged.

**Navaran head** (16x16; `.` transparent; reference: wiki `Lnav_new.png`):
```
palette: K=#1c190e (outline)  S=#b8915c (skin)  L=#c9a36c (light)  D=#9c7a47 (shadow)  R=#a8844f (side)  E=#0d0d0b (eyes)  M=#30240d (mouth)
row 0  ................
row 1  .KKKKKKKKKKKKKK.
row 2  .KLLLLLLLLLLLLK.
row 3  .KLLLLLLLLLLLLK.
row 4  .KSSSSSSSSSSRRK.
row 5  .KSSSSSSSSSSRRK.
row 6  .KSSSEESSEESRRK.
row 7  .KSSSEESSEESRRK.
row 8  .KSSSSSSSSSSRRK.
row 9  .KSSSSSSSSSSRRK.
row 10 .KSSSSSMMSSSRRK.
row 11 .KSSSSSSSSSSRRK.
row 12 .KDDDDDDDDDDDDK.
row 13 .KDDDDDDDDDDDDK.
row 14 .KKKKKKKKKKKKKK.
row 15 ................
```

- [ ] **Step 1: Write the failing tests** in `tests\test_theme.py`:
  - `test_key_color_pixels_untouched`: decode `scroom_assets.BG_PNG`, run `recolor_image`, and check that the set of `#fe00fe` positions is identical before and after.
  - `test_paper_turns_green`: `recolor_hex("#d7cbbf")` has a hue between 75 and 95 and the same v (±0.01).
  - `test_gem_turns_emerald`: `recolor_hex("#790000")` has a hue between 130 and 150.
  - `test_wood_turns_moss`: `recolor_hex("#e8ad72")` has a hue between 50 and 60 and v < 0.6.
  - `test_text_contrast`: the WCAG contrast of `recolor_hex("#423529")` against `recolor_hex("#d7cbbf")` and against `recolor_hex("#d8bca1")` is ≥ 4.5.
  - `test_semantic_colors_untouched`: `apply()` on a namespace with `OKGREEN="#4f8a2b"`, `VIR_BOX="#8ec8ff"`, `GREEN_BOX="#a3d484"` plus all `THEMED_NAMES` leaves those 3 equal and changes each `THEMED_NAMES` value. Also check that `art.RED_PNG` stays the same.
  - `test_recolor_any_size`: random RGB images of 1x1, 7x3 and 400x1100 come back with the same size and mode.
  - `test_apply_sets_bg_png`: after `apply(art, ns)` on a `types.SimpleNamespace` copy of `scroom_assets`, `art.BG_PNG` is a `str` that decodes to a PNG of size `art.BG_SIZE`.
  - `test_head_image`: `head_image(74)` is RGBA 74x74, pixel (0,0) has alpha 0, and the center pixel is skin or eye color (not transparent).
- [ ] **Step 2:** Run `.venv\Scripts\python -m pytest tests\test_theme.py -v`. Expected: FAIL with `ModuleNotFoundError: emulate_theme`.
- [ ] **Step 3:** Implement `emulate_theme.py` with the signatures and rules above. Upstream's `BG_PNG` is a tuple of strings: join it before decoding.
- [ ] **Step 4:** Run the tests again. Expected: all PASS.
- [ ] **Step 5:** Write the themed art to `%TEMP%\emulate_bg_preview.png`, open it with Read and compare it with the mockup (moss wood, green-gray paper, emerald gem). Adjust only the numbers in rules 3 to 5 if the look is off, then rerun the tests.
- [ ] **Step 6:** Commit: `git add emulate_theme.py tests\test_theme.py` and `git commit -m "Tema Pântano (Navaran): recoloração da arte e das cores + cabeça do Navaran"`.

### Task 3: Hook the theme into the main window

**Files:**
- Modify: `CooldownIndicator.py`, after the color constants block (currently line 12384, right after `GREEN_BOX = …`)
- Modify: `CooldownIndicator.py:13077` (window title)
- Modify: `CooldownIndicator.py:13214` and `:13232` (banner image)
- Test: `tests\test_wiring.py`

**Interfaces:**
- Consumes: `emulate_theme.apply`, `emulate_theme.head_image` (Task 2)

- [ ] **Step 1: Write the failing tests:**
  - `test_theme_applied_on_import`: after `import CooldownIndicator as CI`, `CI.PARCH != "#d7cbbf"`, `CI.TAN != "#d8bca1"`, and `CI.OKGREEN == "#4f8a2b"`. If Task 1 Step 6 found that importing has side effects, check the source text with `ast` instead.
  - `test_window_title`: the source contains `r.title("Emulate Tool")`.
  - `test_banner_uses_head`: the source contains `emulate_theme.head_image(` and the banner `create_image(193, 94, …)` uses `self.img_head`.
- [ ] **Step 2:** Run `pytest tests\test_wiring.py -v`. Expected: FAIL.
- [ ] **Step 3:** Right after `GREEN_BOX = …`, insert `import emulate_theme  # EMULATE` and `emulate_theme.apply(ART, globals())  # EMULATE`. At 13077, change the title to `"Emulate Tool"`. Next to `self.img_green`, add `self.img_head = ui_img(emulate_theme.head_image(74))  # EMULATE` and point the banner `create_image` at `self.img_head`. Keep `img_green`, which the Snap Training icons use.
- [ ] **Step 4:** Run `pytest tests -v`. Expected: all PASS.
- [ ] **Step 5:** Run `.venv\Scripts\python CooldownIndicator.py`, take a screenshot of the window and check: moss frame, Navaran head in the banner, "Tracking" under it, readable tabs, no pink pixels. Close the program.
- [ ] **Step 6:** Commit: `git commit -am "Liga o tema Pântano na janela principal (cabeça do Navaran no banner)"`.

### Task 4: Name, updates, license and docs

**Files:**
- Modify: `CooldownIndicator.py:100-101` (`APP_VERSION`, `UPDATE_BASE_URL`), `:2843` (`UPDATE_EXE_NAME`), `:2775` (config migration), `:6515` (Discord footer), the UI help strings that say "Assist Tool" (lines 13933, 13934, 13954, 15056, 16355, 16395, 18045, 18047 and any other `grep "Assist Tool"` finds)
- Modify: `version.txt`, `LICENSE`, `README.md`, `README_BUILD.txt`
- Test: `tests\test_branding.py`

- [ ] **Step 1: Write the failing tests:**
  - `test_version`: `CI.APP_VERSION == "1.3.7.1"` and `CI.parse_version(CI.APP_VERSION) == (1, 3, 7, 1)`.
  - `test_update_link`: `CI.UPDATE_BASE_URL == "https://raw.githubusercontent.com/V1tor123/EmulateTool/main/"` and `CI.UPDATE_EXE_NAME == "Emulate.Tool.exe"`.
  - `test_old_rlat_update_link_is_replaced`: a config whose `settings.update_base` is `"https://raw.githubusercontent.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool/main/"`, after the migration function around line 2775, has `update_base == CI.UPDATE_BASE_URL`. A custom link like `https://example.org/x/` stays untouched.
  - `test_no_assist_tool_text`: `"Assist Tool"` does not appear in `CooldownIndicator.py` anymore.
  - `test_footer`: the default `footer` of `discord_embed` is `"Emulate Tool"`.
  - `test_license_keeps_original`: `LICENSE` still contains the original copyright line and also contains `Copyright (c) 2026 V1tor123`.
- [ ] **Step 2:** Run `pytest tests\test_branding.py -v`. Expected: FAIL.
- [ ] **Step 3:** Make the edits (each line with `# EMULATE`). Next to the migration at 2775, add `RLAT_UPDATE_BASE = "https://raw.githubusercontent.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool/main/"`; when `update_base` equals it, replace it with `UPDATE_BASE_URL`. Replace "Assist Tool" with "Emulate Tool" in the strings.
- [ ] **Step 4:** In `version.txt`, set `version=1.3.7.1`, `exe_url=https://github.com/V1tor123/EmulateTool/releases/latest/download/Emulate.Tool.exe`, and remove the old `exe_sha256`/`script_sha256` lines (Task 5 regenerates them).
- [ ] **Step 5:** `README.md`: Emulate Tool title, one paragraph saying it is a fork of the RLAT by `rtcsim244144-hash` (MIT) with a link, Navaran theme, download from `github.com/V1tor123/EmulateTool/releases`. Keep the original feature, safety and House sections. `README_BUILD.txt`: new names and repo, and how to publish a version (Task 5 and Task 7 commands).
- [ ] **Step 6:** Run `pytest tests -v`. Expected: all PASS.
- [ ] **Step 7:** Commit: `git commit -am "Nome Emulate Tool, atualizações do V1tor123/EmulateTool, versão 1.3.7.1, créditos"`.

### Task 5: Complete build kit and exe

**Files:**
- Create: `find_tcl.py` (prints the Tcl library folder on line 1 and the Tk folder on line 2; the format `build_exe.bat` expects)
- Create: `tools\make_icon.py` → `EmulateTool.ico` (from `emulate_theme.head_image`, sizes 16, 32, 48 and 256)
- Create: `tools\make_version_txt.py` (reads `dist\Emulate Tool.exe` and `APP_VERSION`, and writes `version.txt` with `version`, `exe_sha256` and `exe_url`; keeps a `notes=` line passed as an argument)
- Modify: `build_exe.bat` (`--windows-icon-from-ico=EmulateTool.ico`, `--output-filename="Emulate Tool.exe"`, the banner text "Emulate Tool")
- Test: `tests\test_build_kit.py`

- [ ] **Step 1: Write the failing tests:**
  - `test_find_tcl_output`: running `find_tcl.py` with the venv python gives 2 lines; the first folder contains `init.tcl`, the second contains `tk.tcl`.
  - `test_icon`: after `tools\make_icon.py`, `EmulateTool.ico` exists and PIL lists the sizes (16, 32, 48, 256).
  - `test_make_version_txt`: on a fake file `b"MZ" + bytes(2_000_000)`, the result has `version=1.3.7.1`, `exe_sha256=` equal to `hashlib.sha256` of the file, and the `exe_url` from Task 4, and `CI.parse_update_info` accepts it.
- [ ] **Step 2:** Run `pytest tests\test_build_kit.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement the three scripts and change `build_exe.bat`.
- [ ] **Step 4:** Run `pytest tests -v`. Expected: all PASS.
- [ ] **Step 5:** Run `build_exe.bat admin` (run in the background; the first build downloads a C compiler and takes several minutes). Expected: `dist\Emulate Tool.exe` exists.
- [ ] **Step 6:** Open `dist\Emulate Tool.exe` and check the themed window and the icon in the taskbar. Then run `python tools\make_version_txt.py "Primeira versão do Emulate Tool"`.
- [ ] **Step 7:** Commit (without `dist\`): `git add find_tcl.py tools EmulateTool.ico build_exe.bat version.txt tests` and `git commit -m "Kit de build completo: find_tcl, ícone do Navaran, version.txt"`.

### Task 6: Pulling upstream updates

**Files:**
- Create: `atualizar_do_original.bat`
- Modify: `README_BUILD.txt` (section "PUXAR ATUALIZAÇÕES DO RLAT ORIGINAL")

- [ ] **Step 1:** Write `atualizar_do_original.bat`. It runs `git fetch upstream`, and if `git rev-list --count HEAD..upstream/main` is 0 it prints "Nada novo no original." and stops. Otherwise it shows `git log --oneline HEAD..upstream/main` and `git diff --stat HEAD...upstream/main`, saves the full diff to `upstream_diff.txt` and prints "Revise (ou peça pro Claude revisar) o upstream_diff.txt antes de continuar". After `pause`, it runs `git merge upstream/main`. On a conflict it prints "Conflito: mantenha as linhas # EMULATE e a versão nova do original" and stops. At the end it reminds the user to set `APP_VERSION = "<upstream version>.1"`, run the tests, run `build_exe.bat admin`, and publish (Task 7).
- [ ] **Step 2:** Run `atualizar_do_original.bat` now. Expected: "Nada novo no original." (upstream = 2ade9d6).
- [ ] **Step 3:** Add `upstream_diff.txt` to `.gitignore`. Commit: `git commit -am "Script pra puxar atualizações do RLAT original com revisão"`.

### Task 7: Publish on GitHub *(needs the user)*

- [ ] **Step 1 (user):** Create an **empty, public** repository `EmulateTool` at github.com/new, without README, license or .gitignore.
- [ ] **Step 2:** Install the GitHub CLI: `winget install --id GitHub.cli -e`. **(user)** Log in: type `! gh auth login` in the chat (GitHub.com → HTTPS → browser).
- [ ] **Step 3:** Run `git remote add origin https://github.com/V1tor123/EmulateTool.git` and `git push -u origin main`. Check: `gh repo view V1tor123/EmulateTool --json visibility` → `PUBLIC`.
- [ ] **Step 4:** Copy `dist\Emulate Tool.exe` to `Emulate.Tool.exe` and run `gh release create v1.3.7.1 "Emulate.Tool.exe" --title "Emulate Tool 1.3.7.1" --notes "Primeira versão: tema Navaran, nome Emulate Tool, atualizações deste repositório."`.
- [ ] **Step 5:** Check the updater against the real repo: `.venv\Scripts\python -c "import CooldownIndicator as C; print(C.check_for_update(C.UPDATE_BASE_URL))"`. Expected: version `1.3.7.1`, `False` (already the newest), and `exe_url` from the release.
- [ ] **Step 6:** Copy the exe to `C:\Users\USER\Desktop\EmulateTool\Emulate Tool.exe` and write `COMO USAR.txt` in pt-BR (open it, admin prompt, F2 for the hotbar, Mana Overlay tab, updates, a warning that automations can cause a ban). Do not put anything else in that folder.

### Task 8: In-game resolution test *(with the user)*

**Files:**
- Test (when there are fixes): `tests\screens\<feature>_<width>x<height>.png` + `tests\test_screens.py`

- [ ] **Step 1 (user):** At **1920x1080** (fullscreen or borderless), go through and mark OK or broken: find the hotbar (F2), cooldown boxes, the mana overlay reading %, mana marks, dash/PB coins, buffs, inventory cards, KDA, Instant Menu, House (if you have a friend online), Auto Bard (song), Alchemy/Smith.
- [ ] **Step 2 (user):** Same list at **2560x1440**. For anything broken, send a screenshot of the game at that moment.
- [ ] **Step 3:** For each failure, save the screenshot in `tests\screens\` and write a test that runs the detection function on it (for example `find_mana_bar`, `detect_hotbar`) with the expected result. Swap the hardcoded pixel value for one proportional to the game window, marked `# EMULATE`. One commit per fix.
- [ ] **Step 4:** If there were fixes, set `APP_VERSION = "1.3.7.2"`, build, run `make_version_txt.py`, `git push` and `gh release create v1.3.7.2 …`. Then use **Check for updates** in the 1.3.7.1 exe: it should offer 1.3.7.2 and install it.
