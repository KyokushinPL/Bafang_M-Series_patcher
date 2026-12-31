# Bafang M-Series patcher (M500 / M600 / M510 / M560)

**You are using it at your own risk.**

**Wrong settings may damage your engine. In worst case you may even brick the controller, and have a bike crash in consequence of your own wrong settings.**

**Use in accordance with your local law**

One application that patches the controller firmware of the nineteen supported Bafang
M500, M600 and M510 builds and, new in version 2.0, two files of the newer controllers
(M560 and M510 FC 3.0, only the key-code unlock there so far). Open a firmware file,
pick options, press Generate. The
window and the command line run the same engine, so every check and refusal is the
same in both. The window title and Help show the app's version (2.2.0).

> **Tested on bikes.** On the owner's bike (M500 motor with an M600 controller, firmware
> 46.7): a patched file flashes; with the key-code unlock, unlocking turns the throttle on
> and raises the speed limit to the unlocked limit, the code locks it again, every
> power-up starts locked with the stock limits, and the display's Information > Speed
> Limit page shows the limit that is on. The key-code unlock on the M560 and the M510
> FC 3.0 has been tested on bikes too. The throttle settings have only had short tries on the
> owner's bike: thresholds of 1.0 V, 0.9 V and 0 (automatic), a start strength of 10 % and pedal
> assist with the throttle. The files flash and run, and the lever turns the wheel. 0.9 V and 0
> felt about the same as 1.0 V, so there is still a little way to press before a standing wheel
> turns, and 0.8 V gave error 05. Riding with them has not been reported yet. The Windows app has
> been run on a real PC.
> Keep the stock file for backup and change one option at a time.

![The patcher window with a stock M600 48 V file open, on the Power and assist tab](docs/img/app_screenshot.png)

*The window with a stock M600 48 V file open (Power and assist tab), in its pixel look.*

## Feature compatibility

Which settings the app offers for each supported firmware. The app shows only the
settings the opened file has: "no" means the setting is not shown for that file.

| Setting | M600 46.7 / 45.7 / 47.7 | M600 46.2.yy | M600 45.4 | M500 15.8 / 17.7 | M500 43.9 | M500 Rev. B 71.2 / 55.2-B | M510 03.2 / 02.1.0 / 16.1 / 03.0 / 04.3 | M510 03.6 / 19.4 / 05.0 / 01.0 | M560 F801 1.5, M510 FC 3.0 F803 82.4 |
|---|---|---|---|---|---|---|---|---|---|
| Key-code unlock | yes | yes | yes | yes | yes | yes | yes | yes | yes |
| Show the active limit on the display | yes | yes | yes | yes | yes | yes | yes | yes | yes |
| Limit blink on change | yes | yes | yes | yes | yes | yes | yes | yes | yes |
| Fixed speed limit | yes | yes | yes | yes | yes | yes | no | no | no |
| Battery current limit | yes | yes | yes | yes | yes | yes | no | no | no |
| Throttle cap per level | yes | yes | yes | yes | yes | yes (9 levels) | no | no | no |
| Pedal-assist gain per level | yes | yes | yes | yes | yes | yes (9 levels) | no | no | no |
| Pedal-assist max per level | yes | yes | yes | yes | yes | yes (9 levels) | no | no | no |
| Start-window cap and length | yes | yes | yes | no | yes | yes (9 levels) | no | no | no |
| Stop assist sooner | yes | yes | yes | yes | yes | yes | yes | yes | no |
| Throttle threshold | yes | yes | yes | yes | yes | yes | yes | yes | no |
| Throttle start strength | yes | yes | yes | yes | yes | yes | yes | yes | no |
| Pedal assist with the throttle | yes | yes | yes | yes | yes | yes | yes | yes | no |
| Motor phase advance | yes | no | no | yes | no | no | no | no | no |
| Low-voltage cut | yes | yes | yes | yes | yes | yes | no | no | no |
| Switch-on check | yes | no | yes | yes | yes | no | no | no | no |
| Charge derate | yes | yes (4 steps) | yes | yes | no | yes (3 steps) | no | no | no |
| Level speed % fix | no | no | no | no | no | no | yes | no (1) | no |
| Labels (the texts BESST shows) | yes | yes | yes | yes | yes | yes | yes | yes | no |

1. M510 03.6 and 19.4 already have Bafang's own fix; 05.0 and 01.0 have no level speed %.

- On the M510, the M560 and the M510 FC 3.0, BESST (on the M510 also Bafang's app)
  already sets the power and speed of each level and the speed limit, so the patcher
  doesn't offer those there.
- The M500 43.9 charge derate is built differently and not supported yet. On the M600
  46.2.yy and the M500 Rev. B the charge derate counts for every battery.
- The details of each setting are under [Windows app](#windows-app) and in the app's Help.

## What's here

- `bafanggui.pyw` — the window (tkinter). Built into `BafangPatcher.exe` for Windows.
- `pixeltheme.py` and `pixel/` — the window's 90s pixel look: the pictures and the app's
  icon (drawn by `pixel/make_art.py`), the two fonts it uses and its background music
  (composed by `pixel/make_music.py`), with a switch back to the classic look.
- `bafangpatch.py` — the patch engine and command line. One `MODELS` table holds every
  address for all twenty-one builds. Standard library only.
- `emu/emulators.py` — runs the firmware's own battery, derate, pedal-assist and
  throttle code in Unicorn; `docs/img/make_charts.py` uses it for the charts.
- `unlock/` — source of the key-code unlock blob, the limit blink, the throttle block and the
  automatic throttle threshold, their build script and the built blobs. The engine already
  embeds the built blobs.
- `disasm.py` — the Capstone disassembler used for the `.asm` listings.
- `docs/m600_48v_parameters.md` — the stock M600 48 V parameters in plain numbers,
  with charts in `docs/img/` (`docs/img/make_charts.py` redraws them).
- `.github/workflows/build.yml` — builds the Windows exe on GitHub.
- `LICENSE` — the GPL-3.0 text (see [License](#license)).

## Supported firmware

| Key | Build | Stock file | Size (bytes) | sha256 |
|---|---|---|---|---|
| m600 | M600 48 V (46.7) | CRX10NC4818i132046.7-28-2230-20201121.bin | 74,298 | 4dd80a40... |
| m643 | M600 43 V (45.7) | CRX10NC4320i132045.7-28-2230-20200115.bin | 74,298 | ae6abf85... |
| m636 | M600 36 V (47.7) | CRX10NC3625i132047.7-28-2230-20201121.bin | 74,298 | 978838a9... |
| m600n | M600 48 V (46.2.yy, new bootloader) | CRX10NC4818i132046_2_yy_28_2230_boot3_0_93_20220927190208_1.bin | 74,010 | 97361fab... |
| m643n | M600 43 V (45.4, new bootloader) | CRX10NC4320i132045.4-20230313.bin | 76,270 | 408879aa... |
| m500 | M500 48 V (15.8) | CRX10NC4813i142015.8-28-2230-20210805.bin | 74,994 | d343d6b6... |
| m543 | M500 43 V (43.9) | CRX10NC4315i142043.9-20-1652-20220408.bin | 74,506 | 2f43cef6... |
| m536 | M500 36 V (17.7) | CRX10NC3617i142017.7-28-2230-20200911.bin | 74,414 | 125441fb... |
| m500n | M500 48 V (71.2, Rev. B new bootloader) | CRX10NC4813i142071.2-B boot3.0.bin | 75,850 | 2cc60a59... |
| m536n | M500 36 V (55.2-B, Rev. B new bootloader) | CRX10NC3618i142055.2-B_700W peak_720Wh Batt.bin | 75,902 | 7c0d92bc... |
| m510 | M510 48 V (03.2, FC 1.0) | CRX10NC4814i101003.2-28-2230-boot3.0-20220523131321.bin | 92,114 | ecbebc10... |
| m510_43 | M510 43 V (02.1.0, FC 1.0) | CRX10NC4316i101002.1.0-28-2230-boot3.0-20220721112544.bin | 92,110 | 03fafc43... |
| m510_36 | M510 36 V (16.1, FC 1.0) | CRX10NC3619i101016.1-28-2230-boot3.0-20220507172930.bin | 89,318 | 8d9f7d6e... |
| m510e | M510 48 V (03.0, FC 1.0 Rev_E) | CRX10NC4814i101003.0-28-2230-boot3.0-20220628153910.bin | 88,230 | a8d6638b... |
| m510e_43 | M510 43 V (05.0, FC 1.0 Rev_E, 5 levels) | CRX10NC4318i101005.0-28-2230-boot3.0-20220124140846.bin | 81,242 | a91042c9... |
| m510e_36 | M510 36 V (01.0, FC 1.0 Rev_E, 5 levels) | CRX10NC3619i101001.0-28-2230-boot3.0-20220120144405.bin | 83,350 | aa9450e2... |
| m510n | M510 48 V (03.6, FC 1.0 boot 91) | CRX10NC4814i101003.6-28-2230-boot3.0-91-20221109142919.bin | 93,302 | 1cfacff8... |
| m510n_43 | M510 43 V (04.3, FC 1.0 boot 91) | CRX10NC4316i101004.3-29-2265-boot3.0-91-20220713142030.bin | 92,534 | 9d46e54a... |
| m510n_36 | M510 36 V (19.4, FC 1.1 boot 91) | CRX10NC3619i101019.4-28-2230-boot3.0-91-20220813173135.bin | 92,214 | 49fb8d6f... |
| gd560 | M560 48 V (F801 1.5, 20 Ah) | MMG5300C4825F801001.5_20Ah_20241129.bin | 148,424 | 1bff912c... |
| gd510 | M510 48 V (F803 82.4, FC 3.0) | MMG522C4814F803082.4_202504141.bin | 148,376 | 60f5d266... |

The stock files are in the official
[Bafang_M500_M600](https://github.com/OpenSourceEBike/Bafang_M500_M600) repo under
`Firmwares/Official/Motor` (the `m600` and `m500` folders; M510: the `m510/Rev_I` and
`m510/Rev_E` folders). Five M510 files are not in that repo: the 36 V 16.1 (m510_36), the
36 V 01.0 (m510e_36) and the three boot-91 files (m510n, m510n_43, m510n_36). They were
shared on M510 forums, and you bring your own copy (the patcher checks its sha256). The
same goes for the M600 46.2.yy and 45.4 and the two M500 Rev. B files (m600n, m643n,
m500n, m536n): they come from forum firmware packs. Other new-bootloader
M600 images (such as the factory 46.2 that BESST Pro tunes, 46.3, 46.4), the other M500 Rev. B
files (48 V 55.2, the 36 V 55.2 "A" and "C" versions for other battery sizes, and the "55.9"
files, which are 55.2 converted to the old format), other M510 versions (such as 03.1cs, 03.5)
and the M510 FC 2.x controllers are not supported.

gd560 and gd510 (new in 2.0) are for the newer controllers with a different chip: the
M560 and the M510 with the FC 3.0 controller. They are not on that repo either; you
bring your own copy, and only the official file is accepted (no edited label). Other
M560 files (the USA version, other battery sizes, F802) and other M510 FC 3.0 versions
are not supported yet. On these two the patcher only adds the **key-code unlock** so
far:

- Locked, the assist stops at the speed limit set in BESST and the throttle only works
  up to 4 km/h (it fades out between about 2 and 5.5 km/h). Unlocked, the limit is your unlocked
  limit and the throttle works up to it. The settings of each level (speed % and power
  %) keep counting in both. Every power-up starts locked.
- The same two display choices as on the other motors, both on by default: **Show the
  active limit on the display** (the display's Information > Speed Limit page; it can
  take up to 4 s to change, as these motors send it every 4 s) and **Limit blink on
  change** (the speed on the riding screen shows the new limit for about 1.5 s). Either
  one adds 128 bytes to the file; with both off the file is the unlock alone.
- The unlock has been tested on bikes; the two display choices only in the simulator so far.

| Key | Options | Size with unlock (both display choices off) | With display feedback or the limit blink |
|---|---|---|---|
| gd560 | unlock | 149,016 | 149,144 |
| gd510 | unlock | 148,968 (592 over the official F803 82.4 file) | 149,096 (720 over) |

m600n and m643n are for M600 controllers with the new bootloader (boot3.0, header
`93 69 82 00 40`). Their files carry a CRC16 in the header; the patcher writes a new one
into every output (with no options it is the same CRC, so the same file). Use them only on
a controller that already runs a new-bootloader version; the other M600 files are for the
older controllers.

m500n and m536n are for the newer M500 controllers called Rev. B (boot 92, header
`92 69 82 00 40`, the same CRC; BESST shows "FC 4.2" in the hardware version). Use them
only on a controller that already runs a Rev. B version. Their code is the M600 46.2.yy
code base with **nine assist levels**: the per-level options (throttle cap, assist gain,
assist max, start-window cap) take nine values there. A 5-level display uses levels 2, 4,
6, 8 and 9, a 3-level display levels 3, 5 and 9. The 36 V file is the "B" version, made
for the 720 Wh battery.

The nine M510 files are for the M510 FC 1.0 controllers (new bootloader), one per
bootloader and voltage as for the M500 and M600. Put a file only on a controller that runs
the same kind of version: m510e (03.0), m510e_43 (05.0) and m510e_36 (01.0) on the older
Rev_E controllers (boot 89), m510, m510_43 and m510_36 on Rev_I controllers (boot 90), and
m510n, m510n_43 and m510n_36 on the newest ones (boot 91; 19.4 shows "FC 1.1"). 05.0 and
01.0 are 5-level files (a 9-level display steps through their five levels in pairs). On the M510, BESST and the
official app already set the power and speed of each level, the start, the acceleration
and the speed limit, so the patcher changes only these there: the **key-code
unlock**, the **level speed % fix**, **stop assist sooner**, the **throttle settings** and
the **label texts**.

- **Level speed % fix.** In the stock M510 files a level whose speed % (set in BESST) is
  below 100 stops helping altogether (the firmware divides before it multiplies). The
  fix makes such a level help up to that % of the speed limit, the same way Bafang's own
  fix in 03.6 and 19.4 works (above 100 % the limit rises, as there; every M510 file
  resets such a value to 100 % at the next switch-on). The unlock always includes it.
  03.6 and 19.4 already have Bafang's own fix, and 05.0 and 01.0 have no level speed %,
  so the patcher doesn't offer it there.
- **Unlock on M510.** Locked, the assist stops at the speed limit set in BESST or the
  app and the throttle only works up to 4 km/h; unlocked, the limit is your unlocked
  limit and the throttle works up to it. The per-level speed % keeps scaling whichever
  limit is on (a level at 50 % helps up to half of it). Keep every level at 100 % or less
  for the locked bike to stop at the BESST limit.

**Stop assist sooner** (every M500, M600 and M510 build, off by default). When you ease off but keep turning
the cranks, the stock files fade the assist out over 2 s (M510 03.0, 16.1, 05.0 and 01.0: 0.5 s, 03.6: 3 s)
and stop it after up to 1.5 turns (03.6: 1.7 turns, and it keeps about 5 % assist while
the cranks turn). With this option the assist fades out in 0.5 s and stops after half a
crank turn, and 03.6 loses its 5 % floor. The assist always stops at once when the cranks
stop. It doesn't touch the official app's acceleration setting.

**Throttle settings** (every M500, M600 and M510 build, off by default). They are checked in a
simulator; on a bike they have only had short tries (see the top of this page). The lever sets how
fast the motor tries to turn the cranks. While you ride, the cranks already turn, so the first part
of the lever does nothing you can feel.

- **Throttle threshold** (0 to 3.0 V): the voltage from the lever where the throttle starts.
  Stock is 1.2 V (M600 46.2.yy 1.3 V, M510 1.1 V); full throttle stays at 3.8 V. Most levers
  give 0.8 to 0.9 V released and a little over 4 V fully pressed.
  - **0 is automatic:** the bike measures the released lever and starts the throttle 0.05 V
    above it, at 0.85 V or more and never above the stock threshold. Leave the lever alone for two
    seconds after you switch on; until it has been released for a second and a half the stock
    threshold counts. (If your thumb pressed it a little meanwhile, the start stays too high until
    you switch the bike off and on.) While the lever stays between this start and the stock
    threshold, the start slowly climbs after it, 0.1 V in a minute and a half. So a slow drift does no
    harm, and a very light press fades out if you hold it (let go for two or three seconds and it
    works again). The lever has to come back fully when you let it go: if it sticks a little, or its
    plug has a bad contact when you switch on, the motor may push, or pedal assist may stop, without
    you touching it. That fades out too, but only below the stock threshold, and a start strength
    makes the push harder. A lever that gives less than 0.8 V when released needs a fixed value
    instead (below 0.4 V the bike takes it for a broken cable and keeps the stock threshold).
  - **0.01 to 3.0 V is fixed.** Keep it at least 0.1 V above what your released lever gives; you
    can measure that between its signal wire and ground with a multimeter while the bike is
    switched on. If the lever reads above the threshold when you switch on, the bike gives no help
    at all, not even when you pedal, and the display shows error 05 until the lever drops below it
    (the stock files do that too if you hold the lever while switching on). So with too low a
    value there is no help until you flash another file. And if the lever only sometimes reads
    above it, the motor may push, or pedal assist may stop, without you touching it. The stock files
    ignore a lever below 0.4 V; a threshold of 0.4 V or less takes that away.
- **Throttle start strength** (0 to 50 %): how much the throttle gives right after the
  threshold; from there it climbs to the same full throttle. A higher value makes the throttle
  pull earlier while you ride. It also makes the bike jump more from a standstill, so go up in
  small steps. It hardly changes how far you press before a standing wheel starts to turn: at 0
  the motor needs about 0.1 V more than the threshold for that (an estimate; the first few per
  cent of the voltage don't reach it), and a start strength can only save that bit.
- **Keep pedal assist on while you use the throttle:** in the stock files the lever switches
  pedal assist off as soon as it passes the threshold, so a light press can leave you with
  less help. With this on, the motor gives the stronger of the two. On the M500 and M600 the
  display's boost then also works while you pedal with the throttle pressed; on the M510 the
  throttle still switches boost off (except while locked).

With the key-code unlock the throttle still only works up to the locked throttle speed while
the bike is locked.

| Key | Options | Size with unlock |
|---|---|---|
| m510 | unlock, level speed % fix, stop assist sooner, throttle settings, labels | 92,596 (482 over the official 03.2 file) |
| m510_43 | unlock, level speed % fix, stop assist sooner, throttle settings, labels | 92,592 (478 over the official 03.2 file) |
| m510_36 | unlock, level speed % fix, stop assist sooner, throttle settings, labels | 89,800 |
| m510e | unlock, level speed % fix, stop assist sooner, throttle settings, labels | 88,712 (482 over the official 03.0 file) |
| m510e_43 | unlock, stop assist sooner, throttle settings, labels | 81,724 |
| m510e_36 | unlock, stop assist sooner, throttle settings, labels | 83,832 |
| m510n | unlock, stop assist sooner, throttle settings, labels | 93,784 (482 over the official 03.6 file) |
| m510n_43 | unlock, level speed % fix, stop assist sooner, throttle settings, labels | 93,016 |
| m510n_36 | unlock, stop assist sooner, throttle settings, labels | 92,696 |

Per M500 and M600 build:

| Key | Stock current / max (A) | Low-voltage cut riding / rest / back on (V) | Switch-on (V) | Charge derate | Start window | Phase advance | Size with unlock |
|---|---|---|---|---|---|---|---|
| m600 | 18.0 / 26 | 40.0 / 42.0 / 46.0 | 44.0 | yes | yes (3.0 s) | yes (15 deg at 18 A) | 74,780 |
| m643 | 20.0 / 26 | 36.0 / 38.0 / 42.0 | 41.0 | yes | yes (3.0 s) | yes (15 deg at 20 A) | 74,780 |
| m636 | 25.5 / 26 | 30.4 / 32.4 / 35.4 | 33.8 | yes | yes (3.0 s) | yes (15 deg at 25 A) | 74,780 |
| m600n | 19.0 / 26 | 39.8 / 41.8 / 45.8 (charge estimate 0 % at 42.0 V) | no (no such check) | yes (4 steps for every battery; no warm rows) | yes (3.0 s) | no (no such stage) | 74,492 |
| m643n | 20.0 / 26 | 36.0 / 37.0 / 41.0 | 41.0 | yes | yes (3.0 s) | no (no such stage) | 76,752 (418 over the official 46.3 file) |
| m500 | 13.0 / 20 | 40.0 / 42.0 / 46.0 | 44.0 | yes | no (no window) | yes (15 deg at 10 A) | 75,476 (482 over the largest official image) |
| m543 | 15.0 / 20 | 36.0 / 38.0 / 42.0 | 41.0 | no (restructured, not supported yet) | yes (3.0 s) | no (no such stage) | 74,988 |
| m536 | 18.5 / 20 | 30.8 / 32.8 / 35.8 | 33.8 | yes | no (no window) | yes (15 deg at 17 A) | 74,896 |
| m500n | 13.0 / 20 | 39.8 / 41.8 / 45.8 (charge estimate 0 % at 40.0 V) | no (no such check) | yes (3 steps for every battery; no warm rows) | yes (3.0 s; each level keeps its max there) | no (no such stage) | 76,332 (430 over the official 36 V 55.2 file) |
| m536n | 18.5 / 20 | 29.8 / 31.8 / 34.8 (charge estimate 0 % at 32.0 V) | no (no such check) | yes (3 steps for every battery; no warm rows) | yes (3.0 s; each level keeps its max there) | no (no such stage) | 76,384 (482 over the official 36 V 55.2 file) |

Both "Size with unlock" columns leave out the limit blink, which adds 64 bytes (M500 43 V
then ends 58 bytes past the largest official image), and the throttle settings: a start
strength adds 48 bytes, keeping pedal assist on with the throttle 344 (M510 364, M510 03.6 384),
both together no more than that. The automatic threshold adds 144, a fixed one none. One M600
controller has taken a file of 75,312 bytes, 318 past the largest official image.

The app shows only the options the opened build has; a "no" above means the option
is not shown at all for that build. So M500 43 V has no charge-derate or
phase-advance controls, M500 48 V and 36 V have no start-window rows, M600 46.2.yy
has no switch-on, warm-rows or phase-advance controls (its charge derate has a fourth
step instead), M600 45.4 has no phase-advance controls, and M500 Rev. B has no switch-on,
warm-rows or phase-advance controls (its per-level rows have nine fields). Every other
option, stop assist sooner and the throttle settings included, is on all ten M500 and M600
builds. On the M510 the battery tab is not shown and the power tab only has stop
assist sooner.

On m600n the charge derate counts for every battery: above 40 % full power, 21-40 %
75 %, 11-20 % 37 %, 6-10 % 30 %, 1-5 % 20 %, 0 % none. A battery without Bafang data
gets its charge from the voltage, and stock that estimate reaches 0 % at 42.0 V, so
assist stops near 42 V although the riding cut is 39.8 V. **Low-voltage cut** moves the
estimate's 0 % to the riding cut you set; **Charge derate** sets the four steps or turns
the steps off (0 % still stops).

On m500n and m536n the charge derate also counts for every battery, with three steps:
above 15 % full power, 11-15 % 60 %, 6-10 % 50 %, 1-5 % 30 %, 0 % none. Their start
window (the first seconds after you start or resume pedalling) already holds each level
to its assist max, so the start-window cap can only make a start gentler there, and
ticking it doesn't copy the max row.

## Which files are accepted

The file itself picks the build: size, header and the 16-byte current-sense table.

| What you open | Result |
|---|---|
| An official stock file | accepted |
| A stock file whose identification label was edited (three 64-byte text strings), such as the owner's custom M600 48 V file | accepted; the label is kept in the output unless you set new label texts |
| Any other change outside the label | refused ("not stock") |
| A file that is already patched | refused: open the original instead |
| An M560 or M510 FC 3.0 file | only the official file (by sha256); any change, also to its label, is refused |
| Anything else (other versions, other new-bootloader images, newer M510 versions, display firmware) | refused, with the list of supported files |

Every patch also checks the original bytes at its own site first and refuses on any
mismatch. With no options the output is byte-for-byte the input.

## Windows app

Run `BafangPatcher.exe` (no install, no Python needed). You can also drop a firmware
file onto the exe.

1. **Open firmware...** and pick a stock file (or your label-edited copy). The status
   line says which build it is; the fields switch to that build's stock values, and
   options the build doesn't have are not shown (see [Supported firmware](#supported-firmware)).
2. Set options on the five tabs: **Key-code unlock**, **Battery**, **Power and
   assist**, **Throttle**, **Labels** (on the M510 only **Key-code unlock**, with the level
   speed % fix, **Power and assist** with only **Stop assist sooner**, **Throttle** and
   **Labels**; on the M560 and M510 FC 3.0 only **Key-code unlock**). A tab
   with a change shows `*`, and the line above the buttons lists every change Generate
   will write.
   - The unlock code is written with **+** (one level up) and **-** (one level down):
     4 to 16 presses, with at least one **-**.
   - Two tick boxes under the unlock, both ticked by default: **Show the active limit on
     the display** puts the limit that is on into the display's settings (Information >
     Speed Limit on most displays), and **Limit blink on change** makes the speed on the
     riding screen show the new limit for about 1.5 s after each lock or unlock (for example
     25.0 locked, 99.0 unlocked). The display may keep that number as the trip's top speed.
     The blink adds 64 bytes to the file (on the M560 and M510 FC 3.0 either choice adds
     128 bytes, both together too).
   - **Throttle** sets where the lever starts to work, how strong that start is, and whether
     pedal assist stays on while you use the throttle (see
     [Supported firmware](#supported-firmware)).
   - **Labels** sets the three texts BESST shows: software version, hardware version
     and model. Each row is off and shows the opened file's text; the caption shows
     the stock text. The firmware always sends each text at its stock length (20, 18
     and 22 characters; the model is 14 on M500 48/43 V, M500 Rev. B and the
     new-bootloader M600 files; the software version is 23 on M600 46.2.yy and 22 on
     M500 Rev. B), so a field takes up to that
     many plain ASCII characters and shorter text is padded with spaces. Nothing else
     in the firmware uses these texts.
   - Each field takes only what fits it: digits, with one decimal comma or dot where
     the value takes decimals, + and - in the unlock code, plain ASCII in the label
     texts. The per-level settings (throttle cap, assist gain, assist max, start-window
     cap) have one field per level, L1 to L5 (L1 to L9 on M500 Rev. B), each showing its stock value. A key that would go past the field's maximum, its decimals or a text's
     length does nothing. A ticked value below its minimum, or one that breaks a rule
     between fields (such as the at-rest cut below the riding cut), turns red.
   - **All stock** clears everything.
   - **Export settings...** saves your options to a settings file (`.json`): every
     option's on/off and the values of the options that are on, with the build they
     were made for. **Import settings...** loads such a file back over the opened
     build's stock values, so an option the file leaves out is off. A file saved for
     another build asks first; options that build doesn't have stay off (so do charge
     steps that count for other batteries there, and per-level rows with another number
     of levels), and values outside its limits turn red. A file the app can't read, or one with an option
     turned on but its values missing, changes nothing, and the app says why. Both
     buttons work once a firmware is open (the build sets the limits). A file saved
     before version 1.4.0 loads with the limit blink off, so it makes the same file as before;
     so does an M560 or M510 FC 3.0 file saved by 2.0.0, with both display choices off. A file
     saved before 2.2.0 loads with the throttle settings off.
   - **Classic look** switches the window to the plain system look, and **Pixel look**
     back. The opened file, the fields, the tab and the log stay as they are, and the
     choice is remembered (in `%APPDATA%\BafangPatcher\look.json`).
   - **Small screens.** The window doesn't open larger than the screen. If it is too high, the
     log gets shorter (and the pixel look's title too), and the file and the tabs scroll, with
     the scroll bar on the right or the mouse wheel. If it is too wide, they scroll sideways
     too. The line that lists the changes, the buttons and the log stay in sight.
   - **Music.** On Windows the pixel look plays a quiet synthwave loop. The small
     buttons at the right of the tab row mute it (speaker) and make it quieter (-) or
     louder (+), in five steps; it starts on step 2. The step only changes the music
     (it doesn't touch any Windows volume), and changing it starts the loop again. Mute
     and the step are remembered with the look. The classic look is silent.
3. **Generate...** asks where to save, then writes the file. Phase advance asks for an
   extra confirmation. So does a file that grows past the largest official image we have for
   that bootloader: with the unlock on M500 48 V, M600 45.4, M500 Rev. B, the
   M510 03.2, 02.1.0, 03.0 and 03.6 files and the M510 FC 3.0 file, and on M500 43 V with the
   limit blink or a start-window cap; on M500 Rev. B the start-window cap alone is enough.
   **Keep pedal assist on while you use the throttle** adds 344 to 384 bytes: with the
   unlock most M500, M600 and M510 FC 1.0 files then pass that size, without it some do. The
   automatic threshold adds 144 bytes and a start strength about 50, enough on some files. With
   the unlock or one of these three ticked, a note on its tab says so beforehand.
   Before anything else, Generate checks every ticked value
   against the engine's own limits: if any is refused, it lists them all, opens the tab
   of the first one and writes nothing. The engine checks everything again. The log
   shows the engine's output and the equivalent command line.

The exe is not signed, so SmartScreen may say "Windows protected your PC": click
"More info", then "Run anyway".

With Python 3 installed you can run the window directly: `python bafanggui.pyw`
(keep it next to `bafangpatch.py`).

## Command line

```
python3 bafangpatch.py STOCK.bin OUT.bin [options]
python3 bafangpatch.py -h             # explains every option
```

For example, the key-code unlock with your own code (+ or u is one level up, - or d one
level down, at least one down; write `--unlock-code=-+...` when it starts with -) and a 20 A battery
current limit:

```
python3 bafangpatch.py IN.bin OUT-patched.bin --unlock --unlock-code ++--++-- --current-amps 20
```

Options: `--unlock` (its settings `--unlock-code`, `--throttle-cap-kmh`, `--unlock-limit-kmh`,
`--unlock-gap-s`, `--no-unlock-display`, `--unlock-speed-flash` need it), `--level-speed-fix` (M510 only; always on with
`--unlock` there), `--charge-steps` (3 steps, 4 on m600n),
`--battery-derate warm|off` (warm not on m600n, m500n, m536n),
`--low-voltage-cut R,S,B`, `--switch-on-empty V`, `--current-amps`, `--speed-cap-kmh`,
`--throttle-level-pct`, `--pas-level-gain`, `--pas-level-max-pct` (five values, nine on
m500n and m536n),
`--start-window-max-pct M1,..,M5` and `--start-window-s S` (the ~3 s start window after
you start or resume pedalling: a cap per level, nine values on m500n and m536n, and its
length 0-5 s, 0 = none; M600 builds, M500 43 V and M500 Rev. B only), `--stop-assist-sooner`,
`--throttle-threshold-v V` (0 = automatic, or 0.01 to 3.0 V), `--throttle-start-pct S` (0 to 50 %) and
`--throttle-with-pedal` (every M500, M600 and M510 build), `--phase-advance-deg`,
`--phase-advance-amps`,
`--label-sw TEXT`, `--label-hw TEXT` and `--label-model TEXT` (the texts BESST shows: up
to the stock text's length, shorter is padded with spaces; write `--label-sw=TEXT` when
TEXT starts with -).
On the M510 every option except the unlock, `--level-speed-fix`, `--stop-assist-sooner`,
`--throttle-threshold-v`, `--throttle-start-pct`, `--throttle-with-pedal` and the
labels is refused. On the M560 and M510 FC 3.0 only `--unlock` with `--unlock-code`,
`--throttle-cap-kmh`, `--unlock-limit-kmh`, `--unlock-gap-s`, `--no-unlock-display` and
`--unlock-speed-flash` is taken; every other option is refused. There `--unlock` also adds the
display feedback unless `--no-unlock-display` is given (new in 2.1.0, not yet tried on a bike);
with `--no-unlock-display` and no `--unlock-speed-flash` the file is the same as from 2.0.0.
`--family m600|m500|m510|m560` limits the engine to one motor family (not used by the combined app).

## Building the Windows exe

On GitHub every push builds `BafangPatcher.exe`; download it from
the run's **Artifacts** (Actions tab). Locally on Windows:

```
pip install --require-hashes --only-binary=:all: -r .github/build-requirements.txt
pyinstaller --noconfirm BafangPatcher.spec
```

`BafangPatcher.spec` leaves out the Python modules, Windows runtime files and Tcl/Tk
data the app never uses, which keeps the exe at about 7.9 MB (13 MB without it).

The engine embeds the unlock blobs; the only data the exe needs is `pixel/` (the
pictures, fonts and music of the pixel look). `pixel/make_art.py` redraws the pictures
(needs Pillow and the Press Start 2P font for the title) and `pixel/make_music.py`
writes `pixel/music.pcmz` again (needs numpy; the music is packed without loss in 78 %
of a WAV's size); the app itself only loads the files.

## Rebuilding the unlock blob

See `unlock/README.md`. Needs clang and ld.lld
(`sh unlock/build.sh m600|m500|m500-43|m500-36|m600n|m643n|m500n|m536n|m510|m510-43|m510-36|m510e|m510e-43|m510e-36|m510n|m510n-43|m510n-36|gd560|gd510`);
the nineteen blobs rebuild byte-identical to the copies embedded in `bafangpatch.py`. So do the
blocks shared by several builds: `sh unlock/build.sh flash|throttle|auto|nfbcast`.

## Ground rules

- Every address comes from disassembling the official images ourselves. Hex/offset
  notes from elsewhere (including the "Information after Diffing" section of the
  official Bafang_M500_M600 repo's `Firmwares/Readme.md`) are untested and not used.
- Never flash without the stock file and a tested way back.
- Never commit firmware files to this repo; `firmware/` is ignored by git.

## License

Copyright (C) 2026 KyokushinPL

The code and documentation in this repository are free software under the
**GNU General Public License, version 3 (GPL-3.0)**. The full text is in
[`LICENSE`](LICENSE). In short: anyone may use, study, change and share it, but
whoever shares a changed version must publish its source under the same license.

- **Bafang firmware is not covered.** The stock firmware images belong to Bafang.
  They are not part of this repository (`firmware/` is ignored by git), and this
  license gives no rights to them or to the Bafang code inside a patched file.
  This project is not made by, affiliated with or endorsed by Bafang.
- **Fonts.** The pixel look uses VT323 (Copyright 2011, The VT323 Project Authors) and
  Jersey 10 (Copyright 2023, The Soft Type Project Authors), both under the SIL Open
  Font License 1.1, whose texts are next to them in `pixel/fonts/`. The title picture
  was drawn with Press Start 2P (Copyright 2012, The Press Start 2P Project Authors,
  SIL Open Font License 1.1). All pictures in `pixel/` and the music
  (`pixel/music.pcmz`, composed note by note in `pixel/make_music.py`) are original and
  under GPL-3.0 like the code.
- **No warranty.** Apart from the features named at the top, which were tried on bikes,
  nothing the tool writes has been tested on a real bike. The tool and every file it
  writes come with no warranty of any kind (GPL-3.0 sections 15 and 16). Wrong settings can
  damage the motor or the controller and can cause a crash. You use it at your own
  risk and are responsible for what you flash and how you ride.
