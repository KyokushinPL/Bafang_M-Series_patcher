#!/usr/bin/env python3
"""Bafang M500 / M600 / M510 / M560 firmware patcher

WHAT IT DOES
This tool changes settings in the firmware file of a Bafang M500, M600, M510 or
M560 motor controller. You open the original file, pick what to change and save
a new file. The original file is never changed. If you change nothing, the new
file is an exact copy of the original.

You put the new file on the bike yourself, for example with BESST. Always keep
the original file, so you can go back to it.

WHICH FILES WORK
Only these twenty-one original Bafang files, or a copy of one of the first
nineteen where only the names that BESST shows were changed:

  Motor   Battery   Version   File name
  M600    48 V      46.7      CRX10NC4818i132046.7-28-2230-20201121.bin
  M600    43 V      45.7      CRX10NC4320i132045.7-28-2230-20200115.bin
  M600    36 V      47.7      CRX10NC3625i132047.7-28-2230-20201121.bin
  M600    48 V      46.2.yy   (new bootloader, file names below)
  M600    43 V      45.4      (new bootloader)
  M500    48 V      15.8      CRX10NC4813i142015.8-28-2230-20210805.bin
  M500    43 V      43.9      CRX10NC4315i142043.9-20-1652-20220408.bin
  M500    36 V      17.7      CRX10NC3617i142017.7-28-2230-20200911.bin
  M500    48 V      71.2      (Rev. B, file names below)
  M500    36 V      55.2-B    (Rev. B)
  M510    48 V      03.2      (file names of the M510 files below)
  M510    43 V      02.1.0
  M510    36 V      16.1
  M510    48 V      03.0
  M510    43 V      05.0      (5 levels)
  M510    36 V      01.0      (5 levels)
  M510    48 V      03.6
  M510    43 V      04.3
  M510    36 V      19.4
  M560    48 V      F801 1.5  (newer controller, file names below)
  M510    48 V      F803 82.4 (FC 3.0, newer controller)

The 46.2.yy and 45.4 files are
  CRX10NC4818i132046_2_yy_28_2230_boot3_0_93_20220927190208_1.bin
  CRX10NC4320i132045.4-20230313.bin
They are for M600 controllers with the new bootloader (sold from about 2023).
Only use one on a controller that already runs a new-bootloader version (BESST
shows the version, for example 46.2 or 45.4). The other M600 files are for the
older controllers.

The M500 Rev. B files are
  CRX10NC4813i142071.2-B boot3.0.bin
  CRX10NC3618i142055.2-B_700W peak_720Wh Batt.bin
They are for the newer M500 controllers called Rev. B (BESST shows "FC 4.2" in
the hardware version). Only use one on a controller that already runs a Rev. B
version. The other M500 files are for the older controllers. The 36 V file is the
"B" version, made for the 720 Wh battery; the "A" (630 Wh) and "C" (900 Wh)
versions are not supported yet.
These motors have 9 assist levels: a display with 5 levels uses levels 2, 4, 6,
8 and 9, and one with 3 levels uses 3, 5 and 9.

The M510 files are
  CRX10NC4814i101003.2-28-2230-boot3.0-20220523131321.bin
  CRX10NC4316i101002.1.0-28-2230-boot3.0-20220721112544.bin
  CRX10NC3619i101016.1-28-2230-boot3.0-20220507172930.bin
  CRX10NC4814i101003.0-28-2230-boot3.0-20220628153910.bin
  CRX10NC4318i101005.0-28-2230-boot3.0-20220124140846.bin
  CRX10NC3619i101001.0-28-2230-boot3.0-20220120144405.bin
  CRX10NC4814i101003.6-28-2230-boot3.0-91-20221109142919.bin
  CRX10NC4316i101004.3-29-2265-boot3.0-91-20220713142030.bin
  CRX10NC3619i101019.4-28-2230-boot3.0-91-20220813173135.bin
They are for the M510 controllers called FC 1.0 (BESST shows "FC 1.0" or
"FC 1.1" in the hardware version). There are three kinds of these controllers,
and a file only goes on its own kind: 03.0, 05.0 and 01.0 are for the older
"Rev_E" controllers, 03.2, 02.1.0 and 16.1 are for "Rev_I" controllers, and
03.6, 04.3 and 19.4 (the names with "91") are for the newest ones. Put a file
only on a controller that already runs a version of the same kind. The tool
checks that you opened exactly one of these files.

The M560 and M510 FC 3.0 files are
  MMG5300C4825F801001.5_20Ah_20241129.bin   (M560 48 V, F801 1.5, 20 Ah battery)
  MMG522C4814F803082.4_202504141.bin         (M510 FC 3.0 48 V, F803 82.4)
They are for the newer motor controllers: the M560, and the M510 with the FC 3.0
controller. Only the original file works here, not a copy with changed names.
On these two the tool only adds the key-code unlock so far.

Any other file is refused: other versions (also the factory 46.2 that BESST Pro
can tune, other M510 versions such as 03.1 or 03.5, the M510 FC 2.x
controllers and other M560 or M510 FC 3.0 versions), display firmware, and
files where this tool already changed more than the names (open the original
file instead).

HOW TO USE THE APP
1. Click "Open firmware..." and pick your original file. The app shows which
   motor it is and fills every field with that file's own values.
2. Tick each setting you want to change and type the new value. Each field shows
   the allowed range. A value that is not allowed turns red.
3. Click "Generate..." and choose where to save the new file.

WHAT YOU CAN CHANGE
- Key-code unlock: a secret code on the display switches between the normal
  speed limit and your own higher limit (see HOW THE UNLOCK WORKS below).
- Battery: "Charge derate" (how much power you get as the battery gets empty),
  "Low-voltage cut" (the battery voltage where the assist stops) and "Switch-on"
  (the lowest battery voltage that still gives assist when you switch on).
- Power and assist: the battery current limit, a fixed speed limit, the throttle
  power for each level, the assist strength and the assist maximum for each
  level, the "start window" (the first seconds after you start pedalling: a
  power cap for each level and its length), "Stop assist sooner" and motor
  phase advance (risky: leave it off unless you know you need it).
- Stop assist sooner: when you ease off the pedals but keep turning the cranks,
  the assist fades out in half a second and stops after half a crank turn. On
  the original files this takes up to 2-3 seconds and 1-1.7 turns. The assist
  always stops at once when the cranks stop.
- Throttle: the threshold (where the lever starts to work), the start strength
  (how much the throttle gives right after that) and keeping pedal assist on
  while you use the throttle (see HOW THE THROTTLE SETTINGS WORK below).
- Labels: the software version, hardware version and model names that BESST
  shows. A new name can be as long as the original name, but not longer.

WHICH SETTINGS EACH MOTOR HAS
The columns are these files:
  1  M600 46.7, 45.7, 47.7
  2  M600 46.2.yy
  3  M600 45.4
  4  M500 15.8, 17.7
  5  M500 43.9
  6  M500 Rev. B 71.2, 55.2-B
  7  M510 03.2, 02.1.0, 16.1, 03.0, 04.3
  8  M510 03.6, 19.4, 05.0, 01.0
  9  M560 F801 1.5 and M510 FC 3.0 F803 82.4

                                   1    2    3    4    5    6    7    8    9
  Key-code unlock                 yes  yes  yes  yes  yes  yes  yes  yes  yes
  Show the active limit           yes  yes  yes  yes  yes  yes  yes  yes  yes
  Limit blink on change           yes  yes  yes  yes  yes  yes  yes  yes  yes
  Fixed speed limit               yes  yes  yes  yes  yes  yes   -    -    -
  Battery current limit           yes  yes  yes  yes  yes  yes   -    -    -
  Throttle cap per level          yes  yes  yes  yes  yes  yes   -    -    -
  Pedal-assist gain per level     yes  yes  yes  yes  yes  yes   -    -    -
  Pedal-assist max per level      yes  yes  yes  yes  yes  yes   -    -    -
  Start-window cap and length     yes  yes  yes   -   yes  yes   -    -    -
  Stop assist sooner              yes  yes  yes  yes  yes  yes  yes  yes   -
  Throttle threshold              yes  yes  yes  yes  yes  yes  yes  yes   -
  Throttle start strength         yes  yes  yes  yes  yes  yes  yes  yes   -
  Pedal assist with the throttle  yes  yes  yes  yes  yes  yes  yes  yes   -
  Motor phase advance             yes   -    -   yes   -    -    -    -    -
  Low-voltage cut                 yes  yes  yes  yes  yes  yes   -    -    -
  Switch-on check                 yes   -   yes  yes  yes   -    -    -    -
  Charge derate                   yes  yes  yes  yes   -   yes   -    -    -
  Level speed % fix                -    -    -    -    -    -   yes   -    -
  Labels                          yes  yes  yes  yes  yes  yes  yes  yes   -

Some settings are not there on every motor. On the M500 43 V the charge derate
cannot be changed (the tool does not support it yet), and there is no phase
advance. The M500 48 V and 36 V have no start window (no start-window cap and no
start-window length). The M600 46.2.yy has no phase advance and no switch-on
check, and its charge derate works differently: four steps that count for every
battery, and no "warm rows" choice. The M600 45.4 has no phase advance. The M500
Rev. B has no phase advance and no switch-on check, its charge derate has three
steps that count for every battery and no "warm rows" choice, and its settings
for each level take nine values. Its start window already keeps each level's
assist maximum, so the start-window cap can only make a start gentler there.
The app does not show a setting it cannot change on the opened motor.

On the M510, BESST and the official app already set most things: the power and
speed of each level, the start, the acceleration and the speed limit. So for the
M510 this tool changes only the key-code unlock, the level speed % fix, "Stop
assist sooner", the throttle settings and the names. The battery tab is not
shown, and the power tab only has "Stop assist sooner".
- Level speed % fix: in the original M510 files, a level whose speed % (set in
  BESST) is below 100 stops helping altogether. With the fix, that level helps
  up to that % of the speed limit, the same way as Bafang's own fix. The unlock
  always includes this fix. Bafang already fixed this in 03.6 and 19.4, and
  the 05.0 and 01.0 files (5 assist levels) have no level speed %, so there
  the fix is not offered.

On the M560 and the M510 FC 3.0 this tool only adds the key-code unlock so
far. The app shows only the unlock tab there. The new M510 FC 3.0 file is a
little bigger than the original, so the app asks before it saves it.

HOW THE UNLOCK WORKS
- Locked: the bike is locked every time you switch it on. The assist stops at
  the normal speed limit, and the throttle only works at walking speed (up to
  4 km/h, or the value you set).
- Unlocked: type the secret code with the + and - buttons on the display, with
  short pauses. The code has 4 to 16 presses and at least one -. The assist now
  goes up to your unlocked speed limit (99 km/h, or the value you set), and the
  throttle works up to that limit too.
- To lock again, type the code again or switch the bike off.
- If "Show the active limit on the display" is ticked, the display's settings
  show which limit is on (Information > Speed Limit on most displays).
- If "Limit blink on change" is ticked, the speed on the riding screen shows
  the new limit for about 1.5 seconds each time you lock or unlock (for example
  25.0 when locked, 99.0 when unlocked). The display may keep that number as
  the top speed of the trip.
- On the M510 the normal limit is the speed limit set in BESST or the official
  app. The speed % of each level still counts, locked or unlocked: a level at
  50 % helps up to half of the limit that is on. A level set above 100 % goes
  past the limit until you switch off, so keep every level at 100 % or less if
  the bike must stay within the law when locked.
- On the M560 and M510 FC 3.0 the normal limit is the speed limit set in
  BESST, and the settings of each level still count, locked or unlocked. The
  display's Speed Limit page can take up to 4 seconds to show the change.

HOW THE THROTTLE SETTINGS WORK
The lever sets how fast the motor tries to turn the cranks. While you ride, the
cranks already turn, so the first part of the lever does nothing you can feel.
- Throttle threshold: the voltage from the lever where the throttle starts. The
  original files use 1.1 to 1.3 V. Full throttle always comes at 3.8 V.
  0 = automatic: the bike measures the released lever and starts just above it,
  at 0.85 V or more and never above the original threshold. Leave the lever alone
  for two seconds after you switch on; until then the original threshold counts.
  A very light press, below the original threshold, slowly fades out if you hold
  it (0.1 V in a minute and a half). The lever has to come back fully when you let
  it go. If it sticks a little, or its plug has a bad contact when you switch on,
  the motor may push, or pedal assist may stop, without you touching the lever.
  Below the original threshold that fades out too, above it it does not. A lever
  that gives less than 0.8 V when released needs a fixed value.
  0.01 to 3.0 = fixed, in volts. Keep it at least 0.1 V above what your released
  lever gives (most give 0.8 to 0.9 V). If it is too low, the display shows
  error 05 and the bike gives no help at all, not even when you pedal, until you
  flash another file. Or the motor may push, or pedal assist may stop, without
  you touching the lever.
- Throttle start strength: how much the throttle gives right after the
  threshold, from 0 (original) to 50 %. A higher value makes the throttle pull
  earlier while you ride. It also makes the bike jump more from a standstill, so
  go up in small steps. It hardly changes how far you press before a standing
  wheel starts to turn.
- Keep pedal assist on while you use the throttle: in the original files the
  lever switches pedal assist off as soon as it passes the threshold, so a light
  press can leave you with less help. With this setting the motor gives the
  stronger of the two. On the M500 and M600 the display's boost then also works
  while you pedal with the throttle pressed. On the M510 the throttle still
  switches boost off (except while locked).
With the key-code unlock the throttle still only works at walking speed while
the bike is locked. The automatic threshold and the other two settings make the
file bigger. The app asks before it saves a file bigger than the biggest
original one.

BE CAREFUL
Tested on bikes: on an M600 controller with version 46.7 the throttle, removing
the speed limit and the key-code unlock work, and the key-code unlock works on
the M560 and the M510 FC 3.0. The settings on the Throttle tab have only had
short tries on one bike; riding with them has not been reported yet. There a
threshold of 0 or 0.9 V felt about the same as 1.0 V, and 0.8 V gave error 05.
Change one thing at a time. Wrong settings can damage the motor or the controller
and can cause a crash. You use this tool at your own risk. Follow your local law.

COMMAND LINE
  python3 bafangpatch.py ORIGINAL.bin NEW.bin [options]
Run it with -h to see every option.
"""

# Developer notes (not shown in the Help):
# - Image format: file[0:3] = hardware id (0x89 M600, 0x88 M500), factory 0x45,
#   software type 0x82; the bootloader answers the update announce with these, so
#   they must not change. file[4:16] = 0 on this (pre boot3.0) format; no checksum is
#   stored in the image or sent over CAN. Flash address = file offset + 0x4FE0.
# - Boot3.0 format (M600 46.2.yy and 45.4, header 0x93 0x69 0x82 0x00 0x40; M500 Rev. B
#   0x92 0x69 0x82 0x00 0x40): same flash map, plus a
#   CRC16-XMODEM over file[0x20:] stored big-endian at file[0x10:0x12] and no length field.
#   The output's CRC is always rewritten (no options: the same CRC, so the same bytes); the
#   label-only check ignores those two bytes as well as the label.
# - The input file picks the build by its size, header and current-sense table. Every
#   byte outside the identification label (software id, hardware id, hardware id +
#   rating; 3 x 64 bytes at LABEL) must equal stock, and every patch checks the
#   original bytes at its site first.
# - Label texts: BESST reads them over CAN as software version (0x6001), hardware
#   version (0x6000) and model (0x6002); nothing else in the firmware uses them. Each
#   reply has a fixed length set in the code, equal to the stock text's length (20 /
#   18 / 22 characters; the model is 14 on M500 48 and 43 V), and its last frame copies
#   "text length - 16" bytes, so a text of another length could crash the reply. A new
#   text is therefore plain ASCII up to that length, padded with spaces. The serial
#   number and customer number are not in the file. M600 46.2.yy, 45.4 and M500 Rev. B send
#   their software version with the text's own length (strlen); we still pad to the stock length.
import argparse
import binascii
import os
import re
import struct
import sys
import hashlib

FLASH_BASE = 0x4FE0
NOP = bytes.fromhex("00bf")
FB18 = "0a2243895343e372438902fb03f212122273"

# Same in every build (stock bytes are checked before patching).
VOLT_SCALE = 9842                                       # counts * 9842/4096 = 0.01 V
DERATE_WARM_ORIG = (bytes.fromhex("15db"), bytes.fromhex("13db"), bytes.fromhex("12db"))
DERATE_SKIP_ORIG = bytes.fromhex("a87d")                # ldrb r0,[r5,#0x16]
DERATE_SKIP_NEW = bytes.fromhex("37e2")                 # b to the SOC = 0 check
SPEED_GETTER_ORIG = bytes.fromhex("b0f84a007047")       # ldrh.w r0,[r0,#0x4a]; bx lr
PAS_GAIN_ORIG = bytes([7, 9, 11, 13, 15])
PA_MOVS_ORIG = bytes.fromhex("0f20")                    # movs r0,#0xf
PA_RSBS_ORIG = bytes.fromhex("d0f10f00")                # rsbs.w r0,r0,#0xf
UNLOCK_MAGIC = b"ULK3"
# Speed-readout flash (--unlock-speed-flash), built from unlock/flash.S (sh build.sh flash): one
# position-independent block for every build, appended after the unlock blob (4-byte aligned).
# Entry at +0; the last three words are filled per build: VARS, CFG (= UNLOCK_BASE), speed getter
# (Thumb bit set). It replaces the "bl <speed getter>" in the 0x3201 broadcast (HOOK_SPD_FB).
FLASH_CODE = bytes.fromhex(
    "10b504460d4988470a4a13785179b3ebd11f01d0d901053111f07f0f08d00139517113b10448008910bd"
    "b4f84a0010bd517110bd000000000000000000000000")
FLASH_POOL = len(FLASH_CODE) - 12
FLASH_FRAMES = 5                  # broadcasts carrying the new limit (every 280 ms: about 1.5 s)
# New family: display feedback and the limit blink, built from unlock/nf_bcast.S (sh build.sh
# nfbcast): one position-independent block for both builds, appended after the unlock blob when
# either is on. Entry at +0; the last five words are filled per build: VARS, CFG (= UNLOCK_BASE),
# the speed-limit struct (NF_LIMITS), the stock frame builder (Thumb bit set), the flags
# (NF_FEEDBACK | NF_BLINK). It replaces the "bl <frame builder>" in the broadcaster (NF_BCAST).
NF_BCAST_CODE = bytes.fromhex(
    "70b504461c49884778b3d4f825104a88b2f53e7f29d1154c2378184d0a8843f20326b24216d0023eb2421ed115f0"
    "020f1bd06679b3ebd61f01d0de01063616f07f0f05d0013e667143b90a4ad28c09e066710ae015f0010f07d033b1"
    "044a12890a2672434a71120a8a7170bd0000000000000000000000000000000000000000")
NF_BCAST_POOL = len(NF_BCAST_CODE) - 20
NF_FEEDBACK, NF_BLINK = 1, 2
NF_BCAST_FRAMES = 6               # 0x3201 broadcasts carrying the new limit (every 247 ms: about 1.5 s)
# Throttle options (--throttle-start-pct, --throttle-with-pedal), built from unlock/throttle.S (sh
# build.sh throttle): one position-independent block for every old-family build, appended after the
# unlock's blocks (4-byte aligned) and cut where the build or the options need no more (LEVER_SYMS
# END_START, END_PEDAL, END_M510). Entries replace calls in the ride function (HOOK_THR_ACTIVE,
# HOOK_THR_TAPER, HOOK_PED_TAPER; M510 also HOOK_BOOST, and 03.6 HOOK_THR_SLEW and HOOK_THR_START outside
# it); the words at POOL to POOL4 are filled per build (apply_lever). State: RAM bytes VARS + 8 to
# VARS + 19, not used by the unlock.
LEVER_CODE = bytes.fromhex(
    "5448523110b50849884708494ff480729042b8bf02464a43c1f580514143090b01eb122010bd00bf0000000000000000"
    "434600e04b4638b51d46fff7e3ff3d4cb0b120806560296c098c090742bf4ff4805161802172394a0ab1127832b9686a"
    "3549884700280cbf20880020608138bd2060a06038bdf8b5314b98472d4c217a41b12788334a1268d2f89c200026ba42"
    "23dc26724ce0f8b505462a4b98470646244c278807b9f8bd4ff48051264b2bb160684069984725494143090b01222846"
    "1f4b9847224b13b1014628469847b042b8bf3046227a01212172390b28d1618863681b699d6a3ab95a6922eae272aa42"
    "bcbf5143b1fbf5f15b69164a1268d2f88c20ba1a12f5806facbf7a43120222f388222033ab42b8bf02eae2728918b142"
    "b8bf31462029b8bf20218142b8bf08466080f8bd00000000000000000000000000000000000000000000000000000000"
    "00000000000000005ff82810098809b90149084700207047000000005ff83c10498909b1014908470020704700000000")
LEVER_SYMS = {"lever_start": 0x04, "POOL": 0x28, "END_START": 0x30, "lever_active_r8": 0x30, "lever_active_r9": 0x34,
              "lever_throttle": 0x76, "lever_pedal": 0x96, "POOL2": 0x134, "END_PEDAL": 0x158, "lever_boost": 0x158,
              "POOL3": 0x168, "END_M510": 0x16C, "lever_alone": 0x16C, "POOL4": 0x17C}
LEVER_MAGIC = LEVER_CODE[:4]      # "THR1"
LEVER_START_MAX = 50.0            # --throttle-start-pct, % of full
# The lever's voltage table (LEVER_TABLE, nine words in ADC counts: 0, low fault, high fault, start,
# full, full - start, filter, 55, -55) is the same on every old-family build but for the start.
# Volts on the throttle wire = counts / LEVER_PER_V (5 V reference, 0.681 divider: every stock value
# is a round 0.1 V, truncated).
LEVER_PER_V = 4096 * 0.681 / 5
LEVER_LOW, LEVER_HIGH, LEVER_FULL = 223, 2566, 2119       # 0.4 V, 4.6 V (faults), 3.8 V
LEVER_V_MIN, LEVER_V_MAX, LEVER_V_LEAST = 0, 3.0, 0.01    # --throttle-threshold-v: 0 = automatic, or 0.01 V and up
LEVER_V_NOTE = 1.0                                        # below this a released lever may be above it: say what happens
# The automatic threshold (--throttle-threshold-v 0), built from unlock/lever_auto.S (sh build.sh auto):
# one position-independent block for every old-family build, appended after the throttle block (4-byte
# aligned). Entry at +4; it replaces the only call of the lever function (HOOK_LEVER, every 10 ms) and
# goes on to that function. The last three words are filled per build: LEVER_AUTO_RAM, LEVER_TABLE, the
# lever function (Thumb bit set). LEVER_AUTO_RAM: 48 bytes that the firmware doesn't use, in the half of
# the RAM (0x1FFFC000-0x1FFFFFFF) of which every build only takes the first 1.3 KB; the block writes them
# before it reads them.
LEVER_AUTO_CODE = bytes.fromhex(
    "544852417fb51f4c1f4d816aa14209d0846220216a5862500439fbd54ff4ed72e26226e0016a626891421ddbee68b142"
    "1fdad4e9092301321ed49942c8bf0b46642a19db1c33e16a8b42b8bf0b46e268b24201d1b34207da9342c8bf531cb1f5"
    "ed7f02d1e36200e0eb68e3602169c91a61616ff031020023c4e90923bde87f40dff808f0000000000000000000000000")
LEVER_AUTO_POOL = len(LEVER_AUTO_CODE) - 12
LEVER_AUTO_V = (0.05, 0.85)       # what the block's MARGIN and LOWEST are, in volts
LARGEST_OFFICIAL = 74994          # largest official image of this format (M500 15.8)
# New-bootloader M600 (boot 93) and M500 Rev. B (boot 92): the largest official file we know for
# each bootloader: 46.3 of 2022-10-26 (CRX10NC4818i132046.3-28-2230-boot3.0-93-20221026184223.bin,
# sha256 ad16fdc8..., forum pack; the 74,646-byte "46.3" customs are third-party) and the 36 V
# 55.2 Rev. B files.
SIZE_REF_B93, SIZE_WHAT_B93 = 76334, "the largest official new-bootloader M600 file we know (46.3)"
SIZE_REF_B92, SIZE_WHAT_B92 = 75902, "the largest official M500 Rev. B file we know (36 V 55.2)"
CRC_AT = 0x10                     # boot3.0: CRC16-XMODEM of file[0x20:], big-endian
LABEL_LEN = 0xC0                  # identification label: three 64-byte zero-padded strings
LABEL_FIELD = 0x40                # each of the three texts sits in its own 64-byte field
# The label texts in image order: option, words, and the BESST read (CAN 0x60xx) that sends it.
LABEL_TEXTS = (("--label-sw", "software version", 0x6001),
               ("--label-hw", "hardware version", 0x6000),
               ("--label-model", "model", 0x6002))

# Per-level stock immediates (the same in every 5-level M500 / M600 build; Rev. B: *_REVB).
THR_TEMPL = ("40f26660", "40f6cc00", "40f63330", "40f69950", "4ff48050")      # 40/55/70/85/100%
PAS_MAX_TEMPL = ("40f29954", "40f6cc04", "40f62844", "40f61464", "4ff48054")  # 35/55/76/88/100%
# The outer assist function (the caller of the PAS curve) keeps its own copies of the same
# per-level max: the value it jumps to once the effort estimate reaches 150, and the cap it
# applies every cycle in normal riding. All are movw r0 except L5, which uses mov.w #0x1000;
# the L5 cap is a cmp.w/mov.w pair that is rewritten as the L1-L4 pattern when L5 < 100 %.
PAS_EFF_TEMPL = ("40f29950", "40f6cc00", "40f62840", "40f61460", "4ff48050")
PAS_CAP_TEMPL = PAS_EFF_TEMPL[:4]
PAS_L5_CAP_ORIG = bytes.fromhex("b068b0f5805f02db4ff48050b060")  # ldr r0,[r6,#8]; cmp.w r0,#0x1000; blt; mov.w r0,#0x1000; str
PAS_L5_CAP_TAIL = bytes.fromhex("b168814200dbb06000bf")           # ldr r1,[r6,#8]; cmp r1,r0; blt +2; str r0,[r6,#8]; nop
# Start window: for its first 300 calls (~3 s at 10 ms) after pedalling starts or resumes, the
# outer assist function (state 1) uses the PAS curve alone and caps it only at 4096, with the
# same 14 bytes as the L5 cap (PAS_L5_CAP_ORIG) at START_CAP. M500 48 V and 36 V go straight to
# normal riding and have no start window. --start-window-max-pct replaces those 14 bytes with a
# call to this routine, appended to the image after a "SWC1" marker, and a per-level table
# (levels 0-5, 0-9 on a 9-level build; level 0 and above the top level keep the stock 4096).
# M500 Rev. B caps each level in its window as in normal riding, then at 4096 (START_CAP), so
# there the table only lowers the window further. Registers as at the site: r4 = assist state
# (level byte at +0), r6 = output block (curve value at +8).
# --start-window-s sets the window's length: the call count in the compare at START_WIN (the
# window's last call already hands over to normal riding, so N calls = N x 10 ms). 0 s changes
# the idle state's "movs r0,#1" at START_IDLE to "movs r0,#2": pedalling then goes straight to
# normal riding, byte for byte what the M500 48 V idle code does.
START_MAGIC = b"SWC1"
START_CAP_CODE = bytes.fromhex(
    "2178"          # ldrb   r1, [r4]                 assist level
    "0529"          # cmp    r1, #5                   (#9 on a 9-level build: see start_cap_code)
    "03d8"          # bhi    full                     level 6+ (walk): stock cap
    "05a2"          # adr    r2, table
    "32f81110"      # ldrh.w r1, [r2, r1, lsl #1]
    "01e0"          # b      cap
    "4ff48051"      # full:  mov.w r1, #0x1000
    "b068"          # cap:   ldr r0, [r6, #8]
    "8842"          # cmp    r0, r1
    "00dd"          # ble    done
    "b160"          # str    r1, [r6, #8]
    "7047")         # done:  bx lr                    (table: levels + 1 x u16 follows)


def start_cap_code(levels):
    """The start-window cap routine for a build with `levels` assist levels (5 or 9)."""
    return START_CAP_CODE[:2] + bytes([levels, 0x29]) + START_CAP_CODE[4:]


def start_block_len(levels=5):
    return len(START_MAGIC) + len(START_CAP_CODE) + 2 * (levels + 1)

START_WIN_ORIG = bytes.fromhex("b0f5967f")        # cmp.w r0, #0x12c: 300 calls = 3.0 s
START_IDLE_ORIG = bytes.fromhex("012084f86c00")   # movs r0, #1; strb.w r0, [r4, #0x6c]: idle -> window
START_WIN_STOCK_S, START_WIN_MAX_S = 3.0, 5.0
# Charge-step row (10 Ah class, 0-9 C): (relative addr, stock bytes, kind). Shifted per build.
CHG_TEMPL = ((0x15398, "1538", "subs"), (0x1539A, "0a28", "cmp"), (0x1539E, "40f6d730", "movw"),
             (0x153AC, "0b38", "subs"), (0x153AE, "0a28", "cmp"), (0x153B2, "40f2eb50", "movw"),
             (0x153C0, "0b28", "cmp"), (0x153CA, "40f2cc40", "movw"))
DERATE_WARM_TEMPL = (0x15232, 0x15362, 0x15480)
DERATE_SKIP_TEMPL = 0x15218
CHG_STOCK_3 = "30:74,20:37,10:30"
# M600 46.2.yy rewrote the charge derate (0x1526A): one table for every battery, by charge only
# (no temperature or capacity rows). Four steps (charge 21-40 %: 75 %, 11-20: 37 %, 6-10: 30 %,
# 1-5: 20 %), then 0 % gives no power. The first cap is a cmp.w/mov.w #0xC00 pair (10 bytes),
# rewritten as the movw/cmp/blt/movs pattern of the other three; step 3's "subs r0,r0,#6" (3-bit
# immediate) becomes "subs r0,#n" (8-bit). "off" jumps from the start to the 0 % check.
CHG_SITES_M600N = ((0x1528C, "1538", "subs"), (0x1528E, "1428", "cmp"), (0x15292, "b4f5406f1edb4ff44064", "cap"),
                   (0x152A0, "0b38", "subs"), (0x152A2, "0a28", "cmp"), (0x152A6, "40f2eb50", "movw"),
                   (0x152B4, "801f", "subs3"), (0x152B6, "0528", "cmp"), (0x152BA, "40f2cc40", "movw"),
                   (0x152C8, "0628", "cmp"), (0x152CC, "40f23330", "movw"))
CHG_STOCK_4 = "40:75,20:37,10:30,5:20"
CAP0_ORIG_M600N = bytes.fromhex("b4f5406f1edb4ff44064")  # cmp.w r4,#0xC00; blt; mov.w r4,#0xC00
CAP_TAIL_M600N = bytes.fromhex("84421ddb0400")          # cmp r4,r0; blt 0x152D6; movs r4,r0
# M500 Rev. B (boot 92) has the 46.2.yy kind of charge derate with three steps (charge 11-15 %:
# 60 %, 6-10: 50 %, 1-5: 30 %): step 2 keeps the 3-bit subs and its cap is the cmp.w/mov.w pair
# (#0x800). Sites relative to the "off" jump (the derate's first ldrb), same on both builds.
CHG_SITES_REVB = ((2, "0b38", "subs"), (4, "0528", "cmp"), (8, "40f69910", "movw"),
                  (0x16, "801f", "subs3"), (0x18, "0528", "cmp"), (0x1C, "b4f5006f0adb4ff40064", "cap"),
                  (0x2A, "0628", "cmp"), (0x2E, "40f2cc40", "movw"))
CHG_STOCK_REVB = "15:60,10:50,5:30"
CHG_CAP_REVB = (bytes.fromhex("b4f5006f0adb4ff40064"), bytes.fromhex("844209db0400"), 0x800)

# M500 Rev. B (boot 92): nine assist levels (the 9-level display's 1-9; a 5-level display uses
# levels 2, 4, 6, 8 and 9, a 3-level one 3, 5 and 9; walk is level 10). The throttle caps are the
# 5-level switch with nine cases (level 6 a mov.w). The PAS curve is the 5-level curve with the
# rows of levels 1-4 used twice: levels 1-2, 3-4, 5-6 and 7-8 share a gain byte and the torque
# points, each level has its own full-load value. --pas-level-gain therefore rewrites each level's
# "ldrb.w r1,[r6,#0x114+]" (the gain load) as "mov.w r1,#gain". The outer function has no effort
# boost and no low-cadence blend: it caps each level (movw r0 / cmp / blt / str, 14 bytes apart;
# level 9 the cmp.w/mov.w pair of PAS_L5_CAP_ORIG), once in normal riding and once more in the
# start window (state 1), whose last cap (4096) is START_CAP.
THR_TEMPL_REVB = ("40f2cc40", "40f26660", "40f23370", "40f6cc00", "40f66620",
                  "4ff44060", "40f6cc40", "40f66660", "4ff48050")                # 30/40/45/55/65/75/80/90/100 %
PAS_MAX_TEMPL_REVB48 = ("4ff48064", "40f2cc44", "40f26664", "40f23374", "40f69914",
                        "40f63334", "40f6cc44", "40f66664", "4ff48054")          # 25/30/40/45/60/70/80/90/100 %
PAS_MAX_TEMPL_REVB36 = ("4ff48064", "40f2cc44", "40f26664", "40f23374", "40f66624",
                        "4ff44064", "40f6cc44", "40f66664", "4ff48054")          # 25/30/40/45/65/75/80/90/100 %
PAS_CAP_TEMPL_REVB = ("40f23330", "40f2a340", "40f29950", "40f20a70",
                      "40f69910", "40f6ae30", "40f6cc40", "40f61460")            # 20/29/35/44/60/73/80/88 %
GAIN_TEMPL_REVB = tuple("96f8%02x11" % (0x14 + i // 2) for i in range(9))       # ldrb.w r1,[r6,#0x114 + pair]


def mov_w_r1(imm8):
    """mov.w r1, #imm8 (4 bytes, flags kept): replaces a gain load with the gain itself."""
    return bytes([0x4F, 0xF0, imm8, 0x01])

# Voltage classes: (ride_lo, ride_hi, rest_hi, back_hi, son_lo, son_hi), stock riding V.
V48 = ((36.0, 42.0, 45.0, 50.0, 36.0, 50.0), 40.0)
V43 = ((33.0, 38.5, 41.5, 46.0, 33.0, 46.0), 36.0)
V36 = ((27.5, 32.0, 34.6, 38.5, 27.5, 38.5), 30.4)

# BESST reply for each label text, in label order (software, hardware, model): the
# movs r0,#N that sets the reply's fixed length, and N (= the stock text's length).
LABEL_SEND_M600 = ((0x760A, 20), (0x7792, 18), (0x790C, 22))     # also M500 36 V
LABEL_SEND_M500 = ((0x767E, 20), (0x7814, 18), (0x7992, 14))     # M500 48 V and 43 V
# M600 46.2.yy: the software reply sends strlen(text), so it has no length site (None); the
# text is still padded to the stock 23 characters. The model reply is the M500 kind (14).
LABEL_SEND_M600N = ((None, 23), (0x77E8, 18), (0x7966, 14))
# M600 43 V 45.4 (boot 93) and M500 Rev. B (boot 92) send strlen(text) for the software name too.
LABEL_SEND_M643N = ((None, 20), (0x795E, 18), (0x7ADC, 14))
LABEL_SEND_M500N = ((None, 22), (0x79E8, 18), (0x7B66, 14))
LABEL_SEND_M536N = ((None, 22), (0x79EC, 18), (0x7B6A, 14))

# M510 (FC 1.0): the software reply sends strlen(text) (no length site); hardware 18, model 14.
LABEL_SEND_M510 = ((0xB79A, 18), (0xB932, 14))

# M510 (FC 1.0) level speed %: the speed taper scales the speed limit by the level's speed %
# (BESST), but divides first, limit * (pct / 100), so any value below 100 gives 0 and that level
# stops helping (from a standstill). The fix replaces the taper's level switch (32 bytes at
# taper + 0x38, the same on the three builds with the fault) with one lookup that multiplies
# first, limit * pct / 100, as Bafang's own code in 03.6 and 19.4 does, above 100 % too (owner,
# 2026-12-18: "keep it the same as bafang do"; stock 03.2: 100-199 % count as 100 %, 200-255 %
# as 200 %; every build resets values above 100 to 100 at power-up):
#   subs r1,r0,#1; cmp r1,#8; bhi end; add r1,sb; ldrb.w r0,[r1,#0x70]; smulbb r8,r8,r0;
#   movs r1,#100; sdiv r8,r8,r1; b end; nop x4
# The nine old per-level blocks after it are no longer reached. Levels 0 and walk stay unscaled.
SPD_PCT_ORIG = bytes.fromhex("01280dd053d303281ad011d3052827d01ed3072834d02bd3092841d038d346e0")
SPD_PCT_NEW = bytes.fromhex("411e082953d8494491f8700018fb00f8642198fbf1f84ae000bf00bf00bf00bf")

# ---- embedded unlock blobs (unlock/build.sh: one per target, see there) ----
UNLOCK_BLOB_M600 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2990c604710b5"
    "4af631318847040009d0d9f8080049f65311884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a4370470000242500201c720100"
    "80b501f00f01032911d0092908d005291cd147f2ec334ff0060cc0f201030ce0"
    "47f2f2334ff00a0cc0f2010305e047f2e8334ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22550c2f20000437899420bd147f21c22"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f21c2cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22452c2f20002b0f84a001178002947f21c21c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22454c2f200042378b3fa83f35b09237145f2a113c0f20103984700212171"
    "10bd42f22451c2f20001097809b101207047014647f21c20c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M600 = {'CFG': 94748, 'hook_level': 94760, 'thr_active': 94778, 'fb_limit': 94814,
                    'seq_feed': 94844, 'speed_limit_get': 95078, 'thr_taper': 95130,
                    'thr_allowed': 95166, 'lv3': 95208, 'lv5': 95212, 'lv9': 95218}
UNLOCK_BLOB_M500 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2431c604710b5"
    "4af699618847040009d0d9f8080049f65321884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a437047000024250020d4740100"
    "80b501f00f01032911d0092908d005291cd147f2a4634ff0060cc0f201030ce0"
    "47f2aa634ff00a0cc0f2010305e047f2a0634ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22550c2f20000437899420bd147f2d442"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f2d44cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22452c2f20002b0f84a001178002947f2d441c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22454c2f200042378b3fa83f35b09237145f25943c0f20103984700212171"
    "10bd42f22451c2f20001097809b101207047014647f2d440c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M500 = {'CFG': 95444, 'hook_level': 95456, 'thr_active': 95474, 'fb_limit': 95510,
                    'seq_feed': 95540, 'speed_limit_get': 95774, 'thr_taper': 95826,
                    'thr_allowed': 95862, 'lv3': 95904, 'lv5': 95908, 'lv9': 95914}
UNLOCK_BLOB_M500_36 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2990c604710b5"
    "4af631318847040009d0d9f8080049f65311884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700001025002090720100"
    "80b501f00f01032911d0092908d005291cd147f260434ff0060cc0f201030ce0"
    "47f266434ff00a0cc0f2010305e047f25c434ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f21150c2f20000437899420bd147f29022"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f2902cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f21052c2f20002b0f84a001178002947f29021c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f21054c2f200042378b3fa83f35b09237145f2c123c0f20103984700212171"
    "10bd42f21051c2f20001097809b101207047014647f29020c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M500_36 = {'CFG': 94864, 'hook_level': 94876, 'thr_active': 94894, 'fb_limit': 94930,
                       'seq_feed': 94960, 'speed_limit_get': 95194, 'thr_taper': 95246,
                       'thr_allowed': 95282, 'lv3': 95324, 'lv5': 95328, 'lv9': 95334}
UNLOCK_BLOB_M500_43 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2431c604710b5"
    "4af651618847040009d0d9f8080049f65321884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a437047000024250020ec720100"
    "80b501f00f01032911d0092908d005291cd147f2bc434ff0060cc0f201030ce0"
    "47f2c2434ff00a0cc0f2010305e047f2b8434ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22550c2f20000437899420bd147f2ec22"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f2ec2cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22452c2f20002b0f84a001178002947f2ec21c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22454c2f200042378b3fa83f35b09237145f28133c0f20103984700212171"
    "10bd42f22451c2f20001097809b101207047014647f2ec20c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M500_43 = {'CFG': 94956, 'hook_level': 94968, 'thr_active': 94986, 'fb_limit': 95022,
                       'seq_feed': 95052, 'speed_limit_get': 95286, 'thr_taper': 95338,
                       'thr_allowed': 95374, 'lv3': 95416, 'lv5': 95420, 'lv9': 95426}
UNLOCK_BLOB_M600N = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2171c604710b5"
    "4af629618847040009d0d9f8080049f62b21884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a4370470000d0260020fc700100"
    "80b501f00f01032911d0092908d005291cd147f2cc234ff0060cc0f201030ce0"
    "47f2d2234ff00a0cc0f2010305e047f2c8234ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f2d160c2f20000437899420bd147f2fc02"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f2fc0cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f2d062c2f20002b0f84a001178002947f2fc01c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f2d064c2f200042378b3fa83f35b09237145f21523c0f20103984700212171"
    "10bd42f2d061c2f20001097809b101207047014647f2fc00c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M600N = {'CFG': 94460, 'hook_level': 94472, 'thr_active': 94490, 'fb_limit': 94526,
                     'seq_feed': 94556, 'speed_limit_get': 94790, 'thr_taper': 94842, 'thr_allowed': 94878,
                     'lv3': 94920, 'lv5': 94924, 'lv9': 94930}

UNLOCK_BLOB_M510 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2f94c604710b5"
    "4ff67f418847040009d0d8f808004cf6cf41884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a437047000094230020b4b70100"
    "80b501f00f01032911d0092908d005291cd14bf684134ff0060cc0f201030ce0"
    "4bf68a134ff00a0cc0f2010305e04bf680134ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f29530c2f20000437899420bd14bf2b472"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14bf2b47cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f29432c2f20002b0f84a00117800294bf2b471c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f29434c2f200042378b3fa83f35b09237149f2d123c0f20103984700212171"
    "10bd42f29431c2f20001097809b10120704701464bf2b470c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510 = {'CFG': 112564, 'hook_level': 112576, 'thr_active': 112594, 'fb_limit': 112630,
                    'seq_feed': 112660, 'speed_limit_get': 112894, 'thr_taper': 112946,
                    'thr_allowed': 112982, 'lv3': 113024, 'lv5': 113028, 'lv9': 113034}
UNLOCK_BLOB_M510_43 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2f94c604710b5"
    "4ff67f418847040009d0d8f808004cf6cf41884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a437047000094230020b0b70100"
    "80b501f00f01032911d0092908d005291cd14bf680134ff0060cc0f201030ce0"
    "4bf686134ff00a0cc0f2010305e04bf67c134ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f29530c2f20000437899420bd14bf2b072"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14bf2b07cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f29432c2f20002b0f84a00117800294bf2b071c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f29434c2f200042378b3fa83f35b09237149f2cd23c0f20103984700212171"
    "10bd42f29431c2f20001097809b10120704701464bf2b070c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510_43 = {'CFG': 112560, 'hook_level': 112572, 'thr_active': 112590,
                       'fb_limit': 112626, 'seq_feed': 112656, 'speed_limit_get': 112890,
                       'thr_taper': 112942, 'thr_allowed': 112978, 'lv3': 113020, 'lv5': 113024,
                       'lv9': 113030}
UNLOCK_BLOB_M510_36 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2f94c604710b5"
    "4ff6b7218847040009d0d8f808004cf6cf41884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700008c230020c8ac0100"
    "80b501f00f01032911d0092908d005291cd14af698634ff0060cc0f201030ce0"
    "4af69e634ff00a0cc0f2010305e04af694634ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f28d30c2f20000437899420bd14af6c842"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14af6c84cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f28c32c2f20002b0f84a00117800294af6c841c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f28c34c2f200042378b3fa83f35b09237148f26573c0f20103984700212171"
    "10bd42f28c31c2f20001097809b10120704701464af6c840c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510_36 = {'CFG': 109768, 'hook_level': 109780, 'thr_active': 109798, 'fb_limit': 109834,
                       'seq_feed': 109864, 'speed_limit_get': 110098, 'thr_taper': 110150,
                       'thr_allowed': 110186, 'lv3': 110228, 'lv5': 110232, 'lv9': 110238}
UNLOCK_BLOB_M510E = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2f94c604710b5"
    "4ff6af218847040009d0d8f808004cf6c741884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700008823002088a80100"
    "80b501f00f01032911d0092908d005291cd14af658234ff0060cc0f201030ce0"
    "4af65e234ff00a0cc0f2010305e04af654234ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f28930c2f20000437899420bd14af68802"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14af6880cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f28832c2f20002b0f84a00117800294af68801c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f28834c2f200042378b3fa83f35b09237148f24573c0f20103984700212171"
    "10bd42f28831c2f20001097809b10120704701464af68800c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510E = {'CFG': 108680, 'hook_level': 108692, 'thr_active': 108710, 'fb_limit': 108746,
                     'seq_feed': 108776, 'speed_limit_get': 109010, 'thr_taper': 109062,
                     'thr_allowed': 109098, 'lv3': 109140, 'lv5': 109144, 'lv9': 109150}

UNLOCK_BLOB_M510E_43 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f6293c604710b5"
    "4ef24b618847040009d0d8f808004bf2cb21884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a4370470000642300203c8d0100"
    "80b501f00f01032911d0092908d005291cd148f60c734ff0060cc0f201030ce0"
    "48f612734ff00a0cc0f2010305e048f608734ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f26530c2f20000437899420bd148f63c52"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d148f63c5cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f26432c2f20002b0f84a001178002948f63c51c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f26434c2f200042378b3fa83f35b09237146f6d903c0f20103984700212171"
    "10bd42f26431c2f20001097809b101207047014648f63c50c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510E_43 = {'CFG': 101692, 'hook_level': 101704, 'thr_active': 101722, 'fb_limit': 101758,
                        'seq_feed': 101788, 'speed_limit_get': 102022, 'thr_taper': 102074,
                        'thr_allowed': 102110, 'lv3': 102152, 'lv5': 102156, 'lv9': 102162}
UNLOCK_BLOB_M510E_36 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f64d5c604710b5"
    "4ff2cb018847040009d0d8f808004bf64f51884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700007023002078950100"
    "80b501f00f01032911d0092908d005291cd149f248734ff0060cc0f201030ce0"
    "49f24e734ff00a0cc0f2010305e049f244734ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f27130c2f20000437899420bd149f27852"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d149f2785cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f27032c2f20002b0f84a001178002949f27851c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f27034c2f200042378b3fa83f35b09237147f28d53c0f20103984700212171"
    "10bd42f27031c2f20001097809b101207047014649f27850c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510E_36 = {'CFG': 103800, 'hook_level': 103812, 'thr_active': 103830, 'fb_limit': 103866,
                        'seq_feed': 103896, 'speed_limit_get': 104130, 'thr_taper': 104182,
                        'thr_allowed': 104218, 'lv3': 104260, 'lv5': 104264, 'lv9': 104270}

UNLOCK_BLOB_M510N = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2b55c604710b5"
    "0c498847040009d0d9f808004df24361884700f0b6f8002808bf0024200010bd"
    "054b1b7813b1054a128900e042890a235a4370474b0401002c25002058bc0100"
    "80b501f00f01032911d0092908d005291cd14bf628634ff0060cc0f201030ce0"
    "4bf62e634ff00a0cc0f2010305e04bf624634ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22d50c2f20000437899420bd14bf65842"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14bf6584cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22c52c2f20002b0f84a00117800294bf65841c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22c54c2f200042378b3fa83f35b09237149f28503c0f20103984700212171"
    "10bd42f22c51c2f20001097809b10120704701464bf65840c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510N = {'CFG': 113752, 'hook_level': 113764, 'thr_active': 113782, 'fb_limit': 113816,
                     'seq_feed': 113848, 'speed_limit_get': 114082, 'thr_taper': 114134,
                     'thr_allowed': 114170, 'lv3': 114212, 'lv5': 114216, 'lv9': 114222}
UNLOCK_BLOB_M510N_43 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2f94c604710b5"
    "4ff6b3218847040009d0d8f808004cf6cb41884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700002c25002058b90100"
    "80b501f00f01032911d0092908d005291cd14bf628334ff0060cc0f201030ce0"
    "4bf62e334ff00a0cc0f2010305e04bf624334ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22d50c2f20000437899420bd14bf65812"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14bf6581cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22c52c2f20002b0f84a00117800294bf65811c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22c54c2f200042378b3fa83f35b09237149f21523c0f20103984700212171"
    "10bd42f22c51c2f20001097809b10120704701464bf65810c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510N_43 = {'CFG': 112984, 'hook_level': 112996, 'thr_active': 113014, 'fb_limit': 113050,
                        'seq_feed': 113080, 'speed_limit_get': 113314, 'thr_taper': 113366,
                        'thr_allowed': 113402, 'lv3': 113444, 'lv5': 113448, 'lv9': 113454}
UNLOCK_BLOB_M510N_36 = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014046f2b55c604710b5"
    "0c498847040009d0d9f808004df23f61884700f0b6f8002808bf0024200010bd"
    "054b1b7813b1054a128900e042890a235a437047330401002825002018b80100"
    "80b501f00f01032911d0092908d005291cd14bf6e8134ff0060cc0f201030ce0"
    "4bf6ee134ff00a0cc0f2010305e04bf6e4134ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f22950c2f20000437899420bd14bf61802"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d14bf6180cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f22852c2f20002b0f84a00117800294bf61801c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f22854c2f200042378b3fa83f35b09237149f29513c0f20103984700212171"
    "10bd42f22851c2f20001097809b10120704701464bf61800c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M510N_36 = {'CFG': 112664, 'hook_level': 112676, 'thr_active': 112694, 'fb_limit': 112728,
                        'seq_feed': 112760, 'speed_limit_get': 112994, 'thr_taper': 113046,
                        'thr_allowed': 113082, 'lv3': 113124, 'lv5': 113128, 'lv9': 113134}

UNLOCK_BLOB_M643N = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f28f2c604710b5"
    "4df2e9018847040009d0d9f8080049f6af61884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a4370470000a0280020d0790100"
    "80b501f00f01032911d0092908d005291cd147f6a0334ff0060cc0f201030ce0"
    "47f6a6334ff00a0cc0f2010305e047f69c334ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f6a100c2f20000437899420bd147f6d012"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f6d01cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f6a002c2f20002b0f84a001178002947f6d011c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f6a004c2f200042378b3fa83f35b09237145f22173c0f20103984700212171"
    "10bd42f6a001c2f20001097809b101207047014647f6d010c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M643N = {'CFG': 96720, 'hook_level': 96732, 'thr_active': 96750, 'fb_limit': 96786,
                     'seq_feed': 96816, 'speed_limit_get': 97050, 'thr_taper': 97102,
                     'thr_allowed': 97138, 'lv3': 97180, 'lv5': 97184, 'lv9': 97190}

UNLOCK_BLOB_M500N = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f27f3c604710b5"
    "4bf239118847040009d0d9f8080049f61751884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a4370470000602500202c780100"
    "80b501f00f01032911d0092908d005291cd147f6fc134ff0060cc0f201030ce0"
    "47f602234ff00a0cc0f2010305e047f6f8134ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f26150c2f20000437899420bd147f62c02"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f62c0cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f26052c2f20002b0f84a001178002947f62c01c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f26054c2f200042378b3fa83f35b09237145f6e123c0f20103984700212171"
    "10bd42f26051c2f20001097809b101207047014647f62c00c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M500N = {'CFG': 96300, 'hook_level': 96312, 'thr_active': 96330, 'fb_limit': 96366,
                     'seq_feed': 96396, 'speed_limit_get': 96630, 'thr_taper': 96682,
                     'thr_allowed': 96718, 'lv3': 96760, 'lv5': 96764, 'lv9': 96770}

UNLOCK_BLOB_M536N = bytes.fromhex(
    "554c4b333200101ede03f0f001b5e17a00f026f8bde8014048f2833c604710b5"
    "4bf23d118847040009d0d9f8080049f61b51884700f0b5f8002808bf00242000"
    "10bd054b1b7813b1044a128900e042890a235a43704700006825002060780100"
    "80b501f00f01032911d0092908d005291cd147f630234ff0060cc0f201030ce0"
    "47f636234ff00a0cc0f2010305e047f62c234ff0040cc0f20103c0b2002100bf"
    "5a5c824203d001318c45f9d1ff2142f26950c2f20000437899420bd147f66002"
    "c0f201028178d27991420cd281780131817080bd0022ff298270417018bfff2b"
    "04d1027080bd0021017080bdcb1a591c01d0012bf5d147f6600cc0f2010c9cf8"
    "06e0b0f8051002784900012b08bf01310f2a9abf027801321022724512d34ff0"
    "ff3303fa0ef36fea030ebcf80ac001ea0e03634506d110f8012c82f0010200f8"
    "012c0022a0f80510cbe742f26852c2f20002b0f84a001178002947f66001c0f2"
    "010102d00831088870471279002a08bf704731f8042f904288bf0888704710b5"
    "42f26854c2f200042378b3fa83f35b09237145f61533c0f20103984700212171"
    "10bd42f26851c2f20001097809b101207047014647f66000c0f20100808800f1"
    "140200208a42c8bf01207047000c0203000b0d15170300010b0c0d0215161703")
UNLOCK_SYMS_M536N = {'CFG': 96352, 'hook_level': 96364, 'thr_active': 96382, 'fb_limit': 96418,
                     'seq_feed': 96448, 'speed_limit_get': 96682, 'thr_taper': 96734,
                     'thr_allowed': 96770, 'lv3': 96812, 'lv5': 96816, 'lv9': 96822}

# 2.0 new family (unlock/build.sh gd560 / gd510, -DNF): C hooks called straight from the four
# sites in NF_HOOKS; 0.01 km/h limits, CFG in 0.1 km/h like the old blobs.
UNLOCK_BLOB_GD560 = bytes.fromhex(
    "554c4b333200101ede03f0f080b501f00f01032911d0092908d005291cd14ef6"
    "e2534ff0060cc0f602030ce04ef6e8534ff00a0cc0f6020305e04ef6de534ff0"
    "040cc0f60203c0b2002100bf5a5c824203d001318c45f9d1ff2149f20100c2f2"
    "0000437899420bd14ef6a832c0f602028178d27991420cd281780131817080bd"
    "0022ff298270417018bfff2b04d1027080bd0021017080bdcb1a591c01d0012b"
    "f5d14ef6a83cc0f6020c9cf806e0b0f8051002784900012b08bf01310f2a9abf"
    "027801321022724512d34ff0ff3303fa0ef36fea030ebcf80ac001ea0e036345"
    "06d110f8012c82f0010200f8012c0022a0f80510cbe710b549f2000cc2f2000c"
    "4ff0000e4df69154ccf800e0ccf804e04ff0ff0ec0f601048cf802e0a446bde8"
    "104060472de9f04381b04779867947ea0627c679057a47ea064747ea05663478"
    "7578377996f8058096f8069040f28936c0f6010644ea0524b047b4f5c64f0646"
    "05d1022f03d348464146fff74fff304601b0bde8f0832de9f04381b041f26234"
    "4ef6a83649f20005c2f20004c0f60206c2f20005b4f80080b4f80290b7882d78"
    "55b1378907eb87077f002780378907eb87077e00668005e007eb87077e004e45"
    "38bf66804ef22517c0f60007b847a4f80080a4f8029001b0bde8f08370b549f2"
    "000cc2f2000c9cf800c0bcf1000f4bf6b15cc0f6000c11d143f6504e4ef6a834"
    "c2f2000ec0f60204bef800e0a488c82504eb840405eb4404744502d9bde87040"
    "604743f24676c2f20006358800243480e047358070bd000c0203000b0d151703"
    "00010b0c0d0215161703000000000000"
)
UNLOCK_SYMS_GD560 = {'CFG': 0x802EBA8, 'seq_feed': 0x802EBB4, 'nf_boot': 0x802EC9E, 'nf_write': 0x802ECCC, 'nf_taper': 0x802ED1E, 'nf_arbiter': 0x802ED84, 'lv3': 0x802EDDE, 'lv5': 0x802EDE2, 'lv9': 0x802EDE8}
UNLOCK_BLOB_GD510 = bytes.fromhex(
    "554c4b333200101ede03f0f080b501f00f01032911d0092908d005291cd14ef6"
    "b2534ff0060cc0f602030ce04ef6b8534ff00a0cc0f6020305e04ef6ae534ff0"
    "040cc0f60203c0b2002100bf5a5c824203d001318c45f9d1ff2149f20100c2f2"
    "0000437899420bd14ef67832c0f602028178d27991420cd281780131817080bd"
    "0022ff298270417018bfff2b04d1027080bd0021017080bdcb1a591c01d0012b"
    "f5d14ef6783cc0f6020c9cf806e0b0f8051002784900012b08bf01310f2a9abf"
    "027801321022724512d34ff0ff3303fa0ef36fea030ebcf80ac001ea0e036345"
    "06d110f8012c82f0010200f8012c0022a0f80510cbe710b549f2000cc2f2000c"
    "4ff0000e4df68554ccf800e0ccf804e04ff0ff0ec0f601048cf802e0a446bde8"
    "104060472de9f04381b04779867947ea0627c679057a47ea064747ea05663478"
    "7578377996f8058096f8069040f2a936c0f6010644ea0524b047b4f5c64f0646"
    "05d1022f03d348464146fff74fff304601b0bde8f0832de9f04381b041f26234"
    "4ef6783649f20005c2f20004c0f60206c2f20005b4f80080b4f80290b7882d78"
    "55b1378907eb87077f002780378907eb87077e00668005e007eb87077e004e45"
    "38bf66804ef24517c0f60007b847a4f80080a4f8029001b0bde8f08370b549f2"
    "000cc2f2000c9cf800c0bcf1000f4bf6d15cc0f6000c11d143f6504e4ef67834"
    "c2f2000ec0f60204bef800e0a488c82504eb840405eb4404744502d9bde87040"
    "604743f24676c2f20006358800243480e047358070bd000c0203000b0d151703"
    "00010b0c0d0215161703000000000000"
)
UNLOCK_SYMS_GD510 = {'CFG': 0x802EB78, 'seq_feed': 0x802EB84, 'nf_boot': 0x802EC6E, 'nf_write': 0x802EC9C, 'nf_taper': 0x802ECEE, 'nf_arbiter': 0x802ED54, 'lv3': 0x802EDAE, 'lv5': 0x802EDB2, 'lv9': 0x802EDB8}

# The options an M510 build takes (main() refuses the rest there).
M510_ONLY = ("unlock", "level_speed_fix", "stop_sooner", "throttle", "labels")
M510_ONLY_FIXED = ("unlock", "stop_sooner", "throttle", "labels")   # 03.6 and 19.4: Bafang fixed the level speed %
M510_ONLY_5 = M510_ONLY_FIXED     # the 5-level builds (01.0, 05.0) have no level speed % at all
ONLY_NOTE = ("on M510 this tool changes only the key-code unlock, the level speed % fix, stop assist sooner, the "
             "throttle's threshold, start strength and pedal assist with it, and the names BESST shows; the official "
             "app sets the rest")

# What a build with ONLY set (M510) leaves out: every site of the options it refuses.
_NOT_ON_ONLY = ("VOLT_CFG", "VOLT_RECS", "VOLT_REC_ORIG", "SOC_CFG", "SOC_BP0", "SOC_SL0", "SOC_OF0", "SOC_ORIG",
                "PAS_CFG", "PAS_GAIN", "PAS_GAIN_SITES", "THR_AT", "THR_LEVEL", "PAS_MAX", "PAS_MAX_SITES",
                "PAS_LIMIT", "PAS_EFF_SITES", "PAS_CAP_SITES", "PAS_TOP_CAPS", "CUR_SCALE", "CUR_STOCK",
                "CUR_MAX", "CHG_STEP_SITES", "CHG_STOCK", "CHG_N", "CHG_CAP", "DERATE_SKIP", "PA_IFULL",
                "PA_AMPS", "PA_MOVS", "PA_RSBS")


def _m(**k):
    """Finish a model: fill the derived site addresses from the base ones."""
    k["CUR_LIMIT"] = k["CUR_STRUCT"] + 0x0C
    k.setdefault("ONLY", None)
    k.setdefault("SPD_PCT_AT", None)
    k.setdefault("FORUM", False)      # True: not in the official firmware repo (forum packs; never committed);
                                      # read only by the test suite, which skips such a build when its file is missing
    # assist levels the firmware maps the display to: M500 / M600 5 (M500 Rev. B 9), M510 9 (01.0 / 05.0: 5);
    # on M500 / M600 the per-level options take one value per level
    k.setdefault("LEVELS", 9 if k["ONLY"] is not None else 5)
    if k["ONLY"] is not None:         # a build with only the options in ONLY (M510)
        for name in _NOT_ON_ONLY:
            k.setdefault(name, None)
        k.update(DERATE_OK=False, PA_OK=False, START_CAP=None, START_WIN=None, START_IDLE=None,
                 DERATE_WARM=None, SON=None, SON_IMM=None)
        return _m_defaults(k)
    k["VOLT_RECS"] = (k["VOLT_CFG"] + 0x10, k["VOLT_CFG"] + 0x40)
    k["SOC_BP0"] = k["SOC_CFG"] + 0x28
    k["SOC_SL0"] = k["SOC_CFG"] + 0x58
    k["SOC_OF0"] = k["SOC_CFG"] + 0x84
    n = k["LEVELS"]
    t = k["THR_AT"]
    thr = k.pop("THR_TEMPL", THR_TEMPL)
    k["THR_LEVEL"] = tuple((t + 6 * i, bytes.fromhex(thr[i])) for i in range(n))
    pmax = k.pop("PAS_MAX_TEMPL", PAS_MAX_TEMPL)
    k["PAS_MAX_SITES"] = tuple((a, bytes.fromhex(pmax[i])) for i, a in enumerate(k["PAS_MAX"]))
    if "GAIN_AT" in k:                # 9 levels: each level's gain load (PAS_GAIN: no shared bytes)
        k["PAS_GAIN"] = None
        k["PAS_GAIN_SITES"] = tuple((a, bytes.fromhex(GAIN_TEMPL_REVB[i])) for i, a in enumerate(k.pop("GAIN_AT")))
    else:                             # 5 levels: five gain bytes in the PAS config block
        k["PAS_GAIN"] = k["PAS_CFG"] + 0x114
        k["PAS_GAIN_SITES"] = None
    if "PAS_LIMIT" in k:              # 5 levels: outer function, L1 effort-max movw; blocks 0x36 apart
        a = k["PAS_LIMIT"]
        k["PAS_EFF_SITES"] = tuple((a + 0x36 * i, bytes.fromhex(PAS_EFF_TEMPL[i])) for i in range(5))
        k["PAS_CAP_SITES"] = tuple((a + 6 + 0x36 * i, bytes.fromhex(PAS_CAP_TEMPL[i]), i) for i in range(4))
        k["PAS_TOP_CAPS"] = (a + 0xDE,)
    else:                             # 9 levels: the cap blocks (riding, start window), L1 movw of each
        k["PAS_EFF_SITES"] = ()
        k["PAS_CAP_SITES"] = tuple((c + 14 * i, bytes.fromhex(PAS_CAP_TEMPL_REVB[i]), i)
                                   for c in k["PAS_CAPS"] for i in range(n - 1))
        k["PAS_TOP_CAPS"] = tuple(c + 14 * (n - 1) for c in k["PAS_CAPS"])
    # True: the start window caps each level as normal riding does (M500 Rev. B), so the stock
    # window already keeps the level max; else it caps only at 4096
    k["START_LEVEL_CAPS"] = n == 9
    k.setdefault("CHG_CAP", (CAP0_ORIG_M600N, CAP_TAIL_M600N, 0xC00))
    k.setdefault("CHG_EVERY", False)  # True: one charge table for every battery (else the no-data row)
    if k.get("DERATE_OK") and "DSHIFT" in k:      # the 46.7 layout, shifted per build
        s = k["DSHIFT"]
        k["DERATE_WARM"] = tuple(a + s for a in DERATE_WARM_TEMPL)
        k["DERATE_SKIP"] = (DERATE_SKIP_TEMPL + s, DERATE_SKIP_ORIG, DERATE_SKIP_NEW)
        k["CHG_STEP_SITES"] = tuple((a + s, bytes.fromhex(h), kind) for a, h, kind in CHG_TEMPL)
        k["CHG_STOCK"] = CHG_STOCK_3
    if "CHG_STEP_SITES" in k:
        k["CHG_N"] = len(k["CHG_STOCK"].split(","))
    for name in ("START_CAP", "START_WIN", "START_IDLE", "DERATE_WARM", "SON", "SON_IMM"):
        k.setdefault(name, None)
    return _m_defaults(k)


def _m_defaults(k):
    k["VLIM"], k["V_RIDE_STOCK"] = k.pop("VCLASS")
    k.setdefault("THR_STOCK", "40,55,70,85,100")      # stock per-level values, as the options take them
    k.setdefault("GAIN_STOCK", "7,9,11,13,15")
    k.setdefault("PMAX_STOCK", "35,55,76,88,100")     # (9 levels: the lower of curve and cap per level)
    k.setdefault("CHG_EVERY", False)
    k.setdefault("START_LEVEL_CAPS", False)   # the start window keeps each level's max (Rev. B)
    k.setdefault("SON_NOTE", "")
    k.setdefault("WARM_NOTE", "")
    k.setdefault("BOOT3", False)
    k.setdefault("SIZE_REF", LARGEST_OFFICIAL)
    k.setdefault("SIZE_WHAT", "the largest official image")
    k.setdefault("IMG_BASE", FLASH_BASE)     # file offset = address - IMG_BASE (the global FLASH_BASE is never changed)
    k.setdefault("NF", False)                # True: a new-family build (GD32F303 controller)
    k.setdefault("NF_BCAST", None)           # new family: the broadcaster's frame-builder call (address, stock bytes)
    k.setdefault("NF_LIMITS", None)          # new family: the speed-limit struct (+0x26 the bike's own limit)
    for name in ("LEVER_TABLE", "LEVER_STOCK_V", "LEVER_REG", "HOOK_PED_TAPER", "LEVER_PEDAL_FN", "LEVER_PEDAL_OFF",
                 "LEVER_CAP_FN", "LEVER_CAP_MUL", "LEVER_SOFT_FN", "LEVER_OUTPUT", "HOOK_BOOST", "HOOK_THR_SLEW",
                 "HOOK_THR_START", "HOOK_LEVER", "LEVER_AUTO_RAM"):
        k.setdefault(name, None)             # throttle options: see LEVER_SITES (old family only)
    return k


NF_BASE = 0x0800A7E0          # new family: the image's first byte sits at this address
NF_NOTE = "on the M560 and M510 FC 3.0 only the unlock is available so far"
# The unlock on the command line: --unlock and the settings that go with it (refused without it).
UNLOCK_ARGS = ("unlock", "throttle_cap_kmh", "unlock_limit_kmh", "unlock_code", "unlock_gap_s", "unlock_build",
               "no_unlock_display", "unlock_speed_flash")


def _nf(**k):
    """A new-family build (GD32F303 controller: M560, M510 FC 3.0). Its options are in ONLY (the
    unlock with its display feedback and limit blink); the old-family sites are all None.
    NF_HOOKS: the unlock's four call sites, each (address, stock bytes), by blob symbol; NF_BCAST:
    the frame-builder call the feedback and blink block replaces (address, stock bytes);
    NF_LIMITS: the speed-limit struct. The stock files are the owner's (never in a repo)."""
    k.update(NF=True, BOOT3=True, IMG_BASE=NF_BASE, ONLY=("unlock",), LEVELS=9, SPD_PCT_AT=None,
             LABEL=None, CODE_SHA=k["SHA"], LABEL_SEND=((None, 0),) * 3, LABEL_STOCK=("", "", ""),
             CUR_STRUCT=None, CUR_ORIG=None, CUR_LIMIT=None, DERATE_OK=False, PA_OK=False,
             START_CAP=None, START_WIN=None, START_IDLE=None, DERATE_WARM=None, SON=None, SON_IMM=None,
             UNLOCK_BASE=NF_BASE + k["SIZE"], RUNON_STOCK=((0,), (0,)), RUNON_PPR=1, FLOOR_AT=None)
    k.setdefault("FORUM", True)
    for name in _NOT_ON_ONLY:
        k.setdefault(name, None)
    return _m_defaults(k)


MODELS = {
 "m600": _m(NAME="M600 48 V (46.7)", STOCK_FILE="CRX10NC4818i132046.7-28-2230-20201121.bin",
    SIZE=74298, HEADER=bytes.fromhex("89458200"),
    SHA="4dd80a40f7813ebe64fdfd1448452b2681c62a21888aa2c74dcf58f550bcb006",
    LABEL=0x16D40, CODE_SHA="77b86fe854ba6395264931bfb3618b11c5239f81dc8cc169f5f819a74fc7401f",
    LABEL_SEND=LABEL_SEND_M600, LABEL_STOCK=("CRX10NC4818i132046.7", "CR X10N.500.FC 3.2", "CR X10N.500.FC 3.2 A18"),
    CUR_STRUCT=0x16E80, CUR_ORIG=bytes.fromhex("00008813013e000081000000d0010000"),
    CUR_SCALE=15873, CUR_STOCK=18.0, CUR_MAX=26.0,
    CUR_NOTE="25.5 A is the highest official M600 build (36 V)",
    VOLT_CFG=0x16B68, VOLT_REC_ORIG=((1747, 1914, 1664, 1914), (1747, 1914, 1664, 1914)),
    SOC_CFG=0x16A34, SOC_ORIG=(1664, 1768, 196, -79), SON=0x574C, SON_IMM=42, VCLASS=V48,
    SPEED_GETTER=0x995A, THR_AT=0xAB0A, PAS_CFG=0x1661C,
    PAS_MAX=(0x13DF8, 0x13EFC, 0x14000, 0x14106, 0x1420C), PAS_LIMIT=0x144BC,
    HOOK_LEVEL=(0x8192, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14DE0, bytes.fromhex("f5f7a6fe")),
    HOOK_THR_TAPER=(0x14E34, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6CC2, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6B88, bytes.fromhex("02f0e3fe")),
    DERATE_OK=True, DSHIFT=0,
    PA_OK=True, PA_IFULL=(0x11734, bytes.fromhex("4ff4e161")), PA_AMPS=18.0,
    PA_MOVS=0x11754, PA_RSBS=0x1175E,
    START_CAP=0x143C0, START_WIN=0x143AE, START_IDLE=0x14360,
    UNLOCK_BASE=0x1721C, UNLOCK_BLOB=UNLOCK_BLOB_M600, UNLOCK_SYMS=UNLOCK_SYMS_M600, VARS_RAM=0x20002524),

 "m643": _m(NAME="M600 43 V (45.7)", STOCK_FILE="CRX10NC4320i132045.7-28-2230-20200115.bin",
    SIZE=74298, HEADER=bytes.fromhex("89458200"),
    SHA="ae6abf85632579881481ab2ecb67a7e35d2c6063d4a5cbae0b353efb728fdffa",
    LABEL=0x16D40, CODE_SHA="fff134501140bc8fc461baa1e92cdacefcf21ba9ea1cb5fa64bceb474748c587",
    LABEL_SEND=LABEL_SEND_M600, LABEL_STOCK=("CRX10NC4320i132045.7", "CR X10N.500.FC 3.2", "CR X10N.500.FC 3.2 A18"),
    CUR_STRUCT=0x16E80, CUR_ORIG=bytes.fromhex("00008813013e00008100000004020000"),
    CUR_SCALE=15873, CUR_STOCK=20.0, CUR_MAX=26.0,
    CUR_NOTE="25.5 A is the highest official M600 build (36 V)",
    VOLT_CFG=0x16B68, VOLT_REC_ORIG=((1581, 1747, 1498, 1747), (1581, 1747, 1498, 1747)),
    SOC_CFG=0x16A34, SOC_ORIG=(1539, 1618, 259, -97), SON=0x574C, SON_IMM=39, VCLASS=V43,
    SPEED_GETTER=0x995A, THR_AT=0xAB0A, PAS_CFG=0x1661C,
    PAS_MAX=(0x13DF8, 0x13EFC, 0x14000, 0x14106, 0x1420C), PAS_LIMIT=0x144BC,
    HOOK_LEVEL=(0x8192, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14DE0, bytes.fromhex("f5f7a6fe")),
    HOOK_THR_TAPER=(0x14E34, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6CC2, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6B88, bytes.fromhex("02f0e3fe")),
    DERATE_OK=True, DSHIFT=0,
    PA_OK=True, PA_IFULL=(0x11734, bytes.fromhex("4ff4fa61")), PA_AMPS=20.0,
    PA_MOVS=0x11754, PA_RSBS=0x1175E,
    START_CAP=0x143C0, START_WIN=0x143AE, START_IDLE=0x14360,
    UNLOCK_BASE=0x1721C, UNLOCK_BLOB=UNLOCK_BLOB_M600, UNLOCK_SYMS=UNLOCK_SYMS_M600, VARS_RAM=0x20002524),

 "m636": _m(NAME="M600 36 V (47.7)", STOCK_FILE="CRX10NC3625i132047.7-28-2230-20201121.bin",
    SIZE=74298, HEADER=bytes.fromhex("89458200"),
    SHA="978838a94727219626325461e4adf9efa28318215101ccd0219245f567a0ec58",
    LABEL=0x16D40, CODE_SHA="e1665d113926f4ee69ecd076ce8458a19fd84619713f439e6b8c65f139a78086",
    LABEL_SEND=LABEL_SEND_M600, LABEL_STOCK=("CRX10NC3625i132047.7", "CR X10N.500.FC 3.2", "CR X10N.500.FC 3.2 A18"),
    CUR_STRUCT=0x16E80, CUR_ORIG=bytes.fromhex("00008813013e00008100000092020000"),
    CUR_SCALE=15873, CUR_STOCK=25.5, CUR_MAX=26.0,
    CUR_NOTE="25.5 A is the highest official M600 build (36 V)",
    VOLT_CFG=0x16B68, VOLT_REC_ORIG=((1348, 1473, 1265, 1473), (1352, 1477, 1269, 1477)),
    SOC_CFG=0x16A34, SOC_ORIG=(1248, 1352, 196, -59), SON=0x574C, SON_IMM=32, VCLASS=V36,
    SPEED_GETTER=0x995A, THR_AT=0xAB0A, PAS_CFG=0x1661C,
    PAS_MAX=(0x13DF8, 0x13EFC, 0x14000, 0x14106, 0x1420C), PAS_LIMIT=0x144BC,
    HOOK_LEVEL=(0x8192, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14DE0, bytes.fromhex("f5f7a6fe")),
    HOOK_THR_TAPER=(0x14E34, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6CC2, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6B88, bytes.fromhex("02f0e3fe")),
    DERATE_OK=True, DSHIFT=0,
    PA_OK=True, PA_IFULL=(0x11734, bytes.fromhex("40f6c411")), PA_AMPS=25.0,
    PA_MOVS=0x11754, PA_RSBS=0x1175E,
    START_CAP=0x143C0, START_WIN=0x143AE, START_IDLE=0x14360,
    UNLOCK_BASE=0x1721C, UNLOCK_BLOB=UNLOCK_BLOB_M600, UNLOCK_SYMS=UNLOCK_SYMS_M600, VARS_RAM=0x20002524),

 # M600 48 V 46.2.yy (boot 93): not in the official firmware repo (a forum-pack file, never
 # committed); the owner supplies their own.
 "m600n": _m(NAME="M600 48 V (46.2.yy, new bootloader)",
    STOCK_FILE="CRX10NC4818i132046_2_yy_28_2230_boot3_0_93_20220927190208_1.bin", FORUM=True,
    SIZE=74010, HEADER=bytes.fromhex("93698200"), BOOT3=True,
    SIZE_REF=SIZE_REF_B93, SIZE_WHAT=SIZE_WHAT_B93,
    SHA="97361fabbe32190e900fe16731be1944bf462c19d71f1b053e9f55f4907246e4",
    LABEL=0x16C20, CODE_SHA="72f8556683ef30208ccde34ea81c99601e83279c77dc2524396b5448796967d9",
    LABEL_SEND=LABEL_SEND_M600N, LABEL_STOCK=("CRX10NC4818i132046.2.yy", "CR X10N.500.FC 3.2", "CR X10N.500.FC"),
    CUR_STRUCT=0x16D60, CUR_ORIG=bytes.fromhex("00008813013e000081000000ea010000"),
    CUR_SCALE=15873, CUR_STOCK=19.0, CUR_MAX=26.0,
    CUR_NOTE="25.5 A is the highest official M600 build (36 V)",
    VOLT_CFG=0x16A48, VOLT_REC_ORIG=((1739, 1905, 1656, 1905), (1739, 1905, 1656, 1905)),
    SOC_CFG=0x16914, SOC_ORIG=(1747, 1768, 975, -415), VCLASS=V48,
    SON_NOTE="this build has no switch-on charge check (the value is stored, but no code reads it)",
    SPEED_GETTER=0x9A32, THR_AT=0xAE02, PAS_CFG=0x164BC,
    PAS_MAX=(0x13E74, 0x13F78, 0x1407C, 0x14182, 0x14288), PAS_LIMIT=0x14538,
    HOOK_LEVEL=(0x8210, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14E52, bytes.fromhex("f5f7e9ff")),
    HOOK_THR_TAPER=(0x14EA6, bytes.fromhex("00f0b5f9")), HOOK_FB=(0x6CE0, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6BA4, bytes.fromhex("02f041ff")),
    DERATE_OK=True, DERATE_SKIP=(0x1528A, bytes.fromhex("687d"), bytes.fromhex("24e0")),
    WARM_NOTE="this build's charge derate has no temperature rows (one table for every battery)",
    CHG_STEP_SITES=tuple((a, bytes.fromhex(h), kind) for a, h, kind in CHG_SITES_M600N), CHG_STOCK=CHG_STOCK_4,
    CHG_EVERY=True,
    PA_OK=False, PA_NOTE="this build has no phase-advance stage",
    START_CAP=0x1443C, START_WIN=0x1442A, START_IDLE=0x143DC,
    UNLOCK_BASE=0x170FC, UNLOCK_BLOB=UNLOCK_BLOB_M600N, UNLOCK_SYMS=UNLOCK_SYMS_M600N, VARS_RAM=0x200026D0),

 # M600 43 V 45.4 (boot 93, 2023-03; forum file, never in this repo). The newer boot-93 code line
 # (46.3/46.4) with the 46.7 kind of charge derate (warm rows, 3 steps for a battery without data)
 # and a switch-on check; no phase advance.
 "m643n": _m(NAME="M600 43 V (45.4, new bootloader)", STOCK_FILE="CRX10NC4320i132045.4-20230313.bin", FORUM=True,
    SIZE=76270, HEADER=bytes.fromhex("93698200"), BOOT3=True, SIZE_REF=SIZE_REF_B93, SIZE_WHAT=SIZE_WHAT_B93,
    SHA="408879aa5be261ac646c67cc4f7f9daa06841721a01dcea2c06bbca808c33cd4",
    LABEL=0x174F4, CODE_SHA="7bc9b78ac9837e72eb017044253c1c82eb80904c5de91a7f3a79b2ee1d78e8e2",
    LABEL_SEND=LABEL_SEND_M643N, LABEL_STOCK=("CRX10NC4320i132045.4", "CR X10N.500.FC 3.2", "CR X10N.500.FC"),
    CUR_STRUCT=0x17634, CUR_ORIG=bytes.fromhex("00008813013e00008100000004020000"),
    CUR_SCALE=15873, CUR_STOCK=20.0, CUR_MAX=26.0,
    CUR_NOTE="25.5 A is the highest official M600 build (36 V)",
    VOLT_CFG=0x1731C, VOLT_REC_ORIG=((1539, 1706, 1498, 1747), (1539, 1706, 1498, 1747)),
    SOC_CFG=0x171E8, SOC_ORIG=(1581, 1618, 553, -213), SON=0x5774, SON_IMM=39, VCLASS=V43,
    SPEED_GETTER=0x9EB6, THR_AT=0xD0C2, PAS_CFG=0x16D8C,
    PAS_MAX=(0x14382, 0x14486, 0x1458A, 0x14690, 0x14796), PAS_LIMIT=0x14A4C,
    HOOK_LEVEL=(0x8388, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x15370, bytes.fromhex("f7f7bafe")),
    HOOK_THR_TAPER=(0x153C4, bytes.fromhex("00f0acf9")), HOOK_FB=(0x6DD8, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6C9C, bytes.fromhex("03f007f9")),
    DERATE_OK=True, DSHIFT=0x580,
    PA_OK=False, PA_NOTE="this build has no phase-advance stage",
    START_CAP=0x14950, START_WIN=0x1493E, START_IDLE=0x148F0,
    UNLOCK_BASE=0x179D0, UNLOCK_BLOB=UNLOCK_BLOB_M643N, UNLOCK_SYMS=UNLOCK_SYMS_M643N, VARS_RAM=0x200028A0),

 "m500": _m(NAME="M500 48 V (15.8)", STOCK_FILE="CRX10NC4813i142015.8-28-2230-20210805.bin",
    SIZE=74994, HEADER=bytes.fromhex("88458200"),
    SHA="d343d6b69f87a983e97273e20c87cf8ef8af40dab74109411df7b8c4a2e0811b",
    LABEL=0x16FF8, CODE_SHA="58d0e2cb0d55d82af0c7ff190e931f9f38cf385c092ea369a860d47955cec11e",
    LABEL_SEND=LABEL_SEND_M500, LABEL_STOCK=("CRX10NC4813i142015.8", "CR X10N.250.FC 4.2", "CR X10N.250.FC"),
    CUR_STRUCT=0x17138, CUR_ORIG=bytes.fromhex("00008813001f0000020100009e020000"),
    CUR_SCALE=7936, CUR_STOCK=13.0, CUR_MAX=20.0,
    CUR_NOTE="20 A is the highest official M500 build (36 V); 48 V builds use 10-13 A",
    VOLT_CFG=0x16E20, VOLT_REC_ORIG=((1747, 1914, 1664, 1914), (1747, 1914, 1664, 1914)),
    SOC_CFG=0x16CEC, SOC_ORIG=(1664, 1768, 196, -79), SON=0x5750, SON_IMM=42, VCLASS=V48,
    SPEED_GETTER=0x9A5A, THR_AT=0xAE72, PAS_CFG=0x168D4,
    PAS_MAX=(0x140B0, 0x141B4, 0x142B8, 0x143BE, 0x144C4), PAS_LIMIT=0x14774,
    HOOK_LEVEL=(0x823C, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x15098, bytes.fromhex("f5f7fefe")),
    HOOK_THR_TAPER=(0x150EC, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6D08, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6BCC, bytes.fromhex("02f041ff")),
    DERATE_OK=True, DSHIFT=0x2B8,
    PA_OK=True, PA_IFULL=(0x119D8, bytes.fromhex("4ff47a71")), PA_AMPS=10.0,
    PA_MOVS=0x119F8, PA_RSBS=0x11A02,
    START_NOTE="this build has no start window (normal riding rules from the first moment)",
    UNLOCK_BASE=0x174D4, UNLOCK_BLOB=UNLOCK_BLOB_M500, UNLOCK_SYMS=UNLOCK_SYMS_M500, VARS_RAM=0x20002524),

 "m543": _m(NAME="M500 43 V (43.9)", STOCK_FILE="CRX10NC4315i142043.9-20-1652-20220408.bin",
    SIZE=74506, HEADER=bytes.fromhex("88458200"),
    SHA="2f43cef603a0c762bf7b6ff1daa0adf33ff2221f0c03fe89988c49674ddd0938",
    LABEL=0x16E10, CODE_SHA="a66fbf1ee7ec40a73d3671b685efc76cfa31a4a0c1470de2766593d04874fde3",
    LABEL_SEND=LABEL_SEND_M500, LABEL_STOCK=("CRX10NC4315i142043.9", "CR X10N.250.FC 4.2", "CR X10N.250.FC"),
    CUR_STRUCT=0x16F50, CUR_ORIG=bytes.fromhex("00008813001f00000201000006030000"),
    CUR_SCALE=7936, CUR_STOCK=15.0, CUR_MAX=20.0,
    CUR_NOTE="20 A is the highest official M500 build (36 V)",
    VOLT_CFG=0x16C38, VOLT_REC_ORIG=((1581, 1747, 1498, 1747), (1581, 1747, 1498, 1747)),
    SOC_CFG=0x16B04, SOC_ORIG=(1539, 1618, 259, -97), SON=0x5750, SON_IMM=39, VCLASS=V43,
    SPEED_GETTER=0x9A5A, THR_AT=0xAE2A, PAS_CFG=0x166EC,
    PAS_MAX=(0x13FE4, 0x140E8, 0x141EC, 0x142F2, 0x143F8), PAS_LIMIT=0x146A8,
    HOOK_LEVEL=(0x823C, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14FC0, bytes.fromhex("f5f746ff")),
    HOOK_THR_TAPER=(0x15014, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6D08, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6BCC, bytes.fromhex("02f041ff")),
    DERATE_OK=False, DERATE_NOTE="this build's SOC derate is restructured; not supported yet",
    PA_OK=False, PA_NOTE="this build has no phase-advance stage",
    START_CAP=0x145AC, START_WIN=0x1459A, START_IDLE=0x1454C,
    UNLOCK_BASE=0x172EC, UNLOCK_BLOB=UNLOCK_BLOB_M500_43, UNLOCK_SYMS=UNLOCK_SYMS_M500_43, VARS_RAM=0x20002524),

 "m536": _m(NAME="M500 36 V (17.7)", STOCK_FILE="CRX10NC3617i142017.7-28-2230-20200911.bin",
    SIZE=74414, HEADER=bytes.fromhex("88458200"),
    SHA="125441fb99b853a89e5d22805250288ade73ead1650c0ddd887d0367e6ecfc2f",
    LABEL=0x16DB4, CODE_SHA="feafaddf8b220114514a5d47cd21fcbd8812f1ae0bdeee4dc155f89c101cfad3",
    LABEL_SEND=LABEL_SEND_M600, LABEL_STOCK=("CRX10NC3617i142017.7", "CR X10N.250.FC 4.2", "CR X10N.250.FC 4.2 A30"),
    CUR_STRUCT=0x16EF4, CUR_ORIG=bytes.fromhex("00008813001f000002010000ba030000"),
    CUR_SCALE=7936, CUR_STOCK=18.5, CUR_MAX=20.0,
    CUR_NOTE="20 A is the highest official M500 build (36 V)",
    VOLT_CFG=0x16BDC, VOLT_REC_ORIG=((1364, 1489, 1281, 1489), (1352, 1477, 1269, 1477)),
    SOC_CFG=0x16AA8, SOC_ORIG=(1248, 1352, 196, -59), SON=0x574C, SON_IMM=32, VCLASS=V36,
    SPEED_GETTER=0x995A, THR_AT=0xAB0A, PAS_CFG=0x16690,
    PAS_MAX=(0x13F9C, 0x140A0, 0x141A4, 0x142AA, 0x143B0), PAS_LIMIT=0x145FC,
    HOOK_LEVEL=(0x8192, bytes.fromhex("fff781ff")), HOOK_THR_ACTIVE=(0x14F04, bytes.fromhex("f5f714fe")),
    HOOK_THR_TAPER=(0x14F64, bytes.fromhex("00f0acf9")), HOOK_FB=(0x6CC2, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6B88, bytes.fromhex("02f0e3fe")),
    DERATE_OK=True, DSHIFT=0x120,
    PA_OK=True, PA_IFULL=(0x118D8, bytes.fromhex("40f2a461")), PA_AMPS=17.0,
    PA_MOVS=0x118F8, PA_RSBS=0x11902,
    START_NOTE="this build has no start window (normal riding rules from the first moment)",
    UNLOCK_BASE=0x17290, UNLOCK_BLOB=UNLOCK_BLOB_M500_36, UNLOCK_SYMS=UNLOCK_SYMS_M500_36, VARS_RAM=0x20002510),

 # M500 Rev. B (boot 92; forum files, never in this repo): the M600 46.2.yy code base with nine
 # assist levels (see THR_TEMPL_REVB), the 46.2.yy kind of charge derate with three steps for
 # every battery, a start window that keeps each level's cap, no switch-on check and no phase
 # advance. 71.2 and 55.2-B differ only in RAM offsets, battery size and data tables.
 "m500n": _m(NAME="M500 48 V (71.2, Rev. B new bootloader)", STOCK_FILE="CRX10NC4813i142071.2-B boot3.0.bin",
    FORUM=True, SIZE=75850, HEADER=bytes.fromhex("92698200"), BOOT3=True,
    SIZE_REF=SIZE_REF_B92, SIZE_WHAT=SIZE_WHAT_B92,
    SHA="2cc60a59474161f73f2ad960d2a8fe9553220295a49c14b7913a6374f7e5de60",
    LABEL=0x17350, CODE_SHA="b932d8bfa609e397ffd55fe4724363de0173a07f5791bd233f8742586a687c4c",
    LABEL_SEND=LABEL_SEND_M500N, LABEL_STOCK=("CRX10NC4813i142071.2-B", "CR X10N.250.FC 4.2", "CR X10N.250.FC"),
    CUR_STRUCT=0x17490, CUR_ORIG=bytes.fromhex("00008813013e0000810000004f010000"),
    CUR_SCALE=15873, CUR_STOCK=13.0, CUR_MAX=20.0,
    CUR_NOTE="20 A is the highest official M500 build (36 V); 48 V builds use 10-13 A",
    VOLT_CFG=0x17178, VOLT_REC_ORIG=((1739, 1905, 1656, 1905), (1739, 1905, 1656, 1905)),
    SOC_CFG=0x17044, SOC_ORIG=(1664, 1768, 196, -79), VCLASS=V48,
    SON_NOTE="this build has no switch-on charge check (the value is stored, but no code reads it)",
    SPEED_GETTER=0x9D1E, PAS_CFG=0x16BEC, LEVELS=9,
    THR_AT=0xB0FA, THR_TEMPL=THR_TEMPL_REVB, THR_STOCK="30,40,45,55,65,75,80,90,100",
    PAS_MAX=(0x14348, 0x1444E, 0x14552, 0x14656, 0x1475A, 0x1485E, 0x14964, 0x14A6A, 0x14B70),
    PAS_MAX_TEMPL=PAS_MAX_TEMPL_REVB48, PMAX_STOCK="20,29,35,44,60,70,80,88,100",
    GAIN_AT=(0x142F4, 0x143FA, 0x144FE, 0x14602, 0x14706, 0x1480A, 0x14910, 0x14A16, 0x14B1C),
    GAIN_STOCK="6,6,9,9,11,11,13,13,15", PAS_CAPS=(0x14EA0, 0x14D3E),
    HOOK_LEVEL=(0x8488, bytes.fromhex("fff779ff")), HOOK_THR_ACTIVE=(0x15720, bytes.fromhex("f5f70afd")),
    HOOK_THR_TAPER=(0x15774, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6DF8, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6CBC, bytes.fromhex("03f02bf8")),
    DERATE_OK=True, DERATE_SKIP=(0x15B56, bytes.fromhex("687d"), bytes.fromhex("1ae0")),
    WARM_NOTE="this build's charge derate has no temperature rows (one table for every battery)",
    CHG_STEP_SITES=tuple((0x15B56 + r, bytes.fromhex(h), kind) for r, h, kind in CHG_SITES_REVB),
    CHG_STOCK=CHG_STOCK_REVB, CHG_CAP=CHG_CAP_REVB, CHG_EVERY=True,
    PA_OK=False, PA_NOTE="this build has no phase-advance stage",
    START_CAP=0x14DBC, START_WIN=0x14D0A, START_IDLE=0x14CBA,
    UNLOCK_BASE=0x1782C, UNLOCK_BLOB=UNLOCK_BLOB_M500N, UNLOCK_SYMS=UNLOCK_SYMS_M500N, VARS_RAM=0x20002560),

 "m536n": _m(NAME="M500 36 V (55.2-B, Rev. B new bootloader)",
    STOCK_FILE="CRX10NC3618i142055.2-B_700W peak_720Wh Batt.bin",
    FORUM=True, SIZE=75902, HEADER=bytes.fromhex("92698200"), BOOT3=True,
    SIZE_REF=SIZE_REF_B92, SIZE_WHAT=SIZE_WHAT_B92,
    SHA="7c0d92bc6ef0ee42e51cb4bc30517c2a201f843a822db2733578f6f04c73b636",
    LABEL=0x17384, CODE_SHA="3cd8cb59ca6273f650d4dbe53aa59909c0c7c0537b2ec5198edb5f742add77f8",
    LABEL_SEND=LABEL_SEND_M536N, LABEL_STOCK=("CRX10NC3618i142055.2-B", "CR X10N.250.FC 4.2", "CR X10N.250.FC"),
    CUR_STRUCT=0x174C4, CUR_ORIG=bytes.fromhex("00008813001f000002010000ba030000"),
    CUR_SCALE=7936, CUR_STOCK=18.5, CUR_MAX=20.0,
    CUR_NOTE="20 A is the highest official M500 build (36 V)",
    VOLT_CFG=0x171AC, VOLT_REC_ORIG=((1323, 1448, 1240, 1448), (1323, 1448, 1240, 1448)),
    SOC_CFG=0x17078, SOC_ORIG=(1331, 1352, 975, -316), VCLASS=V36,
    SON_NOTE="this build has no switch-on charge check (the value is stored, but no code reads it)",
    SPEED_GETTER=0x9D22, PAS_CFG=0x16C20, LEVELS=9,
    THR_AT=0xB0FE, THR_TEMPL=THR_TEMPL_REVB, THR_STOCK="30,40,45,55,65,75,80,90,100",
    PAS_MAX=(0x1437C, 0x14482, 0x14586, 0x1468A, 0x1478E, 0x14892, 0x14998, 0x14A9E, 0x14BA4),
    PAS_MAX_TEMPL=PAS_MAX_TEMPL_REVB36, PMAX_STOCK="20,29,35,44,60,73,80,88,100",
    GAIN_AT=(0x14328, 0x1442E, 0x14532, 0x14636, 0x1473A, 0x1483E, 0x14944, 0x14A4A, 0x14B50),
    GAIN_STOCK="6,6,9,9,11,11,13,13,15", PAS_CAPS=(0x14ED4, 0x14D72),
    HOOK_LEVEL=(0x848C, bytes.fromhex("fff779ff")), HOOK_THR_ACTIVE=(0x15754, bytes.fromhex("f5f7f2fc")),
    HOOK_THR_TAPER=(0x157A8, bytes.fromhex("00f0b4f9")), HOOK_FB=(0x6DFC, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6CC0, bytes.fromhex("03f02bf8")),
    DERATE_OK=True, DERATE_SKIP=(0x15B8A, bytes.fromhex("687d"), bytes.fromhex("1ae0")),
    WARM_NOTE="this build's charge derate has no temperature rows (one table for every battery)",
    CHG_STEP_SITES=tuple((0x15B8A + r, bytes.fromhex(h), kind) for r, h, kind in CHG_SITES_REVB),
    CHG_STOCK=CHG_STOCK_REVB, CHG_CAP=CHG_CAP_REVB, CHG_EVERY=True,
    PA_OK=False, PA_NOTE="this build has no phase-advance stage",
    START_CAP=0x14DF0, START_WIN=0x14D3E, START_IDLE=0x14CEE,
    UNLOCK_BASE=0x17860, UNLOCK_BLOB=UNLOCK_BLOB_M536N, UNLOCK_SYMS=UNLOCK_SYMS_M536N, VARS_RAM=0x20002568),

 # M510 (FC 1.0, boot3.0 header). Only the unlock, the level speed % fix and the label texts:
 # the official app (BESST) already sets the level assist %, level speed %, speed limit, start
 # pulses and acceleration on these. Boot 90 = Rev_I controllers, boot 89 = Rev_E; a file only
 # flashes on its own bootloader, so the size note compares with the largest file for it.
 # The ride struct is r8 at the throttle-active call (unlock built with RIDE_REG=r8); the level
 # hook is the 0x6300 handler's mapper call (the copy at 0x67AE sits behind a 0x6300 check in
 # the 0x6900 handler and never runs).
 "m510": _m(NAME="M510 48 V (03.2, FC 1.0)", FAMILY="m510", ONLY=M510_ONLY,
    STOCK_FILE="CRX10NC4814i101003.2-28-2230-boot3.0-20220523131321.bin",
    SIZE=92114, HEADER=bytes.fromhex("90698200"), BOOT3=True,
    SIZE_REF=92114, SIZE_WHAT="the largest official file for this controller (M510 03.2)",
    SHA="ecbebc10c4b109098834c1459de82cd41b0f6aed5d103b294ce32b60c5f11c12",
    LABEL=0x1B2D8, CODE_SHA="85d8569c0c07183ebe17a0dc44ace0373a389c9023a9c416d0dc9c1d71280379",
    LABEL_SEND=((None, 20),) + LABEL_SEND_M510,
    LABEL_STOCK=("CRX10NC4814i101003.2", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1B418, CUR_ORIG=bytes.fromhex("00008813013e00008100000069010000"), VCLASS=V48,
    SPEED_GETTER=0xCCD6, SPD_PCT_AT=0x192D0 + 0x38,
    HOOK_LEVEL=(0x66AA, bytes.fromhex("fff725ff")), HOOK_THR_ACTIVE=(0x18EEA, bytes.fromhex("f6f7c8fe")),
    HOOK_THR_TAPER=(0x18F3A, bytes.fromhex("00f0c9f9")), HOOK_FB=(0xA928, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xA7EC, bytes.fromhex("02f06ffa")),
    UNLOCK_BASE=0x1B7B4, UNLOCK_BLOB=UNLOCK_BLOB_M510, UNLOCK_SYMS=UNLOCK_SYMS_M510, VARS_RAM=0x20002394),

 "m510_43": _m(NAME="M510 43 V (02.1.0, FC 1.0)", FAMILY="m510", ONLY=M510_ONLY,
    STOCK_FILE="CRX10NC4316i101002.1.0-28-2230-boot3.0-20220721112544.bin",
    SIZE=92110, HEADER=bytes.fromhex("90698200"), BOOT3=True,
    SIZE_REF=92114, SIZE_WHAT="the largest official file for this controller (M510 03.2)",
    SHA="03fafc4360f584ff74294ebed65d7d23da0c948aa8a3ea41470eb0eb9cbd2b9a",
    LABEL=0x1B2D4, CODE_SHA="ed8d3f1ea19e2f7416214c02b42025b1a06191b749cede62f97724f7514d4dce",
    LABEL_SEND=((None, 22),) + LABEL_SEND_M510,
    LABEL_STOCK=("CRX10NC4316i101002.1.0", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1B414, CUR_ORIG=bytes.fromhex("00008813013e000081000000a2010000"), VCLASS=V43,
    SPEED_GETTER=0xCCD6, SPD_PCT_AT=0x192CC + 0x38,
    HOOK_LEVEL=(0x66AA, bytes.fromhex("fff725ff")), HOOK_THR_ACTIVE=(0x18EE6, bytes.fromhex("f6f7cafe")),
    HOOK_THR_TAPER=(0x18F36, bytes.fromhex("00f0c9f9")), HOOK_FB=(0xA928, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xA7EC, bytes.fromhex("02f06ffa")),
    UNLOCK_BASE=0x1B7B0, UNLOCK_BLOB=UNLOCK_BLOB_M510_43, UNLOCK_SYMS=UNLOCK_SYMS_M510_43, VARS_RAM=0x20002394),

 # Boot 90, 36 V: 16.1 is a forum file (never in this repo; the owner supplies their own). Its
 # unlock functions are 03.2's, its speed taper and run-on code those of 03.1cs / 03.0 June: the
 # same level switch with the integer fault (fixed like 03.2), and the 48-pulse run-on tables.
 "m510_36": _m(NAME="M510 36 V (16.1, FC 1.0)", FAMILY="m510", ONLY=M510_ONLY,
    STOCK_FILE="CRX10NC3619i101016.1-28-2230-boot3.0-20220507172930.bin", FORUM=True,
    SIZE=89318, HEADER=bytes.fromhex("90698200"), BOOT3=True,
    SIZE_REF=92114, SIZE_WHAT="the largest official file for this controller (M510 03.2)",
    SHA="8d9f7d6eecf498f71ff5de55a129292cf533e2936aecff732b8f933229ba4a32",
    LABEL=0x1A7EC, CODE_SHA="2b33136b5ef7f06922cb323e29795386c2cd36cfc373739158a557ca2635f2ea",
    LABEL_SEND=((None, 20),) + LABEL_SEND_M510,
    LABEL_STOCK=("CRX10NC3619i101016.1", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1A92C, CUR_ORIG=bytes.fromhex("00008813013e000081000000ea010000"), VCLASS=V36,
    SPEED_GETTER=0xCCD6, SPD_PCT_AT=0x18764 + 0x38,
    HOOK_LEVEL=(0x66AA, bytes.fromhex("fff725ff")), HOOK_THR_ACTIVE=(0x18366, bytes.fromhex("f7f7a6fb")),
    HOOK_THR_TAPER=(0x183B6, bytes.fromhex("00f0d5f9")), HOOK_FB=(0xA928, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xA7EC, bytes.fromhex("02f06ffa")),
    UNLOCK_BASE=0x1ACC8, UNLOCK_BLOB=UNLOCK_BLOB_M510_36, UNLOCK_SYMS=UNLOCK_SYMS_M510_36, VARS_RAM=0x2000238C),

 "m510e": _m(NAME="M510 48 V (03.0, FC 1.0 Rev_E)", FAMILY="m510", ONLY=M510_ONLY,
    STOCK_FILE="CRX10NC4814i101003.0-28-2230-boot3.0-20220628153910.bin",
    SIZE=88230, HEADER=bytes.fromhex("89458200"), BOOT3=True,
    SIZE_REF=88230, SIZE_WHAT="the largest official file for this controller (M510 Rev_E 03.0, June 2022)",
    SHA="a8d6638b169ed51bd85ebe8b8e5492378a9b68354268d226e9a159097b5ed621",
    LABEL=0x1A3AC, CODE_SHA="bb36d27ad67cce786befded9dd5325104bdbf8f0843fcbbd0ac8e1112df62fcb",
    LABEL_SEND=((None, 20),) + LABEL_SEND_M510,
    LABEL_STOCK=("CRX10NC4814i101003.0", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1A4EC, CUR_ORIG=bytes.fromhex("00008813013e00008100000069010000"), VCLASS=V48,
    SPEED_GETTER=0xCCCE, SPD_PCT_AT=0x18744 + 0x38,
    HOOK_LEVEL=(0x66AA, bytes.fromhex("fff725ff")), HOOK_THR_ACTIVE=(0x1835E, bytes.fromhex("f7f7a6fb")),
    HOOK_THR_TAPER=(0x183AE, bytes.fromhex("00f0c9f9")), HOOK_FB=(0xA928, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xA7EC, bytes.fromhex("02f06bfa")),
    UNLOCK_BASE=0x1A888, UNLOCK_BLOB=UNLOCK_BLOB_M510E, UNLOCK_SYMS=UNLOCK_SYMS_M510E, VARS_RAM=0x20002388),

 # Boot 89, 43 V and 36 V: only 5-level builds exist (05.0 official, 01.0 a forum file). Their own
 # level mapper (display codes -> levels 1-5, walk 6) sits behind the same 0x6300 call, and every
 # other hook has the 9-level shape; the speed taper reads no level speed % (nothing to fix) and
 # takes a third argument (mode, r2), passed on by the unlock's throttle wrapper as on M600.
 # The 43 V 06.0 is 05.0's code at 20 A (a "test" file): 05.0 is the one supported.
 "m510e_43": _m(NAME="M510 43 V (05.0, FC 1.0 Rev_E, 5 levels)", FAMILY="m510", ONLY=M510_ONLY_5, LEVELS=5,
    STOCK_FILE="CRX10NC4318i101005.0-28-2230-boot3.0-20220124140846.bin",
    SIZE=81242, HEADER=bytes.fromhex("89458200"), BOOT3=True,
    SIZE_REF=88230, SIZE_WHAT="the largest official file for this controller (M510 Rev_E 03.0, June 2022)",
    SHA="a91042c924576a1c4ecd2b5a9f3ac66dde1ec9c89564e7587c5c8ee5c5a7af02",
    LABEL=0x18860, CODE_SHA="6dae8d3a406da97f4e21fb4f1d8ae624c6460f3d0cdbd687d76e7ee05785b534",
    LABEL_SEND=((None, 20), (0x7BBE, 18), (0x7D56, 14)),
    LABEL_STOCK=("CRX10NC4318i101005.0", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x189A0, CUR_ORIG=bytes.fromhex("00008813013e000081000000d0010000"), VCLASS=V43,
    SPEED_GETTER=0xB2D2,
    HOOK_LEVEL=(0x8CB0, bytes.fromhex("fff73aff")), HOOK_THR_ACTIVE=(0x164F2, bytes.fromhex("f8f7aaf8")),
    HOOK_THR_TAPER=(0x16544, bytes.fromhex("00f0c8f9")), HOOK_FB=(0x6DCC, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6C90, bytes.fromhex("04f01bfb")),
    UNLOCK_BASE=0x18D3C, UNLOCK_BLOB=UNLOCK_BLOB_M510E_43, UNLOCK_SYMS=UNLOCK_SYMS_M510E_43, VARS_RAM=0x20002364),

 "m510e_36": _m(NAME="M510 36 V (01.0, FC 1.0 Rev_E, 5 levels)", FAMILY="m510", ONLY=M510_ONLY_5, LEVELS=5,
    STOCK_FILE="CRX10NC3619i101001.0-28-2230-boot3.0-20220120144405.bin", FORUM=True,
    SIZE=83350, HEADER=bytes.fromhex("89458200"), BOOT3=True,
    SIZE_REF=88230, SIZE_WHAT="the largest official file for this controller (M510 Rev_E 03.0, June 2022)",
    SHA="aa9450e209975fd1cf45abf12bdd320d22530e010a797f5bbf9d0f9e9f393187",
    LABEL=0x1909C, CODE_SHA="910bcf68dd80aa7992c05b596427c40a8dcc9e470c03d6c696ac7dccb721bef9",
    LABEL_SEND=((None, 20), (0x7BE2, 18), (0x7D7A, 14)),
    LABEL_STOCK=("CRX10NC3619i101001.0", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x191DC, CUR_ORIG=bytes.fromhex("00008813013e000081000000ea010000"), VCLASS=V36,
    SPEED_GETTER=0xBD56,
    HOOK_LEVEL=(0x8ED4, bytes.fromhex("fff73aff")), HOOK_THR_ACTIVE=(0x171BE, bytes.fromhex("f7f784ff")),
    HOOK_THR_TAPER=(0x17210, bytes.fromhex("00f0bcf9")), HOOK_FB=(0x6DCC, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0x6C90, bytes.fromhex("05f05df8")),
    UNLOCK_BASE=0x19578, UNLOCK_BLOB=UNLOCK_BLOB_M510E_36, UNLOCK_SYMS=UNLOCK_SYMS_M510E_36, VARS_RAM=0x20002370),

 # M510 boot 91 (newer FC 1.0 / 1.1 controllers). These files are only on the forum, never in
 # this repo: the owner supplies their own. 04.3 is the 03.2 code; 03.6 and 19.4 have a rewritten
 # speed taper that already computes the level speed % correctly (no fix), the ride struct in
 # r9 at the throttle-active call, and the level mapper's second caller live for 0x6900 frames
 # from device 9 (only the 0x6300 caller is hooked, as on every other build).
 "m510n": _m(NAME="M510 48 V (03.6, FC 1.0 boot 91)", FAMILY="m510", ONLY=M510_ONLY_FIXED,
    STOCK_FILE="CRX10NC4814i101003.6-28-2230-boot3.0-91-20221109142919.bin", FORUM=True,
    SIZE=93302, HEADER=bytes.fromhex("91698200"), BOOT3=True,
    SIZE_REF=93302, SIZE_WHAT="the largest official file for this controller (M510 boot 91, 03.6)",
    SHA="1cfacff8584ecbe93b85bc487ac6ab0116dd993970190a01ea6d51407262e4c6",
    LABEL=0x1B77C, CODE_SHA="926a410be9c82bbad867b3ce25a212f7741dd11cc13279383d105f82ddb5d961",
    LABEL_SEND=((None, 20), (0xC12A, 18), (0xC2A8, 14)),
    LABEL_STOCK=("CRX10NC4814i101003.6", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1B8BC, CUR_ORIG=bytes.fromhex("00008813013e00008100000069010000"), VCLASS=V48,
    SPEED_GETTER=0xD64A,
    HOOK_LEVEL=(0x675C, bytes.fromhex("fff72aff")), HOOK_THR_ACTIVE=(0x18CD4, bytes.fromhex("f7f7b9fb")),
    HOOK_THR_TAPER=(0x18D22, bytes.fromhex("00f0aff9")), HOOK_FB=(0xB3B8, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xB27A, bytes.fromhex("02f0e2f9")),
    UNLOCK_BASE=0x1BC58, UNLOCK_BLOB=UNLOCK_BLOB_M510N, UNLOCK_SYMS=UNLOCK_SYMS_M510N, VARS_RAM=0x2000252C),

 "m510n_43": _m(NAME="M510 43 V (04.3, FC 1.0 boot 91)", FAMILY="m510", ONLY=M510_ONLY,
    STOCK_FILE="CRX10NC4316i101004.3-29-2265-boot3.0-91-20220713142030.bin", FORUM=True,
    SIZE=92534, HEADER=bytes.fromhex("91698200"), BOOT3=True,
    SIZE_REF=93302, SIZE_WHAT="the largest official file for this controller (M510 boot 91, 03.6)",
    SHA="9d46e54af17d01b45d3fe760ac211b33e633d1a8f9444ddda6218de2473674b0",
    LABEL=0x1B47C, CODE_SHA="39dbf7899e6111d30e465cb0193bbc6da7a70d09f7165288a126896f336c09a4",
    LABEL_SEND=((None, 20), (0xB7A2, 18), (0xB920, 14)),
    LABEL_STOCK=("CRX10NC4316i101004.3", "CR X10N.510.FC 1.0", "CR X10N.510.FC"),
    CUR_STRUCT=0x1B5BC, CUR_ORIG=bytes.fromhex("00008813013e000081000000a2010000"), VCLASS=V43,
    SPEED_GETTER=0xCCD2, SPD_PCT_AT=0x19214 + 0x38,
    HOOK_LEVEL=(0x66AA, bytes.fromhex("fff725ff")), HOOK_THR_ACTIVE=(0x18E2E, bytes.fromhex("f6f740fe")),
    HOOK_THR_TAPER=(0x18E7E, bytes.fromhex("00f0c9f9")), HOOK_FB=(0xA98C, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xA850, bytes.fromhex("02f03bfa")),
    UNLOCK_BASE=0x1B958, UNLOCK_BLOB=UNLOCK_BLOB_M510N_43, UNLOCK_SYMS=UNLOCK_SYMS_M510N_43, VARS_RAM=0x2000252C),

 "m510n_36": _m(NAME="M510 36 V (19.4, FC 1.1 boot 91)", FAMILY="m510", ONLY=M510_ONLY_FIXED,
    STOCK_FILE="CRX10NC3619i101019.4-28-2230-boot3.0-91-20220813173135.bin", FORUM=True,
    SIZE=92214, HEADER=bytes.fromhex("91698200"), BOOT3=True,
    SIZE_REF=93302, SIZE_WHAT="the largest official file for this controller (M510 boot 91, 03.6)",
    SHA="49fb8d6fff38b9726759f43ed400163be5a724a6a2b0edb74f5f0c275e7031b6",
    LABEL=0x1B33C, CODE_SHA="41206930693c2f49e86ef6310e059bbc1eda04c0e120a091602711a0ab9e4ef4",
    LABEL_SEND=((None, 20), (0xC11E, 18), (0xC29C, 14)),
    LABEL_STOCK=("CRX10NC3619i101019.4", "CR X10N.510.FC 1.1", "CR X10N.510.FC"),
    CUR_STRUCT=0x1B47C, CUR_ORIG=bytes.fromhex("00008813013e000081000000ea010000"), VCLASS=V36,
    SPEED_GETTER=0xD646,
    HOOK_LEVEL=(0x675C, bytes.fromhex("fff72aff")), HOOK_THR_ACTIVE=(0x18DEA, bytes.fromhex("f7f722fb")),
    HOOK_THR_TAPER=(0x18E38, bytes.fromhex("00f0acf9")), HOOK_FB=(0xB3B0, bytes.fromhex(FB18)),
    HOOK_SPD_FB=(0xB272, bytes.fromhex("02f0e4f9")),
    UNLOCK_BASE=0x1B818, UNLOCK_BLOB=UNLOCK_BLOB_M510N_36, UNLOCK_SYMS=UNLOCK_SYMS_M510N_36, VARS_RAM=0x20002528),

 # New family (2.0): GD32F303 controller, header byte 0 = hardware (0x73 M560 Europe, 0x72 M510 FC 3.0).
 # Owner's files, never committed. Only the unlock (NF_NOTE); hooks: main's first call (start
 # locked), the receive dispatcher's write-frame copy (display level frames), the drive-mode
 # choice and the speed taper; with display feedback or the limit blink also the broadcaster's
 # frame-builder call (NF_BCAST). The emulator sites are in emu/emulators.py NF_SITES.
 "gd560": _nf(NAME="M560 48 V (F801 1.5, 20 Ah)", FAMILY="m560",
    STOCK_FILE="MMG5300C4825F801001.5_20Ah_20241129.bin",
    SIZE=148424, HEADER=bytes.fromhex("73428200"), VCLASS=V48,
    SHA="1bff912c1cf2d2ef1819412f35ae14f84e18b11a3059996e3d555f06e2dccb21",
    NF_HOOKS=dict(nf_boot=(0x08021338, bytes.fromhex("fcf72afd")), nf_write=(0x0800FA2A, bytes.fromhex("00f0adfc")),
                  nf_arbiter=(0x0801AEC6, bytes.fromhex("f0f773ff")), nf_taper=(0x0801AF18, bytes.fromhex("f3f704f9"))),
    NF_BCAST=(0x08010FF8, bytes.fromhex("fff760fe")), NF_LIMITS=0x2000133C,
    UNLOCK_BLOB=UNLOCK_BLOB_GD560, UNLOCK_SYMS=UNLOCK_SYMS_GD560, VARS_RAM=0x20009000,
    SIZE_REF=153544, SIZE_WHAT="the largest official M560 file we know (F802 060.5)"),
 "gd510": _nf(NAME="M510 48 V (F803 82.4, FC 3.0)", FAMILY="m510",
    STOCK_FILE="MMG522C4814F803082.4_202504141.bin",
    SIZE=148376, HEADER=bytes.fromhex("72428200"), VCLASS=V48,
    SHA="60f5d266d8210cb52bef10ee10d5393256479321867a6b5641d7164f6f44d0c1",
    NF_HOOKS=dict(nf_boot=(0x08021304, bytes.fromhex("fcf73efd")), nf_write=(0x0800FA4A, bytes.fromhex("00f0adfc")),
                  nf_arbiter=(0x0801AEBA, bytes.fromhex("f0f789ff")), nf_taper=(0x0801AF0C, bytes.fromhex("f3f71af9"))),
    NF_BCAST=(0x08011018, bytes.fromhex("fff760fe")), NF_LIMITS=0x2000133C,
    UNLOCK_BLOB=UNLOCK_BLOB_GD510, UNLOCK_SYMS=UNLOCK_SYMS_GD510, VARS_RAM=0x20009000,
    SIZE_REF=148376, SIZE_WHAT="the largest official M510 FC 3.0 file we know (this one, F803 82.4)"),
}

# "Stop assist sooner" (owner card 2026-12-18, "Yes, on all builds"). The PAS config block (the
# cadence sensor's config, RUNON_CFG) holds, per speed band (cadence band on the 48-pulse M510
# builds), the time the assist output takes to fade from full to nothing (ms, 8 halfwords) and
# how many cadence edges without pedal force clear the assist (8 bytes; 32 or 48 edges per crank
# turn). The option sets the fade to 500 ms (Bafang's own value on M510 03.0) and the edges to
# half a turn, never above stock; on M510 03.6 it also drops the 5 % floor of its pedalling state
# (target below 0xCD held at 0xCC: bge -> b). (block, ppr, stock fade ms, stock edges)
_E32 = (16, 16, 32, 32, 32, 48, 48, 48)
RUNON_SITES = {
    "m600": (0x1661C, 32, 2000, _E32), "m643": (0x1661C, 32, 2000, _E32), "m636": (0x1661C, 32, 2000, _E32),
    "m600n": (0x164BC, 32, 2000, _E32), "m500": (0x168D4, 32, 2000, _E32),
    "m543": (0x166EC, 32, 2000, (32, 32, 32, 32, 32, 48, 48, 48)), "m536": (0x16690, 32, 2000, _E32),
    "m510": (0x1ABD8, 32, 2000, (48,) * 8), "m510_43": (0x1ABD4, 32, 2000, (48,) * 8),
    "m510_36": (0x19F8C, 48, 500, (48,) * 8),
    "m510n_43": (0x1AD78, 32, 2000, _E32),
    "m510e": (0x19AE0, 48, 500, (48,) * 8), "m510n": (0x1AF14, 48, 3000, (80,) * 8),
    "m510e_43": (0x17FAC, 48, 500, (48,) * 8), "m510e_36": (0x187E0, 48, 500, (48,) * 8),
    "m510n_36": (0x1AAD8, 48, 2000, (48,) * 8),
    "m643n": (0x16D8C, 32, 2000, _E32), "m500n": (0x16BEC, 32, 2000, (32, 32, 32, 32, 32, 48, 48, 48)),
    "m536n": (0x16C20, 32, 2000, (32, 32, 32, 32, 32, 48, 48, 48)),
}
SOONER_MS = 500
for _k, (_cfg, _ppr, _ms, _edges) in RUNON_SITES.items():
    MODELS[_k].update(RUNON_CFG=_cfg, RUNON_PPR=_ppr, RUNON_STOCK=((_ms,) * 8, _edges),
                      RUNON_DOWN=_cfg + (0x3C if _ppr == 32 else 0x4C), RUNON_EDGES=_cfg + (0x8C if _ppr == 32 else 0x9C),
                      FLOOR_AT=None)
MODELS["m510n"].update(FLOOR_AT=0x181CE, FLOOR_ORIG=bytes.fromhex("01da"), FLOOR_NEW=bytes.fromhex("01e0"))

# Throttle options, every old-family build: (the lever's voltage table, its start in volts, the
# register that holds the ride struct at HOOK_THR_ACTIVE, the pedal-assist branch's call of the speed
# taper and its stock bytes, pedal assist's output getter, the M510 byte that switches pedal assist
# off, the level's throttle cap and what the throttle branch multiplies it by (of 4096), the
# throttle's soft start, the pointer to the motor output object). 0: the build has none. M510 gives
# the throttle 100 % on every level.
LEVER_SITES = {
    "m600": (0x170C0, 1.2, "r9", 0x14F98, "00f002f9", 0x9A76, 0, 0xAADE, 4096, 0x157AC, 0x20001EE0),
    "m643": (0x170C0, 1.2, "r9", 0x14F98, "00f002f9", 0x9A76, 0, 0xAADE, 4096, 0x157AC, 0x20001EE0),
    "m636": (0x170C0, 1.2, "r9", 0x14F98, "00f002f9", 0x9A76, 0, 0xAADE, 4096, 0x157AC, 0x20001EE0),
    "m600n": (0x16FA0, 1.3, "r9", 0x1500A, "00f003f9", 0x9B4E, 0, 0xADD6, 4096, 0x153FA, 0x20001EF8),
    "m643n": (0x17874, 1.2, "r9", 0x15516, "00f003f9", 0x9FD2, 0, 0xD096, 4096, 0, 0x200020C8),
    "m500": (0x17378, 1.2, "r9", 0x15250, "00f002f9", 0x9B76, 0, 0xAE46, 4096, 0x15A64, 0x20001EE0),
    "m543": (0x17190, 1.2, "r9", 0x15178, "00f002f9", 0x9B76, 0, 0xADFE, 4096, 0x1587A, 0x20001EE0),
    "m536": (0x17134, 1.2, "r9", 0x150B6, "00f003f9", 0x9A76, 0, 0xAADE, 0xEB8, 0, 0x20001ECC),
    "m500n": (0x176D0, 1.2, "r9", 0x158D8, "00f002f9", 0x9E3A, 0, 0xB0C2, 4096, 0x15CB2, 0x20001F1C),
    "m536n": (0x17704, 1.2, "r9", 0x1590C, "00f002f9", 0x9E3E, 0, 0xB0C6, 4096, 0x15CE6, 0x20001F24),
    "m510": (0x1B658, 1.1, "r8", 0x1916C, "00f0b0f8", 0xC572, 0x2000243C, 0, 4096, 0x196CE, 0x20001CE8),
    "m510_43": (0x1B654, 1.1, "r8", 0x19168, "00f0b0f8", 0xC572, 0x2000243C, 0, 4096, 0x196CA, 0x20001CE8),
    "m510_36": (0x1AB6C, 1.1, "r8", 0x185E8, "00f0bcf8", 0xC572, 0x20002434, 0, 4096, 0, 0x20001CE0),
    "m510e": (0x1A72C, 1.1, "r8", 0x185E0, "00f0b0f8", 0xC572, 0x20002430, 0, 4096, 0x18B92, 0x20001CE0),
    "m510e_43": (0x18BE0, 1.1, "r8", 0x16778, "00f0aef8", 0xB3EE, 0x2000240C, 0, 4096, 0x17120, 0x20001CC0),
    "m510e_36": (0x1941C, 1.1, "r8", 0x17446, "00f0a1f8", 0xBE72, 0x20002418, 0, 4096, 0x17912, 0x20001CCC),
    "m510n": (0x1BAFC, 1.1, "r9", 0x18F24, "00f0aef8", 0xCEEE, 0x200025DD, 0, 4096, 0, 0x20001CEC),
    "m510n_43": (0x1B7FC, 1.1, "r8", 0x190B0, "00f0b0f8", 0xC566, 0x200025D6, 0, 4096, 0x19612, 0x20001CEC),
    "m510n_36": (0x1B6BC, 1.1, "r9", 0x1903C, "00f0aaf8", 0xCEE2, 0x200025D2, 0, 4096, 0, 0x20001CE8),
}
for _k, (_tab, _v, _reg, _ped, _orig, _flag, _off, _cap, _mul, _soft, _out) in LEVER_SITES.items():
    MODELS[_k].update(LEVER_TABLE=_tab, LEVER_STOCK_V=_v, LEVER_REG=_reg, HOOK_PED_TAPER=(_ped, bytes.fromhex(_orig)),
                      LEVER_PEDAL_FN=_flag, LEVER_PEDAL_OFF=_off, LEVER_CAP_FN=_cap, LEVER_CAP_MUL=_mul,
                      LEVER_SOFT_FN=_soft, LEVER_OUTPUT=_out)
# M510: where the ride function reads the speed to see if boost may run (25 km/h or more), and its stock
# bytes. The M510's boost commands 85 % voltage, less than a strong lever, so there the lever keeps it off.
for _k, _at, _orig in (
        ("m510", 0x19096, "f3f71afe"), ("m510_43", 0x19092, "f3f71cfe"), ("m510_36", 0x18512, "f4f7dcfb"),
        ("m510e", 0x1850A, "f4f7dcfb"), ("m510e_43", 0x166A0, "f4f713fe"), ("m510e_36", 0x1736C, "f4f7effc"),
        ("m510n", 0x18E50, "f4f7f7fb"), ("m510n_43", 0x18FDA, "f3f776fe"), ("m510n_36", 0x18F66, "f4f76afb")):
    MODELS[_k].update(HOOK_BOOST=(_at, bytes.fromhex(_orig)))
# M510 03.6 also asks "throttle in use?" outside the ride function. The current limit rises in 1.5 s
# with the throttle and in 0.5 s without (SLEW), and with the throttle the current limiter starts
# fully closed when the motor starts, so the pull comes about 0.1 s later (START).
MODELS["m510n"].update(HOOK_THR_SLEW=(0x12298, bytes.fromhex("fef7d7f8")),
                       HOOK_THR_START=(0x12A4A, bytes.fromhex("fdf7fefc")))
# The main loop's call of the lever function (every 10 ms, the only one) and free RAM, for the automatic
# threshold.
for _k, _at, _orig in (
        ("m600", 0x10CBA, "f9f765fe"), ("m643", 0x10CBA, "f9f765fe"), ("m636", 0x10CBA, "f9f765fe"),
        ("m600n", 0x10D50, "f9f796ff"), ("m643n", 0x1120C, "fbf798fe"), ("m500", 0x10F88, "f9f7b2fe"),
        ("m543", 0x10F40, "f9f7b2fe"), ("m536", 0x10E88, "f9f77efd"), ("m500n", 0x11226, "f9f7a1fe"),
        ("m536n", 0x1122A, "f9f7a1fe"), ("m510", 0x140A6, "fbf73dfd"), ("m510_43", 0x140A6, "fbf73dfd"),
        ("m510_36", 0x13EDE, "fbf73dfd"), ("m510e", 0x13ED6, "fbf73dfd"), ("m510e_43", 0x12662, "fbf745ff"),
        ("m510e_36", 0x13182, "fbf7f5fe"), ("m510n", 0x11D68, "fef7c2fa"), ("m510n_43", 0x13EDA, "fbf73dfd"),
        ("m510n_36", 0x14872, "fbf731fd")):
    MODELS[_k].update(HOOK_LEVER=(_at, bytes.fromhex(_orig)), LEVER_AUTO_RAM=0x1FFFD000)


def init_units(counts):
    return (((counts * VOLT_SCALE) >> 12) * 40) >> 12


def volts_to_counts(v):
    return int(v * 100 * 4096 / VOLT_SCALE + 1e-9)


def counts_to_volts(c):
    return c * VOLT_SCALE / 4096 / 100


def lever_counts(v):
    """The firmware's reading of v volts on the throttle wire, truncated like its own table."""
    return int(v * LEVER_PER_V + 1e-9)


# Inputs recognised by their exact sha256 beyond the seven official files. Each one
# must still pass the label-only check below (same code as its stock build).
KNOWN_INPUTS = {
    "86d4ecd24c87ce4e8ea80abc541114e18358ac2d4f83ce93594e2eb444fbfc6a":
        ("m600", "owner's custom M600 48 V firmware (46.7 code, custom label)"),
}


def read_labels(d, key):
    """The three identification strings of build `key` in image `d`."""
    o = MODELS[key]["LABEL"] - MODELS[key]["IMG_BASE"]
    return [bytes(d[o + 64 * i:o + 64 * (i + 1)]).split(b"\0")[0].decode("ascii", "replace")
            for i in range(3)]


def code_sha(d, key):
    """sha256 of the image with the identification label zeroed (and, on a boot3.0 build, the
    header CRC, which a label edit changes)."""
    o = MODELS[key]["LABEL"] - MODELS[key]["IMG_BASE"]
    m = bytearray(d)
    m[o:o + LABEL_LEN] = bytes(LABEL_LEN)
    if MODELS[key]["BOOT3"]:
        m[CRC_AT:CRC_AT + 2] = bytes(2)
    return hashlib.sha256(m).hexdigest()


def image_crc(d):
    """The boot3.0 header CRC for image `d` (CRC16-XMODEM of everything after the header)."""
    return crc16_xmodem(bytes(d[0x20:]))


def label_problem(text, n):
    """Why `text` can't be a label text that the firmware sends as n characters, or None."""
    if not text.strip():
        return "no text"
    if any(not " " <= c <= "~" for c in text):
        return "plain ASCII only"
    if len(text) > n:
        return "%d characters, at most %d" % (len(text), n)
    return None


def label_field(text, n):
    """The 64-byte field for label text `text`: padded with spaces to the n characters the
    firmware sends, then zeros like stock."""
    return text.encode("ascii").ljust(n, b" ").ljust(LABEL_FIELD, b"\0")


def apply_labels(d, texts):
    """Write the label texts given in `texts` (image order; None keeps that text)."""
    for i, ((opt, what, can), text) in enumerate(zip(LABEL_TEXTS, texts)):
        if text is None:
            continue
        site, n = LABEL_SEND[i]
        if site is not None and d[off(site):off(site) + 2] != bytes([n, 0x20]):          # movs r0, #n
            sys.exit("%s: the %s reply length at 0x%X does not match stock; refusing" % (opt, what, site))
        bad = label_problem(text, n)
        if bad:
            sys.exit("%s: %s" % (opt, bad))
        o = off(LABEL) + LABEL_FIELD * i
        d[o:o + LABEL_FIELD] = label_field(text, n)
        print("label %s: %r at file 0x%X (BESST 0x%04X, sent as %d characters%s)"
              % (what, text, o, can, n, ", padded with %d space%s" % (n - len(text), "s" * (n - len(text) > 1))
                 if len(text) < n else ""))


def identify(d):
    """Classify an input image. Returns a dict with:
      kind  "stock"   the official file (exact sha256)
            "custom"  a known custom file (KNOWN_INPUTS) with stock code
            "label"   stock code with an edited identification label
            "modified" the build is recognised but bytes outside the label differ
            "patched" the build is recognised and already carries a patch block
            "unknown" not one of the supported builds
      key, name, labels (for the first five kinds), note (custom files)."""
    d = bytes(d)
    sha = hashlib.sha256(d).hexdigest()
    cands = [(key, m) for key, m in MODELS.items() if d[:4] == m["HEADER"]]
    for key, m in cands:              # new family: the stock file by size + sha256 (no label to edit yet)
        if m["NF"] and len(d) == m["SIZE"]:
            return dict(kind="stock" if sha == m["SHA"] else "modified", key=key, name=m["NAME"],
                        labels=None, note="", nf=True)
        if m["NF"] and len(d) > m["SIZE"] and d[m["SIZE"]:m["SIZE"] + 3] == b"ULK":   # our unlock appended
            return dict(kind="patched", key=key, name=m["NAME"], labels=None, note="", nf=True)
    cands = [(key, m) for key, m in cands if not m["NF"]]

    def cur_ok(m):
        o = m["CUR_STRUCT"] - FLASH_BASE
        return d[o:o + 16] == m["CUR_ORIG"]

    # 1. a supported build: size + header + current-sense table
    for key, m in cands:
        if len(d) == m["SIZE"] and cur_ok(m):
            info = dict(key=key, name=m["NAME"], labels=read_labels(d, key), note="")
            if sha == m["SHA"]:
                info["kind"] = "stock"
            elif code_sha(d, key) == m["CODE_SHA"]:
                known = KNOWN_INPUTS.get(sha)
                if known and known[0] == key:
                    info["kind"], info["note"] = "custom", known[1]
                else:
                    info["kind"] = "label"
            else:
                info["kind"] = "modified"
            return info
    # 2. already patched: an unlock, throttle or start-window block appended at a supported build's base
    hits = [(key, m) for key, m in cands if len(d) > m["SIZE"]
            and d[off(m["UNLOCK_BASE"]):off(m["UNLOCK_BASE"]) + 3] in (b"ULK", LEVER_MAGIC[:3], START_MAGIC[:3])]
    if hits:
        key, m = next(((k, mm) for k, mm in hits if cur_ok(mm)), hits[0])
        return dict(kind="patched", key=key, name=m["NAME"], labels=read_labels(d, key), note="")
    # 3. size and header of a supported build, but the current table differs (patched in place)
    for key, m in cands:
        if len(d) == m["SIZE"]:
            return dict(kind="modified", key=key, name=FAMILY_NAME[family_of(key)] + " (%d bytes)" % len(d),
                        labels=read_labels(d, key), note="")
    return dict(kind="unknown", key=None, name=None, labels=None, note="")


def detect_model(d):
    """Return (key, exact) for an accepted input, else (None, False).
    Accepted: the official stock file (exact = True) or a copy that differs only
    in its identification label (exact = False)."""
    info = identify(d)
    if info["kind"] in ("stock", "custom", "label"):
        return info["key"], info["kind"] == "stock"
    return None, False


def stock_values(key):
    """Stock values of build `key`, for front ends (GUI fields, hints)."""
    m = MODELS[key]
    only = m["ONLY"] is not None                # M510 and the new family: battery and power values not read
    rec = m["VOLT_REC_ORIG"][0] if not only else None   # rest-cut, rest-back, ride-cut, ride-back
    volts = lambda c: None if only else round(counts_to_volts(c), 1)
    son_v = (counts_to_volts(min(n for n in range(1000, 3000) if init_units(n) > m["SON_IMM"]))
             if m["SON"] else None)
    return dict(
        name=m["NAME"], family=family_of(key), stock_file=m["STOCK_FILE"], size=m["SIZE"],
        only=list(m["ONLY"]) if only else None, nf=m["NF"], level_speed_fix=m["SPD_PCT_AT"] is not None,
        current=m["CUR_STOCK"], current_max=m["CUR_MAX"], current_note=m.get("CUR_NOTE", ""),
        lv_ride=volts(rec and rec[2]), lv_rest=volts(rec and rec[0]),
        lv_back=volts(rec and rec[1]), lv_records_differ=not only and m["VOLT_REC_ORIG"][0] != m["VOLT_REC_ORIG"][1],
        lv_limits=m["VLIM"], volts_class=m["V_RIDE_STOCK"], son=round(son_v, 1) if son_v else None,
        son_note=m.get("SON_NOTE", ""), estimate_v=volts(m["SOC_ORIG"] and m["SOC_ORIG"][0]),
        derate=m["DERATE_OK"], derate_note=m.get("DERATE_NOTE", ""),
        derate_warm=m["DERATE_WARM"] is not None, derate_steps=m.get("CHG_N", 0),
        derate_every=m["CHG_EVERY"], levels=m["LEVELS"],
        boot3=m["BOOT3"], size_ref=m["SIZE_REF"],
        pa=m["PA_OK"], pa_note=m.get("PA_NOTE", ""), pa_deg=15, pa_amps=m.get("PA_AMPS"),
        charge_steps=m.get("CHG_STOCK", CHG_STOCK_3), thr_levels=m["THR_STOCK"], pas_gain=m["GAIN_STOCK"],
        pas_max=m["PMAX_STOCK"], start_window=m["START_CAP"] is not None,
        start_level_caps=bool(m.get("START_LEVEL_CAPS")),
        start_cap=",".join(["100"] * m["LEVELS"]), start_s=START_WIN_STOCK_S if m["START_WIN"] else None,
        start_note=m.get("START_NOTE", ""),
        labels=list(m["LABEL_STOCK"]), label_max=[n for _, n in m["LABEL_SEND"]],
        unlock_size=m["UNLOCK_BASE"] - m["IMG_BASE"] + len(m["UNLOCK_BLOB"]),
        runon_s=max(m["RUNON_STOCK"][0]) / 1000, runon_turns=max(m["RUNON_STOCK"][1]) / m["RUNON_PPR"],
        runon_floor=m["FLOOR_AT"] is not None,
        throttle=m["LEVER_TABLE"] is not None, thr_volts=m["LEVER_STOCK_V"],
        thr_volt_limits=(LEVER_V_MIN, LEVER_V_MAX), thr_start_max=LEVER_START_MAX)


def start_cap_table(pct):
    """Start-window cap table for level 0 and each assist level (of 4096, truncated like the
    level max), or None when every level is 100 %: that is the stock cap, so nothing is written."""
    vals = [4096] + [int(p * 4096 / 100) for p in pct]
    return None if all(v == 4096 for v in vals) else vals


def lever_block_len(key, start=False, pedal=False):
    """Bytes of the throttle block build `key` gets: start = a start strength above 0 %
    (--throttle-start-pct), pedal = --throttle-with-pedal."""
    if pedal:
        m = MODELS[key]
        end = LEVER_SYMS["END_M510" if m["HOOK_BOOST"] else "END_PEDAL"]
        return len(LEVER_CODE) if m["HOOK_THR_SLEW"] else end
    return LEVER_SYMS["END_START"] if start else 0


def output_size(key, unlock=False, start_cap=False, flash=False, display=True, thr_start=False, thr_pedal=False,
                thr_auto=False):
    """Size of the patched file for build `key` (only the appended blocks change it);
    start_cap: a start-window cap table is written (see start_cap_table); flash: the unlock's
    speed-readout flash block (--unlock-speed-flash, only with the unlock); display: the unlock's
    display feedback (off: --no-unlock-display; it adds a block only on the new family, which
    holds the feedback and the blink in one); thr_start, thr_pedal: see lever_block_len; thr_auto: the
    automatic throttle threshold (--throttle-threshold-v 0)."""
    m = MODELS[key]
    n = m["UNLOCK_BASE"] - m["IMG_BASE"] + len(m["UNLOCK_BLOB"]) if unlock else m["SIZE"]
    if unlock and m["NF"]:
        return n + (-n % 8) + len(NF_BCAST_CODE) if display or flash else n
    if unlock and flash:
        n += -n % 4 + len(FLASH_CODE)
    lever = lever_block_len(key, thr_start, thr_pedal)
    if lever:
        n += -n % 4 + lever
    if thr_auto:
        n += -n % 4 + len(LEVER_AUTO_CODE)
    return n + (-n % 4) + start_block_len(m["LEVELS"]) if start_cap else n


def select_model(key):
    globals().update(MODELS[key])
    globals()["MODEL"] = key
    return MODELS[key]


# Variant families, keyed by the header's first byte (0x89 = M600, 0x93 = M600 with the new
# bootloader, 0x88 = M500, 0x92 = M500 Rev. B with the new bootloader). An M510 build names its
# family (FAMILY): its Rev_E header starts with 0x89 like M600.
FAMILY_OF_HW = {0x89: "m600", 0x93: "m600", 0x88: "m500", 0x92: "m500"}


def family_of(key):
    m = MODELS[key]
    return m.get("FAMILY") or FAMILY_OF_HW[m["HEADER"][0]]


FAMILIES = {fam: [k for k in MODELS if family_of(k) == fam] for fam in ("m600", "m500", "m510", "m560")}
FAMILY_NAME = {"m600": "M600", "m500": "M500", "m510": "M510", "m560": "M560"}
# Which variants this build accepts. A single-family app narrows it via set_family();
# left at all seven, the tool is the combined patcher.
ALLOWED = set(MODELS)


def set_family(fam):
    """Restrict this build to one family (used by the per-model apps)."""
    global ALLOWED
    ALLOWED = set(FAMILIES[fam])
    return ALLOWED


select_model("m600")       # import-time default; main() selects by the input file


def off(addr):
    return addr - FLASH_BASE


def movw(rd, imm):
    imm4 = (imm >> 12) & 0xF
    i = (imm >> 11) & 1
    imm3 = (imm >> 8) & 7
    imm8 = imm & 0xFF
    return struct.pack("<HH", 0xF240 | (i << 10) | imm4, (imm3 << 12) | (rd << 8) | imm8)


def movw_r0(imm):
    return movw(0, imm)


def level_list(text, name, lo, hi, conv=float):
    """One value per assist level of the selected build (LEVELS: 5, or 9 on M500 Rev. B)."""
    n = LEVELS
    try:
        v = [conv(x) for x in text.split(",")]
    except ValueError:
        sys.exit("%s: give %d comma-separated numbers" % (name, n))
    if len(v) != n or not all(lo <= x <= hi for x in v):
        sys.exit("%s: give %d values (levels 1-%d), each %s..%s" % (name, n, n, lo, hi))
    return v


def stock_levels(text):
    """A build's stock per-level values ("40,55,70,85,100") as numbers."""
    return [float(x) for x in text.split(",")]


def patch_levels(d, sites, rd, values, what, keep=()):
    """movw rd,#value at each (addr, stock bytes) site; levels in `keep` (indexes) stay stock.
    Every site is checked first, kept ones included."""
    for (addr, orig) in sites:
        if d[off(addr):off(addr) + 4] != orig:
            sys.exit("%s at 0x%X does not match stock bytes; refusing" % (what, addr))
    for i, ((addr, _), v) in enumerate(zip(sites, values)):
        if i not in keep:
            d[off(addr):off(addr) + 4] = movw(rd, v)


def thumb_branch(src, dst, link=True):
    o = dst - (src + 4)
    if o % 2 or not -(1 << 24) <= o < (1 << 24):
        raise ValueError("branch out of range")
    s = (o >> 24) & 1
    j1 = (~((o >> 23) & 1) ^ s) & 1
    j2 = (~((o >> 22) & 1) ^ s) & 1
    return struct.pack("<HH", 0xF000 | (s << 10) | ((o >> 12) & 0x3FF),
                       (0xD000 if link else 0x9000) | (j1 << 13) | (j2 << 11) | ((o >> 1) & 0x7FF))


def branch_target(src, hw):
    """Target of the 32-bit Thumb BL / B.W encoded in the 4 bytes `hw` placed at `src`."""
    hw1, hw2 = struct.unpack("<HH", hw)
    s = (hw1 >> 10) & 1
    i1, i2 = ~(((hw2 >> 13) & 1) ^ s) & 1, ~(((hw2 >> 11) & 1) ^ s) & 1
    o = (s << 24) | (i1 << 23) | (i2 << 22) | ((hw1 & 0x3FF) << 12) | ((hw2 & 0x7FF) << 1)
    return src + 4 + (o - (1 << 25) if s else o)


def cmp_r0_imm(n):
    """cmp.w r0, #n with n as a Thumb-2 modified immediate: 0-255, or an 8-bit value with its
    top bit set shifted left (every even value up to 510)."""
    if 0 <= n <= 0xFF:
        imm12 = n
    else:
        for rot in range(8, 32):
            u = ((n << rot) | (n >> (32 - rot))) & 0xFFFFFFFF
            if 0x80 <= u <= 0xFF:
                imm12 = (rot << 7) | (u & 0x7F)
                break
        else:
            raise ValueError("%d is not a Thumb-2 modified immediate" % n)
    return struct.pack("<HH", 0xF1B0 | ((imm12 >> 11) << 10),
                       0x0F00 | (((imm12 >> 8) & 7) << 12) | (imm12 & 0xFF))


def load_unlock(build_dir):
    if build_dir is None:
        return UNLOCK_BLOB, UNLOCK_SYMS
    suffix = {"m600": "", "m643": "", "m636": "", "m600n": "-m600n", "m500": "-m500",
              "m536": "-m500-36", "m543": "-m500-43", "m510": "-m510", "m510_43": "-m510-43",
              "m510_36": "-m510-36", "m510e": "-m510e", "m510e_43": "-m510e-43", "m510e_36": "-m510e-36",
              "m510n": "-m510n", "m510n_43": "-m510n-43", "m510n_36": "-m510n-36",
              "m643n": "-m643n", "m500n": "-m500n", "m536n": "-m536n", "gd560": "-gd560", "gd510": "-gd510"}[MODEL]
    path = os.path.join(build_dir, "unlock%s" % suffix)
    if not (build_dir and os.path.isfile(path + ".bin") and os.path.isfile(path + ".sym")):
        sys.exit('--unlock-build: no unlock%s.bin and .sym in the folder "%s" (unlock/README.md)' % (suffix, build_dir))
    with open(path + ".bin", "rb") as f:
        blob = f.read()
    syms = {}
    with open(path + ".sym") as f:
        for line in f:
            addr, kind, name = line.split()
            if kind in ("T", "t"):
                syms[name] = int(addr, 16)
    return blob, syms


def unlock_values(a):
    """The unlock's settings from the command line, checked: (cap, code, gap, ulim, code_bits),
    speeds in 0.1 km/h, the code as u / d, the gap in 0.1 s."""
    cap = round(a.throttle_cap_kmh * 10)
    if not 10 <= cap <= 40:
        sys.exit("--throttle-cap-kmh must be 1.0..4.0: the locked throttle fades to zero 2 km/h "
                 "above it and must give nothing from 6 km/h (EU start-up assistance)")
    code = a.unlock_code.strip().lower().replace("+", "u").replace("-", "d")
    if not re.fullmatch(r"[ud]{4,16}", code):
        sys.exit("--unlock-code: 4 to 16 presses, + or u (level up), - or d (level down)")
    if "d" not in code:
        # the blob starts with "last level 0"; the first level the display sends after switch-on
        # (1) then counts as one up press, so a code of only ups typed at once would toggle a
        # press early (emulated). A code with a down press can't match that way.
        sys.exit("--unlock-code needs at least one - (level down): right after switch-on a code "
                 "of only + presses could unlock one press early")
    pos = lo = hi = 0
    for c in code:
        pos += 1 if c == "u" else -1
        lo, hi = min(lo, pos), max(hi, pos)
    if hi - lo > 5:
        sys.exit("--unlock-code needs %d levels between its lowest and highest point; "
                 "a 5-level display has 5" % (hi - lo))
    code_bits = 0
    for c in code:
        code_bits = (code_bits << 1) | (c == "u")
    ulim = round(a.unlock_limit_kmh * 10)
    if not cap < ulim <= 3000:
        sys.exit("--unlock-limit-kmh must be above the throttle cap and at most 300")
    gap = round(a.unlock_gap_s * 10)
    if not 5 <= gap <= 255:
        sys.exit("--unlock-gap-s must be 0.5..25.5")
    return cap, code, gap, ulim, code_bits


def unlock_blob(a):
    """The unlock blob and its symbols, checked: linked at UNLOCK_BASE, with its config block."""
    blob, syms = load_unlock(a.unlock_build)
    if syms.get("CFG") != UNLOCK_BASE or blob[:4] != UNLOCK_MAGIC or len(blob) < 12:
        sys.exit("unlock blob is not linked at 0x%X or has no config block" % UNLOCK_BASE)
    return blob, syms


def apply_unlock(d, a):
    blob, syms = unlock_blob(a)
    for name in ("hook_level", "thr_active", "thr_taper", "speed_limit_get", "fb_limit"):
        if name not in syms:
            sys.exit("unlock blob lacks symbol " + name)
    sites = [HOOK_LEVEL, HOOK_THR_ACTIVE, HOOK_THR_TAPER, (SPEED_GETTER, SPEED_GETTER_ORIG)]
    if not a.no_unlock_display:
        sites.append(HOOK_FB)
    if a.unlock_speed_flash:
        sites.append(HOOK_SPD_FB)
    for addr, orig in sites:
        if d[off(addr):off(addr) + len(orig)] != orig:
            sys.exit("hook site 0x%X does not match stock bytes; refusing" % addr)

    cap, code, gap, ulim, code_bits = unlock_values(a)
    blob = bytearray(blob)
    struct.pack_into("<HBBHH", blob, 4, cap, len(code), gap, ulim, code_bits)

    pad = off(UNLOCK_BASE) - len(d)
    if pad < 0 or pad > 3:
        sys.exit("unexpected image end")
    d += b"\xff" * pad + blob

    put = lambda addr, data: d.__setitem__(slice(off(addr), off(addr) + len(data)), data)
    put(HOOK_LEVEL[0], thumb_branch(HOOK_LEVEL[0], syms["hook_level"]))
    put(HOOK_THR_ACTIVE[0], thumb_branch(HOOK_THR_ACTIVE[0], syms["thr_active"]))
    put(HOOK_THR_TAPER[0], thumb_branch(HOOK_THR_TAPER[0], syms["thr_taper"]))
    put(SPEED_GETTER, thumb_branch(SPEED_GETTER, syms["speed_limit_get"], link=False))
    if not a.no_unlock_display:
        put(HOOK_FB[0], thumb_branch(HOOK_FB[0], syms["fb_limit"])
            + bytes.fromhex("e272120a2273") + NOP * 4)
    print("unlock: %d bytes at flash 0x%X (file 0x%X), throttle cap %.1f km/h when locked,"
          " unlocked limit %.1f km/h, code %s (%s), gap < %.1f s, display feedback %s"
          % (len(blob), UNLOCK_BASE, off(UNLOCK_BASE), cap / 10, ulim / 10,
             code.replace("u", "+").replace("d", "-"), code, gap / 10, "off" if a.no_unlock_display else "on"))
    if a.unlock_speed_flash:
        d += b"\xff" * (-len(d) % 4)
        base = FLASH_BASE + len(d)
        block = bytearray(FLASH_CODE)
        struct.pack_into("<III", block, FLASH_POOL, VARS_RAM, UNLOCK_BASE,
                         branch_target(HOOK_SPD_FB[0], HOOK_SPD_FB[1]) | 1)
        d += block
        put(HOOK_SPD_FB[0], thumb_branch(HOOK_SPD_FB[0], base))
        print("limit blink on change: after each lock or unlock the speed readout shows the new limit "
              "for about 1.5 s (%d broadcasts); %d bytes at flash 0x%X (file 0x%X), called from file 0x%X"
              % (FLASH_FRAMES, len(block), base, off(base), off(HOOK_SPD_FB[0])))


def apply_level_speed_fix(d, with_unlock):
    """M510: the speed taper multiplies the limit by the level's speed % before dividing by 100
    (stock divides first, so below 100 % gives a limit of 0). See SPD_PCT_NEW."""
    o = off(SPD_PCT_AT)
    if d[o:o + len(SPD_PCT_ORIG)] != SPD_PCT_ORIG:
        sys.exit("level speed %% switch at 0x%X does not match stock bytes; refusing" % SPD_PCT_AT)
    d[o:o + len(SPD_PCT_NEW)] = SPD_PCT_NEW
    print("level speed %%: a level below 100 %% now helps up to that %% of the speed limit (stock: "
          "no help), as Bafang's own fix in 03.6 and 19.4 (file 0x%X)%s"
          % (o, "; part of the unlock: the level speed % also scales the unlocked limit" if with_unlock else ""))


def apply_stop_sooner(d):
    """Shorter assist run-on: the fade-out time table to SOONER_MS and the edge-count table to half
    a crank turn (never above stock), and on M510 03.6 no 5 % floor. See RUNON_SITES."""
    down, edges = off(RUNON_DOWN), off(RUNON_EDGES)
    ms, n = RUNON_STOCK
    if struct.unpack_from("<8H", d, down) != ms or tuple(d[edges:edges + 8]) != n:
        sys.exit("assist fade/edge tables at 0x%X do not match stock bytes; refusing" % RUNON_CFG)
    half = RUNON_PPR // 2
    struct.pack_into("<8H", d, down, *(min(v, SOONER_MS) for v in ms))
    d[edges:edges + 8] = bytes(min(v, half) for v in n)
    floor = ""
    if FLOOR_AT:
        o = off(FLOOR_AT)
        if d[o:o + 2] != FLOOR_ORIG:
            sys.exit("assist floor site at 0x%X does not match stock bytes; refusing" % FLOOR_AT)
        d[o:o + 2] = FLOOR_NEW
        floor = "; the 5 % assist floor is gone"
    turns = ("%.2f" % (max(n) / RUNON_PPR)).rstrip("0").rstrip(".")
    print("stop assist sooner: with no pedal force the assist fades out over %.1f s (stock %.1f s) and stops "
          "after half a crank turn (stock up to %s turn%s)%s (file 0x%X, 0x%X)"
          % (min(max(ms), SOONER_MS) / 1000, max(ms) / 1000, turns, "" if turns == "1" else "s",
             floor, down, edges))


def lever_table(d):
    """File offset of the lever's voltage table, after checking that it is stock."""
    o, s = off(LEVER_TABLE), lever_counts(LEVER_STOCK_V)
    if struct.unpack_from("<9i", d, o) != (0, LEVER_LOW, LEVER_HIGH, s, LEVER_FULL, LEVER_FULL - s, 2573, 55, -55):
        sys.exit("throttle voltage table at 0x%X does not match stock bytes; refusing" % LEVER_TABLE)
    return o


def apply_lever_threshold(d, v):
    """--throttle-threshold-v above 0: the voltage on the throttle wire where the throttle starts. The
    lever's table gets the new start and the new span up to full throttle (3.8 V, unchanged). At 0.4 V
    and less the low wire-fault limit has to go too: the firmware ignores the lever below it."""
    if not LEVER_V_LEAST <= v <= LEVER_V_MAX:
        sys.exit("--throttle-threshold-v: need %g to %g V (stock here %g V), or 0 for automatic"
                 % (LEVER_V_LEAST, LEVER_V_MAX, LEVER_STOCK_V))
    o, new = lever_table(d), lever_counts(v)
    low = ""
    if new <= LEVER_LOW:
        struct.pack_into("<i", d, o + 0x04, -1)
        low = "; the 0.4 V limit for a broken wire is off (file 0x%X)" % (o + 0x04)
    struct.pack_into("<i", d, o + 0x0C, new)
    struct.pack_into("<i", d, o + 0x14, LEVER_FULL - new)
    print("throttle threshold: %g V on the throttle wire, %d counts at file 0x%X (stock %g V = %d); full throttle "
          "stays at 3.8 V%s" % (v, new, o + 0x0C, LEVER_STOCK_V, lever_counts(LEVER_STOCK_V), low))


def apply_lever_auto(d):
    """--throttle-threshold-v 0: LEVER_AUTO_CODE after the image and every throttle and unlock block. It
    measures the released lever while the bike is on and starts the throttle just above it."""
    lever_table(d)
    addr, orig = HOOK_LEVER
    if d[off(addr):off(addr) + 4] != orig:
        sys.exit("throttle site 0x%X does not match stock bytes; refusing" % addr)
    d += b"\xff" * (-len(d) % 4)
    base = FLASH_BASE + len(d)
    block = bytearray(LEVER_AUTO_CODE)
    struct.pack_into("<3I", block, LEVER_AUTO_POOL, LEVER_AUTO_RAM, LEVER_TABLE, branch_target(addr, orig) | 1)
    d += block
    d[off(addr):off(addr) + 4] = thumb_branch(addr, base + len(LEVER_MAGIC))
    print("throttle threshold: automatic, %g V above the released lever (from %g V up to the stock %g V); full "
          "throttle stays at 3.8 V; %d bytes at flash 0x%X (file 0x%X), called from file 0x%X"
          % (*LEVER_AUTO_V, LEVER_STOCK_V, len(block), base, off(base), off(addr)))


def apply_lever(d, pct, pedal, syms):
    """The throttle block (LEVER_CODE) after the image and the unlock's blocks. pct: the start
    strength (0 = stock); pedal: with the pedal-assist part; syms: the unlock's symbols ({} without
    it): the block then calls the unlock's throttle functions, which its hooks held until now."""
    if not 0 <= pct <= LEVER_START_MAX:
        sys.exit("--throttle-start-pct: need 0 to %g %% (stock 0)" % LEVER_START_MAX)
    start = max(1, int(pct * 4096 / 100)) if pct else 0
    hooks = [(HOOK_THR_ACTIVE, "thr_active", "lever_active_" + LEVER_REG if pedal else "lever_start")]
    if pedal:
        hooks += [(HOOK_THR_TAPER, "thr_taper", "lever_throttle"), (HOOK_PED_TAPER, None, "lever_pedal")]
        hooks += [(h, None, name) for h, name in ((HOOK_BOOST, "lever_boost"), (HOOK_THR_SLEW, "lever_alone"),
                                                  (HOOK_THR_START, "lever_alone")) if h]
    now = {}                                         # what each call goes to now
    for (addr, orig), name, entry in hooks:
        want = thumb_branch(addr, syms[name]) if name in syms else orig
        if d[off(addr):off(addr) + 4] != want:
            sys.exit("throttle site 0x%X does not match stock bytes; refusing" % addr)
        now[entry] = branch_target(addr, want) | 1
    fn = lambda addr: addr | 1 if addr else 0
    block = bytearray(LEVER_CODE[:lever_block_len(MODEL, True, pedal)])
    struct.pack_into("<2I", block, LEVER_SYMS["POOL"], now[hooks[0][2]], start)
    if pedal:
        struct.pack_into("<9I", block, LEVER_SYMS["POOL2"], VARS_RAM + 8, fn(LEVER_PEDAL_FN), LEVER_PEDAL_OFF,
                         now["lever_throttle"], now["lever_pedal"], fn(LEVER_CAP_FN), LEVER_CAP_MUL, fn(LEVER_SOFT_FN),
                         LEVER_OUTPUT)
        if HOOK_BOOST:
            struct.pack_into("<I", block, LEVER_SYMS["POOL3"], now["lever_boost"])
        if HOOK_THR_SLEW:
            struct.pack_into("<I", block, LEVER_SYMS["POOL4"], now["lever_alone"])
    d += b"\xff" * (-len(d) % 4)
    base = FLASH_BASE + len(d)
    d += block
    for (addr, _), _, entry in hooks:
        d[off(addr):off(addr) + 4] = thumb_branch(addr, base + LEVER_SYMS[entry])
    what = []
    if pct:
        what.append("throttle start strength %g %%" % pct)
    if pedal:
        what.append("pedal assist stays on with the throttle (the motor gives the stronger of the two)")
    print("%s: %d bytes at flash 0x%X (file 0x%X), called from file %s"
          % ("; ".join(what), len(block), base, off(base), ", ".join("0x%X" % off(h[0][0]) for h in hooks)))


def apply_phase_advance(d, a):
    if not PA_OK:
        sys.exit("--phase-advance-* not available: %s" % PA_NOTE)
    if a.phase_advance_deg is not None:
        n = a.phase_advance_deg
        if not 0 <= n <= 25:
            sys.exit("--phase-advance-deg: need 0..25 degrees (0 disables it)")
        if d[off(PA_MOVS):off(PA_MOVS) + 2] != PA_MOVS_ORIG or \
           d[off(PA_RSBS):off(PA_RSBS) + 4] != PA_RSBS_ORIG:
            sys.exit("phase-advance angle site does not match stock bytes; refusing")
        d[off(PA_MOVS)] = n                       # movs r0,#n
        d[off(PA_RSBS) + 2] = n                   # rsbs.w r0,r0,#n (imm8 low byte)
        print("phase advance (RISKY): max angle %d deg (stock 15; 0 = off) at file 0x%X/0x%X"
              % (n, off(PA_MOVS), off(PA_RSBS)))
    if a.phase_advance_amps is not None:
        amps = a.phase_advance_amps
        if not 1.0 <= amps <= 60.0:
            sys.exit("--phase-advance-amps: need 1..60 A")
        addr, orig = PA_IFULL
        if d[off(addr):off(addr) + 4] != orig:
            sys.exit("phase-advance current site does not match stock bytes; refusing")
        counts = round(amps * 100)
        d[off(addr):off(addr) + 4] = movw(1, counts)
        print("phase advance (RISKY): full angle at %.1f A (stock %.1f A) at file 0x%X"
              % (amps, PA_AMPS, off(addr)))


def apply_start_cap(d, pct):
    """Cap the start window (the first seconds of pedalling) at a per-level table: append the
    routine and table after the image (after the unlock block if there is one) and call it
    from the window's own cap site."""
    if not START_CAP:
        sys.exit("--start-window-max-pct: %s" % START_NOTE)
    o = off(START_CAP)
    if d[o:o + len(PAS_L5_CAP_ORIG)] != PAS_L5_CAP_ORIG:
        sys.exit("start-window cap at 0x%X does not match stock bytes; refusing" % START_CAP)
    vals = start_cap_table(pct)
    if vals is None:
        print("start-window cap: 100 % on every level is the stock cap; nothing changed")
        return
    d += b"\xff" * (-len(d) % 4)
    base = FLASH_BASE + len(d)
    d += START_MAGIC + start_cap_code(LEVELS) + struct.pack("<%dH" % len(vals), *vals)
    d[o:o + len(PAS_L5_CAP_ORIG)] = thumb_branch(START_CAP, base + len(START_MAGIC)) + NOP * 5
    print("start window (first seconds of pedalling) capped per level: %s; %d bytes at flash 0x%X "
          "(file 0x%X), called from file 0x%X"
          % (", ".join("L%d %g%%" % (i + 1, p) for i, p in enumerate(pct)), start_block_len(LEVELS), base,
             off(base), o))


def apply_start_window_len(d, secs):
    """Set how long the start window lasts (0.1 s steps). 0 removes it: the idle state then goes
    straight to normal riding, with the byte M500 48 V has there."""
    o, oi = off(START_WIN), off(START_IDLE)
    if d[o:o + 4] != START_WIN_ORIG or d[oi:oi + len(START_IDLE_ORIG)] != START_IDLE_ORIG:
        sys.exit("start window at 0x%X / 0x%X does not match stock bytes; refusing" % (START_WIN, START_IDLE))
    n = round(secs * 10) * 10                              # calls of 10 ms
    if n == 0:
        d[oi] = 0x02
        print("start window: off (0 s); pedalling goes straight to normal riding, as on M500 48 V "
              "(movs r0,#2 at file 0x%X)" % oi)
    else:
        d[o:o + 4] = cmp_r0_imm(n)
        print("start window: %.1f s (%d calls of 10 ms; stock %.1f s) at file 0x%X"
              % (n / 100, n, START_WIN_STOCK_S, o))


def parse_charge_steps(text, n, stock):
    """([T1..Tn], [P1..Pn]) from "T1:P1,...,Tn:Pn" (charge % falling, power %), or exit."""
    try:
        steps = [tuple(float(x) for x in st.split(":")) for st in text.split(",")]
        if len(steps) != n or any(len(st) != 2 for st in steps):
            raise ValueError
    except ValueError:
        sys.exit("--charge-steps: give %d steps T1:P1,...,T%d:P%d (stock %s)" % (n, n, n, stock))
    ts, ps = [t for t, _ in steps], [p for _, p in steps]
    if not all(t == int(t) for t in ts):
        sys.exit("--charge-steps: charge points must be whole percents")
    ts = [int(t) for t in ts]
    if not (ts[0] <= 99 and ts[-1] >= 1 and all(x > y for x, y in zip(ts, ts[1:]))):
        sys.exit("--charge-steps: need 99 >= T1 > %s >= 1" % " > ".join("T%d" % i for i in range(2, n + 1)))
    if not all(0 <= p <= 100 for p in ps):
        sys.exit("--charge-steps: power caps must be 0..100")
    return ts, ps


def charge_step_bytes(ts, caps):
    """New bytes for CHG_STEP_SITES, in site order. Step i caps the power at caps[i] for a charge
    from ts[i+1] + 1 to ts[i] %: "subs r0,#(ts[i+1] + 1); cmp r0,#(ts[i] - ts[i+1])"; the last
    step is "cmp r0,#(ts[-1] + 1)" (charge up to ts[-1], 0 % included: the 0 % stop follows).
    Site kinds: a "subs3" site (the 3-bit "subs r0,r0,#k") keeps that form while k fits; a "cap"
    site (a cmp.w/mov.w pair, CHG_CAP) stays stock at its stock cap, otherwise it becomes the
    movw/cmp/blt/movs pattern of the others. So the stock values give the stock bytes back."""
    n, out, it = len(caps), [], iter(CHG_STEP_SITES)
    for i, cap in enumerate(caps):
        if i < n - 1:
            k = ts[i + 1] + 1
            kind = next(it)[2]
            out.append(struct.pack("<H", 0x1E00 | (k << 6)) if kind == "subs3" and k <= 7 else bytes([k, 0x38]))
            next(it)
            out.append(bytes([ts[i] - ts[i + 1], 0x28]))
        else:
            next(it)
            out.append(bytes([ts[i] + 1, 0x28]))
        if next(it)[2] == "cap":
            cap_orig, tail, stock = CHG_CAP
            out.append(cap_orig if cap == stock else movw(0, cap) + tail)
        else:
            out.append(movw(0, cap))
    return out


def crc16_xmodem(data):
    """CRC16-XMODEM (polynomial 0x1021, start 0): the boot3.0 controller header (and the
    display image header) use it. binascii.crc_hqx is the same CRC, in C."""
    return binascii.crc_hqx(bytes(data), 0)


# What a new-family build takes on the command line: the files and the app's family.
NF_ARGS = ("inp", "out", "family")


def apply_unlock_nf(d, a):
    """The unlock on a new-family build: the blob after the image, a bl to it at each NF_HOOKS
    site. Display feedback (on unless --no-unlock-display) and the limit blink
    (--unlock-speed-flash): the NF_BCAST_CODE block right after the blob, called from the
    broadcaster (NF_BCAST); with both off the file is the unlock alone."""
    blob, syms = unlock_blob(a)
    o = lambda addr: addr - IMG_BASE
    flags = (0 if a.no_unlock_display else NF_FEEDBACK) | (NF_BLINK if a.unlock_speed_flash else 0)
    sites = list(NF_HOOKS.items()) + ([("nf_bcast", NF_BCAST)] if flags else [])
    for name, (addr, orig) in sites:
        if name in NF_HOOKS and name not in syms:
            sys.exit("unlock blob lacks symbol " + name)
        if name in NF_HOOKS and (syms[name] & 1 or not UNLOCK_BASE + 12 <= syms[name] < UNLOCK_BASE + len(blob)):
            sys.exit("unlock blob symbol %s (0x%X) is not code inside the blob; refusing" % (name, syms[name]))
        if d[o(addr):o(addr) + len(orig)] != orig:
            sys.exit("hook site 0x%X does not match stock bytes; refusing" % addr)
    cap, code, gap, ulim, code_bits = unlock_values(a)
    blob = bytearray(blob)
    struct.pack_into("<HBBHH", blob, 4, cap, len(code), gap, ulim, code_bits)
    pad = o(UNLOCK_BASE) - len(d)
    if pad < 0 or pad > 3:
        sys.exit("unexpected image end")
    d += b"\xff" * pad + blob
    for name, (addr, _) in NF_HOOKS.items():
        d[o(addr):o(addr) + 4] = thumb_branch(addr, syms[name])
    print("unlock: %d bytes at flash 0x%X (file 0x%X), throttle cap %.1f km/h when locked,"
          " unlocked limit %.1f km/h, code %s (%s), gap < %.1f s, display feedback %s"
          % (len(blob), UNLOCK_BASE, o(UNLOCK_BASE), cap / 10, ulim / 10,
             code.replace("u", "+").replace("d", "-"), code, gap / 10, "off" if a.no_unlock_display else "on"))
    if flags:
        d += bytes(-len(d) % 8)           # (a built blob already ends 8-byte aligned)
        base = IMG_BASE + len(d)
        site, orig = NF_BCAST
        block = bytearray(NF_BCAST_CODE)
        struct.pack_into("<IIIII", block, NF_BCAST_POOL, VARS_RAM, UNLOCK_BASE, NF_LIMITS,
                         branch_target(site, orig) | 1, flags)
        d += block
        d[o(site):o(site) + 4] = thumb_branch(site, base)
        print("%s: %d bytes at flash 0x%X (file 0x%X), called from file 0x%X"
              % (" and ".join(w for w, on in (
                  ("display feedback (the display's Information > Speed Limit shows the unlocked limit "
                   "while unlocked)", flags & NF_FEEDBACK),
                  ("limit blink on change (after each lock or unlock the speed readout shows the new limit "
                   "for about 1.5 s, %d broadcasts)" % NF_BCAST_FRAMES, flags & NF_BLINK)) if on),
                 len(block), base, o(base), o(site)))
        print("  (new in 2.1.0 and not yet tried on a bike on this motor; --no-unlock-display without"
              " --unlock-speed-flash leaves it out: the unlock alone, as from 2.0.0)")


def settings_need_unlock(a, given):
    """Refuse an unlock setting without --unlock: alone it changes nothing, so the output would be
    a plain copy that looks patched. given: the arguments on the command line."""
    alone = ["--" + k.replace("_", "-") for k in given if k in UNLOCK_ARGS[1:]]
    if alone and not a.unlock:
        sys.exit("%s: only with --unlock" % ", ".join(alone))


def main_nf(a, d, given):
    """The new family (M560, M510 FC 3.0): only the unlock (NF_NOTE); with no options the output
    is an exact copy of the stock input (identify() took only the official file, by sha256).
    given: the arguments on the command line (parsed with no defaults)."""
    takes = NF_ARGS + (UNLOCK_ARGS if "unlock" in ONLY else ())
    bad = ["--" + k.replace("_", "-") for k in given if k not in takes]
    if bad:
        sys.exit("%s: not available, %s" % (", ".join(bad), NF_NOTE))
    settings_need_unlock(a, given)
    print("model: %s  [official stock file]" % NAME)
    was = struct.unpack_from(">H", d, CRC_AT)[0]
    if a.unlock:
        apply_unlock_nf(d, a)
        struct.pack_into(">H", d, CRC_AT, image_crc(d))
    print("new-bootloader header: CRC16 0x%04X at file 0x%X (input 0x%04X)"
          % (struct.unpack_from(">H", d, CRC_AT)[0], CRC_AT, was))
    with open(a.out, "wb") as f:
        f.write(d)
    print("wrote", a.out)
    if len(d) > SIZE_REF:
        print("note: %d bytes is %d more than %s (%d B); the bootloader might refuse a file this big"
              % (len(d), len(d) - SIZE_REF, SIZE_WHAT, SIZE_REF))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--current-amps", type=float, help="battery current limit (A)")
    ap.add_argument("--speed-cap-kmh", type=float, help="fixed speed limit (km/h)")
    ap.add_argument("--battery-derate", choices=("warm", "off"), help="charge derate behaviour")
    ap.add_argument("--charge-steps", metavar="T1:P1,T2:P2,...",
                    help="charge derate steps, charge %% : power %% (3 steps for a battery without "
                         "Bafang data; M600 46.2.yy: 4 steps for every battery)")
    ap.add_argument("--low-voltage-cut", metavar="R,S,B", help="riding,rest,back-on volts")
    ap.add_argument("--switch-on-empty", type=float, metavar="V", help="switch-on 0%% voltage")
    ap.add_argument("--throttle-level-pct", metavar="P1,..,P5",
                    help="throttle power cap per level, %% (nine values on M500 Rev. B, as for the "
                         "other per-level options)")
    ap.add_argument("--throttle-threshold-v", type=float, metavar="V",
                    help="throttle threshold: below this voltage on the throttle wire the lever does nothing, 0-3.0 "
                         "(stock 1.2; M600 46.2.yy 1.3, M510 1.1). 0 = automatic: just above what the released "
                         "lever gives (0.85 up to stock), measured after each switch-on. Any other value is fixed: keep it at least "
                         "0.1 V above what the released lever gives, or the motor stays off with error 05, or it "
                         "pushes without the lever being touched")
    ap.add_argument("--throttle-start-pct", type=float, metavar="S",
                    help="throttle start strength: how much the throttle gives right after its threshold, 0-50 %% "
                         "of full (stock 0)")
    ap.add_argument("--throttle-with-pedal", action="store_true",
                    help="keep pedal assist on while the throttle is used: the motor gives the stronger of "
                         "the two (stock: the throttle switches pedal assist off). On the M500 and M600 the "
                         "display's boost then also works with both; on the M510 the throttle still switches "
                         "boost off (except while locked)")
    ap.add_argument("--pas-level-gain", metavar="G1,..,G5", help="assist strength per level, 1-60")
    ap.add_argument("--pas-level-max-pct", metavar="M1,..,M5", help="assist maximum per level, %%")
    ap.add_argument("--start-window-max-pct", metavar="M1,..,M5",
                    help="cap the start window (first seconds of pedalling) per level, %% "
                         "(stock none = 100); not on M500 48 V 15.8 and 36 V 17.7")
    ap.add_argument("--start-window-s", type=float, metavar="S",
                    help="start window length, 0-5 s in 0.1 s steps (stock 3.0; 0 = none, as on "
                         "M500 48 V); not on M500 48 V 15.8 and 36 V 17.7")
    ap.add_argument("--phase-advance-deg", type=int, metavar="DEG",
                    help="RISKY: motor phase-advance max angle, 0-25 (0 = off)")
    ap.add_argument("--phase-advance-amps", type=float, metavar="A",
                    help="RISKY: battery current at which the angle is full")
    ap.add_argument("--unlock", action="store_true",
                    help="key-code unlock: every switch-on starts locked, with the normal speed limit; the "
                         "code on the + and - buttons unlocks, and locks again")
    ap.add_argument("--throttle-cap-kmh", type=float, default=4.0, metavar="KMH",
                    help="with --unlock: how fast the throttle works while locked, 1.0-4.0 (default 4)")
    ap.add_argument("--unlock-limit-kmh", type=float, default=99.0, metavar="KMH",
                    help="with --unlock: the speed limit while unlocked, above the locked throttle's, up to 300 "
                         "(default 99)")
    ap.add_argument("--unlock-code", default="uuuudddduuuudddd", metavar="CODE",
                    help="with --unlock: 4-16 short presses, at least one down: + or u = level up, - or d = level "
                         "down (default ++++----++++----); write --unlock-code=-... when it starts with -")
    ap.add_argument("--unlock-gap-s", type=float, default=3.0, metavar="S",
                    help="with --unlock: longest pause between two presses, 0.5-25.5 s (default 3)")
    ap.add_argument("--no-unlock-display", action="store_true",
                    help="with --unlock: leave out the active limit in the display's settings (Information > "
                         "Speed Limit)")
    ap.add_argument("--unlock-speed-flash", action="store_true",
                    help="with --unlock: after each lock or unlock the display's speed readout shows "
                         "the new limit for about 1.5 s")
    ap.add_argument("--unlock-build", metavar="DIR",
                    help="with --unlock: take the unlock from DIR, a fresh build of unlock/ (unlock/README.md)")
    ap.add_argument("--stop-assist-sooner", action="store_true",
                    help="when you stop pushing the pedals, the assist fades out in 0.5 s and stops after "
                         "half a crank turn (stock: up to 2-3 s and 1-1.7 turns)")
    ap.add_argument("--level-speed-fix", action="store_true",
                    help="M510: a level whose speed %% (set in BESST) is below 100 keeps helping, up to "
                         "that %% of the speed limit (stock: it stops helping), as Bafang's own fix in 03.6 "
                         "and 19.4; always on with --unlock")
    for opt, what, _ in LABEL_TEXTS:
        ap.add_argument(opt, metavar="TEXT",
                        help="the %s name BESST shows: plain characters (no accents), up to the "
                             "original name's length; a shorter name is filled with spaces" % what)
    ap.add_argument("--family", choices=("m600", "m500", "m510", "m560"),
                    help="accept only this motor family (the per-model apps set it)")
    a = ap.parse_args(argv)
    if a.family:
        set_family(a.family)

    same = os.path.normcase(os.path.abspath(a.out)) == os.path.normcase(os.path.abspath(a.inp))
    if same or (os.path.exists(a.out) and os.path.samefile(a.out, a.inp)):
        sys.exit("output file must differ from the input file (keep the stock file)")
    if a.charge_steps is not None and a.battery_derate:
        sys.exit("--charge-steps and --battery-derate both change the charge derate; pick one")
    if a.unlock and a.speed_cap_kmh is not None:
        sys.exit("--unlock and --speed-cap-kmh both patch the speed-limit getter; pick one")

    with open(a.inp, "rb") as f:
        d = bytearray(f.read())
    in_crc = image_crc(d)             # what the input's own header CRC should be (boot3.0)
    info = identify(d)
    kind, key = info["kind"], info["key"]
    if kind == "unknown":
        sys.exit("not a supported stock firmware (size/header/current-table mismatch). Supported: "
                 + "; ".join("%s (%d B)" % (MODELS[k]["STOCK_FILE"], MODELS[k]["SIZE"])
                             for k in MODELS if k in ALLOWED))
    if kind == "patched":
        sys.exit("this %s file is already patched (it carries a patch block); open the unmodified "
                 "stock file" % info["name"])
    if kind == "modified" and info.get("nf"):
        sys.exit("this %s file is not stock: some bytes differ. Only the unmodified official file is "
                 "accepted for this motor" % info["name"])
    if kind == "modified":
        sys.exit("this %s file is not stock: bytes outside the identification label differ. Only the "
                 "official stock file or a copy with an edited label is accepted" % info["name"])
    if key not in ALLOWED:
        fam = family_of(key)
        sys.exit("this is an %s firmware (%s); use the %s app"
                 % (FAMILY_NAME[fam], MODELS[key]["NAME"], FAMILY_NAME[fam]))
    select_model(key)
    for act in ap._actions:           # parse again with no defaults: what is left was given
        act.default = argparse.SUPPRESS
    typed = vars(ap.parse_args(argv))
    if NF:
        return main_nf(a, d, typed)
    settings_need_unlock(a, typed)
    if ONLY:
        given = [o for o, on in (("--current-amps", a.current_amps is not None),
                                 ("--speed-cap-kmh", a.speed_cap_kmh is not None),
                                 ("--battery-derate", a.battery_derate), ("--charge-steps", a.charge_steps is not None),
                                 ("--low-voltage-cut", a.low_voltage_cut is not None),
                                 ("--switch-on-empty", a.switch_on_empty is not None),
                                 ("--throttle-level-pct", a.throttle_level_pct is not None),
                                 ("--pas-level-gain", a.pas_level_gain is not None),
                                 ("--pas-level-max-pct", a.pas_level_max_pct is not None),
                                 ("--start-window-max-pct", a.start_window_max_pct is not None),
                                 ("--start-window-s", a.start_window_s is not None),
                                 ("--phase-advance-deg", a.phase_advance_deg is not None),
                                 ("--phase-advance-amps", a.phase_advance_amps is not None)) if on]
        if given:
            sys.exit("%s: not available, %s" % (", ".join(given), ONLY_NOTE))
    if a.level_speed_fix and not SPD_PCT_AT:
        sys.exit("--level-speed-fix: only the M510 builds have this fault" if family_of(MODEL) != "m510"
                 else "--level-speed-fix: this 5-level build has no level speed %, so there is nothing to fix"
                 if LEVELS == 5 else "--level-speed-fix: Bafang already fixed the level speed % in this build")
    print("model: %s  [%s]" % (NAME, {
        "stock": "official stock file",
        "custom": info["note"],
        "label": "stock code, edited identification label"}[kind]))
    texts = [getattr(a, opt[2:].replace("-", "_")) for opt, _, _ in LABEL_TEXTS]
    if kind != "stock":
        print("label: %s (%s)" % (" | ".join(info["labels"]),
                                  "kept unchanged" if texts == [None] * 3 else "in the input"))
        for i, ((opt, what, _), text) in enumerate(zip(LABEL_TEXTS, texts)):
            (site, n), o = LABEL_SEND[i], off(LABEL) + LABEL_FIELD * i
            kept = bytes(d[o:o + LABEL_FIELD]).split(b"\0")[0]
            if text is None and site is not None and len(kept) != n:
                print("caution: the input's %s text is %d characters, but the firmware always sends %d, "
                      "so that BESST reply may fail or come out cut or garbled (set a new text with %s)"
                      % (what, len(kept), n, opt))

    rl, rh, sh, bh, snl, snh = VLIM

    if a.current_amps is not None:
        o = off(CUR_STRUCT)
        if d[o:o + 16] != CUR_ORIG:
            sys.exit("current struct does not match stock bytes; refusing")
        if not 5.0 <= a.current_amps <= CUR_MAX:
            sys.exit("--current-amps: need 5 <= A <= %g (%s; stock here %g A)"
                     % (CUR_MAX, CUR_NOTE, CUR_STOCK))
        counts = round(a.current_amps * 4096 * 100 / CUR_SCALE)
        stock_counts = struct.unpack_from("<I", CUR_ORIG, 0x0C)[0]
        struct.pack_into("<I", d, off(CUR_LIMIT), counts)
        print("current limit: %.2f A -> %d counts at file 0x%X (stock %d = %.1f A)"
              % (a.current_amps, counts, off(CUR_LIMIT), stock_counts, CUR_STOCK))

    if a.speed_cap_kmh is not None:
        o = off(SPEED_GETTER)
        if d[o:o + 6] != SPEED_GETTER_ORIG:
            sys.exit("speed getter does not match stock bytes; refusing")
        val = round(a.speed_cap_kmh * 10)
        if not 0 < val <= 3000:
            sys.exit("speed cap must be 0.1..300.0 km/h")
        d[o:o + 4] = movw_r0(val)
        print("speed getter: returns %d (%.1f km/h) at file 0x%X" % (val, val / 10, o))

    if (a.battery_derate or a.charge_steps is not None) and not DERATE_OK:
        sys.exit("--battery-derate / --charge-steps: %s" % DERATE_NOTE)

    if a.battery_derate == "warm":
        if DERATE_WARM is None:
            sys.exit("--battery-derate warm: %s" % WARM_NOTE)
        for addr, orig in zip(DERATE_WARM, DERATE_WARM_ORIG):
            if d[off(addr):off(addr) + 2] != orig:
                sys.exit("derate branch at 0x%X does not match stock bytes; refusing" % addr)
        for addr in DERATE_WARM:
            d[off(addr):off(addr) + 2] = NOP
        print("battery derate: always >=10 C rows (nop at %s)"
              % ", ".join("0x%X" % off(x) for x in DERATE_WARM))
    elif a.battery_derate == "off":
        addr, orig, new = DERATE_SKIP
        o = off(addr)
        if d[o:o + 2] != orig:
            sys.exit("derate entry does not match stock bytes; refusing")
        d[o:o + 2] = new
        print("battery derate: caps skipped, SOC 0 cut kept (file 0x%X)" % o)

    if a.charge_steps is not None:    # an empty value ("--charge-steps=") is refused, not ignored
        ts, ps = parse_charge_steps(a.charge_steps, CHG_N, CHG_STOCK)
        for addr, orig, _ in CHG_STEP_SITES:
            if d[off(addr):off(addr) + len(orig)] != orig:
                sys.exit("charge step at 0x%X does not match stock bytes; refusing" % addr)
        for (addr, _, _), b in zip(CHG_STEP_SITES, charge_step_bytes(ts, [int(p * 4096 / 100) for p in ps])):
            d[off(addr):off(addr) + len(b)] = b
        print("charge steps (%s): %s" % ("every battery" if CHG_EVERY else "no-data battery",
                                         ", ".join("%g%% from %d%%" % (p, t) for t, p in zip(ts, ps))))

    if a.low_voltage_cut is not None:
        try:
            r_v, s_v, b_v = (float(x) for x in a.low_voltage_cut.split(","))
        except ValueError:
            sys.exit("--low-voltage-cut: give riding,rest,back-on volts")
        if not (rl <= r_v <= rh and r_v <= s_v <= sh and s_v + 1.0 <= b_v <= bh):
            sys.exit("--low-voltage-cut: need %g <= riding <= %g, riding <= rest <= %g, "
                     "rest + 1 <= back-on <= %g (this is a %g V build)"
                     % (rl, rh, sh, bh, V_RIDE_STOCK))
        if struct.unpack_from("<i", d, off(VOLT_CFG + 4))[0] != VOLT_SCALE:
            sys.exit("voltage scale does not match stock; refusing")
        for rec, orig in zip(VOLT_RECS, VOLT_REC_ORIG):
            if struct.unpack_from("<4i", d, off(rec + 6 * 4)) != orig:
                sys.exit("low-voltage record at 0x%X does not match stock; refusing" % rec)
        bp0, bp1 = struct.unpack_from("<2i", d, off(SOC_BP0))
        sl0 = struct.unpack_from("<i", d, off(SOC_SL0))[0]
        of0 = struct.unpack_from("<h", d, off(SOC_OF0))[0]
        if (bp0, bp1, sl0, of0) != SOC_ORIG:
            sys.exit("charge-estimate table does not match stock; refusing")
        if SON and bytes(d[off(SON):off(SON) + 2]) != bytes([SON_IMM, 0x21]):
            sys.exit("switch-on charge check at 0x%X does not match stock; refusing" % SON)
        rc, sc, bc = (volts_to_counts(v) for v in (r_v, s_v, b_v))
        for rec in VOLT_RECS:
            struct.pack_into("<4i", d, off(rec + 6 * 4), sc, bc, rc, bc)
        if rc != bp0:
            nsl = round(5 * 4096 / (bp1 - rc))
            struct.pack_into("<i", d, off(SOC_BP0), rc)
            struct.pack_into("<i", d, off(SOC_SL0), nsl)
            struct.pack_into("<h", d, off(SOC_OF0), -((rc * nsl) >> 12))
        msg = ("low-voltage cut: riding %.2f V, rest %.2f V, back on above %.2f V; charge estimate 0%% at %.2f V"
               % (counts_to_volts(rc), counts_to_volts(sc), counts_to_volts(bc), counts_to_volts(rc)))
        if SON:
            init_c = init_units(rc) - 1
            d[off(SON)] = init_c
            init_v = min(c for c in range(rc - 200, rc + 1) if init_units(c) > init_c)
            msg += "; switch-on reads 0%% only below %.2f V" % counts_to_volts(init_v)
        print(msg)

    if a.switch_on_empty is not None:
        if not SON:
            sys.exit("--switch-on-empty: %s" % SON_NOTE)
        v = a.switch_on_empty
        if not snl <= v <= snh:
            sys.exit("--switch-on-empty: need %g <= V <= %g (this is a %g V build)"
                     % (snl, snh, V_RIDE_STOCK))
        cur = bytes(d[off(SON):off(SON) + 2])
        if cur[1] != 0x21 or (not a.low_voltage_cut and cur[0] != SON_IMM):
            sys.exit("switch-on charge check at 0x%X does not match stock; refusing" % SON)

        def init_thr(c):
            return counts_to_volts(min(n for n in range(1000, 3000) if init_units(n) > c))
        c = min(range(20, 55), key=lambda c: abs(init_thr(c) - v))
        d[off(SON)] = c
        print("switch-on: starts at 0%% (no assist) below %.2f V (imm %d at file 0x%X)"
              % (init_thr(c), c, off(SON)))

    # Per-level options: a level left at its stock value keeps its stock bytes.
    if a.throttle_level_pct is not None:
        pct = level_list(a.throttle_level_pct, "--throttle-level-pct", 0, 100)
        keep = {i for i, (p, q) in enumerate(zip(pct, stock_levels(THR_STOCK))) if p == q}
        patch_levels(d, THR_LEVEL, 0, [round(p * 4096 / 100) for p in pct], "throttle level cap", keep)
        print("throttle level caps: " + ", ".join("L%d %.0f%%" % (i + 1, p) for i, p in enumerate(pct)))

    if a.pas_level_gain is not None:
        g = level_list(a.pas_level_gain, "--pas-level-gain", 1, 60, int)
        if PAS_GAIN_SITES:            # 9 levels: each level's gain load becomes its own constant
            for addr, orig in PAS_GAIN_SITES:
                if d[off(addr):off(addr) + 4] != orig:
                    sys.exit("assist gain load at 0x%X does not match stock bytes; refusing" % addr)
            for (addr, _), v, st in zip(PAS_GAIN_SITES, g, stock_levels(GAIN_STOCK)):
                if v != st:
                    d[off(addr):off(addr) + 4] = mov_w_r1(v)
            print("assist gains: %s (stock %s)" % (",".join(map(str, g)), GAIN_STOCK))
        else:
            o = off(PAS_GAIN)
            if d[o:o + 5] != PAS_GAIN_ORIG:
                sys.exit("assist gain bytes do not match stock; refusing")
            d[o:o + 5] = bytes(g)
            print("assist gains: %s at file 0x%X (stock %s)" % (",".join(map(str, g)), o, GAIN_STOCK))

    if a.pas_level_max_pct is not None:
        pct = level_list(a.pas_level_max_pct, "--pas-level-max-pct", 0, 100)
        vals = [int(p * 4096 / 100) for p in pct]       # truncated like stock: 35 % = 1433
        keep = {i for i, (p, q) in enumerate(zip(pct, stock_levels(PMAX_STOCK))) if p == q}
        top = LEVELS - 1              # the top level's caps are cmp.w/mov.w #0x1000 pairs (PAS_TOP_CAPS)
        for addr in PAS_TOP_CAPS:
            if d[off(addr):off(addr) + len(PAS_L5_CAP_ORIG)] != PAS_L5_CAP_ORIG:
                sys.exit("assist level %d cap at 0x%X does not match stock bytes; refusing" % (LEVELS, addr))
        patch_levels(d, PAS_MAX_SITES, 4, vals, "assist full-load output", keep)
        patch_levels(d, PAS_EFF_SITES, 0, vals, "assist high-effort output", keep)
        patch_levels(d, [(addr, orig) for addr, orig, _ in PAS_CAP_SITES], 0,
                     [vals[i] for _, _, i in PAS_CAP_SITES], "assist level cap",
                     {n for n, (_, _, i) in enumerate(PAS_CAP_SITES) if i in keep})
        if top not in keep and vals[top] < 4096:
            for addr in PAS_TOP_CAPS:
                d[off(addr):off(addr) + len(PAS_L5_CAP_ORIG)] = movw(0, vals[top]) + PAS_L5_CAP_TAIL
        print("assist max per level (%s): " % ("cap and full-load values" if PAS_GAIN_SITES else
                                               "cap, high-effort and full-load values")
              + ", ".join("L%d %.0f%%" % (i + 1, p) for i, p in enumerate(pct)))

    if a.phase_advance_deg is not None or a.phase_advance_amps is not None:
        apply_phase_advance(d, a)

    if a.start_window_max_pct is not None:
        if not START_CAP:
            sys.exit("--start-window-max-pct: %s" % START_NOTE)
        sw = level_list(a.start_window_max_pct, "--start-window-max-pct", 0, 100)

    if a.start_window_s is not None:
        if not START_WIN:
            sys.exit("--start-window-s: %s" % START_NOTE)
        t = a.start_window_s
        if not (0 <= t <= START_WIN_MAX_S and abs(t * 10 - round(t * 10)) < 1e-6):
            sys.exit("--start-window-s: give 0 to %g s in 0.1 s steps (stock %.1f; 0 = no start window)"
                     % (START_WIN_MAX_S, START_WIN_STOCK_S))
        if round(t * 10) == 0 and a.start_window_max_pct:
            sys.exit("--start-window-s 0 removes the start window, so --start-window-max-pct would do "
                     "nothing; drop one of them")
        apply_start_window_len(d, t)

    if a.level_speed_fix or (a.unlock and SPD_PCT_AT):
        apply_level_speed_fix(d, a.unlock and not a.level_speed_fix)

    if a.stop_assist_sooner:
        apply_stop_sooner(d)

    if a.throttle_threshold_v not in (None, 0):
        apply_lever_threshold(d, a.throttle_threshold_v)

    if a.unlock:
        apply_unlock(d, a)

    if a.throttle_start_pct or a.throttle_with_pedal:
        apply_lever(d, a.throttle_start_pct or 0, a.throttle_with_pedal, unlock_blob(a)[1] if a.unlock else {})
    elif a.throttle_start_pct is not None:
        print("throttle start strength: 0 % is stock; nothing changed")

    if a.throttle_threshold_v == 0:
        apply_lever_auto(d)

    if a.start_window_max_pct is not None:
        apply_start_cap(d, sw)

    if texts != [None] * 3:
        apply_labels(d, texts)

    if BOOT3:                         # new-bootloader header: the CRC of everything after it
        was = struct.unpack_from(">H", d, CRC_AT)[0]
        if was != in_crc:             # a hand-edited label, for example: still patched, CRC put right
            # (not a "note:" line: the app's final message shows those, and this one asks nothing of
            # the rider)
            print("new-bootloader header: the input's CRC16 0x%04X does not match its contents (0x%04X); "
                  "the output gets a correct one" % (was, in_crc))
        crc = image_crc(d)
        struct.pack_into(">H", d, CRC_AT, crc)
        print("new-bootloader header: CRC16 0x%04X at file 0x%X (input 0x%04X)" % (crc, CRC_AT, was))

    with open(a.out, "wb") as f:
        f.write(d)
    print("wrote", a.out)
    if a.throttle_threshold_v == 0:
        print("note: automatic throttle threshold: leave the lever alone for two seconds after each switch-on. Until the bike "
              "has measured it, the throttle starts where it does in the original file, at %g V. A very light press slowly "
              "fades out if you hold it. A lever that gives less than 0.8 V when released needs a fixed value" % LEVER_STOCK_V)
    elif a.throttle_threshold_v is not None and a.throttle_threshold_v < LEVER_V_NOTE:
        print("note: a fixed throttle threshold of %g V only fits a lever that gives clearly less when released, 0.1 V "
              "or more (most give 0.8 to 0.9 V). With any other lever the bike shows error 05 and gives no help at all "
              "until you flash another file, or the motor pushes or pedal assist stops without you touching the "
              "lever. If you don't know what yours gives, use 0: then the bike measures it" % a.throttle_threshold_v)
    if len(d) > SIZE_REF:
        print("note: %d bytes is %d more than %s (%d B); the bootloader might refuse a file this big"
              % (len(d), len(d) - SIZE_REF, SIZE_WHAT, SIZE_REF))


if __name__ == "__main__":
    main()
