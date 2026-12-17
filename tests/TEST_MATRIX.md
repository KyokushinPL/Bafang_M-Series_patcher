# Bafang M-Series patcher: test matrix

Last run: Dec 17 2026.

- With the per-level fields (Dec 17 2026): `python3 -I tests/run_all.py --fw <Bafang_M500_M600>/Firmwares/Official/Motor --custom <owner's file>`
  **427 checks, 427 pass** (418 without `--custom`); `xvfb-run -a python3 tests/test_gui.py` (same inputs)
  **1058 checks, 1058 pass** (932 without `--custom`).

- With the start-window options (Dec 16 2026): `python3 -I tests/run_all.py --fw <Bafang_M500_M600>/Firmwares/Official/Motor`
  **364 checks, 364 pass**; `xvfb-run -a python3 tests/test_gui.py` (same folder) **310 checks, 310 pass**.
  No custom file in these two runs. The counts below are from the earlier runs.

- `python3 -I tests/run_all.py --fw <Bafang_M500_M600>/Firmwares/Official/Motor --custom <owner's custom M600 48 V file>`:
  **312 checks, 312 pass**. Without `--custom` and with only the six fetched images: 303 checks.
- `xvfb-run -a python3 tests/test_gui.py` (same inputs): **291 checks, 291 pass** (Linux, Python 3.12, Tk 8.6).
- `tests/test_gui.py` on Windows Python 3.12.10 + Tk 8.6.15 under Wine, six stock images + custom file:
  **290 checks, 290 pass** (no "other images" check: only the six were in the folder).
- GitHub Actions (first run, commit e43661e), six fetched stock images only: engine **303 / 303** on
  Ubuntu; GUI **246 / 246** on Ubuntu and **246 / 246 on windows-latest** (real Windows, Python 3.12);
  `BafangPatcher.exe` built and uploaded as the run's artifact.

Everything runs the firmware's own code in Unicorn, decodes it with Capstone, or
compares bytes. Nothing here replaces a bench test on the bike.

## Sources used

| Source | What it gave us |
|---|---|
| The six official images (own disassembly) | every address, struct layout and stock value in `bafangpatch.MODELS` and `emu/emulators.py` |
| M600 / M500 dealer manuals | rated power, 36/43/48 V classes, sensors |
| DP C240.CAN display manual | levels 0-5, level 1 at switch-on, short press < 0.5 s, walk on hold |
| CAN logs in the Bafang_M500_M600 repo | 0x6300 level frame every ~100 ms (the unlock counts presses on it) |
| S32K1xx SDK linker files + S32K142 datasheet | 256 KB flash, SRAM_U ends at 0x20003000 |
| 18650 cell datasheets (Samsung 30Q/35E, LG MJ1, Molicel P28A) | 2.5 V/cell discharge minimum |
| EN 15194 | start-up assistance up to 6 km/h (locked throttle cap max 4.0 km/h, zero from +2 km/h) |

## Engine (tests/run_all.py), per build

Every row runs for m600, m643, m636, m500, m543 and m536 (ID prefix `M600-`, `M643-`, ...).

| ID | Area | Expected | Based on |
|---|---|---|---|
| S1 | Input | stock file identified as its own build | image fingerprint |
| S2 | RAM | initial SP 0x20003000 = top of SRAM_U | vector table, SDK |
| S3 | RAM | no literal in the stock image points into the unlock RAM slot | image |
| S4 | Flash | unlock block starts after the image end, inside 256 KB flash | image, SDK |
| S5 | RAM | unlock RAM slot below the stack | image, SDK |
| R1 | Round trip | no options -> byte-identical | engine |
| R2 | Round trip | stock charge steps -> byte-identical (builds with charge derate) | engine |
| R3 | Round trip | stock switch-on volts -> byte-identical | engine |
| R4 | Round trip | stock low-voltage volts change only the switch-on byte, plus the second voltage record on 36 V builds and the charge estimate's 0 % point where it differs from the riding cut; estimate is 0 % at the riding cut | emulator |
| R5 | Refusals | 47-48 invalid option sets refused (out-of-range current, volts, codes, levels, unlock + fixed speed, label texts too long / blank / not ASCII, ...) | engine |
| R6-R7 | Family | `--family` of the other family refuses and names the right one; own family accepts | engine |
| I1-I2 | Inputs | a label-edited copy is accepted; its patch equals the stock patch with the label kept | engine |
| I3 | Inputs | one changed code byte -> refused | engine |
| I4 | Inputs | an already patched file (with the unlock block) -> refused | engine |
| I5 | Inputs | a same-size file with the current limit patched in place -> refused | engine |
| C1 | Current | `--current-amps` writes the expected counts at CUR_LIMIT and nothing else | image |
| C2 | Speed | `--speed-cap-kmh 32`: the speed-limit getter returns 320 | emulator |
| C3 | Phase advance | `--phase-advance-deg 10 --phase-advance-amps` decodes as the expected movs / rsbs.w / movw (builds with phase advance) | Capstone |
| A1 | Diff audit | each single option builds; bytes changed reported | engine |
| A2 | Diff audit | the combination changes only bytes its single options change | engine |
| A3 | Diff audit | every changed byte equals the value its own option writes | engine |
| U1 | Unlock | 39-check emulator suite on the combination (unlock, relock, wrong press, pauses, walk, 9-level display, fast presses, throttle taper, 0x3203 field) | emulator, display manual, CAN logs |
| U2 | Unlock | the suite again for codes uuuddd, ddduuu, ududud with cap 2.5 km/h and limit 45 km/h | emulator |
| U3 | Unlock | stored config block ULK3 decodes to the requested values | engine |
| U4 | Unlock | size with unlock vs the largest official image (74,994 B); M500 48 V is 482 B over | engine |
| U5 | Unlock | codes written with + and - (`+++---`, `---+++`, `+-+-+-`, `++++----++++----`) build the same files as their u/d forms | engine |
| B0 | Battery | emulator on stock: cut / back-on thresholds = stored records | emulator |
| B1 | Battery | new rest / riding / back-on volts land on the nearest count | emulator |
| B2 | Battery | riding cut per cell above the 2.5 V cell minimum | cell datasheets |
| B3 | Battery | charge estimate 0 % at the riding cut and below | emulator |
| B4-B5 | Battery | switch-on: 0 % (no assist) below the threshold, not above; stock threshold matches `stock_values` | emulator |
| B6-B7 | Battery | stock and custom charge steps give the expected power % per charge % (builds with charge derate) | emulator |
| B8 | Battery | charge steps change nothing else (20 C / -5 C, capacity 0 / 13000) | emulator |
| B9 | Battery | `--battery-derate warm` and `off` at 0 C | emulator |
| B10 | Battery | no-data estimate falls under sag and comes back after rest | emulator |
| L1-L2 | Levels | pedal assist and throttle per level unchanged in the combination | emulator |
| L3 | Levels | `--throttle-level-pct` gives those caps | emulator |
| L4 | Levels | `--pas-level-gain` stored and never lowers assist | emulator |
| L5 | Levels | stock final assist (outer function) never exceeds the level max over a torque/cadence sweep | emulator |
| L6 | Levels | `--pas-level-max-pct` with stock values is byte-identical | bytes |
| L7 | Levels | `--pas-level-max-pct` moves the cap, the high-effort value and the full-load value; light pedalling unchanged | emulator |
| W1 | Start window | stock bytes at the window cap block, the window compare (300 calls) and the idle → window site; on m500/m536 both options are refused and the emulated outer function goes straight from idle to riding | bytes, emulator |
| W2 | Start window | stock: the window lasts 300 ticks and caps only at 4096, every level | emulator |
| W3 | Start window | `--start-window-max-pct 20,40,60,80,90` caps each level (levels 0 and 6 keep 4096), still 300 ticks; only the site and the appended block change; size = `output_size` | emulator, bytes |
| W4 | Start window | riding unchanged by the cap | emulator |
| W5 | Start window | a file carrying the `SWC1` block is refused as already patched | engine |
| W6 | Start window | with `--unlock`: cap and unlock suite both pass; size and size note | emulator, unlock suite |
| W7 | Start window | stock values (100 % on every level, 3.0 s, both) are byte-identical | bytes |
| W8 | Start window | `--start-window-s 0.1 / 1.5 / 5`: only the compare changes; 10 / 150 / 500 ticks; riding unchanged | emulator, bytes |
| W9 | Start window | `--start-window-s 0`: only the idle byte changes (the M500 48 V byte), no window, riding unchanged | emulator, bytes |
| W10 | Start window | length 2 s with the cap 20..90: 200 ticks, capped per level | emulator |
| T1 | Label texts | stock label = `LABEL_STOCK`; each text fills its reply length exactly (`movs r0,#N` at `LABEL_SEND`: 20/18/22, model 14 on m500/m543), rest of each 64-byte field zero | image |
| T2 | Label texts | only the BESST replies read the label: the only pc-relative loads into it are +0 and +8 of each field | image |
| T3 | Label texts | emulated replies on stock: `0x6001` / `0x6000` / `0x6002` send the three texts with their fixed total | emulator |
| T4 | Label texts | the stock texts written back leave the file byte-identical | bytes |
| T5 | Label texts | full-length new texts: only the text bytes change; the replies send them; the output opens as a label-edited copy | emulator, bytes |
| T6 | Label texts | short texts are padded with spaces; the replies send text + spaces with the same total | emulator |
| T7 | Label texts | one text alone changes only its field; `--label-model=-Q` (text starting with -) works | bytes |
| T8 | Label texts | why the length is fixed: a 7-character text written straight in crashes the emulated reply, a 21-character one announces 18 but sends 21 | emulator |

M543 has no charge-derate (restructured) or phase-advance stage, so R2, C3 and B6-B9
do not run for it, and the engine refuses those options there.

| ID | Area | Expected |
|---|---|---|
| FW-1 | Inputs | all six stock images found in `--fw` (by sha256) |
| FW-2 | Inputs | every other motor image in `--fw` is refused (29 in the Bafang_M500_M600 repo) |
| CUST-1 | Custom | the owner's custom file is identified as m600 (custom) |
| CUST-2 | Custom | it differs from stock 46.7 only inside the identification label |
| CUST-3 | Custom | five option sets (incl. the owner's build): output = stock output with the custom label kept |
| CUST-4 | Custom | unlock emulator suite on the patched custom file |
| CUST-5 | Custom | the stock texts written into the custom file give back the official stock file (its texts have the stock lengths) |

## Window (tests/test_gui.py)

Runs for each of the six builds and for every `--custom` file (prefix `m600/`, `m600-cust/`, ...).
Each output is compared with the engine run on the same input with options written out by hand.

| ID | Check |
|---|---|
| start/disabled | no file: Generate, presets and every option disabled |
| open, gen, status | opens as the right build, Generate enabled, green OK status |
| label | label line shown only for a label-edited file, with its three strings |
| owner-btn | "My M600 48 V build" enabled only on M600 48 V files |
| fields | fields reset to the opened build's stock values |
| derate-ui, pa-ui, derate-note | charge-derate and phase-advance controls disabled (with a note) where the build has none |
| summary-* | change summary and tab `*` markers (four tabs) follow the fields; All stock clears them |
| label-ui | label rows off, showing the opened file's texts; captions name the build's stock texts; hints count the fixed length |
| label-hint, label-pad, label-reset | a too long text turns its hint red and the summary and Labels tab show it; a short text says how many spaces pad it; All stock puts the file's texts back |
| code-default, code-bad-hint | the unlock code shows `++++----++++----` with a 16-press hint; another letter says "Use only + and -" |
| unlock-plusminus, unlock-mixed | `-+-+-+` and ` ++U-d− ` (mixed forms, a Unicode minus) = the engine with `dududu` / `uuuddd` |
| label-sw, label-hw-short, label-model-dash, label-trailing, label-all-stock | label texts = engine (full length, short, starting with -, trailing spaces trimmed, all three stock texts) |
| stock, stock-box | stock fields write a byte-identical copy and show the success box |
| unlock-*, low-voltage, switch-on, current, speed-cap, thr-levels, pas-gain, pas-max, derate-* | each option alone = the engine with the same option |
| *-size, *-sizebox, size-no, size-note | unlock size as predicted; the size confirmation appears only on M500 48 V, and "No" writes nothing |
| pa-no, pa-deg, pa-amps | phase advance asks "RISKY CHANGE"; "No" writes nothing; "Yes" = engine (degrees, and amps) |
| sw-ui, sw-stock | start-window rows enabled only where the build has a window (else disabled with a note); both off, showing the stock values (cap 100 each, length 3.0 s; 0.0 where there is none) in the fields and labels |
| sw-prefill, sw-typed, swl-summary | ticking the cap fills in the max row when it still shows the stock 100s, keeps values the rider typed; the summary lists both rows |
| start-cap, start-len, start-off, start-both | cap, length 1.5 s, length 0 and both together = engine |
| sw-size-no, sw-size-note, sw-size-yes | M500 43 V unlock + cap (75,032 B) asks the size question; "No" writes nothing; the note names the cap; "Yes" = engine |
| bad-start-* | length 5.5 s, length 1.25 s, length 0 with the cap, cap 101 %, cap `inf` / `1e309`: error box, nothing written |
| bad-* | throttle cap 9, bad code, a two-press code, non-number amps, amps over the maximum, amps below 5 / with 3 decimals / with two separators, gain 0 or 7.5, switch-on over the maximum, gap 0.4, unlock speed below the locked speed, equal or decimal charge points, phase advance 26 deg or 0.5 A, 10 V cut, unlock + fixed speed, three levels, label text too long / blank / not ASCII: error box, nothing written |
| type-letters, type-decimal, type-whole, type-max, type-padded | keys typed one by one into the real entries: letters, minus signs and spaces refused; one decimal comma or dot, no more decimals than the field takes; whole-number fields refuse a separator, level fields take a decimal comma or dot; nothing above the maximum; one padding zero is fine (`04.0`, `0300`, also pasted), more are not |
| type-code, type-label, type-over-selection, type-delete | the code takes + and - (and a Unicode minus), 16 presses at most; a label text stops at its length and takes plain ASCII; a refused key or paste over selected text keeps the text; deleting always works, even in a field that is still too long |
| levels-ui | throttle cap, gain, assist max and start-window cap rows have five fields (L1-L5), each showing that level's stock value; captions list the stock values |
| tab-order | the Tab key goes through the power tab in screen order: L1-L5 row by row, the start-window length after the start-window cap |
| sw-preset | a preset that ticks the start-window cap along with a new max row copies the new row, whatever order it lists them in (found by the PR review bot) |
| mark, mark-empty, mark-pair | a ticked value the engine would refuse turns red and the summary says so; unticked or fixed it doesn't; an empty level field is marked and the summary names empty fields; the at-rest cut below the riding cut marks the at-rest field |
| precheck, precheck-* | Generate lists every refused value, opens the first one's tab, writes nothing and doesn't run the engine; rules between fields: unlock speed above the locked speed, at rest at least the riding cut, back on at least rest + 1 V, length 0 with the cap, falling charge points |
| *-comma, unlock-padded | a decimal comma (current, speed, low-voltage cut, switch-on, unlock values, start-window length, charge-step power, phase-advance current, an assist-max level) = the engine with a dot; padded `04.0` / `0300` = the engine with 4.0 / 300 |
| limit-* | every field on every build (each of the 20 level fields on its own): its lowest and highest value pass the app and the engine, one step past either end is refused by both; the top can be typed into the field, one step more can't |
| combo | everything the build supports at once = engine |
| owner | owner preset = engine owner build (sha256 e3484203... on stock 46.7) |
| cust/owner-label, cust/owner-keeps | owner build of the custom file differs from stock's only in the label, and keeps the custom label |
| ref/* | already patched, one changed code byte, same-size patched, missing file and every other image refused at Open; options disabled afterwards |
| switch/* | owner preset disabled and inert after switching to an M500 file |

## Windows

| ID | Check | Result |
|---|---|---|
| X1 | `BafangPatcher.exe` (PyInstaller 6.22, Windows Python 3.12.10, Tk 8.6.15) under Wine: opens the owner's custom file passed on the command line and shows "OK: M600 48 V (46.7), owner's custom ..." with its label | PASS |
| X2 | `tests/test_gui.py` on that Windows Python under Wine | 290 / 290 PASS |
| X3 | `tests/test_gui.py` on the GitHub windows-latest runner (six stock images) | 246 / 246 PASS |

## Not covered (needs the bike)

- The bootloader was not dumped. Files up to 74,994 B match the largest official image;
  the M500 48 V unlock build (75,476 B) is larger and its acceptance is unknown.
- Real loop timing, real voltage sag, ride feel, motor temperature with phase advance.
- The exe on a real Windows PC (tested under Wine only). It is unsigned.

## Toolkit checks not ported (M600 48 V only, verified once in the old toolkit)

S6 over-voltage trip values untouched, S7 18 A = 464 counts vs the "4818" name,
S8 unlock level tables = display firmware tables, S9 0x6300 timing from the CAN log,
A4 temperature tables untouched. A2/A3 above already prove no patch touches bytes
outside its own sites on every build.
