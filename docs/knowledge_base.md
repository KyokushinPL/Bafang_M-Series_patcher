# Bafang M500 / M600 firmware — knowledge base

The single working reference for the project. It collects everything we know about
the M500/M600 controller firmware, the patch tool and its tests, the owner's
decisions, and what is still open, so any session can pick up the work from here.
Update it whenever a finding is made, a test is run or a decision is taken.

Last updated: 2026-12-17. Home: `docs/knowledge_base.md` in the private
[Bafang_M-Series_patcher](https://github.com/KyokushinPL/Bafang_M-Series_patcher) repo
(copy in the project files).

## What's here

- **Scope and ground rules** — what we trust, what we never do. **Read this first.**
- **Quick start** — run the tool and the tests in a few commands.
- **1. Hardware and image format** — MCU, flash map, header, checksum, bootloaders.
- **2. Supported variants** — the six official builds, their fingerprints and every
  per-variant address.
- **3. Speed, throttle, pedal assist, phase advance** — how the firmware limits
  speed and power, and where the knobs are.
- **4. Derating and protection** — low-voltage cut, charge derate, charge
  estimate, switch-on check, temperature.
- **5. CAN frames and display firmware** — the frames we use and the display's
  level tables.
- **6. Key-code mode toggle ("unlock")** — design, config block, hook sites, RAM.
- **7. Code and tools** — the combined app, the engine, the emulators, the tests,
  the Windows exe, the older toolkit, and how to rebuild.
- **8. Verification status** — what is proven, how, and when.
- **9. Owner decisions on record.**
- **10. Open questions, known bugs and risks.**
- **11. Roadmap** — next steps in order.
- **12. Sources** — documents provided and our own reversing material.
- **`docs/m600_48v_parameters.md`** — plain-number tables of the stock M600 48 V
  parameters (template for the other five builds, once the owner is happy with it).
- **`docs/third_party_tool_study.md`** — what an other 3rd party custom tool offers
  us (third-party, unverified, with our own checks).
- **`docs/endless_sphere_study.md`** — study of the Endless Sphere M500/M600 forum
  topic: what matches us, what doesn't, action items A1–A8 (untested user reports).
- **`docs/new_bootloader_and_m510_study.md`** — can the new-bootloader (boot3.0) M600
  and the M510 images change assist over CAN (`0x6011`/`0x6012`), which M510 versions
  people use, and their odd features.
- **Changelog.**

Status tags used below: **[verified]** = checked by an emulator run or a byte
comparison (date given); **[reversed]** = read from the disassembly, not executed;
**[unverified]** = stated somewhere, not yet checked; **[needs bike]** = only a
bench or ride test can settle it.

## Scope and ground rules

- Every address and value comes from our own disassembly of the official images,
  or from the documents listed in section 12. Nothing is taken from third-party
  offset lists.
- Third-party data such as the "Information after Diffing" notes in the repo's
  `Firmwares/Readme.md` is untested. We note that it exists, but we neither use it
  nor treat it as right or wrong.
- Nothing has been flashed to a bike. Every output is `*-UNTESTED.bin`. Keep the
  unmodified stock image and a proven way to re-flash it before any flash.
- The tool only accepts the six official stock images, or a copy whose only
  change is the identification label (such as the owner's custom M600 48 V file).
  Anything else is refused.
- Context of use: the owner services their own mid-drive e-bike for use on private
  land. The work is reverse engineering of firmware the owner already runs, plus a
  patch tool that edits that firmware offline.

## Quick start

Everything lives in the Bafang_M-Series_patcher repo. The app needs Python 3
(standard library) or just `BafangPatcher.exe`; the tests also need
`pip install unicorn capstone`. The six stock images are in the public
Bafang_M500_M600 repo under `Firmwares/Official/Motor/m500` and
`Firmwares/Official/Motor/m600/old bootloader (original version)`;
`tests/fetch_stock.py` downloads them (sha256-checked) into `firmware/`.

```
python bafanggui.pyw                         # the window (or BafangPatcher.exe)
python3 -I bafangpatch.py STOCK.bin OUT.bin  # no change -> identical file
python3 -I bafangpatch.py -h                 # every option, with limits
python3 -I tests/fetch_stock.py              # stock images into firmware/
python3 -I tests/run_all.py [--custom MY_FILE.bin]       # engine, 312 checks
xvfb-run -a python3 tests/test_gui.py [--custom ...]     # window, 291 checks
python3 unlock/test_unlock.py PATCHED.bin    # unlock suite on one file
sh unlock/build.sh m600                      # rebuild a blob (also m500, m500-36, m500-43)
```

The owner's current M600 build (sha256 of the result on stock 46.7 starts `e3484203`;
in the window: **My M600 48 V build**):

```
python3 -I bafangpatch.py STOCK_46.7.bin OUT-UNTESTED.bin --unlock \
    --charge-steps 15:74,10:37,5:30 --low-voltage-cut 39,41,45 --switch-on-empty 43
```

---

## 1. Hardware and image format

- **Controller MCU:** NXP S32K142 (ARM Cortex-M4F, Thumb-2), IAR-built image.
  Flash 0x0–0x3FFFF (256 KB); SRAM_L 0x1FFFC000–0x1FFFFFFF, SRAM_U
  0x20000000–0x20002FFF; initial SP 0x20003000 = top of SRAM_U. [verified M600,
  toolkit S2]
- **Display MCU:** STM32F103-class (Cortex-M3), Keil-built. The repo/dealer says
  C8T6 / 64 KB, but the chip photo reads CBT6 / 128 KB. [unverified]
- **Flash mapping:** the application image loads at flash `0x5000`, behind a
  bootloader that is **not** in the firmware file. File offset = flash − `0x4FE0`.
  The 32-byte header sits at flash 0x4FE0–0x4FFF; vectors at `0x5000`.
- **Header:** `file[0:3]` = hardware id (`0x89` M600, `0x88` M500), factory
  `0x45`, software type `0x82`. The bootloader answers the update announce with
  these, so they must not change. `file[4:16]` = 0 on this (pre-boot3.0) format.
- **Integrity:** the controller image carries **no checksum**, the firmware never
  checks itself, and the over-CAN update sends none. A patched image therefore
  flashes without a checksum fix-up. The bootloader is not in the dump, so a
  post-upload check can't be fully ruled out. [reversed] Owner report
  (2026-12-16): his bike runs his label-edited 46.7 file, so the bootloader accepts
  an image whose label bytes differ from stock. A code patch is still untested on
  the bike.
- **Bootloader generations:** the six supported images are the old format. The
  repo also holds a 2023+ M600 image ("new bootloader") whose header is
  `93 69 82 00 40 …` (boot3.0, 74,010 B); the M510 boot3.0 images keep a CRC-16 in
  the header. The tool does not support boot3.0. **Owner's bike: old format**
  (owner report 2026-12-16: the file running on it starts `89 45 82`; forum users
  report that boot-93 controllers refuse old-format files). Check again before
  flashing any other bike. The header's first bytes alone don't tell the format:
  M510 Rev_E boot3.0 images also start `89 45 82`; byte 4 = `0x40` plus a matching
  CRC16-XMODEM over `file[0x20:]` (big-endian at `0x10`) marks boot3.0 (all eight repo
  boot3.0 images match). The application never reads its header and has no CRC
  routine. M510 FC2.x images (`71 42 82`) are for an STM32-style chip, not the
  S32K142. [verified 2026-12-17; details in `docs/new_bootloader_and_m510_study.md`]
- **Free space:** the image has no internal gap of 0xFF/0x00 large enough for the
  unlock blob (checked on M500 15.8), so the blob is appended after the image.
  [verified 2026-12-15]
- **Speed limit:** the controller uses whatever limit arrives on the `0x3203` CAN
  frame from the service/programming tool. Changing the limit itself needs no
  patch; assist fades out between the limit and limit + 2 km/h.

## 2. Supported variants

Six official builds, one code base with per-variant data and small layout shifts.
Detection: size + 4-byte header + 16-byte current-sense struct (so a label-edited
copy is still recognised); `exact` = SHA-256 match. All six SHA-256s match the
images in the repo. [verified 2026-12-15]

| Key  | Model / build    | Stock file                                  | Size (B) | Header      | Stock current | SHA-256 (start) |
|------|------------------|---------------------------------------------|----------|-------------|---------------|-----------------|
| m600 | M600 48 V (46.7) | CRX10NC4818i132046.7-28-2230-20201121.bin   | 74,298   | 89 45 82 00 | 18.0 A        | 4dd80a40        |
| m643 | M600 43 V (45.7) | CRX10NC4320i132045.7-28-2230-20200115.bin   | 74,298   | 89 45 82 00 | 20.0 A        | ae6abf85        |
| m636 | M600 36 V (47.7) | CRX10NC3625i132047.7-28-2230-20201121.bin   | 74,298   | 89 45 82 00 | 25.5 A        | 978838a9        |
| m500 | M500 48 V (15.8) | CRX10NC4813i142015.8-28-2230-20210805.bin   | 74,994   | 88 45 82 00 | 13.0 A        | d343d6b6        |
| m543 | M500 43 V (43.9) | CRX10NC4315i142043.9-20-1652-20220408.bin   | 74,506   | 88 45 82 00 | 15.0 A        | 2f43cef6        |
| m536 | M500 36 V (17.7) | CRX10NC3617i142017.7-28-2230-20200911.bin   | 74,414   | 88 45 82 00 | 18.5 A        | 125441fb        |

**Identification label:** three zero-padded 64-byte ASCII strings (0xC0 bytes) at
`LABEL`: m600/m643/m636 `0x16D40`, m500 `0x16FF8`, m543 `0x16E10`, m536 `0x16DB4`.
Field 1 is the software version, field 2 the hardware version, field 3 the model
(BESST reads them as `0x6001`, `0x6000`, `0x6002`). They are the only text in the
images, and only the BESST replies read them: the code loads just +0 and +8 of each
field (section 5). Patches leave them alone; the `--label-*` options change them.
[reversed; verified 2026-12-17, T1-T3]

| Build | Software version (`0x6001`) | Hardware version (`0x6000`) | Model (`0x6002`) |
|---|---|---|---|
| m600 | `CRX10NC4818i132046.7` (20) | `CR X10N.500.FC 3.2` (18) | `CR X10N.500.FC 3.2 A18` (22) |
| m643 | `CRX10NC4320i132045.7` (20) | as m600 | as m600 |
| m636 | `CRX10NC3625i132047.7` (20) | as m600 | as m600 |
| m500 | `CRX10NC4813i142015.8` (20) | `CR X10N.250.FC 4.2` (18) | `CR X10N.250.FC` (14) |
| m543 | `CRX10NC4315i142043.9` (20) | `CR X10N.250.FC 4.2` (18) | `CR X10N.250.FC` (14) |
| m536 | `CRX10NC3617i142017.7` (20) | `CR X10N.250.FC 4.2` (18) | `CR X10N.250.FC 4.2 A30` (22) |

The number in brackets is the text's length, which is also the fixed length its
reply always sends (`LABEL_SEND`, section 5). The software version names the
voltage and a current (`4818` = 48 V, 18 A); changing the text changes nothing but
what BESST shows (the current stays the stored limit). [verified 2026-12-17]

**Input classes** (`bafangpatch.identify`): `stock` (exact SHA-256); `custom` (a
known label-edited file, listed in `KNOWN_INPUTS`); `label` (SHA-256 of the image
with the label zeroed equals that build's `CODE_SHA`); `modified` (build recognised,
other bytes differ: refused); `patched` (unlock block at `UNLOCK_BASE`: refused);
`unknown` (refused). The first three are accepted. [verified 2026-12-16, I1-I5]

**Owner's custom M600 48 V file** (`CRX10NC4818i132046.7-28-2230-20201121_fk.bin`,
sha256 `86d4ecd2...`, 74,298 B): stock 46.7 code; only the label differs:
`CRX10NC4810i142015.5 | CR X10N.250.FC 4.2 | CR X10N.250.FC 4.2 A30` (stock:
`CRX10NC4818i132046.7 | CR X10N.500.FC 3.2 | CR X10N.500.FC 3.2 A18`). Accepted as
m600; every patch of it equals the stock patch with its label kept. Not in any
repo. [verified 2026-12-16, CUST-1..4]

Notes: m643/m636 share every address with m600. m500 code is mostly +0x2B8 vs
m600. m543 has a restructured charge derate and **no phase-advance stage**. m536
has mixed layout shifts and its RAM pool at 0x200024C0.

Current-sense scale: the stored limit word at `CUR_STRUCT + 0x0C` is in counts;
amps = counts × scale / 409600 with scale **15873** on M600 (two shunts) and
**7936** on M500 (one shunt). Stock counts: m600 464, m643 516, m636 658,
m500 670, m543 774, m536 954.
At run time the current object (init m600 `0x9708`, update `0x9848`; +0x100 on
m500/m543) adds the word at `CUR_STRUCT + 0x34` (25 on M600, 51 on M500, both
≈ 1.0 A) to the stored limit in normal riding and scales the sum by a factor that
starts at 4096: stock m600 464 counts (18.0 A) → active word 489 (≈ 19.0 A); a
patched 15 A (387) → 412. Same in stock, so the tool's amps are the stored value,
not the final word. Whether the measured current carries the same offset is not
known. [emulated 2026-12-16 on all six; purpose = hypothesis]

Per-variant key addresses (flash; subtract 0x4FE0 for file offset). The stock
bytes at every patch site were confirmed on all six by applying each option.
[verified 2026-12-15]

```
                 m600      m643   m636      m500      m543      m536
CUR_STRUCT     0x16E80     =m600  =m600     0x17138   0x16F50   0x16EF4
VOLT_CFG       0x16B68     =m600  =m600     0x16E20   0x16C38   0x16BDC
SOC_CFG        0x16A34     =m600  =m600     0x16CEC   0x16B04   0x16AA8
SPEED_GETTER   0x995A      =m600  =m600     0x9A5A    0x9A5A    0x995A
THR_AT (caps)  0xAB0A      =m600  =m600     0xAE72    0xAE2A    0xAB0A
PAS_CFG        0x1661C     =m600  =m600     0x168D4   0x166EC   0x16690
PAS_MAX (L1)   0x13DF8     =m600  =m600     0x140B0   0x13FE4   0x13F9C
PAS_LIMIT      0x144BC     =m600  =m600     0x14774   0x146A8   0x145FC
START_CAP      0x143C0     =m600  =m600     none      0x145AC   none
START_WIN      0x143AE     =m600  =m600     none      0x1459A   none
START_IDLE     0x14360     =m600  =m600     none      0x1454C   none
HOOK_LEVEL     0x8192      =m600  =m600     0x823C    0x823C    0x8192
HOOK_THR_ACT   0x14DE0     =m600  =m600     0x15098   0x14FC0   0x14F04
HOOK_THR_TAPER 0x14E34     =m600  =m600     0x150EC   0x15014   0x14F64
HOOK_FB        0x6CC2      =m600  =m600     0x6D08    0x6D08    0x6CC2
SON imm site   0x574C      =m600  =m600     0x5750    0x5750    0x574C
PA_IFULL       0x11734     =m600  =m600     0x119D8   none      0x118D8
PA_MOVS/RSBS   0x11754/5E  =m600  =m600     0x119F8/A02 none    0x118F8/902
UNLOCK_BASE    0x1721C     =m600  =m600     0x174D4   0x172EC   0x17290
LABEL_SEND     0x760A/0x7792/0x790C (20/18/22) on m600/m643/m636/m536;
               0x767E/0x7814/0x7992 (20/18/14) on m500/m543
VARS (RAM)     0x20002524  =m600  =m600     0x20002524 0x20002524 0x20002510
```

Correction to the earlier brief: its address table gave m636 the m536 values for
`CUR_STRUCT`, `VOLT_CFG`, `SOC_CFG`, `PAS_CFG`, `HOOK_THR_ACT` and
`HOOK_THR_TAPER` (0x16EF4, 0x16BDC, 0x16AA8, 0x16690, 0x14F04, 0x14F64). The engine
uses the m600 addresses for m636, and those are the ones its stock-byte checks and
the unlock emulator pass on. [verified 2026-12-15]

Derived sites: `CUR_LIMIT = CUR_STRUCT+0x0C`; voltage records at `VOLT_CFG+0x10`
and `+0x40` (fields 6..9 = rest-cut / rest-back / ride-cut / ride-back counts);
charge-estimate table at `SOC_CFG+0x28` (breakpoints), `+0x58` (slopes), `+0x84`
(offsets); PAS gain bytes at `PAS_CFG+0x114`; throttle level caps at
`THR_AT + 6·i` (i = 0..4). Outer assist function (`PAS_LIMIT` = L1 high-effort
`movw r0`): high-effort value at `PAS_LIMIT + 0x36·i` (i = 0..4, L5 is `mov.w r0,#0x1000`),
cap at `PAS_LIMIT + 6 + 0x36·i` (i = 0..3), L5 cap block (14 bytes, `cmp.w`/`mov.w
#0x1000`) at `PAS_LIMIT + 0xDE`. [verified 2026-12-16 on all six stock images]
Start window (state 1 of the outer function, which begins at `START_CAP − 0xB2`):
its 14-byte cap block at `START_CAP` (the same bytes as the L5 cap block), the window
compare `cmp.w r0,#0x12c` at `START_WIN` (= `START_CAP − 0x12`; counter at +0x98,
cleared when the window starts) and the idle → window `movs r0,#1` at `START_IDLE`
(= `START_CAP − 0x60`). M500 48 V has the same outer function with `movs r0,#2` there
(m500 `0x14618`: idle → riding) and its state-1 code unused; m536 has no state-1 code.
The state byte is written only there, in the outer function itself and by two resets
to 0. [verified 2026-12-16, disassembly of all six]

Stock functions the hooks call (decoded from the BL at each hook site, identical
to the addresses hard-coded in `build.sh`) [verified 2026-12-15]:

```
                       m600/m643/m636   m500      m543      m536
level-code mapper      0x8098           0x8142    0x8142    0x8098
throttle-active fn     0xAB30           0xAE98    0xAE50    0xAB30
speed taper            0x151A0          0x15458   0x15380   0x152C0
current-speed fn       0x9952           0x9A52    0x9A52    0x9952
```

The mapper and throttle-active function read only r0, so the hook shims may
clobber r1–r3 safely. [verified 2026-12-15, disassembly]

Functions the emulators call (`emu/emulators.py`, Thumb addresses without the +1)
[verified 2026-12-16 on all six stock images]:

```
                    m600/m643/m636  m500     m543     m536
low-voltage status  0x95EA          0x96EA   =m500    =m600
voltage back-on     0x9632          0x9732   =m500    =m600
SOC table lookup    0x6164          0x6198   =m500    =m600
switch-on check     0x572E          0x5730   =m500    =m600
charge estimate     0x6286 / 0x645E 0x62BC / 0x6496   =m500  =m600
charge derate       0x151F6         0x154AE  none     0x15316
PAS output          0x13CA2         0x13F5A  0x13E8E  0x13E46
torque filter       0x13C20         0x13ED8  0x13E0C  0x13DC4
level band          0x13BE8         0x13EA0  0x13DD4  0x13D8C
outer assist, from  0x14444         0x146FC  0x14630  0x14584
  effort update to  0x145DC         0x14894  0x147C8  0x146F6
effort (RAM)        0x200001C8      =m600    =m600    0x200001C4
throttle cap        0xAADE          0xAE46   0xADFE   =m600
ride state          0x94E0          0x95E0   =m500    =m600
label reply, SW     0x75F8 (4 steps) 0x766A  =m500    =m600
label reply, HW     0x7780          0x7800   =m500    =m600
label reply, model  0x78FA          0x797E   =m500    =m600
frame start/mid/end 0x6056/60A0/6100 0x608A/60D4/6134 =m500 =m600
```

`label_reply()` calls the four step functions of one reply in order (each step's
address is in the step table, section 5), with the frame builders, the CAN send
(m600 `0x5E64`, m500 `0x5E9A`), the check (`0x7530` / `0x75A0`) and the bookkeeping
calls stubbed; memcpy and strlen run from the image. It returns the announced total,
the bytes handed to the frames and the sub id. [2026-12-17, T3]

`start_window()` runs the whole outer function (m600 `0x1430E`–`0x14600`, m500
`0x145C6`–`0x148B8`, m543 `0x144FA`–`0x147EC`, m536 `0x144A0`–`0x1471A`) once per
10 ms tick with every function it calls in the original image stubbed (the curve
returns a set value); code appended after the image, such as the start-window cap
routine, runs for real. [2026-12-16]

Struct layout shifts: on M500 48/43 V the CAN sub-object sits at +0x80 (M600 and
m536: +0x7C) and the voltage / current objects at +0x20 / +0x24 (others +0x1C /
+0x20); m536 reads the PAS config pointer at r5+0x98 (others +0x9C).

## 3. Speed, throttle, pedal assist, phase advance

- **Speed limit getter** (m600 `0x995A`): a 6-byte leaf, `ldrh.w r0,[r0,#0x4a];
  bx lr` (limit in 0.1 km/h). Assist fades between the limit and limit + 2 km/h.
  The taper does signed 16-bit math, so never use `0xFFFF` as "no limit"; keep
  values well below 3276. `--speed-cap-kmh` replaces the load with
  `movw r0,#limit`. [reversed; emulator-checked through the taper]
- **Current limit (ceiling):** one stored word at `CUR_LIMIT`. m600 stock 464
  counts = 18 A. It tracks the rated current on all six builds. An "18" seen
  elsewhere in the image is for the battery gauge / display, not the ceiling.
  Tool range 5 A to `CUR_MAX` (26 A M600, 20 A M500). [reversed; needs bike]
- **Throttle:** the firmware has a real throttle ride mode. It reads the throttle
  wire directly and uses the **same speed taper** as pedal assist. Per-level caps
  are five `movw` immediates near `THR_AT`: stock 40 / 55 / 70 / 85 / 100 % (of
  4096). [reversed; emulator L2]
- **Pedal assist:** torque-sensor board over CAN (source 1, frame `0x3100`; torque in
  mV, 750 at rest, and cadence in rpm per the repo's CAN notes). Two functions, both
  emulated on all six builds [reversed 2026-12-16; emulator L1, L5-L7]:
  - *Assist curve* (`PAS output` in section 2): start value below `PAS_CFG+0xE0`
    (806 mV): 200 / 200 / 200 / 300 / 800 of 4096. Above it, linear:
    `((gain·[+0x110]·357 >> 12) − 100)·1000 / (E/3.3 − E0/3.3) · (t − E0) · band / div`
    with gain u8 at +0x114.., E = full-load u32 at +0xE8.. (11878 / 11059 / 10240 /
    9216 / 8601), div 650 on L1-L2 and 1000 on L3-L5. Note the units mix: t − E0 is in
    mV but the span divides E0 by 3.3 too. Band (speed multiplier, table at +0x1C
    thresholds / +0x94 values): ×1.0 to 10 km/h, then 1.2 / 1.3 / 1.4 / 1.5 / 1.6 / 1.7
    up to 15 / 20 / 25 / 30 / 35 / 60 km/h (speed taken as 0.1 km/h; above 60 the
    lookup falls off its table and returns a stray value). Above t = E/3.3 the curve
    switches to the level max (`PAS_MAX` movw r4 sites).
  - *Outer function* (caller, state machine at +0x6C: 0 idle, 1 start, 2 riding;
    called every 10 ms by the status task). **Start window:** on m600/m643/m636 and
    m543, each time pedalling starts or resumes (also after coasting), state 1 runs
    for 300 calls (≈ 3 s) and uses the curve alone, capped only at 4096: no effort
    boost, no low-cadence blend and **no level max** (none of the three copies; the
    curve's own full-load copy limits only part of the range). m500 and m536 go from
    idle straight to state 2 (no start window). The tool can cap the window per level
    and change its length, both off by default (start-window options below). State 2 updates a smoothed effort
    number `G += ((t − 901)·cad·88/3195·10/95 − G)·([+0xFC]/10) >> 12` (1/32 per cycle),
    then per level: if G ≥ 100 / 90 / 80 / 75 / 65, assist ×= G / that; if G ≥ 150,
    assist = level max; then assist = min(assist, level max); then, if cadence < 71,
    assist = assist·cad·50 >> 12 + 11·(70 − cad). m536 has no low-cadence blend, uses
    the raw cadence, and multiplies the curve by 0.92 (`movw #0xEB8`, m536 `0x14534`)
    on every level before the per-level step; only L5 with torque ≥ 3686 mV keeps
    ×1.0 for the first 200 calls (≈ 2 s) after pedalling starts. So m536 gives 92 %
    of the M600 value below the level max; the max itself is unchanged. Its throttle
    caps are ×0.92 too (ride function, after the cap lookup). [emulated 2026-12-16;
    the earlier "on L5 ×0.92 after 200 cycles" reading was backwards. The repo
    emulator's m536 `assist()` starts after this stage, so it shows m536 at ×1.0;
    open item in section 10.]
  - Start window measured (m600 and m543 alike, 80 rpm, start-window peak vs riding,
    % of full demand) [emulated 2026-12-16]. Stock: L1 at 2,400 / 2,800 mV gives
    34–41 / 42–51 % (5–15 km/h) vs 35 % riding; L2 48–57 / 59–71 % vs 55 %; L3–L5
    never above their max. With `--pas-level-max-pct 20,40,60,80,90`: L1 25–30 % from
    2,000 mV up to 42–51 % at 2,800 mV (max 20 %); L2 up to 59–71 % (max 40 %); L3
    62 % at 15 km/h (max 60 %); L4/L5 hold. Below ~1,600–2,000 mV the start window
    gives less than riding. A lower `--pas-level-gain` softens it (L1/L2 gain 3/5
    instead of stock 7/9: peaks 23 / 41 % at 5 km/h, 28 / 49 % at 15 km/h).
  - *Start-window options* (owner decision 2026-12-16; both off by default; M600 builds
    and m543 only, refused with a note on m500/m536). `--start-window-max-pct M1..M5`
    replaces the 14-byte cap block at `START_CAP` with `bl` + 5 `nop` to a 44-byte block
    appended after the image (after the unlock block when both are used): `SWC1`
    marker, a 28-byte routine and six u16 caps for levels 0–5 (level 0 and 6+ keep
    4096). The routine reads the level byte at `[r4]` and lowers `[r6+8]` to the level's
    cap. Values are truncated like the level max (35 % = 1433); 100 % on every level is
    the stock cap and writes nothing. The app fills in the max row when the cap is
    ticked, so the max holds from the first second; lower values give gentler starts.
    `--start-window-s S` (0–5 s in 0.1 s steps, stock 3.0) rewrites the window compare
    at `START_WIN` with S × 100 calls (a Thumb-2 modified immediate: every value up to
    255 and every even value up to 510 fits); 0 s instead changes `START_IDLE` to
    `movs r0,#2`, the M500 48 V byte, so pedalling goes straight to riding. 0 s together
    with a cap is refused (the cap would do nothing). Neither option changes riding
    (state 2). The curve's own soft start stays (about 7 calls from the start value up
    to the target), so with 0 s riding ramps up the same way from the first call, never
    above the level max. [emulated 2026-12-16: repo tests W1–W10 and a whole-chain
    harness, 1,350 cap and 2,948 length checks on m600/m643/m636/m543; needs bike]
  - The level max lives in three places per level (curve full-load value, outer
    high-effort value, outer cap); `--pas-level-max-pct` changes all three, which
    holds the max in riding (state 2) on all six, but not in the start window above
    (M600 builds and m543); `--start-window-max-pct` covers the window. Per-level
    values are ROM constants, not exposed over CAN (no `0x6011`/`0x6012` parameter
    block handler on any of the six [verified 2026-12-16]; see section 5). The
    earlier reading "max applies only past the full-load point" came from emulating
    the curve alone and was wrong.
- **Phase advance** (m600 `0x11700`): angle = maxdeg × I / Ifull, no clamp above
  Ifull. maxdeg = two `0xF` immediates (`movs r0,#0xf` and `rsbs.w r0,r0,#0xf`);
  Ifull = a `mov(w) r1` in 0.01 A (stock m600 18.0, m643 20.0, m636 25.0, m500
  10.0, m536 17.0 A). Absent on m543. **RISKY:** too much advance makes the motor
  hotter and weaker past its best point, can push voltage up at high revs, and can
  run rough. Tool range 0–25° and 1–60 A. [reversed; needs bike]
- **Ride chain** (ride function m600 `0x14D38`, same structure on all six). Pedal
  assist: PAS demand → speed taper → charge derate → controller temperature → motor
  temperature. Throttle: per-level cap → taper → the same three → throttle soft
  start (m600 `0x157AC`: 50–85 % until a motor-speed value reaches 46). Walk mode
  only below 6.1 km/h. The speed-limit getter has exactly one caller (the taper) on
  all six builds, and no other stage uses wheel speed, so there is **no second speed
  cap** (no ~32 km/h limit) in 46.7 and the other five. [reversed 2026-12-16, all six]
- **Boost** (display long press; the owner confirmed it from the display manual):
  `0x6300` byte 0 bit 5 sets state bit 19. With that bit set, speed ≥ 25.0 km/h,
  level ≥ 1 and the throttle not in use, the ride function sends **full demand
  (4096) with no PAS curve, no speed taper and no controller-temperature stage**
  (charge derate and motor temperature still apply). Boost therefore has no speed
  limit at all. Same code on all six builds. **It bypasses the locked mode and the
  unlocked safety limit**: no unlock hook sits on this path (section 10).
  [reversed 2026-12-16, all six]
- **PAS band above 60 km/h:** the band lookup runs past its last threshold and
  returns the low 16 bits of the object pointer, a fixed but meaningless
  multiplier. In normal riding the outer function still caps assist at the level
  max, so it cannot go above the level max. [reversed 2026-12-16]

## 4. Derating and protection

- **Low-voltage cut** (status fn 0x106E0; voltage obj 0x20001EDC; 0.02403 V per
  count, `counts × 9842 / 4096 = 0.01 V`). On/off, not a taper. Below the cut
  for 100 checks sets a warning bit that stops the motor; it comes back only above
  the back-on voltage or after a power cycle (state in RAM). Stock values:

  | Build        | Rest cut | Ride cut | Back on | Charge 0 % | Switch-on 0 % below |
  |--------------|----------|----------|---------|------------|---------------------|
  | 48 V (m600, m500) | 42.0 V | 40.0 V | 46.0 V | 40.0 V | 44.0 V |
  | 43 V (m643, m543) | 38.0 V | 36.0 V | 42.0 V | 37.0 V | 41.0 V |
  | 36 V m636    | 32.4 / 32.5 V | 30.4 / 30.5 V | 35.4 / 35.5 V | 30.0 V | 33.8 V |
  | 36 V m536    | 32.8 / 32.5 V | 30.8 / 30.5 V | 35.8 / 35.5 V | 30.0 V | 33.8 V |

  "Rest" applies when battery current is under ~1 A. On the 36 V builds the two
  voltage records differ (record 1 / record 2). [verified 2026-12-16, emulator
  B0–B5 on all six]
- **What `--low-voltage-cut` moves:** both voltage records, the switch-on threshold,
  and, where the charge estimate's 0 % point differs from the riding cut (43 V and
  36 V builds), the first breakpoint / slope / offset of the SOC table, so the
  estimate reads 0 % exactly at the new riding cut. [verified 2026-12-16, R4/B3]
- **Over-voltage trip:** > 59.18 V, clears < 57.19 V on M600 48 V (display error
  07). The tool never touches it. [verified M600, toolkit S6/A4]
- **Speed-sensor watchdog (display error 21)** (method m600/m643/m636 `0x131AC`,
  m500 `0x13464`, m543 `0x13394`, m536 `0x13350`; called from the 10 ms status
  task). It counts while the controller is in the riding state (12), a motor-speed
  value is ≥ 10 and a wheel-speed channel reads 0. It trips after 146 calls (~1.5 s)
  with the motor value ≥ 200, and after 290 / 506 / 794 / 1154 / 1442 calls below
  200 / 150 / 100 / 50 / 20 (up to ~14.4 s); in walk mode 234–2322. It never counts
  with the motor value < 10, and never trips while the brake is held. The caller
  passes 400 (walk 1000) but truncates it to 8 bits (144 / 232), a stock bug that
  shortens the intended timeouts. On a trip: fault bit 21 → error 21; the start
  check refuses any fault, so the run request drops and the riding state goes to
  the stop sequence. It latches until both wheel-speed channels pulse again.
  **Until it trips, speed reads 0**, so the speed limit and the locked throttle cap
  see 0 km/h: full assist and throttle for ~1.5–14 s. Timing assumes the usual
  8 MHz crystal (core 80 MHz, SysTick reload 40,000 = 0.5 ms, status task every 20th
  tick). [timeouts emulated 2026-12-16 on all six; stop path reversed]
- **Charge derate** (m600 0x151F6): state of charge × battery temperature band ×
  capacity class. A battery that sends no data reads as 0 °C, so the cold rows
  apply and the cap starts around 30–40 % charge — the "goes weak too early"
  effect. Stock no-data steps: 74 % from 30 %, 37 % from 20 %, 30 % from 10 %.
  Class-10 (0–9 °C) row at m600 `0x15398..0x153CA`. Same layout on
  m600/m643/m636/m500/m536 at shifts {0, 0, 0, +0x2B8, +0x120}; **restructured on
  m543 (0x153D6), not patched.** [reversed; emulator B6–B8 on M600]
  Full M600 48 V matrix [emulated 2026-12-16]: **four** temperature bands
  (below −10 °C, −10 to −1 °C, 0–9 °C, ≥ 10 °C); **three** capacity classes by the
  capacity the battery reports in `0x3400` bytes 0–1 (class fn m600 `0x968A`):
  6,000–9,999 → class 8, ≥ 12,000 → class 12, anything else (incl. 0 = no data) →
  class 10. Below −10 °C (every class): 20/30/50/83 % up to 10/20/50/100 % charge,
  so never full power even when full (only a battery that reports its temperature
  can get there; no data reads 0 °C). Class 10 (every no-data battery): −10 to −1 °C
  30/37/54 % up to 10/20/40 % charge; 0–9 °C 30/37/74 % up to 10/20/30 %;
  ≥ 10 °C 40/60 % up to 10/15 %. Class 12: −10 to −1 °C 37/74 % up to 10/30 %;
  0–9 °C 37/74 % up to 10/20 %; ≥ 10 °C 50/78 % up to 5/10 %. Class 8 (harsher):
  −10 to −1 °C 20/30/54 % up to 10/20/50 %; 0–9 °C 20/30/37/75 % up to
  5/10/20/40 %; ≥ 10 °C 30/60 % up to 10/20 % (same on m600/m643/m636/m500/m536;
  m543 not emulated) [verified 2026-12-16; class 8 and the below −10 °C band were
  missed before]. `--charge-steps` changes only the class 10 0–9 °C row; `warm`
  uses the ≥ 10 °C row at every temperature, for every class (all four bands), so it
  also drops the cold caps of a battery that reports a real sub-zero temperature (a
  user-chosen override: a −15 °C pack then gets the warm caps); `off` leaves only the
  0 % cut.
- **Charge estimate without battery data** (0x6286): voltage → % via 0x6164 and
  the `SOC_CFG` table. No sag compensation. It rises toward the reading when the
  reading is well above it and ticks down slowly otherwise. [emulator B9 on M600]
- **Switch-on empty check** (0x572E, imm at the SON site): at switch-on, charge
  is forced to 0 (no assist) if the pack is below the stored threshold. A value
  below the charge estimate's 0 % point (the riding cut) changes nothing, because
  the estimate reads 0 % there anyway: m600 `--switch-on-empty 38` alone still
  reads 0 % below 40.2 V; with `--low-voltage-cut 36,36,37` added, assist starts
  from 37.9 V (m536: 29 V needs a lower cut too). [emulated 2026-12-16]
- **Temperature derates** (ride obj 0x20001F00): controller NTC and motor PT1000;
  fade functions at 0x15696 (controller) and 0x15716 (motor), a compare chain on
  the sensor reading (getter 0x9F3C, field +0x12) with `movw` multipliers of 4096.
  Decoded and emulated on M600 48 V (2026-12-16), reading taken as °C:
  controller 100 % below 70, 95 / 85 / 75 / 45 / 35 % from 70 / 72 / 74 / 76 / 78,
  0 % from 82 to 150 (151+ = sensor-fault range → 35 %); motor 100 % below 130,
  90 / 80 / 70 / 60 / 50 / 30 % from 130 / 135 / 140 / 145 / 150 / 155, 0 % from
  165. Hard protect: controller > 90 °C, motor > 180 °C, with hysteresis;
  sensor-open faults on the ADC rail. The tool never touches them.
- **d-axis correction** (0xAFA4): when Id < 0 it adds a step per control cycle to
  an output accumulator up to a limit. Ride effect unknown. [reversed]

## 5. CAN frames and display firmware

| Frame    | Direction            | What we use it for |
|----------|----------------------|--------------------|
| `0x3203` | service tool → controller, and controller broadcast | Speed limit (0.1 km/h in the settings object; reported in 0.01 km/h). Hooked at `HOOK_FB` so the display shows the active limit |
| `0x6300` | display → controller, ~every 100 ms | Assist level: byte 0 bits 0–3 = level count (3/5/9), byte 1 = level code. `05 0B …` = 5-level display at level 1 |
| `0x3100` | torque-sensor board → controller | Pedal torque/cadence for assist (source 1) |

**CAN protocol** (29-bit ID = `source<<24 | target<<19 | op<<16 | code<<8 | sub`;
devices 1 torque sensor, 2 controller, 3 display, 4 battery, 5 BESST, 0x1F broadcast;
ops 0 write, 1 read, 2 ack, 3 error ack, 4/5/6 long start/middle/end). The
controller's own decode matches this layout. [verified 2026-12-16, disassembly]

- From BESST (source 5) the controller answers only `0x6000`–`0x6004` (HW, SW,
  model, SN, customer no.), `0x0000`, `0x62xx` (position-sensor calibration flag;
  any sub on the M600 builds and m536, only `0x6200` on m500/m543), `0x3203`,
  `0x32FE` (undocumented: two bytes kept in params `0x49`/`0x4A`), `0x2000` and
  `0x80xx`. Handler m600 `0x8B38`, m500 `0x8BFC`. **There is no handler for the
  `0x6011`–`0x6018` parameter blocks**, so tools that edit them (BESST "configurable
  firmware" pages, other 3rd party custom tools) change nothing on these builds. [verified
  2026-12-16, all six]
- **Other builds (2026-12-17):** the repo's boot-93 M600 46.2.yy answers the same
  services (update announce moved to `0x4000`, still empty) and has no
  `0x6011`/`0x6012` either. The M510 images (FC1.0) and one forum build, "M600 46.2
  BESST Pro" (M510-based code), do handle them, but a write only changes per-level
  assist max %, per-level speed %, start pulses and an acceleration step; on most of
  them a speed % below 100 switches that level off (integer bug). [emulated on M510;
  `docs/new_bootloader_and_m510_study.md`]
- **Label replies** (`0x6000` hardware version, `0x6001` software version, `0x6002`
  model): a long transfer whose steps come from a step table (0x1C-byte records,
  three handler pointers, type, state id, group, step and the step function; m600
  `0x15FCC`, m500 `0x16284`). The start frame announces a fixed total set by
  `movs r0,#N` at `LABEL_SEND` (20 / 18 / 22, or 20 / 18 / 14 on m500/m543). Then
  8 bytes from +0, 8 bytes from +8 and an end frame with `strlen(text) − 16` bytes
  from +16; m500/m543 send their 14-character model as 8 bytes, then a fixed 6. So
  a text must keep length N: under 16 characters the copy length goes negative (the
  emulated reply crashes), and longer text announces N but sends more than an 8-byte
  frame holds. `--label-sw` / `--label-hw` / `--label-model` therefore take up to N
  plain ASCII characters and pad shorter text with spaces; the emulated replies then
  send the new text with the same total. [verified 2026-12-17, disassembly and
  `label_reply()` on all six, T1-T8]
- `0x6003` (serial number, 40 bytes) and `0x6004` (customer number, 24 bytes) are
  written by BESST into the controller's RAM and parameters, not into the firmware
  image, so the tool can't set them. [reversed]
- `0x3203` write (m600 `0x8904`): u16 speed in 0.01 km/h with no upper clamp
  (0 → 25.00 km/h), wheel code (high 12 bits inches, low nibble tenths; 0 or `FF FF`
  → 28.0"), circumference mm (0 → 2232). Stored as params `0x1C` (speed, 0.1 km/h),
  `0x1D`, `0x1E`, so it survives a power cycle; acked with op 2. [reversed]
- `0x2000` (update announce) calls an empty function in the application on all six.
  [verified 2026-12-16, disassembly] So only the bootloader can take an update,
  presumably at power-up. [hypothesis, needs bike; open question in section 10]
- Battery `0x3400` (source 4): bytes 0–1 capacity (→ charge-derate class, section 4),
  2–3 remaining, byte 4 charge % (used if ≤ 100). [reversed]
- Third-party notes on these frames: `docs/third_party_tool_study.md`.

Level codes as the display sends them (display tables at `0x08019ACC/AD0/AD6`;
the unlock blob uses the same tables) [verified, toolkit S8]:

```
3 levels: 00 0C 02 03
5 levels: 00 0B 0D 15 17 03
9 levels: 00 01 0B 0C 0D 02 15 16 17 03      walk = 06
```

Display firmware **DPC241CI10202.3** (92,864 B):

- STM32F103-class, Keil, FreeRTOS, compressed `.data`. Flash = file offset +
  `0x08003FE0` (image at `0x08004000`).
- Header: `81 49 83` = hw/factory/sw type; `0x10` = len(file) − 32 (LE u32);
  `0x14` = CRC16-XMODEM over `file[0x20:]` (LE). A modified display image must fix
  both. (The controller image has neither.)
- Keys are GPIO (PB10/PA10/PA9…). Scanner at `0x08005BC6`; event bits at RAM
  `0x20000034`; dispatch table of {mask, handler} at RAM `0x20000038`.
- Level index at `0x2000126C+0x8F`. The `0x6300` frame is built at `0x08007B7A`.
- The display also reads the battery's own `0x3400`/`0x3401` frames (CAN dispatch at
  `0x08006EA8`: codes 0x31, 0x32, 0x34, 0x35, 0x60, 0x63, 0x64, 0x99, 0xAA).
  [reversed 2026-12-16]
- The display only shows the controller's speed limit (`0xFFFF` renders as "no
  limit"); it never writes it. So level-sequence detection lives in the
  controller alone and the display stays stock.
- Display manual (DP C240.CAN; C241 is the Bluetooth twin): levels 0–5, level 1 at
  switch-on, short press < 0.5 s, hold > 2 s (hold "−" = walk, hold "+" =
  lights).

## 6. Key-code mode toggle ("unlock")

A rider-selectable mode for private land: toggle between the configured limit and
a higher owner-set safety limit, with the throttle kept compliant while locked.

- **Always starts locked.** The unlocked flag lives only in RAM (a free slot in a
  RAM pool), never in EEPROM, so every power-on starts at the configured limit with
  the throttle capped.
- **Locked throttle:** full up to `thr_cap` (default 4.0 km/h), fading to zero by
  `thr_cap + 2` km/h, and ignored above that so pedal assist keeps working. The
  tool refuses a cap above 4.0, so the throttle gives nothing from 6 km/h
  (EN 15194 start-up assistance).
- **Unlocked:** pedal assist and throttle run to the owner-set safety limit
  (default 99.0 km/h; a cap so an off-ground wheel can't spin up without bound).
- **Toggle:** enter a code of level presses (+ = one up, − = one down; default
  `++++----++++----`), each within the gap (default 3 s = 30 frames). The app shows
  + and − and hands the engine u and d; the command line takes either
  (`uuuudddduuuudddd` is the same code). A pause,
  walk mode or a two-level jump starts over. Start from a level that leaves
  room for the code (default code on a 0-5 display: level 0 or 1; a press at
  the top or bottom level changes nothing and breaks the code; the app shows
  the start levels). The same code toggles back;
  power-off always locks. Only the last N presses are compared, so extra presses
  before the code don't matter.
- **Blob:** ~480 bytes, appended after the image at `UNLOCK_BASE`, built from
  `unlock.c` + `shims.S` per target (m600 covers m600/m643/m636; m500; m500-36;
  m500-43). Five hook sites branch into it:

  | Hook              | Replaces                              | Blob entry        |
  |-------------------|---------------------------------------|-------------------|
  | `HOOK_LEVEL`      | `bl mapper` in the `0x6300` handler    | `hook_level`      |
  | `HOOK_THR_ACTIVE` | `bl throttle-active` in the ride state machine | `thr_active` |
  | `HOOK_THR_TAPER`  | `bl taper` in the throttle ride mode   | `thr_taper`       |
  | `SPEED_GETTER`    | the getter itself (`b`, not `bl`)      | `speed_limit_get` |
  | `HOOK_FB`         | 18 bytes in the `0x3203` broadcast     | `fb_limit` (optional, `--no-unlock-display`) |

- **Config block** at the blob start (`CFG`):

  ```
  +0  "ULK3" magic
  +4  u16 thr_cap        0.1 km/h   (tool: 1.0–4.0 km/h)
  +6  u8  code_len       presses    (tool: 4–16)
  +7  u8  gap            0.1 s      (tool: 0.5–25.5 s)
  +8  u16 unlocked_limit 0.1 km/h   (tool: above thr_cap, max 300 km/h)
  +10 u16 code_bits      last press in bit 0, 1 = up
  ```

- **RAM vars** (8 bytes at `VARS`): unlocked, count, last level, idle frames,
  thr_override, pad, u16 history. `VARS` is the third slot of a 3-slot object pool
  (0x200024D4 on most builds, 0x200024C0 on m536; 0x28 bytes each). Only two
  objects are ever created, so the slot is zeroed at start-up and never touched.
  On M600 the slot is inside .bss below the stack, and no stock literal points into
  it. [verified M600, toolkit S3/S5; reversed on the other five]
- **Image size with the blob:** M600 74,780 B (below the largest official image);
  **M500 48 V 75,476 B, 482 B above the largest official image (74,994 B).**
  Bootloader acceptance at that size is unknown. [needs bike]

## 7. Code and tools

Repo: private **KyokushinPL/Bafang_M-Series_patcher** (the project workspace since
2026-12-16). No firmware files are committed; `firmware/` is git-ignored.

- `bafanggui.pyw` — **one window for all six builds** (2026-12-16). The opened file
  picks the build; fields reset to that build's stock values; four tabs (Key-code
  unlock, Battery, Power and assist, Labels) with `*` on a tab that holds a change and a
  summary line of every change; "All stock"; "My M600 48 V build" preset (M600 48 V
  files only); phase advance in red with a RISKY CHANGE confirm; a size confirm for
  the M500 48 V unlock build; charge-derate and phase-advance controls disabled on
  m543; start-window cap and length rows (off, showing the stock values; disabled
  with a note on m500/m536); the unlock code shown as + and −; label text rows
  (software version, hardware version, model: off, showing the opened file's text,
  the stock text in the caption, a live count of the fixed length). Input checks
  (2026-12-17): each field takes only what fits (digits; one decimal comma or dot
  where the value takes decimals; one field per level, L1–L5, for the throttle cap,
  assist gain, assist max and start-window cap; + and − in the code; plain ASCII up to
  the reply length in label texts) and
  ignores a key that would pass the field's maximum or decimals; a ticked value the
  engine would refuse turns red; Generate lists every refused value (and opens the
  first one's tab) before it runs the engine. The limits are in `field_rules()`,
  which mirrors the engine's checks; `test_limits` proves both ends of every field
  against the engine. A decimal comma is sent to the engine as a dot. It calls
  `bafangpatch.main()`, so checks and refusals equal the command line. Accepts
  label-edited files and shows their label.
- `bafangpatch.py` — the engine. One `MODELS` table (a `_m()` finisher derives the
  sites), `identify()` / `stock_values()` for front ends, per-site stock-byte checks,
  per-build limits, the four embedded unlock blobs. `--family m600|m500` still
  exists but the combined app does not use it. With no options the output is
  byte-identical. Outputs are unchanged vs the export engine on 140 regression cases.
- `emu/emulators.py` — Unicorn harnesses for the low-voltage cut, back-on, SOC
  table, switch-on check, charge estimate (with a sag/recovery sim), charge derate,
  pedal assist, throttle caps, the start window (whole outer function) and the BESST
  label replies on all six builds (call sites in section 2).
- `tests/run_all.py` (engine, 418 checks; 427 with the owner's file), `tests/test_gui.py`
  (window, 932; 1058 with the owner's file),
  `tests/fetch_stock.py`, `tests/TEST_MATRIX.md`.
- `unlock/` — `unlock.c`, `shims.S`, `link.ld`, `build.sh` (clang 18 + ld.lld),
  `test_unlock.py` (Unicorn; reads code, cap and limit from the image), reference
  `.bin`/`.sym` blobs.
- `disasm.py` — Capstone Thumb disassembler (flash = file offset + 0x4FE0).
- `.github/workflows/build.yml` — on every push: engine and GUI tests on Linux, then
  `BafangPatcher.exe` built with PyInstaller on Windows and uploaded as an artifact.
- `BafangPatcher.exe` — PyInstaller 6.22 one-file build (Windows Python 3.12.10,
  Tk 8.6.15). Built under Wine on 2026-12-16; unsigned; not yet run on a real PC.
- Older material (superseded, kept in the project files): the export package
  (`src/` engine + a broken GUI), `m600-toolkit/` (M600 46.7 only: `m600patch.py`,
  `m600gui.pyw`, per-feature emulators, tests) and `M600Patcher.exe` (its GUI).
  The engine matches the toolkit's output on M600 46.7.
- The public Bafang_M500_M600 repo (fork of OpenSourceEBike) keeps documents, CAN
  dumps, BESST and the firmware images; no tool code.

Patch options (engine):

```
--current-amps A               battery current limit
--speed-cap-kmh K              fixed speed limit (not with --unlock)
--battery-derate warm|off      charge derate: always >=10 C rows, or caps skipped
--charge-steps T1:P1,T2:P2,T3:P3   no-data charge derate steps (not m543)
--low-voltage-cut R,S,B        riding, rest, back-on volts
--switch-on-empty V            switch-on 0 % voltage
--throttle-level-pct P1..P5    throttle cap per level
--pas-level-gain G1..G5        assist gain per level (1-60)
--pas-level-max-pct M1..M5     assist max per level (cap, high-effort and full-load values)
--start-window-max-pct M1..M5  start-window cap per level, % (stock 100 = none; M600, m543)
--start-window-s S             start-window length, 0-5 s in 0.1 s (stock 3.0; 0 = none; M600, m543)
--phase-advance-deg DEG        RISKY, 0-25 (not m543)
--phase-advance-amps A         RISKY, 1-60 A (not m543)
--label-sw TEXT                software version text BESST shows (up to 20 characters)
--label-hw TEXT                hardware version text (up to 18)
--label-model TEXT             model text (up to 22; 14 on m500/m543); shorter is padded
                               with spaces; write --label-model=TEXT if TEXT starts with -
--unlock [--unlock-code +-..|ud..] [--throttle-cap-kmh] [--unlock-limit-kmh]
         [--unlock-gap-s] [--no-unlock-display] [--unlock-build DIR]
--family m600|m500
```

## 8. Verification status

Run on 2026-12-15 against the stock images from the repo:

| Check | Variants | Result |
|-------|----------|--------|
| SHA-256 of stock images vs `MODELS` | all 6 | match |
| No options → byte-identical output | all 6 | pass |
| `--unlock` → `test_unlock.py` (39 checks each) | all 6 | 0 failures |
| Rebuild 4 unlock blobs from source (clang 18) | 4 targets | byte-identical to shipped and embedded blobs |
| `build.sh` call targets vs stock BL targets | all 6 | match |
| Every option applies or refuses as designed | all 6 | pass (m543 refuses derate, charge steps, phase advance) |
| Engine vs toolkit output | M600 46.7 | identical (owner build + 7 single options) |
| Toolkit `run_all.py` | M600 46.7 | 57/57 pass |
| Toolkit `test_gui.py` (xvfb) | M600 46.7 | 25/25 pass |
| Export GUI `bafanggui.pyw` opens a file | M600, M500 | **fails** (NameError); replaced 2026-12-16 |
| New engine vs export engine output (140 cases) | all 6 + custom file | identical (2026-12-16) |
| `tests/run_all.py` (S, R, I, C, A, U, B, L, FW, CUST) | all 6 + custom file | 312/312 pass (2026-12-16) |
| `tests/test_gui.py`, Linux xvfb | all 6 + custom file | 291/291 pass (2026-12-16) |
| `tests/test_gui.py`, Windows Python 3.12.10 + Tk 8.6.15 under Wine | all 6 + custom file | 290/290 pass (2026-12-16) |
| `BafangPatcher.exe` under Wine opens the custom file | M600 48 V | identified correctly (2026-12-16) |
| GitHub Actions: engine + GUI on Ubuntu, GUI on windows-latest, exe build | all 6 | 303/303, 246/246, 246/246, exe built (2026-12-16) |
| Unlock blobs rebuilt after the comment fixes in `unlock.c` | 4 targets | byte-identical (2026-12-16) |
| Independent re-verification: own disassembly of every patch site and call chain; own harness running the images' code (ride chain + throttle/boost/speed limit + 0x6300 handler + 0x3203 broadcast + unlock 4,284 checks; outer assist 5,516; charge derate 398; voltage/switch-on 306; current 48; phase advance 26; byte audit of every changed instruction; start-up zero-init) | all 6 | all pass except the start-window gap (section 3, now an option) and the switch-on caveat (section 4) (2026-12-16) |
| Start-window options: `tests/run_all.py` W1–W10 (stock bytes, cap per level, length 0.1 / 1.5 / 5 s, 0 s, stock values byte-identical, with unlock, riding unchanged) | all 6 (W1 only on m500/m536: refused) | 364/364 pass (2026-12-16) |
| Start-window rows in `tests/test_gui.py`, Linux xvfb (stock values shown, prefill, GUI = CLI, bad values, size confirm) | all 6 | 310/310 pass (2026-12-16) |
| Whole-chain harness through the real outer function, idle → window → riding: cap (1,350 checks) and length (2,948: tick count, window output = stock, riding aligned with stock, 0 s never above the level max) | m600/m643/m636/m543 | all pass (2026-12-16) |
| Label texts: `tests/run_all.py` T1–T8 (stock texts fill their reply lengths, only the replies read the label, emulated replies on stock and on patched files, stock texts byte-identical, padding, one field alone, why the length is fixed) and U5 (codes with + and − build the same files as u and d) | all 6 | 418/418 pass (2026-12-17); 427/427 with the owner's file (CUST-5: his file with the stock texts written back is the official stock file) |
| Labels tab and + / − unlock code in `tests/test_gui.py`, Linux xvfb (rows off showing the file's text, hints, GUI = CLI, bad texts, codes with + and −) | all 6 + custom file | 436/436 on the six stock files, 515/515 with the owner's file (2026-12-17) |
| App input checks in `tests/test_gui.py`, Linux xvfb (keys typed into the real entries, red marks, the check before Generate, a decimal comma = the engine with a dot, and every field's limits: lowest and highest value pass the app and the engine, one step past either end is refused by both, the top can be typed and one step more can't) | all 6 + custom file | 816/816 on the six stock files, 937/937 with the owner's file (2026-12-17); engine unchanged, 427/427 with the owner's file |
| Per-level fields (five per row, L1–L5) in `tests/test_gui.py`, Linux xvfb (each level shows its stock value, typing per level, a decimal comma in a level, an empty level marked, ticking the start-window cap copies the max row level by level, also from a preset, the Tab key in screen order, and the limits of all 20 level fields against the engine) | all 6 + custom file | 932/932 on the six stock files, 1058/1058 with the owner's file (2026-12-17); engine unchanged, 427/427 |

Ticking an option and leaving its stock value can still change a byte by one count:
throttle 55 % / 85 % write `0x8CD` / `0xD9A` (stock `0x8CC` / `0xD99`, 1/4096) and
100 % a `movw` instead of the stock `mov.w` (same value); m500 13.0 A → 671 counts
(stock 670), m536 18.5 A → 955 (stock 954), 0.02 A. Harmless; unticked options never
change a byte.

Not covered by any test: the bootloader (never dumped), real loop timing, real
voltage sag, ride feel, throttle between 4 and 6 km/h on the road, the exe on a
real Windows PC, and how BESST shows or uses an edited label (the owner's
relabelled file was accepted, with the stock lengths). [needs bike]

## 9. Owner decisions on record

- All variants default to their own stock values in the GUI; Generate with no
  change reproduces the input file. The owner's build is one button away ("My M600
  48 V build") on M600 48 V files. (Implemented 2026-12-16.)
- Locked throttle stays compliant: zero from 6 km/h (`--throttle-cap-kmh` default
  and maximum 4.0).
- Unlocked safety limit default 99.0 km/h (configurable).
- Phase advance exposed but marked red "RISKY CHANGE" with an extra confirm when
  changed; not offered on m543.
- **One application covering all six builds** (2026-12-16), replacing the earlier
  plan of two per-family apps.
- The owner's custom M600 48 V file (label-edited 46.7) must be accepted as M600
  48 V input (2026-12-16).
- The owner relabelled that file only as a test, and BESST accepted it (owner,
  2026-12-16): BESST does not refuse a file whose label bytes differ from stock.
  That relabelled file is what runs on the bike now.
- Workspace: the private Bafang_M-Series_patcher repo holds all code and docs
  (2026-12-16). Firmware files and the custom file stay out of it.
- **Owner's bike (confirmed by the owner 2026-12-16):** M500 motor with an M600
  controller running 46.7. So the M600 builds and the 15873 current scale apply.
  The M500 gearbox still has its plastic gear (owner, 2026-12-16), so keep the
  current modest: the owner preset keeps the stock 18 A, which he rides today.
- Boost stays as stock (2026-12-16): the unlock does not block it, so a boost long
  press still gives full power above 25 km/h in locked mode (section 3).
- **Start-window options** (owner, 2026-12-16): a cap per level 1–5 plus the window
  length, both off by default (stock behaviour), with the stock values shown in the
  app like the other options. M600 builds and m543 only (section 3).
- **Label text fields** (owner, 2026-12-16): software version, hardware version and
  model, off by default with the stock value shown. Each takes up to its stock
  length and is padded with spaces, because the reply length is fixed (section 5).
- **Unlock code shown as + and −** in the app (owner, 2026-12-16). The engine and the
  command line keep u/d and also accept + and −.
- **Input checks in the app** (owner, 2026-12-17): number fields take digits only, with
  a decimal comma or dot where the value takes decimals; values stay within the
  engine's min–max (the maximum while typing; the minimum shown in red and checked);
  label texts stop at their length; Generate checks every value first. The per-level
  settings have one field per level, L1–L5 (owner, 2026-12-17: the single comma list
  looked like it took one value).
- Nothing flashed to a bike yet.
- Use only our own reversing and the provided documents (2026-12-15).

## 10. Open questions, known bugs and risks

Bugs found 2026-12-15 (1–7 fixed on 2026-12-16 by the new GUI and engine; kept for the record):

1. `bafanggui.pyw` crashes on Open: `BY_SHA` is never defined, and it reads
   `m["EXPECTED_SIZE"]` (the engine key is `SIZE`).
2. The GUI never sets `FAMILY` or passes `--family`; no M600/M500 launchers exist.
3. Phase advance is not wired: `options()` never emits `--phase-advance-*`, and
   there is no RISKY confirm.
4. GUI text is M600 48 V only (stock 40/42/46 V and 44.0 V labels, warning text,
   Open dialog). The low-voltage defaults 39/41/45 are refused on 43 V and 36 V
   builds. The current field is not refreshed on Open.
5. The GUI accepts only the exact SHA; the engine also accepts label-edited
   copies. One rule should apply to both.
6. Dead code: the boot3.0 CRC block (`d[4] == 0x40`) can never run, and it
   writes big-endian at 0x10.
7. Stale comments in `unlock.c` (thr_cap default 5.0 km/h, "m600patch.py",
   code length 2..16).

Open questions:

- **36 V voltage records:** `--low-voltage-cut` writes the same values into both
  records, which removes the stock difference on m636/m536. Keep or preserve the
  offset?
- **M500 48 V size:** 75,476 B with the unlock, above any official image. Accept
  the risk, or find space inside the image?
- ~~**Bootloader:** old or 2023+ (boot3.0) on the owner's bike?~~ Answered
  2026-12-16: old format (section 1).
- **Boost bypasses the locked mode** (found 2026-12-16): a boost long press gives
  full power above 25 km/h with no speed limit, in locked mode too (section 3).
  Owner decided 2026-12-16 to leave boost as stock (section 9).
- After switch-on, the toggle's `last` level starts at 0, so the first level
  frame (level 1) counts as one "up" press. Harmless today; keep it in mind.
- `0x32FE` from BESST stores two bytes (params `0x49`/`0x4A`); purpose unknown.
- Does BESST use the hardware version or model to choose or allow updates? The
  owner's relabelled file (M500 hardware and model texts on M600 code) was accepted,
  so it doesn't block a flash; what it offers afterwards is unknown. [needs bike]
- Does the bootloader listen for `0x2000` at every power-up (the recovery path for a
  bad application)? The application ignores it. [needs bike]
- A CAN battery reporting 6,000–9,999 capacity gets the harsher class-8 derate,
  which `--charge-steps` does not change. Does the owner's battery send CAN data?
  Owner (2026-12-16): doesn't know; the display shows the battery level. That doesn't
  settle it, because the display shows a charge % either way (from the battery's
  `0x3400` data, or the controller's voltage estimate). Clues: a % that drops under
  load and climbs back after a stop is the voltage estimate (no data); a BESST or
  other 3rd party custom tool battery page with values, or `04F834xx` frames in a CAN log, means a
  CAN battery.
- ~~**Start window ignores the level max**~~ (found 2026-12-16): on m600/m643/m636 and
  m543 the first ~3 s after pedalling starts or resumes use the curve alone, so hard
  pushing (≥ ~2,000 mV) goes past a lowered `--pas-level-max-pct` (L1 up to ~50 %,
  L2 up to ~70 %); stock does the same past its own max (section 3). Answered
  2026-12-16: the owner chose start-window options, off by default (section 9);
  `--start-window-max-pct` and `--start-window-s` (section 3).
- **m536 current naming:** it stores 954 counts = 18.5 A at the M500 scale, but its
  file name says 17 A; the other five names match their stored current. Either the
  name is off or m536 has another current scale (7,300 would give 17.0 A; then amps
  for m536 read ~8 % high). [needs bike or hardware]
- The current limit word carries a fixed ~1 A on top of the stored limit (section 2).
  Does the measured current carry the same offset? [needs bike]
- **Repo emulator, m536 assist:** `emu/emulators.py` runs m536's outer function from
  `0x14584`, after its ×0.92 stage at `0x14534`, so `assist()` gives M500 36 V assist
  at ×1.0 (the tests don't catch it). Fix it before using the emulator for M500 36 V
  numbers, for example the planned per-build parameter docs.
- The engine keeps state in module globals and exits via `sys.exit`; a Model
  object with exceptions would make the GUI and tests sturdier.

## 11. Roadmap

1. ~~Code, tests and this knowledge base in a GitHub repo~~ (done 2026-12-16:
   Bafang_M-Series_patcher).
2. ~~One GUI for all six builds, phase-advance confirm~~ (done 2026-12-16).
3. ~~Tests on all six builds~~ (done 2026-12-16); CI runs them on every push.
4. Run `BafangPatcher.exe` on a real Windows PC.
5. Decide the 36 V record handling and the M500 48 V size issue (section 10). The
   bootloader check is done: old format on the owner's bike (2026-12-16).
6. On the bike: prove the re-flash path with stock → stock first, then a minimal
   single-option patch, then the unlock.
7. Custom firmware goals beyond patching (button-driven limit/throttle control,
   power profiles): design on top of the hook framework from section 6.

## 12. Sources

Documents provided (in the project repo unless noted):

- Bafang M600 Dealer Manual (MM G521.500) — 500 W rated, 36/43/48 V, 120 Nm.
- DP C240.CAN display manual (C241 = Bluetooth twin) — levels, key timing, error
  codes (07 high voltage, 10 motor temp, 22 BMS comms, 30 comms).
- `BAFANG_Workbook_OEM_2021-2.pdf` — M600 "speed" motor (500 W, 45 km/h); C240
  supports 0–3 / 0–5 / 0–9 levels.
- NXP S32K1xx SDK RTM 4.0.2 (S32K142 linker files) and S32K datasheet — memory map.
- Controller connector sheets — throttle is an analog input on the
  display/throttle connector.
- HGN036N08S MOSFET datasheet — 80 V, 60 A package limit, 6 FETs.
- CAN logs in `CANBUS/CANBUS dumps/` — `0x6300` timing, level codes.
- 18650 cell datasheets (Samsung 30Q/35E, LG MJ1, Molicel P28A) — 2.5 V/cell
  discharge cut-off (35E 2.65 V), 4.2 V charge.
- EN 15194 / Regulation 168/2013 — start-up assistance up to 6 km/h.

Our own material:

- `bafang_m500_m600_context.md` — the handoff brief (source of most of sections
  1–6).
- Disassembly listings from `src/disasm.py`, and the export, toolkit and app
  packages.

Untested third-party data (noted, not used): the repo's `Firmwares/Readme.md`
"Information after Diffing"; the repo's `BESST Parameter 6011-6012-6017-6018.md`
(parameter blocks our builds don't handle);
an other 3rd party custom tool (BESST USB and CAN protocol code; study in
`docs/third_party_tool_study.md`); the Endless Sphere
"Bafang M500/M600 thread", all 1,912 posts (study in `docs/endless_sphere_study.md`);
the emtbforums topics "Bafang M510 Firmware thread", "Bafang m510" and "Bafang
M500/M600 Tuning & The BESST Tool", and forum firmware files checked in the browser
by byte signatures only, not kept (study in `docs/new_bootloader_and_m510_study.md`).

## Changelog

| Date       | Change |
|------------|--------|
| 2026-12-17 | New-bootloader M600 and M510 study (owner request, `docs/new_bootloader_and_m510_study.md`; sections 1, 5, 12). Repo boot-93 M600 46.2.yy: same CAN services as 46.7, no `0x6011`/`0x6012`, same ROM level max and throttle caps, so only the speed limit changes over CAN. Forum boot-93 46.3/46.4/45.4: none either; forum "46.2 BESST Pro": has them, built on M510 03.2 code. All seven repo M510 images (and four forum boot-91 builds) take `0x6011`/`0x6012` writes from BESST and a second device (9), emulated: per-level assist max % (on 9-level builds only below the ROM level max; not in the start window), per-level speed % (integer bug: below 100 % gives limit 0 and switches the level off, fixed in M510 03.6/19.4), start pulses, acceleration 1–8; nothing else, no checksum or range check; byte positions differ per build. M510 `0x4000` from BESST resets the controller. Forum: M510 FC1.0 boot 89/90/91 files don't cross-flash, FC2.x is another chip. Patcher unaffected (refuses all boot3.0 images). No engine change. |
| 2026-12-17 | Per-level settings as five fields (owner request): the throttle cap, assist gain, assist max and start-window cap rows now have one field per level under an L1–L5 header, each showing its stock value and checked against its own limits (decimal comma or dot allowed per level). The old single comma list refused a space after a comma, so it looked like it took one value. The summary names empty fields (an empty field has no text to turn red). Ticking the start-window cap copies the max row level by level; a preset sets its values before its ticks, so ticking the cap copies the preset's max row (found by the PR review bot). The Tab key follows the screen order. App 932/932 (1058 with the owner's file); engine unchanged (427/427). No options: still byte-identical. |
| 2026-12-17 | App input checks (owner request): a typing filter on every field (digits; one decimal comma or dot where decimals apply, dots in the level lists; + and − in the code; plain ASCII up to the fixed length in label texts; no key past a field's maximum or decimals; deleting always works), red marks on ticked values the engine would refuse, and a check before Generate that lists every refused value, opens the first one's tab and writes nothing. Rules between fields checked too (unlock speed above the locked speed, at-rest cut ≥ riding cut, back on ≥ rest + 1 V, falling charge points, length 0 with the cap, unlock with a fixed speed). Limits in `field_rules()` mirror the engine; new GUI checks prove both ends of every field against the engine on all six. Captions show each range; phase advance on one line. App 816/816 (937 with the owner's file). Engine unchanged (427/427). No options: still byte-identical. |
| 2026-12-17 | Label text options (owner request, off by default): `--label-sw`, `--label-hw`, `--label-model` write the software version, hardware version and model BESST shows. Found: these three label fields are the only text in the images and only the BESST replies read them; each reply sends a fixed length (`movs r0,#N` at the new `MODELS` site `LABEL_SEND`, 20 / 18 / 22, model 14 on m500/m543) and copies `strlen − 16` bytes in its end frame, so a new text takes up to N plain ASCII characters, padded with spaces (sections 2, 5). New emulator `label_reply()`, tests T1–T8. Unlock code shown as + and − in the app (the engine takes u/d or +/−; U5). App: Labels tab. Engine 418/418 (427 with the owner's file), app 436/436 (515 with it). No options: still byte-identical. |
| 2026-12-16 | Start-window options (owner decision, both off by default; M600 builds and m543): `--start-window-max-pct` caps the ~3 s start window per level through a 44-byte routine appended after the image and called from the window's cap block; `--start-window-s` sets the window length, 0–5 s in 0.1 s steps (0 = straight to riding, the M500 48 V byte). App rows show the stock values (cap 100 on every level, 3.0 s); ticking the cap fills in the max row. New `MODELS` sites `START_CAP` / `START_WIN` / `START_IDLE`, emulator `start_window()` (whole outer function), engine tests W1–W10 and GUI checks: 364/364 and 310/310 pass (a cap of `inf` no longer breaks the app's size check, found by the PR review bot); whole-chain harness 4,298 checks pass. No options: still byte-identical. |
| 2026-12-16 | Independent re-verification of every patch on all six (own disassembly and a separate emulation harness, 10,000+ checks; section 8): every option writes what it claims at the right place. Found: the ~3 s start window (state 1) on M600 builds and m543 ignores the level max, and m500/m536 have no start window (section 3); m536 multiplies assist below the max and the throttle caps by 0.92 on every level (the old "L5 only" reading was backwards; the repo emulator's m536 `assist()` skips that stage); a fourth charge-derate band below −10 °C (83 % max even when full); the controller adds ~1 A to the stored current limit (stock too); a switch-on value below the riding cut does nothing on its own; ticking an option at its stock value can change a byte by one count. Open questions added (section 10). Parameter doc: start window ≈ 3 s and its effect, below −10 °C table, derate chart relabelled. `docs/third_party_tool_study.md`: the bootloader-only `0x2000` reading tagged as a hypothesis. No engine change. |
| 2026-12-16 | Forum study checks A5/A8 (section 3, 4, 10). No second speed cap in the ride chain on any build (the limit getter has one caller). Boost (display long press) gives full demand above 25 km/h with no taper, bypassing the locked mode; owner decided to leave it as stock. Speed-sensor watchdog (error 21) decoded and emulated on all six: trips after ~1.5–14 s without wheel pulses, then stops assist; until then speed reads 0. PAS band above 60 km/h returns a stray multiplier, still capped at the level max. |
| 2026-12-16 | Endless Sphere "Bafang M500/M600 thread" studied (all 1,912 posts, `docs/endless_sphere_study.md`): forum reports match our start surge, charge derate, 43/48 V currents and cut-offs, 59 V trip, PT1000 sensor and no-checksum image; eight reversing action items (A1–A8) and owner questions recorded. Owner confirmed his bike: M500 motor, M600 controller, 46.7; and that BESST accepted his relabelled file, which runs on the bike now; so the bike has the old (boot 89) bootloader (sections 1, 9, 10). Own check: none of the 46.2 parameter-block (`0x6011`/`0x6012`) byte runs occurs in any of the 35 controller images in the reference repo. No engine change. |
| 2026-12-16 | Other 3rd party custom tool studied (`docs/third_party_tool_study.md`). Own checks: CAN ID layout and the BESST services the controller answers (section 5); no `0x6011`–`0x6018` handler on any build; `0x3203` stores the limit (params `0x1C`–`0x1E`); the application ignores `0x2000`. Correction: the charge derate has a third capacity class (6,000–9,999, harsher), emulated on five builds (section 4, parameter doc). |
| 2026-12-16 | Two-mode spec re-verified on all six: start-up data-init emulated (unlock flag cleared = locked at power-on), speed-limit getter has one caller (the speed taper) on every build, unlock suite 0 failures. Start-level rule added to section 6 and the `unlock.c` header (blobs rebuild byte-identical). |
| 2026-12-16 | Pedal assist re-reversed: the outer function caps every level at its max in normal riding, adds an effort boost and a low-cadence blend; the curve's internal drop on L1-L2 only shows in the 300-cycle start window. `--pas-level-max-pct` now changes all three copies of each level max (it changed only the curve's copy before). New emulator `assist()` / `effort()`, sites `PAS_LIMIT`, tests L5-L7 (321 + 290 checks pass). Assist charts and the parameter doc redrawn with the full chain. |
| 2026-12-16 | `docs/m600_48v_parameters.md` (plain-number tables of stock values; owner build columns removed at the owner's request). Temperature fade functions decoded and emulated; full charge-derate matrix (temperature bands, 12,000 capacity class split) emulated. |
| 2026-12-16 | One app for all six builds (tabs, per-build stock values, owner preset, RISKY confirm). Engine accepts label-edited copies (owner's custom file). Emulators and tests ported to all six (312 + 291 checks pass). Windows exe built under Wine. Code and docs moved to the Bafang_M-Series_patcher repo. Label, input classes, emulator call sites and struct shifts added to section 2; `--low-voltage-cut` side effects to section 4. |
| 2026-12-15 | Knowledge base created from the handoff brief, the export, the M600 toolkit and app, and the day's verification runs. m636 addresses corrected to the m600 values. |

Status: the engine, the combined app for all six builds, the mode toggle and the
tests are done and verified in emulation. Remaining: run the exe on a real Windows
PC, settle the bootloader, 36 V record and M500 size questions, then the first
bench flash (stock → stock) — see sections 10 and 11.
