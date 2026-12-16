> **Historical handoff brief (Dec 2026), kept for reference.** Superseded by
> `docs/knowledge_base.md`. Known error: its address table gives m636 the m536
> addresses; m636 shares every address with m600.

# Bafang M500 / M600 controller firmware — project context and handoff

This document is a self-contained technical brief so a fresh project (and a fresh
assistant session) can continue the work without the earlier conversation. It
covers the hardware, what has been reverse-engineered, the exact addresses and
findings, the patch tool and its tests, the owner's decisions, and the current
state.

Everything here was derived by disassembling the official firmware images. No
offsets or byte values were taken from any third-party repository. Nothing in the
tool has been flashed to a bike yet; every output is marked UNTESTED, and the
rule throughout is: keep the unmodified stock image and a way to re-flash ready.

Context of use: the owner services his own mid-drive e-bike for use on private
land. The work is reverse engineering of firmware the owner already runs, plus a
patch tool that edits that firmware offline.

---

## 1. Hardware and image basics

- **Controller MCU:** NXP S32K142 (ARM Cortex-M4F, Thumb-2), IAR-built image.
- **Display MCU:** STM32F103-class (Cortex-M3), Keil-built (the dealer sticker/
  repo says C8T6 / 64 KB, but the chip photo reads CBT6 / 128 KB).
- **Flash mapping (controller):** the application image loads at flash `0x5000`,
  behind a bootloader that is **not** contained in the firmware file. To convert
  a flash address to a file offset, subtract **0x4FE0**. Vectors are at `0x5000`.
- **Header:** the first 4 bytes identify hardware/factory/software type. For the
  controller these are `89 45 82 00` (M600) or `88 45 82 00` (M500). They must be
  preserved on any modified image.
- **Integrity / upload:** the controller image carries **no checksum**, the
  firmware never checks itself, and the over-CAN update sends none. A patched
  image of the same size therefore flashes without any checksum fix-up. (The newer
  M510-class bootloader does keep a CRC-16 in its header; these M500/M600 images
  do not.) The bootloader is not in the dump, so a post-upload check cannot be
  fully ruled out, but an upload never overwrites the bootloader, so a bad image
  should still be re-flashable.
- **Speed limit:** the controller accepts whatever speed limit is delivered on the
  `0x3203` CAN frame from the external service/programming tool. Changing the
  limit needs no firmware patch at all; the firmware simply fades assist out
  between the limit and limit + 2 km/h.

## 2. Supported variants (six official builds)

All six are the same code base with per-variant data and small layout shifts.
`exact` detection is by SHA-256; the tool also accepts a copy whose **text label
was edited** (same size and same current-sense table) by fingerprinting on
(size, 4-byte header, 16-byte current-sense struct).

| Key  | Model / build        | Size (B) | Header       | Stock current | Notes |
|------|----------------------|----------|--------------|---------------|-------|
| m600 | M600 48 V (46.7)     | 74,298   | 89 45 82 00  | 18.0 A        | reference build |
| m643 | M600 43 V (45.7)     | 74,298   | 89 45 82 00  | 20.0 A        | same addrs as m600 |
| m636 | M600 36 V (47.7)     | 74,298   | 89 45 82 00  | 25.5 A        | same addrs as m600 |
| m500 | M500 48 V (15.8)     | 74,994   | 88 45 82 00  | 13.0 A        | most code +0x2B8 vs m600 |
| m543 | M500 43 V (43.9)     | 74,506   | 88 45 82 00  | 15.0 A        | derate restructured; no phase-advance stage |
| m536 | M500 36 V (17.7)     | 74,414   | 88 45 82 00  | 18.5 A        | RAM pool 0x200024C0; mixed layout shifts |

Current-sense scale: **M600 = 15873 counts/A-ish** via the stored word; **M500 =
7936** (M500 has one shunt, M600 two, so M500 counts are ~half). The stored limit
word lives at `CUR_STRUCT + 0x0C`.

Per-variant key addresses (flash addresses; subtract 0x4FE0 for file offset).
Where a column says "= m600" the value is identical to the m600 row.

```
                 m600      m643   m636      m500      m543      m536
CUR_STRUCT     0x16E80     =m600  0x16EF4   0x17138   0x16F50   0x16EF4
VOLT_CFG       0x16B68     =m600  0x16BDC   0x16E20   0x16C38   0x16BDC
SOC_CFG        0x16A34     =m600  0x16AA8   0x16CEC   0x16B04   0x16AA8
SPEED_GETTER   0x995A      =m600  0x995A    0x9A5A    0x9A5A    0x995A
THR_AT (caps)  0xAB0A      =m600  0xAB0A    0xAE72    0xAE2A    0xAB0A
PAS_CFG        0x1661C     =m600  0x16690   0x168D4   0x166EC   0x16690
HOOK_LEVEL     0x8192      =m600  0x8192    0x823C    0x823C    0x8192
HOOK_THR_ACT   0x14DE0     =m600  0x14F04   0x15098   0x14FC0   0x14F04
HOOK_THR_TAPER 0x14E34     =m600  0x14F64   0x150EC   0x15014   0x14F64
HOOK_FB        0x6CC2      =m600  0x6CC2    0x6D08    0x6D08    0x6CC2
SON imm site   0x574C      =m600  0x574C    0x5750    0x5750    0x574C
UNLOCK_BASE    0x1721C     =m600  0x1721C   0x174D4   0x172EC   0x17290
appended VARS  0x20002524  =m600  =m600     0x20002524 0x20002524 0x20002510
phase advance  yes         yes    yes       yes       NONE      yes
```

Derived sites: `CUR_LIMIT = CUR_STRUCT+0x0C`; voltage records at `VOLT_CFG+0x10`
and `+0x40`; SOC table at `SOC_CFG+0x28` (breakpoints), `+0x58` (slopes), `+0x84`
(offsets); PAS gain byte at `PAS_CFG+0x114`.

## 3. Speed limit, throttle, pedal assist, phase advance

- **Speed limit (0x3203 / getter 0x995A on m600).** The limit getter is a 6-byte
  leaf: `ldrh.w r0,[r0,#0x4a]; bx lr`. Assist fades between the limit and the
  limit + 2 km/h. The taper does signed 16-bit math, so never use `0xFFFF` as a
  "no limit" sentinel. The limit itself is delivered over CAN and needs no patch.
- **Current limit (ceiling).** A single stored word at `CUR_LIMIT`. m600 stock =
  464 counts (18 A at ~25.8 counts/A). Confirmed against the M500 builds where the
  same word tracks rated current. The "18" seen elsewhere in the image is only for
  the battery gauge / display, not the real ceiling.
- **Throttle.** Firmware has a real throttle ride mode: it reads the throttle wire
  directly and uses the **same speed taper** as pedal assist. Throttle ride state
  machine is its own object; active check and level cap are near `THR_AT`.
- **Pedal assist.** Torque-sensor board over CAN (source 1, frame `0x3100`). PAS
  curve function uses the per-level config at `PAS_CFG`: gain (u8 at +0x114),
  full-load point (u32 at +0xE8), and over-full-load multiplier (movw sites listed
  per variant in the tool as `PAS_MAX`). Per-level values are ROM constants; they
  are not exposed/lockable over CAN.
- **Phase advance (m600 `0x11700`).** angle = maxdeg * I / Ifull, no clamp above
  Ifull. maxdeg is two `0xf` immediates (a `movs` and an `rsbs.w`); Ifull is a
  `movw/mov.w r1` (rated current, units 100/A). Present on m600/m643/m636, m500,
  m536. **Absent on m543 (M500 43 V).** This is marked a RISKY edit in the tool:
  too much advance makes the motor hotter and weaker past its best point, can push
  voltage up at high revs, and can run rough.

## 4. Derating and protection

- **Low-voltage cut (status fn 0x106E0; voltage obj 0x20001EDC; 0.02403 V/count).**
  On/off, not a taper. m600 stock: cut at 42.0 V if battery current < ~1 A, else
  40.0 V; 100 checks below sets a warning bit that stops the motor; comes back
  only above 46.0 V or on a power cycle (state in RAM). Thresholds live in the two
  voltage records at `VOLT_CFG+0x10` / `+0x40`, fields [6..9] =
  rest-cut / rest-back / ride-cut / ride-back (counts). 36 V builds have the two
  records differing.
- **State-of-charge derate (0x151F6).** SOC x battery-temp band x capacity class.
  With a battery that sends no data the controller assumes 0 C and uses the cold
  rows, so the cap starts around 30-40% charge — this is the "goes weak too early"
  effect. Class-10 (0-9C) row at m600 `0x15398..0x153CA`. The derate is identical
  in layout on m600/m643/m636/m500/m536 at shifts {0, 0, 0, +0x2B8, +0x120}; on
  **m543 it is restructured (0x153D6) and not patched**.
- **SOC estimate without battery data (0x6286).** Voltage -> % via 0x6164; table
  at `SOC_CFG` (+0x28 breakpoints, +0x58 slopes, +0x84 offsets). m600 stock 0% =
  40.0 V. No sag compensation. The estimate rises toward the reading when the
  reading is well above it, and ticks down slowly otherwise.
- **Switch-on empty check (0x572E, imm at SON site).** At switch-on, SOC is forced
  to 0 (no assist) if the pack is below the stored threshold (m600 stock 44.0 V).
- **Temperature derates (ride obj 0x20001F00).** Controller NTC and motor PT1000;
  fade tables at 0x15696 (controller) and 0x15716 (motor). Hard protect: controller
  >90 C, motor >180 C, with hysteresis; sensor-open faults on ADC rail.
- **d-axis correction (0xAFA4).** When Id<0 adds a step per control cycle to an
  output accumulator up to a limit. Ride effect unverified.

## 5. Display firmware (DPC241CI10202.3, 92,864 B)

- STM32F103-class Cortex-M3, Keil, FreeRTOS, compressed `.data`. Flash =
  file offset + `0x08003FE0` (image at `0x08004000`).
- Header: `81 49 83` = hw/factory/sw type; `0x10` = len(file)-32 LE u32;
  `0x14` = CRC16-XMODEM over file[0x20:] LE. A modified display image must fix
  both. (The controller image has neither.)
- Keys are GPIO (PB10/PA10/PA9...). Scanner at `0x08005BC6`; event bits at RAM
  `0x20000034`; dispatch table of {mask,handler} at RAM `0x20000038`.
- Level index at `0x2000126C+0x8F`. `0x6300` frame built at `0x08007B7A`; level-
  code tables (3/5/9 levels) at `0x08019ACC/AD0/AD6`.
- The display only shows the controller's speed limit (`0xFFFF` renders as "no
  limit"); it never writes the limit. So the level-sequence detection can live in
  the controller alone, with the display left stock.

## 6. Key-code mode toggle ("unlock") design

The owner rides on private land and wanted a rider-selectable mode. The firmware
already enforces a configured speed limit and already has a throttle; this feature
adds a toggle between the configured limit and a higher, owner-set safety limit,
and shapes the throttle to be compliant in the default (locked) state.

- **Always starts locked.** The unlocked state lives only in RAM (free slot in a
  RAM pool, `VARS` per variant above); it is never written to EEPROM, so every
  power-on starts at the configured limit with the throttle capped.
- **Locked throttle.** Full up to `thr_cap` (default 4.0 km/h), fading to zero by
  `thr_cap + 2` km/h, and ignored above that so pedal assist keeps working. The
  default and the tool's maximum keep it at zero from 6 km/h.
- **Unlocked.** Pedal assist and throttle run to the owner-set safety limit
  (default 99.0 km/h; a cap so an off-ground wheel can't free-spin without bound).
- **Toggle.** The rider enters a code of assist-level presses (u = one level up,
  d = one down; default `uuuudddduuuudddd`), each press within a set gap (default
  3 s). The controller only sees assist level from the `0x6300` frame, so the
  detector watches level changes. The same code toggles back; power-off always
  locks.
- **Implementation.** ~480-byte position-independent blob appended after the image
  at `UNLOCK_BASE`, plus five hook sites branched into it: the level-frame handler
  (`HOOK_LEVEL`), the throttle-active wrapper (`HOOK_THR_ACTIVE`), the throttle
  taper call (`HOOK_THR_TAPER`), the speed-limit getter (`SPEED_GETTER`, a `b` not
  `bl`), and the frame that reports the limit back (`HOOK_FB`, for the display
  readout). A config block at the blob start ("ULK3" magic) holds: `+4` cap u16
  (0.1 km/h), `+6` code length u8, `+7` gap u8 (0.1 s), `+8` unlocked limit u16
  (0.1 km/h), `+10` code bits u16. The blob is built from `unlock.c`/`shims.S`
  (see `src/unlock/`), one target per variant.

## 7. The patch tool

`src/bafangpatch.py` is the single engine (one source of truth for every address;
a `MODELS` dict with a `_m()` finisher). `src/bafanggui.pyw` is a tkinter front
end that calls `bafangpatch.main()` so every check/refusal is identical. The two
are packaged as a per-family app: an M600 app (accepts m600/m643/m636) and an M500
app (accepts m500/m543/m536); each refuses the other family with a clear message.
The combined engine supports a `--family m600|m500` switch the apps set.

Core guarantees:
- Detects the variant by fingerprint; accepts a label-edited copy; refuses any
  other file (and names the right family if you open the wrong one).
- With no options, output is **byte-identical** to input (verified on all six).
- Every option validates against that variant's stock bytes before writing, and
  per-variant physical limits (voltage class, current max) are enforced.

Options: `--current-amps`, `--speed-cap-kmh`, `--battery-derate warm|off`,
`--charge-steps T1:P1,T2:P2,T3:P3`, `--low-voltage-cut R,S,B`,
`--switch-on-empty V`, `--throttle-level-pct`, `--pas-level-gain`,
`--pas-level-max-pct`, `--phase-advance-deg` / `--phase-advance-amps` (RISKY),
and the toggle: `--unlock` with `--unlock-code`, `--throttle-cap-kmh` (<=4.0),
`--unlock-limit-kmh`, `--unlock-gap-s`, `--no-unlock-display`, `--unlock-build`.
`--charge-steps`/`--phase-advance-*` are refused on m543 (restructured derate / no
phase-advance stage).

Tests: `src/unlock/test_unlock.py` runs each patched image's own code in a Unicorn
ARM emulator (sequence detector via the `0x6300` hook, speed getter, stock taper
through the throttle wrapper, throttle-active wrapper, limit readout). It detects
the variant the same way the tool does and reads the config block, so it follows
whatever code/limits are set. It passes on all six variants (39 checks each).
Per-feature Python emulators for current/derate/charge/low-voltage/levels also
exist (M600-focused) under the original `m600-re/` tree.

## 8. Owner decisions on record

- All variants default to their own stock values in the GUI; Generate with no
  change reproduces the stock file.
- Locked throttle kept compliant: zero from 6 km/h (`--throttle-cap-kmh` default
  and max 4.0).
- Unlocked safety limit default 99.0 km/h (configurable).
- Phase advance exposed but marked RED "RISKY CHANGE" with an extra confirm when
  changed; not offered on m543.
- Two separate apps, one per motor family.
- Nothing flashed to a bike yet.

## 9. Current state and what remains

Done: the six-variant engine; fingerprint detection; no-option byte-identical
output on all six; the family split (M600 app / M500 app, each refusing the
other); the key-code toggle built for all six and passing the emulator (234 checks
total); the current-limit base address for m543 corrected.

In progress / remaining: finish the two GUIs (per-variant stock defaults; the
RISKY phase-advance confirm wired into Generate); build the two Windows exes;
extend the per-feature emulators and the test runner to all six and run the full
matrix; refresh documentation and packaging. Size note: M500 48 V with the toggle
appended = 75,476 B, which is above the largest official image (74,994 B);
bootloader acceptance at that size is unverified.

