# New-bootloader M600 and M510 firmware: study notes

Study of 2026-12-17. Questions from the owner: (1) can the new-bootloader (boot3.0)
M600 firmware change support parameters (assist, current, speed) from BESST or an app
over CAN; (2) the same for the M510 images; (3) which M510 versions people use and
which odd features could break our patcher app.

Sources: our own disassembly of the eight boot3.0 images in the public
Bafang_M500_M600 repo (`Firmwares/Official/Motor/m600/new bootloader (2023+)/` and
`.../m510/Rev_E`, `.../m510/Rev_I`), and a Unicorn emulation that runs each image's own
start-up code until its main loop, so every object is built by the firmware itself;
CAN frames are then fed to the image's own handlers. Forum builds were checked in the
browser with byte signatures only (nothing saved, not emulated). Forum text is an
untested user report: noted, never relied on. Status tags as in the knowledge base
(**[emulated]**, **[reversed]**, **[signature]** = byte-pattern check calibrated on the
repo images, **[forum]** = user report). Nothing was flashed and the engine is unchanged.

## In short

- **M600 boot 93, repo file 46.2.yy (74,010 B): no parameter blocks.** It answers the
  same BESST services as our six old builds (`0x6000`–`0x6004`, `0x0000`, `0x6200`,
  `0x3203`, `0x32FE`, `0x80xx`); the update announce moved from `0x2000` to `0x4000`
  and is still an empty function. The level max, throttle caps and speed getter are the
  same ROM code as 46.7 (the 46.7 `PAS_LIMIT` block is byte-identical at `0x14538`,
  throttle caps at `0xAE02`, speed getter at `0x9A32`). So only the speed limit
  (`0x3203`) can be changed over CAN, as on 46.7. [reversed]
- **Forum M600 boot-93 builds 46.3 (file named "15-35-55-75-100"), 46.4 and 43 V 45.4:
  no parameter blocks either.** [signature]
- **Forum "46.2 BESST Pro" (`93_CRX10NC4818i132046.2_besst-pro.bin`, 89,618 B, boot 93):
  has the `0x6011`/`0x6012` handlers.** It is built on the M510 03.2 code: the same
  parameter map (below), the same speed % bug, about half of its 16-byte blocks occur
  verbatim in M510 03.2. Its zip carries a note "Power-levels are on 100% - Set them
  accordingly!!". This is the only M600 build we found that BESST Pro can tune.
  [signature; not emulated, the file is not in the repo]
- **All seven repo M510 images (FC1.0) and four forum boot-91 M510 builds answer
  `0x6011`/`0x6012`**, from BESST (CAN device 5) and from a second device, 9 (not
  identified; possibly the app/Bluetooth side). [emulated on 03.2 and 03.1]
- **What a write can change is small:** per-level assist max ("level current %"),
  per-level speed limit %, the number of cadence pulses before assist starts, and an
  acceleration step 1–8. Battery current, voltages, torque curves and the other
  block fields are ignored on every build. The blocks differ per build (table in
  section 3). [emulated, reversed]
- **Speed % bug:** on most of these builds the taper computes
  `limit × (percent / 100)` in integers, so any level speed % below 100 gives a limit
  of 0 and **switches that level's assist off** above about 1.5 km/h; 200 % doubles
  the limit until power-off. Fixed in M510 03.6 and 19.4. [emulated on 03.2]
- **No checksum or range check** on a written block: the sum byte is ignored, values
  go straight into the live objects and the parameter store. A tool that shifts bytes
  (the other 3rd party custom tool writes the speed % one byte early) changes the
  wrong levels. [emulated on 03.2]
- **Our patcher is not affected today:** it refuses every boot3.0 image. Odd features
  to remember if M510 or boot 93 support is ever added are in section 5.

## 1. Images checked

All boot3.0 files: header byte 4 = `0x40`, CRC16-XMODEM over `file[0x20:]` stored
big-endian at `0x10` (matches on every file below); same S32K142 flash layout as the old
builds (vectors at `0x5000`, SP `0x20003000`). The application never reads its own
header and has no CRC routine, so the CRC is a bootloader matter. [reversed]

| File (label) | Board | Header | Size | `0x6011`/`0x6012` |
|---|---|---|---|---|
| M600 46.2.yy (repo) | `CR X10N.500.FC 3.2` | `93 69 82` | 74,010 | no |
| M600 46.3 "15-35-55-75-100" (forum) | as above | `93 69 82` | 74,646 | no [signature] |
| M600 46.4 (forum) | as above | `93 69 82` | 76,158 | no [signature] |
| M600 43 V 45.4 (forum) | as above | `93 69 82` | 76,270 | no [signature] |
| M600 46.2 BESST Pro (forum, zip) | as above | `93 69 82` | 89,618 | **yes** [signature] |
| M510 Rev_E 05.0, 43 V (2022-01-24) | `CR X10N.510.FC 1.0` | `89 45 82` | 81,242 | yes, 5 levels |
| M510 Rev_I 03.1, 48 V (2022-01-27) | as above | `90 69 82` | 84,442 | yes, 5 levels |
| M510 Rev_E 03.0, 48 V (2022-02-18) | as above | `89 45 82` | 84,162 | yes, 5 levels |
| M510 Rev_I 03.1.cs (2022-05-17) | as above | `90 69 82` | 89,242 | yes, 9 levels |
| M510 Rev_I 03.2 (2022-05-23) | as above | `90 69 82` | 92,114 | yes, 9 levels |
| M510 Rev_E 03.0, 48 V (2022-06-28) | as above | `89 45 82` | 88,230 | yes, 9 levels |
| M510 Rev_I 02.1.0, 43 V (2022-07-21) | as above | `90 69 82` | 92,110 | yes, 9 levels |
| M510 boot 91: 04.3 (43 V), 19.4 (36 V, `FC 1.1`), 03.6 (48 V) (forum) | | `91 69 82` | 90–93 K | yes, 9 levels [signature] |
| M510 FC2.0/FC2.1 `MMG522C4814F802010.1` (forum) | `CR X10N.510.FC 2.x` | `71 42 82` | 83–85 K | other chip, see section 4 |

Note: the two "03.0" Rev_E files share a version number but are different code (one
5-level, one 9-level). The forum file named `90_CRX10NC5217i101003.2…` ("52 V 17 A") is
byte-identical to the repo's 48 V 03.2 (SHA-256 `ecbebc10…`). [checked]

## 2. M600 boot 93 (46.2.yy)

- CAN source dispatch: sources 1, 3, 4, 5 only, as on 46.7 (no device 9). Display
  (source 3) handler identical to 46.7. [reversed]
- BESST (source 5) to the controller: `0x60` subs 0–4 (read texts; subs 0A–0C do
  nothing), `0x00`, `0x62` (now sub 0 only; it also stores two parameters), `0x32`
  subs 03 and FE, `0x40` sub 0 (update announce, empty function), `0x80`. Nothing
  else. [reversed]
- The parameter store has 0x6C entries (46.7: 0x4B), but no CAN path writes the
  assist values; there is no RAM per-level cap. [reversed]
- So 46.2.yy could in principle be patched the same way as 46.7 (same code with shifted
  addresses), but it needs its own `MODELS` entry and the boot3.0 CRC fix. Not planned.

## 3. M510 (FC1.0) parameter blocks

**Protocol** (handler 03.2 `0x799A`/`0x71F6`, same shape on all seven) [emulated]:
read = op 1 → a 64-byte long reply (start frame with length 0x40, then 8 frames);
write = op 0 with the length byte, op 4 (bytes 0–7), op 5 frames, op 6; each frame is
acked (op 2, code `0x60`, sub `0x11`/`0x12`). After the last frame the handler copies
the chosen bytes into the live objects (effective at once) and into the parameter
store (RAM shadow `0x1FFFC400`, flushed to the emulated EEPROM in FlexRAM as
value + inverted value). The trailing sum byte is never checked.

**What each build takes from a write** (byte = offset in the 64-byte block; p = param):

| Builds | `0x6011` | `0x6012` |
|---|---|---|
| 05.0 | level % ×5 from bytes 40, 43, 45, 47, 48 (p56–5A); byte 38 → p5B and a ramp value (×10 + 100) | byte 36 (p5C) |
| 03.1 (Jan), 03.0 (Feb) | level % ×5 from bytes 41, 43, 45, 47, 48 (p56–5A); 03.0 device-9 path also speed % ×5 from 50, 52, 54, 56, 57 | byte 36 (p5C); acceleration read from byte 54 of the last **`0x6011`** block (wrong buffer), stored as 150…500 |
| 03.1.cs, 03.2, 03.0 (Jun), 02.1.0, boot 91 04.3 / 19.4 / 03.6, M600 46.2 BESST Pro | level % ×9 from bytes 40–48 (p56–5A, p66–69); speed % ×9 from bytes 49–57 (p5D–65) | byte 36 start pulses (p5C); byte 54 acceleration 1–8 (p5B) |

Everything else in the blocks (battery current and voltages, torque profiles, wheel,
lights) is ignored on write by all of them.

**Effect, M510 03.2** (whole outer assist function and speed taper run with the
image's own objects; only the PAS curve, cadence and speed getters stubbed) [emulated]:

- *Level current %* is a second cap after the ROM level max: assist =
  min(ROM max, % × 4096 / 100). ROM max L1–L9 = 15 / 25 / 35 / 45 / 55 / 65 / 75 / 85 /
  100 %. So BESST can lower a level but not raise it above the ROM max. Written
  10…90 % gave caps of 409…3686 (= 10…90 %). The cap is not applied in the ~3 s start
  window (state 1), the same gap as on the M600 builds. Code defaults for an empty
  parameter (0xFF): 15 / 25 / 35 / 45 / 55 / 65 / 75 / 90 / 100, each forced ≤ the next
  level at power-up.
- *Level speed %*: limit × (% div 100). 100 → stock taper (full to 24 km/h with a
  25.0 km/h limit, 490 at 25, 245 at 26, 0 from 30); 80 or 99 → limit 0 → 490 at a
  standstill and 0 from 5 km/h; 200 → limit 50 km/h. At power-up values ≥ 100 are
  reset to 100 but values below 100 are kept, so a level stays dead after a restart.
  03.6 and 19.4 compute `limit × % / 100` correctly. [signature]
- *Start pulses* (byte 36): assist starts after this many cadence pulses (default 1).
  [reversed]
- *Acceleration* (byte 54, 1–8): sets a ramp value 500 / 450 / 400 / 350 / 300 / 250 /
  200 / 150 (other values 250) handed to the motor-current controller; lower is
  presumably faster. Unit not decoded. [reversed]
- 9-level internal scale: display codes 01, 0B, 0C, 0D, 02, 15, 16, 17, 03 → levels 1–9,
  so a 5-level display uses the values of levels 2, 4, 6, 8, 9. The 5-value builds map
  01/0B → 1, 0C/0D → 2, 02/15 → 3, 16/17 → 4, 03 → 5. [reversed]

**Effect, M510 03.1 (5 values)** [emulated]: the level % is the only per-level max in
riding (no ROM level cap, no effort boost), so BESST can raise a level up to 100 %.
Empty store gave 20 / 40 / 60 / 80 / 100.

**Other differences from the M600 builds** [reversed]:

- CAN sources 1, 3, 4, 5, 9 and 0x13. Device 9 may write `0x6011`/`0x6012` and
  `0x3203` (speed limit) and send `0x4000`. BESST also gets `0x6007` (error-code list)
  and `0x6008`.
- **`0x4000` from BESST resets the controller** (writes `0x05FA0004` to AIRCR), so
  the application hands over to the bootloader itself; on the M600 builds the announce
  does nothing.
- 106 stored parameters on 9-level builds (0x5D–0x62 on the early ones).

## 4. Which M510 versions people use, and odd features [forum]

From the emtbforums "Bafang m510" and "Bafang M510 Firmware thread" topics (read
2026-12-17):

- **Four controller generations that don't share firmware.** FC1.0 has three
  revisions told apart by the boot code: `0x89` (first, "Rev E", looks like an M600
  controller), `0x90` ("Rev I") and `0x91` (last FC1.0); a file for one boot code
  "just won't flash" on another. Later FC2.0/FC2.1 (boot code `71 42`), FC3 and FC4.x.
  FC1.0 and FC2.0 torque sensors (SR / GR prefix) are not interchangeable.
- **FC2.x runs on a different chip.** Our check of two FC2.x files: vectors point to
  `0x0800xxxx` with SP `0x200078xx`, an STM32-style map, not the S32K142 of FC1.0 and
  the M600 [checked]. Users say it can only be read out from the chip directly.
- **Popular FC1.0 builds:** 3.1cs and 3.2 (boot 90) for their natural feel and no
  run-on; 3.5/3.6 (boot 91) keep driving for 1–3 s after pedalling stops ("full power
  for 2–3 seconds", called dangerous). **FC2.x:** Bafang's 8.1, the well-liked 10.1,
  5.1 shipped on FC2.1, and a custom "Vitus" 47.1.
- Tuning is done with BESST Pro (assist %, acceleration, max power); FC2.x users
  report assist % up to 200–230 % and per-level power from the Bafang Go+ app or the
  DPC245 v3 display. Newer BESST Pro caps the speed at 25 km/h without a high-privilege
  login. A reflash resets the settings to defaults.
- Flashing trouble: "Update failed" and ERR 30 are common; files often load into BESST
  but never reach the controller. One controller died after a flash (cause unconfirmed).
  No confirmed brick from a wrong-revision file.
- Others: FC2.x throttle fixed at 32 km/h; without a CAN battery the low-voltage cut is
  about 46 V (wastes a 52 V pack); renamed files circulate (see section 1).

## 5. What it means for our patcher app

- The app accepts only the six old-format builds and refuses every image here, so
  nothing changes today.
- A header check alone is not enough to tell builds apart: M510 Rev_E starts
  `89 45 82` like the old M600; only byte 4 (`0x40`) and the CRC mark boot3.0. Keep
  fingerprinting by size, code hash and structure.
- If boot3.0 support is added: fix the CRC at `0x10`; expect 81–93 KB images; check
  the bootloader takes a larger image; never feed an M510 file to an M600 (or the
  other way round).
- On M510 or 46.2 BESST Pro bikes the per-level values live in the parameter store, so
  BESST/app writes can change what a patched image would do, and a reflash resets them.
  Any tool that offers "speed %" on these builds must keep it at 100 (or above, which
  only lasts until power-off) unless the build has the fix.
- FC2.x (STM32) is a different firmware family: out of scope.

## 6. Method and scratch tools

Scratch scripts (not part of the repo) are in the project files under
`verification/m510/`: a boot emulator that runs the reset handler with peripherals as
RAM, snapshots, the CAN-frame feeder for `0x6011`/`0x6012`, a RAM-diff of every write on
all seven images, and the outer-assist / speed-taper runs. Forum files were fetched
in the browser and checked in memory (header, CRC, labels, byte signatures); copies
were not kept.

Sources: [Bafang M510 Firmware thread](https://www.emtbforums.com/threads/bafang-m510-firmware-thread.35371/),
[Bafang m510](https://www.emtbforums.com/threads/bafang-m510.26180/) (pages 52, 55, 58),
[Bafang M500/M600 Tuning & The BESST Tool](https://www.emtbforums.com/threads/bafang-m500-m600-tuning-the-besst-tool.18860/)
(pages 15–18, attachments).
