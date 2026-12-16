# Other 3rd party custom tool: what it gives this project

Study of an other 3rd party custom tool (a desktop CAN configuration app).
Third-party and **unverified**: nothing from it goes into the engine. Items marked
**[checked]** were confirmed in our own disassembly or emulator on 2026-12-16. Nothing
was flashed.

## In short

- It is a CAN **configuration** tool that talks through the official BESST USB box.
  It has **no firmware flashing, no bootloader code, no images and no image checksum.**
- Its motor pages (current limit, voltages, per-level current/speed %, torque
  profiles) use parameter blocks `0x6011`/`0x6012`. **Our six builds have no handler
  for `0x6011`–`0x6018`** [checked], so on them those pages stay empty. What does
  work on our builds: version strings, live data, speed limit / wheel / circumference
  (`0x3203`), position-sensor calibration (`0x62xx`).
- So patching the image stays the only way to change current, assist and throttle on
  these builds. The speed limit (our **locked** limit) can be changed over CAN with no
  flash.
- Useful to us: the CAN ID layout, the BESST USB protocol, the multi-frame write, the
  battery frame fields. Its 0x6011 code has bugs that would corrupt parameters on a
  configurable controller (see Pitfalls).

## Matches our knowledge base

| Item | Other 3rd party custom tool | Ours |
|---|---|---|
| `0x3203` speed limit | u16, 0.01 km/h, + wheel code + circumference | same [checked] |
| `0x6300` level codes 3/5/9 | `00 0C 02 03` / `00 0B 0D 15 17 03` / `00 01 0B 0C 0D 02 15 16 17 03`, walk `06` | identical |
| `0x3100` torque sensor | torque mV (u16), cadence rpm | same |
| `0x3200`/`0x3201` live data | SOC, trip, cadence, torque, range / speed, A, V, temps −40 | same as the reference repo |
| Per-level assist values | only via 0x6011 on configurable firmware | ROM constants on our builds [checked] |

## New for us

- **CAN ID (29-bit):** `source<<24 | target<<19 | op<<16 | code<<8 | sub`.
  Devices 1 torque sensor, 2 controller, 3 display, 4 battery, 5 BESST, 0x1F broadcast.
  Ops 0 write, 1 read, 2 ack, 3 error ack, 4/5/6 long start/middle/end, 7 long warning.
  Matches the controller's own decode [checked].
- **Long write:** op 0 with `[length]`, then op 4 (code/sub, bytes 0–7), op 5 frames
  (code 0, sub = sequence), op 6 last frame. Blocks end with a sum-mod-256 byte.
- **BESST USB box:** HID, VID `0x0323` PID `0x0627`, product "BaFang Besst", 65-byte
  reports. Types `0x15` CAN out, `0x12` CAN in (13-byte frame slots), `0x30/31/32`
  box HW/SN/SW, `0x34` activate drive unit (`01 01 00 00`), `0x39` box reset.
- **What our controller answers from BESST** (handler m600 `0x8B38`, m500 `0x8BFC`;
  same set on all six) [checked]: `0x6000`–`0x6004` (HW, SW, model, SN, customer no.),
  `0x0000`, `0x62xx` (calibration; any sub on M600 and M500 36 V, only `0x6200` on
  M500 48/43 V), `0x3203` (read/write), `0x32FE` (undocumented, two bytes kept in
  params `0x49`/`0x4A`), `0x2000`, `0x80xx`.
- **`0x3203` write** (m600 `0x8904`) [checked]: no upper clamp; speed 0 → 25.00 km/h,
  wheel 0 or `FF FF` → 28.0", circumference 0 → 2232 mm. Stored to params `0x1C`
  (speed, 0.1 km/h), `0x1D` (circumference), `0x1E` (wheel ×10), so it survives a
  power cycle. Wheel code: high 12 bits = whole inches, low nibble = tenths.
- **Update announce `0x2000` is ignored by the running firmware** (an empty
  function, all six) [checked]. Only the bootloader handles it, so an update has to
  start at power-up. Not in the other tool. [needs bike]
- **Battery `0x3400`:** bytes 0–1 full capacity, 2–3 remaining, 4 RSOC %, 5 ASOC, 6 SOH.
  Our controller takes the charge % from byte 4 (if ≤ 100) and the capacity class from
  bytes 0–1 [checked].
- **Charge derate has three capacity classes, not two** [checked, emulator, five
  builds; m543 not emulated]: 6,000–9,999 is a third, harsher class (see knowledge
  base section 4). It only applies to a battery that reports that capacity over CAN;
  `--charge-steps` doesn't change it.
- **4-level display** codes `00 01 0C 15 03`. Our unlock knows 3/5/9 only; with 4 it
  never unlocks (fails safe). The DP C240 offers 3/5/9.

## Conflicts between sources

- **0x6011 layout:** the other tool reads bytes 3, 4, 5 as single-volt bytes. Its own
  demo dump (36 V) decodes as u16 in 0.01 V: bytes 3–4 = 32.00 V, 5–6 = 35.00 V. The
  reference repo's table also lists "3-4" and "5-6".
- **`0x6300` byte 2/3:** the other tool: byte 0 bit 4 = mode, bit 5 = boost; byte 2
  bit 0 light, bit 1 button. Reference repo: byte 2 bit 0 light, bit 2 "+", bit 5 "−";
  byte 3 = boost. We use neither (the unlock reads the level code).
- **Position-sensor calibration:** the other tool writes `0x6200` (5 zero bytes); the
  reference repo reads it. Our firmware reacts to either; on the M600 builds and M500
  36 V to **any** `0x62xx` sent to the controller [checked].

## Pitfalls if anyone uses it on the bike

- **0x6011 write bug:** reads level speed % at bytes 49–57 but writes them at 48–56,
  so saving shifts every level's speed % and overwrites level 9's current %. With the
  voltage bytes above, a save could also set a nonsense low-voltage cut. Only matters
  on configurable firmware, but never save the motor page.
- **Position-sensor calibration spins the motor fast.** Chain off, cranks free.
- Speed limit field is capped at 25 km/h in its UI; BESST or raw CAN can write more.
  Keep any `0x3203` value well under 327 km/h (our taper uses signed 16-bit math).
- Wheel table bugs: 18" sends the 17" code; 450 mm sends 705.
- Battery current loses its sign (magnitude only).

## What it means for our plan

- Locked mode: the locked limit is whatever `0x3203` holds, set by BESST, this tool
  or a CAN adapter. No reflash needed to change it; the unlock blob leaves it alone.
- Unlocked mode, current, throttle and assist: still image patches.
- A small "set speed limit over CAN" helper could reuse the BESST protocol above.
  Not planned.
- Recovery: if the bootloader listens at power-up (as the `0x2000` stub suggests), a
  bad application can still be replaced. Prove stock → stock first. [needs bike]

Not read: the project's GitHub issues page (the fetch service hit its limit). The
Endless Sphere thread is covered by a separate study.
