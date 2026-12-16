# Endless Sphere "Bafang M500/M600 thread": study notes

Study of the whole forum topic
[Bafang M500/M600 thread](https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/)
(77 pages, 1,912 posts, 2019-06-12 to 2026-10-18), read on 2026-12-16 and compared
with `docs/knowledge_base.md` (KB) and the other 3rd party custom tool study (PR #1).

**Everything below from the forum is an untested user report.** It is noted, never
relied on. Nothing here changes the engine, and nothing was flashed. Items marked
**[checked]** were confirmed in our own disassembly or by a byte search of the official
images; everything else is a forum claim. A link like [#994] opens that post
(numbers count posts from the start of the topic).

## In short

- **Andrew's own bike (2022 posts):** an **M600 controller fitted in an M500 motor**
  ([#1161]–[#1170], [#1393]). After the BESST position-sensor calibration it ran;
  he used 15 A M600 firmware first, then settled on **46.7** ([#1189]). So the M600
  two-shunt current scale in our tool fits that controller. The gearbox is still the
  M500 one: he wrote that 18 A "will eat a plastic gear" ([#1165]). See *Questions
  for the owner*.
- **Field reports match our reversing** of the start surge (state 1, first 300
  cycles), the low-SOC power cut with non-Bafang batteries (charge derate, no-data
  battery = 0 °C), the 43 V vs 48 V current and cut-off values, the 59 V over-voltage
  trip, the PT1000 motor sensor, and the "no checksum, no signing" image.
- **Our 46.7 can't be tuned over CAN**: BESST Pro and the `0x6011`/`0x6012` parameter
  blocks only work on the new-bootloader **46.2** (boot 93) M600 controllers
  ([#1666], [#1714], [#1757]). Our builds have no handler for those blocks
  [checked in PR #1]. Patching the image stays the only way, which is what this
  project does.
- **Torque sensor data** ([#1280], [#1307]): reading ≈ 52.2 per kg on the pedal +
  ~738 at rest, linear, saturating near 40 kg. If the units match our firmware's mV,
  the curve's full-load point on levels 1–3 lies beyond what the sensor can report
  (action A3).
- **Andrew's "offroad mode" idea** was discussed in 2022 ([#994], [#1265],
  [#1405], [#1410]): always legal at power-on, a button for 60 km/h and throttle. The
  forum's route is an external CAN box; there is **no CAN command to disable the
  throttle** ([#1410]), and CAN speed writes persist in the controller. Our in-firmware
  RAM flag avoids both problems.
- **Pitfalls:** a position-sensor calibration can reverse the motor and is stored in
  flash ([#265], [#500]); a new controller needs that calibration before it drives
  ([#1162], [#1897]); a bad file transfer leaves the motor dead until re-flashed
  ([#363], [#407]); the bootloader lives only in the MCU, so erasing it with a debugger
  kills the controller ([#709]); boot-89 and boot-93 M600 controllers can't take each
  other's firmware ([#1714]).

## Questions for the owner

1. ~~Is the bike still the M500 motor with the M600 controller?~~ **Answered
   2026-12-16: yes, M500 motor on an M600 controller running 46.7.** So our M600
   builds and the 15873 current scale apply, but the current limit should stay
   modest for the M500 plastic gear (you used 15 A firmware first, then 46.7, which
   peaked at about 17 A and rarely 20 A, [#1189]).
2. ~~Was your custom file relabelled so BESST accepts it?~~ **Answered 2026-12-16:
   relabelled only as a test (label `CRX10NC4810i142015.5`, an M500 48 V 10 A
   identity, [#767], [#768], [#1484], on 46.7 M600 code), and BESST accepted it.**
   So BESST does not refuse a file whose label bytes differ from stock, which fits
   "no checksum" ([#628], [#720]) and the serial check reported in [#291], [#563]
   not covering the label.
3. ~~Which bootloader does your controller have?~~ **Answered 2026-12-16:** the
   relabelled 46.7 file runs on your bike now, and it starts `89 45 82`, so the
   controller takes old-format (boot 89) files, the only kind our tool supports.
   It is also the first real proof that the controller boots an image whose bytes
   differ from stock (label only; a code patch is still untested on the bike).

## Matches with our knowledge base

| Topic | Forum | KB |
|---|---|---|
| MCU | NXP FS32K142HAT0VLHT ([#673], [#680]) | S32K142 [verified] |
| Image integrity | No validation, signing or encryption ([#628], [#720]) | No checksum [reversed] |
| Bootloader | Only on the MCU, not in any file; firmware can't be read back ([#457], [#709], [#1755]) | Not in the file |
| File family byte | M500 0x88, M600 0x89 or 0x93, M510 0x90/91/71/72, M560 0x73/74 ([#1748]) | 0x89 M600, 0x88 M500; 0x93 = boot3.0 |
| Speed limit | Lives in the controller, set by `0x3203`, persists ([#219], [#1411], [#1785]) | `0x3203` stored to params 0x1C–0x1E [checked in PR #1] |
| `0x3203` layout | u16 speed 0.01 km/h, wheel code (inch<<4 \| tenths), circumference mm ([#424], [#574], [#743]) | Same [checked in PR #1] |
| BESST cap | 60 km/h max on a full account ([#326]) | Band table ends at 60 km/h |
| Stock currents | 43 V build 20 A vs 48 V 18 A ([#401]); M500 48 V sees 10 A on a 10 A file ([#1299]) | m643 20 A, m600 18 A |
| M600 vs M500 board | M600: two parallel shunts, 2+2 FETs per phase, extra caps; M500: one shunt, 1+1 ([#375], [#701], [#1160]) | Scale 15873 vs 7936 |
| M600 code on M500 board | "Half power, one shunt less" ([#773]) | Consistent with the scale |
| Start surge | Peak when you start pedalling, needs a full stop to repeat ([#824]); same ~350 W surge on all 9 levels for ~1.5 crank turns ([#1316], [#1318]) | State 1 = first 300 cycles, curve alone |
| Low cadence | M600 responsive at 70–90 rpm, sluggish below ([#1880]) | Low-cadence blend below 71 rpm |
| Low-SOC cut | Power drops at 30–40 % with DIY packs ([#235]–[#240], [#530]–[#532]); casainho cut to ~100 W at 36 % / 46.8 V ([#1424]) | Charge derate; no-data battery reads 0 °C |
| Low-voltage cut | 48 V firmware stops at 41 V, 43 V firmware at 36 V ([#1208]) | 48 V ride/rest 40/42 V; 43 V ride 36.0 V |
| Over-voltage | 46.2 parameter block: OV = 59 V ([#1669]); many run 14S at 58.4–58.8 V ([#1124], [#1295], [#1559]) | Trip > 59.18 V, clears < 57.19 V |
| Motor temperature | Stator 100 °C routine, 140 °C once, "where is the protection?" ([#1444]); M600 motor sensor is a 1 kΩ PTC ([#1867]) | Motor PT1000; fade from 130 °C, 0 % from 165 °C |
| Torque frame | `0x01F83100`: bytes 0–1 torque, byte 2 cadence, every 10 ms; 750 at rest ([#881], [#1252], [#1270]) | `0x3100`, torque mV, 750 at rest |
| Throttle | Analog hall throttle on the throttle cable, not CAN ([#1039], [#1700]); throttle overrides PAS ([#112]) | Throttle ride mode reads the wire |
| CAN ID layout | `0x02F8xxxx` controller broadcast, `0x0510xxxx` tool → controller, `0x0310xxxx` display → controller | source<<24 \| target<<19 \| op<<16 \| code [checked in PR #1] |
| Per-level values | Not reachable by BESST / CAN on 46.7 ([#357], [#1453], [#1502]) | ROM constants; no 0x6011 handler [checked in PR #1] |

## Does not match, or open

| Forum claim | Our view |
|---|---|
| Controller is STM32-based ([#631]); Efim_Rus: STM32 board with 3 motor halls ([#860]) | Corrected in the forum ([#673], [#680]). Efim's board may be another generation; our six images are S32K142 code. |
| Motor sensor is a 10 kΩ NTC ([#1605], casainho, not measured) | KB: PT1000 (our disassembly); [#1867] also says 1 kΩ PTC on M600. KB stands. |
| "Hard 58 V maximum; above it the board won't start" ([#117], [#166], [#724]) | Others start at 57.8–58.8 V ([#729], [#1124], [#1295]). KB knows only the 59.18 V trip. Open (action A7). |
| Full power only to ~32 km/h after raising the limit to 60 by CAN ([#1407], motor not named) | KB band table keeps rising to 60 km/h; no 32 km/h cut found. M510 FC2.0 has a separate 32 km/h throttle limit ([#1912]); BOOST ceilings of ~32 km/h exist ([#795]–[#802]). Open (action A5). |
| Torque zero is re-taken at every power-on ([#975], [#1184]) vs "always 750 at rest, factory calibrated" ([#1353]) | KB uses fixed constants (750 mV rest, 806 mV start threshold). Open (action A4). |
| BESST once reported "checksum error, file may be corrupted" but loaded the file ([#1186]) | No checksum in the image; probably a host-side file check. Note only. |
| CAN speed write reverted after a power cycle on one M500 ([#547]) | PR #1 found the write stored to params. Maybe that unit refused it (old firmware or account); note only. |

## New for us (not in the KB)

### Hardware

- **Rotor sensing:** a magnet on the rotor shaft end and an MT6804 magnetic angle
  sensor on the controller board; no halls ([#51], [#1019], [#1020]). The
  "position-sensor calibration" stores the angle offset in the controller. It is
  needed after changing the controller, magnet or motor; a firmware flash was said
  not to need it ([#1021], [#1022]).
- **S32K142 pin map** (4πr^2's trace, [#1081]): gate driver on PTD15/PTE3/PTB4/PTB5/
  PTE8/PTE9; CAN0 Tx/Rx PTC3/PTC2 via a 1042 transceiver; op-amp outputs on PTB0/PTB1/
  PTB13/PTA3; FET NTC on PTA1; status LED PTB2; SWD on PTC4/PTA4, reset PTA5.
- **Power stage:** HGN036N08S FETs (80 V, 60 A package limit) ([#673], [#762]); one
  DC-bus shunt with single-shunt current reconstruction (NXP AN5327) ([#701]); MP2459
  buck (55 V rated, 60 V abs. max) feeding the LDOs is the weakest part for high
  voltage ([#721]).
- **2×11 controller connector** (same on M500/M510/M560/M600, [#1893]): 1/16/22 +5 V;
  2 CAN L; 3 CAN H; 4/10/20 GND; 5 speed sensor 1; 11 speed sensor 2 (direction);
  12 battery +; 13 POWER and DOWN buttons, resistor-coded (POWER 500 Ω, DOWN 1500 Ω to
  GND); 14 brake; 15 throttle; 18 shift sensor (not working on M500/M600, [#522]);
  19 front light; 21 rear light. Torque sensor on a separate 2×3 connector; the black
  pair is the motor temperature probe ([#1600], [#1906]).
- **Display cable** ([#1043], [#1045], corrected in [#1146], colours in [#1751]):
  GND, CAN H, CAN L, P+ (battery +, brown), VCC/KEY (wake, orange). Off: P+ 0 V,
  VCC = battery. On: P+ = battery, VCC ≈ 4.5 V. Pulling VCC/KEY to GND starts the
  controller in BESST mode ([#1684], [#1686]). Throttle cable: GND, 5 V, signal. Bafang
  battery plug: CAN H, CAN L, battery temperature line ([#1043]), +5 V for BMS wake
  ([#1760]).
- **Torque sensor:** magnetostrictive (two coils, herringbone pattern on the shaft,
  patent EP3056421A1; magnet ring only for cadence and direction) ([#1797]). Its own
  MCU and TJA1042 ([#884]); fault patterns in [#881]. Same electronics on M500/M600
  and M620 ([#1745]); M510/M560 use a different, non-CAN sensor ([#1721], [#1857]).
- **Gear and rpm:** M500 7:32, M600 6:27 ([#375]); max motor rpm M500 ~100–110,
  M600 ~115–130 (workbook n0) ([#1391], [#1397]). On Andrew's gearing pedal assist
  tops out near 53 km/h ([#1391]), so the 99 km/h unlocked limit is in practice "no
  limit".
- **BESST box:** STM32F072, W25Q256 SPI flash, RTC battery; can store a firmware and
  flash several units without a PC ([#1197], [#1202]).

### CAN (all 250 kbit/s, 29-bit IDs)

| ID | From → to | Content (forum) |
|---|---|---|
| `0x05103203` | tool → controller | Write speed limit / wheel / circumference. Some tools need the extended flag typed: `85103203` ([#712], [#744], [#1303]). Send the complete frame ([#735]). |
| `0x02F83203` | controller broadcast | Same three fields (6 or 8 bytes) ([#424], [#1284], [#1694]) |
| `0x02F83200` | controller broadcast | Byte 0 battery %; bytes 6–7 a level-dependent value (L1 8000 … L5 2700) ([#1006]) |
| `0x02F83201` | controller broadcast | Speed 0.01 km/h, current 0.01 A, voltage 0.01 V, controller and motor °C + 40 ([#1001], [#1006]) |
| `0x01F83100` | torque sensor broadcast | Torque u16, cadence; every 10 ms. Cadence often reads 0 or spikes; last byte unknown ([#1353], [#1611], [#1617]) |
| `0x03106300` | display → controller | Level frame; byte 2 = light flag (rear-hub dump, [#1284]) |
| `0x0511601x` / `0x022D…` | tool → controller | Read parameter blocks 6011/6012/6017/6018; reply frames `0x022D0000`–`0x022E0007` ([#1669]). From a display the prefix is `031` instead of `051` ([#1816]). |
| `0x05106011` … `0x05160006` | tool → controller | Multi-frame block write, each frame acked by `0x022A6011` ([#1669]) |
| `0x05106101`, `0x05116201` | tool → controller | Torque-sensor and position-sensor calibration; no reply ([#1853], [#1857]). PR #1: our builds answer `0x62xx`, no `0x61xx` handler. |
| `0x041A6402`–`09` | battery broadcast | Cell voltages ([#1813]) |

### Parameter blocks 6011 / 6012 (46.2 only)

CiDi's full byte map read from a boot-93 46.2 M600 48 V ([#1669]); BESST source code
by bikelpl ([#1372], [#1373], [#1379]). On 46.2 only the level fields are accepted
([#1689]). **Not usable on our builds** (no handler [checked in PR #1]); listed
because the field names may name our ROM constants.

- **6011:** nominal 48 V; max current 18 A; over-voltage 59 V; under-voltage fields
  (bytes `D8 0E 68 10`, plausibly 38.00 V and 42.00 V as u16); battery 10,000 mAh;
  current when battery low 5 A; current starts to drop at 10 % SOC, to 50 %; range
  44 km; speed-sensor teeth / channels; 5 pole pairs; temperature-sensor type 2;
  reduction ratio 0x01C8; max motor speed 200 rpm; Ld/Lq/R/back-EMF; throttle (?)
  start 1.2 V, end 3.9 V; dynamic current 40 %; current ramp-up 500 ms, ramp-down
  300 ms; **level current %: 5, 10, 20, 30, 40, 50, 62, 75, 100** (9-level map);
  level speed % all 100; boost speed 20; checksum (sum mod 256).
- **6012** (six profiles): starting torque 13/4/2/1/1/1; full-load torque
  10/10/9/8/7/6; return torque 13/4/2/1/1/1; max current 100 %; min current 4 %;
  torque decay 80 ms; start pulses; current decay 10 ms; max pedal pulse width 500 ms;
  motor derate / overheat temperature (bytes unclear).
- **Our byte search [checked 2026-12-16]:** none of these byte runs (for example
  `05 0A 14 1E 28 32 3E 4B`, `30 12 3B D8 0E 68 10 10`, `60 00 0C 27 01 28 05 03`)
  occurs in any of the 35 controller images in the reference repo, the boot-93 46.2
  file included. The defaults are not stored as this block in the image.

### Firmware versions and naming

- **Name pattern** (inferred from every name seen): `CRX10NC<VV><AA>i<13|14>20<ver>`;
  VV = volts, AA = amps, i13 = M600 line, i14 = M500 line. It matches all six stock
  currents. Example: `4815i132020.8` = M600 48 V 15 A ([#1182]).
- **Provenance of our stock images:** m600 46.7 posted by CiDi from Bafang service
  ([#615]); m500 15.8 and m536 17.7 posted by Andrew from Bafang ([#766]).
- **Newer old-boot M600 48 V builds exist:** 46.8 (2021-09-07, [#918]) and 46.9
  (2022-03-15, in the reference repo). 46.8 has a longer assist tail after you stop
  pedalling (~1.5 s, [#922], [#934], [#1348]). Not supported by our tool.
- **Boot 93 (2022+) M600:** 43 V 45.2, 45.4; 48 V 46.2 ([#1714], [#1718]). The repo's
  `46.2.yy` file is **not** the BESST-Pro-adjustable one ([#1754], [#1757]); the
  adjustable one was posted in [#1763] (levels default to 100 %). Third-party files:
  never use.
- **M500 BOOST:** `CRX10NC3615i142037.5-…-boost-15KM` and a DP C240 test display
  ([#648]); BOOST on DP C241 ('b' at the top level) or automatic on 860C above 25 km/h,
  ceiling set by the controller (32 or 50 km/h) ([#749], [#795]–[#802]).

### BESST and other tools

- BESST changes only speed limit, wheel, circumference and the two calibrations
  ([#357], [#966]). Speed can only be lowered on a Dealer/Assembler account ([#473],
  [#1490]–[#1494]); the official EU-server version allows 27 km/h max ([#1728]–
  [#1730]). It reads the motor serial first and refuses an update otherwise ([#291],
  [#563]). Login-bypass recipes are in the topic; not reproduced here.
- BESST Pro (2022) sets per-level power, acceleration, speed and start angle on M510
  and boot-93 M600 only; not on 46.7 ([#1436], [#1437], [#1453], [#1755]).
- A 600C display can write speed and wheel; settings persisted, and a display swap
  afterwards gave Error 30 ([#1785]).
- Ready-made CAN boxes (other 3rd party custom tool: limit by magnet or "3 clicks",
  reset at power-on, [#1489]) and DIY CAN nodes do the street/offroad switch from outside
  ([#1303], [#1795]). M510/M560 need a power cycle before a new limit applies
  ([#1799]); on M500/M600 it applies on the fly ([#1271]).

## Action items for our own reversing

None of these needs the bike. Results go into the KB.

- **A1 — CAN telemetry builders.** Find the code that builds `0x3200` and `0x3201`
  and confirm the fields in the table above (battery %, the per-level value in bytes
  6–7, speed/current/voltage scales, temperature + 40).
- **A2 — Calibration path.** PR #1 found a `0x62xx` handler. Trace what it stores
  (angle offset? direction?) and whether a reflash keeps it (forum: calibration can
  reverse the motor and lives in flash). Note whether a `0x61xx` torque calibration
  exists anywhere.
- **A3 — Torque units vs sensor range.** If the CAN torque value is the same mV our
  firmware uses, the forum fit gives: start threshold 806 mV ≈ 1.3 kg, effort offset
  901 ≈ 3.1 kg, curve full-load points L1–L5 ≈ 55 / 50 / 45 / 39 / 36 kg, against a
  sensor that saturates near 40 kg (≈ 2,820). Then on L1–L3 the level max comes only
  from the outer function's effort boost, and the m536 L5 branch at 3686 mV can never
  fire. Check with the emulator before using this for tuning advice.
- **A4 — Torque zero at power-on.** Does 46.7 sample a torque offset at start-up, or
  only use the fixed 750 / 806 constants? (Forum: switching on with a foot on the
  pedal gives wild assist.)
- **A5 — Second speed ceiling / BOOST.** Search for a fixed ~32 km/h cap, a boost
  ceiling or a throttle speed limit separate from the `0x3203` limit, and for any
  BOOST handling in the display frames. Matters for the unlocked mode.
  **Done 2026-12-16 (KB sections 3, 10):** no second speed cap on any build; the limit
  getter has one caller, the taper. Boost (display long press, `0x6300` byte 0 bit 5)
  gives full demand above 25 km/h with no taper at all, so it bypasses the locked
  mode; the owner chose to leave it as stock. The forum's ~32 km/h is not a firmware
  cap in 46.7.
- **A6 — Assist tail after pedalling stops.** Locate the ramp-down that sets the
  overrun (46.7 short, 46.8 ~1.5 s) and the start ramp; candidate patch knobs.
- **A7 — Power-on voltage check.** Look for a switch-on maximum near 58 V (~2414
  counts at 0.02403 V) separate from the 59.18 V trip.
- **A8 — Speed-sensor fault.** With the speed magnet out of range the M600 assisted
  with no limit ([#1781]); error 21 appears on some faults ([#245]–[#247], [#1161]).
  Check what 46.7 does with no speed pulses while the motor turns, since our unlock
  logic trusts the speed signal.
  **Done 2026-12-16 (KB section 4):** a speed-sensor watchdog on all six builds raises
  error 21 after ~1.5 s (motor fast) to ~14 s (motor slow) without wheel pulses, then
  stops assist until pulses return; never while braking. Until it trips, speed reads 0,
  so the limit and the locked throttle cap see 0 km/h. The forum report may come from
  a sensor that still gave some pulses.

## Bricking and recovery notes

- Keep the stock file: firmware can't be read back from the controller ([#457]).
- A wrong or damaged file can leave the motor dead until a good file is flashed
  again over BESST ([#363], [#407]); flashing works as long as the bootloader is
  intact ([#709]).
- Never erase the MCU with a debugger: the bootloader is not in any file ([#709]).
- Position-sensor calibration: run it only after a controller, magnet or motor
  change, wheel free; redo it if the motor runs backwards ([#265], [#500]).
- Display and controller pairing matters on some bikes (860C refused, [#494]).
- Error 27 (controller over-current) was cured by a reflash for months, then the
  controller died ([#940]).

## Pointers (outside sources, not checked)

- OpenSourceEBike `Bafang_M500_M600` repo (upstream of our reference fork): CAN notes,
  connector PDF, BESST parameter doc, display schematics.
- A replacement controller with its own firmware (other 3rd party custom tool) reads
  the stock torque sensor at `0x01F83100` ([#1589], [#1858]).
- Open firmware for the newer GD32F303 Bafang controllers (other 3rd party custom
  tool); not for our NXP boards ([#1881]). Its author notes that those images carry a
  32-byte version header before the code ([#1865]), which mirrors our 0x4FE0 header.
- CAN message lists in two other 3rd party custom tools ([#1859]; PR #1).
- Telegram development group `t.me/bafang_m500_m600_development` ([#1068]).

[#51]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1501064
[#112]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1527903
[#117]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1528431
[#166]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1545538
[#219]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1560940
[#235]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1565511
[#240]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1566114
[#245]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1568699
[#247]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1569145
[#265]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1573990
[#291]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1577417
[#326]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1584734
[#357]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1586659
[#363]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1589038
[#375]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1591183
[#401]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1594562
[#407]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1595238
[#424]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1597442
[#457]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1606221
[#473]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1607114
[#494]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1613622
[#500]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1615097
[#522]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1624893
[#530]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1627963
[#532]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1629637
[#547]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1651352
[#563]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1655098
[#574]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1656746
[#615]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1662551
[#628]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1666693
[#631]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1666833
[#648]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1667018
[#673]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1667707
[#680]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1667787
[#701]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1667900
[#709]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668041
[#712]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668199
[#720]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668259
[#721]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668303
[#724]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668336
[#729]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668407
[#735]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668522
[#743]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668832
[#744]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1668833
[#749]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1669292
[#762]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1669797
[#766]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1670217
[#767]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1670275
[#768]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1670277
[#773]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1670303
[#795]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1671170
[#802]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1671529
[#824]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1676026
[#860]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1690513
[#881]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1692521
[#884]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1692524
[#918]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1697025
[#922]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1697738
[#934]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1698163
[#940]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1699902
[#966]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1705092
[#975]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1705473
[#994]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1705751
[#1001]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706246
[#1006]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706277
[#1019]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706481
[#1020]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706482
[#1021]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706486
[#1022]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706503
[#1039]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706653
[#1043]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706670
[#1045]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706674
[#1068]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706906
[#1081]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1706941
[#1124]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707278
[#1146]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707454
[#1160]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707855
[#1161]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707859
[#1162]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707861
[#1165]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707866
[#1170]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1707920
[#1182]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1708066
[#1184]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1708085
[#1186]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1708110
[#1189]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1708166
[#1197]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1709102
[#1202]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1709120
[#1208]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1709528
[#1252]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1711317
[#1265]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1711753
[#1270]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1714022
[#1271]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1714143
[#1280]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1714939
[#1284]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1715821
[#1295]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1716194
[#1299]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1716311
[#1303]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1716702
[#1307]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1717226
[#1316]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1718498
[#1318]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1718505
[#1348]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1719197
[#1353]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1719497
[#1372]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1720426
[#1373]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1720431
[#1379]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1720699
[#1391]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721047
[#1393]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721051
[#1397]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721081
[#1405]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721215
[#1407]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721242
[#1410]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721247
[#1411]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1721258
[#1424]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1722459
[#1436]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1725559
[#1437]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1725560
[#1444]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1726507
[#1453]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1729335
[#1484]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1731369
[#1489]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1733402
[#1490]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1734051
[#1494]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1734091
[#1502]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1737226
[#1559]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1740626
[#1589]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1742356
[#1600]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1743745
[#1605]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1744024
[#1611]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1744341
[#1617]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1744548
[#1666]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1748591
[#1669]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1748679
[#1684]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1750869
[#1686]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1751123
[#1689]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1752976
[#1694]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1756250
[#1700]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1758442
[#1714]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1765130
[#1718]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1767431
[#1721]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1767547
[#1728]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1768175
[#1730]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1768235
[#1745]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1784252
[#1748]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1785371
[#1751]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1789273
[#1754]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1791930
[#1755]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1792672
[#1757]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1793685
[#1760]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1794183
[#1763]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1794365
[#1781]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1805017
[#1785]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1805482
[#1795]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1832575
[#1797]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1832650
[#1799]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1833306
[#1813]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1851075
[#1816]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1853875
[#1853]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1870508
[#1857]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1871045
[#1858]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1871066
[#1859]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1871089
[#1865]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1877478
[#1867]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1877918
[#1880]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1878824
[#1881]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1878826
[#1893]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1880844
[#1897]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1883884
[#1906]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1894905
[#1912]: https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/post-1902296
