#!/usr/bin/env python3
"""Emulator tests for the --unlock patch (needs: pip install unicorn).

  python3 -I test_unlock.py PATCHED.bin    (any of the six builds, picked by header + current table)

Runs the patched image's own code in Unicorn: the 0x6300 level hook with the
sequence detector, the speed-limit getter, the stock speed taper through the
throttle wrapper, the throttle-active wrapper and the 0x3203 limit field.
"""
import os
import struct
import sys

_here = os.path.dirname(os.path.abspath(__file__))
for _cand in (_here, os.path.dirname(_here)):
    if os.path.exists(os.path.join(_cand, "bafangpatch.py")) and _cand not in sys.path:
        sys.path.insert(0, _cand)
import bafangpatch as bp

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R4,
                               UC_ARM_REG_R9, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

FLASH_BASE = bp.FLASH_BASE
STOP = 0x3F000                    # unused flash, used as return address
FRAME, SPD, RIDE, FLOOR, STUB, SET = 0x20002800, 0x20002880, 0x20002900, 0x20002980, 0x200029C0, 0x200029E0

img = open(sys.argv[1], "rb").read()


def branch_target(addr, hw):
    """Target of the 32-bit Thumb BL/B.W in the 4 bytes `hw` placed at `addr`."""
    hw1, hw2 = struct.unpack("<HH", hw)
    s = (hw1 >> 10) & 1
    j1, j2 = (hw2 >> 13) & 1, (hw2 >> 11) & 1
    i1, i2 = ~(j1 ^ s) & 1, ~(j2 ^ s) & 1
    o = (s << 24) | (i1 << 23) | (i2 << 22) | ((hw1 & 0x3FF) << 12) | ((hw2 & 0x7FF) << 1)
    if s:
        o -= 1 << 25
    return addr + 4 + o


def detect(d):
    """Variant from header + current-sense table, ignoring size (the patched
    file is larger than the stock image). Same fingerprint bafangpatch uses."""
    for key, mm in bp.MODELS.items():
        if bytes(d[:4]) != mm["HEADER"]:
            continue
        o = mm["CUR_STRUCT"] - FLASH_BASE
        if bytes(d[o:o + 16]) == mm["CUR_ORIG"]:
            return key, mm
    sys.exit("not a supported build (header / current-sense table not recognised)")


KEY, MM = detect(img)
VARS = MM["VARS_RAM"]
_fb = MM["HOOK_FB"][0]
# Every address comes from the model table; the two stock functions the hooks
# used to call are decoded straight from the stock bytes recorded there.
M = dict(name=MM["NAME"], level=MM["HOOK_LEVEL"][0], thr=MM["HOOK_THR_ACTIVE"][0],
         taper_site=MM["HOOK_THR_TAPER"][0], getter=MM["SPEED_GETTER"], cfg=MM["UNLOCK_BASE"],
         taper=branch_target(MM["HOOK_THR_TAPER"][0], MM["HOOK_THR_TAPER"][1]),
         thr_fn=branch_target(MM["HOOK_THR_ACTIVE"][0], MM["HOOK_THR_ACTIVE"][1]),
         fb=(_fb, _fb + 0x12))
print("firmware: %s  [%s]  vars 0x%08X  stock taper 0x%X  stock throttle fn 0x%X"
      % (M["name"], KEY, VARS, M["taper"], M["thr_fn"]))
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
uc.mem_map(0, 0x40000)
uc.mem_write(FLASH_BASE, img)
uc.mem_map(0x1FFFC000, 0x7000)    # SRAM_L + SRAM_U


def bl_target(addr):
    return branch_target(addr, bytes(img[addr - FLASH_BASE:addr - FLASH_BASE + 4]))


# entry points are read from the patched hook sites, so the test follows the build
SYMS = {"hook_level": bl_target(M["level"]), "thr_active": bl_target(M["thr"]),
        "thr_taper": bl_target(M["taper_site"]), "getter": M["getter"]}

# config block (CFG) written by bafangpatch: struct "<HBBHH" at CFG+4 =
#   cap (0.1 km/h), code length, gap (0.1 s), unlocked limit (0.1 km/h), code bits
CAP, _CLEN, _GAP, ULIM, _CBITS = struct.unpack_from("<HBBHH", img, M["cfg"] - FLASH_BASE + 4)

fake = {}                          # address -> python callable returning r0


def on_code(u, addr, size, _):
    if addr in fake:
        u.reg_write(UC_ARM_REG_R0, fake[addr]() & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))


uc.hook_add(UC_HOOK_CODE, on_code)


def call(fn, r0=0, r1=0, r2=0, r4=0, r9=0):
    uc.reg_write(UC_ARM_REG_SP, 0x20003000)
    for reg, v in ((UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, r1), (UC_ARM_REG_R2, r2),
                   (UC_ARM_REG_R4, r4), (UC_ARM_REG_R9, r9)):
        uc.reg_write(reg, v & 0xFFFFFFFF)
    uc.reg_write(UC_ARM_REG_LR, STOP | 1)
    uc.emu_start(fn | 1, STOP, count=20000)
    r = uc.reg_read(UC_ARM_REG_R0)
    return r - (1 << 32) if r & 0x80000000 else r


def vars_():
    return uc.mem_read(VARS, 8)


def reset_vars():
    uc.mem_write(VARS, bytes(8))


fails = 0


def check(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print("%-58s %s%s" % (name, "ok" if ok else "FAIL", "" if ok else " (got %r, want %r)" % (got, want)))


# ---- 1. sequence detector through the real 0x6300 hook -----------------------
LV5 = [0x00, 0x0B, 0x0D, 0x15, 0x17, 0x03]
LV9 = [0x00, 0x01, 0x0B, 0x0C, 0x0D, 0x02, 0x15, 0x16, 0x17, 0x03]
LV5_MAPPED = [0, 1, 2, 3, 4, 5]               # what the level mapper returns for these codes


def feed(levels, table=LV5, gears=5, frames=5, settle=True):
    """Each level is held for `frames` 0x6300 frames (100 ms each). With settle,
    the bike first sits at its current level for 4 s, so the previous case
    cannot leave a half-finished sequence behind."""
    mapped = []
    if settle:
        last = uc.mem_read(VARS + 2, 1)[0]
        code = table[last] if last < len(table) else 0x06
        for _ in range(40):
            uc.mem_write(FRAME + 0xB, bytes([gears, code]))
            call(SYMS["hook_level"], r0=code, r4=FRAME)
    for lv in levels:
        code = 0x06 if lv == "walk" else table[lv]
        for _ in range(frames):
            uc.mem_write(FRAME + 0xB, bytes([gears, code]))
            mapped.append(call(SYMS["hook_level"], r0=code, r4=FRAME))
    return mapped


# unlock code from the config block (+6 = length, +10 = bits, last press in bit 0)
CODE_LEN = _CLEN
CODE_BITS = _CBITS
CODE = "".join("u" if CODE_BITS >> (CODE_LEN - 1 - i) & 1 else "d" for i in range(CODE_LEN))
print("unlock code: %s   locked cap %.1f km/h   unlocked limit %.1f km/h" % (CODE, CAP / 10, ULIM / 10))


def path(code, start=None, top=5):
    """Levels visited when the code is entered from the lowest start level that
    keeps it inside 0..top (or from `start`)."""
    pos, lo, hi, steps = 0, 0, 0, []
    for c in code:
        pos += 1 if c == "u" else -1
        lo, hi = min(lo, pos), max(hi, pos)
        steps.append(pos)
    s0 = -lo if start is None else start
    assert s0 + lo >= 0 and s0 + hi <= top, "code does not fit the display"
    return [s0] + [s0 + x for x in steps]


SEQ = path(CODE)
reset_vars()
m = feed(SEQ)
check("hook returns the stock mapped level", m[::5], [LV5_MAPPED[x] for x in SEQ])
check("code %s unlocks" % CODE, vars_()[0], 1)
feed(SEQ)
check("same code again locks", vars_()[0], 0)
for i in range(CODE_LEN):
    wrong = CODE[:i] + ("d" if CODE[i] == "u" else "u") + CODE[i + 1:]
    try:
        p = path(wrong)
    except AssertionError:
        continue
    feed(p)
    check("one press wrong (step %d) does not unlock" % (i + 1), vars_()[0], 0)
    break
feed(path(CODE[:-1]))
check("code without its last press does not unlock", vars_()[0], 0)
half = CODE_LEN // 2
p = path(CODE)
feed(p[:half + 1])
feed([p[half]], frames=35, settle=False)          # 3.5 s pause
feed(p[half + 1:], settle=False)
check("3.5 s pause mid-code does not unlock", vars_()[0], 0)
feed(p[:half + 1])
feed([p[half]], frames=25, settle=False)          # 2.5 s pause is fine
feed(p[half + 1:], settle=False)
check("2.5 s pause mid-code still unlocks", vars_()[0], 1)
feed(SEQ)
check("and locks again", vars_()[0], 0)
feed(p[:half + 1] + ["walk"] + p[half + 1:])
check("walk mode in the middle does not unlock", vars_()[0], 0)
if max(p) + 2 <= 9:
    feed(path(CODE, start=p[0] + 2, top=9), table=LV9, gears=9)
    check("9-level display, same code unlocks", vars_()[0], 1)
    feed(SEQ, frames=1)
    check("one frame per level (fast presses) locks", vars_()[0], 0)
# extra presses before the code do not matter
pre = "u" if max(p) < 5 else "d"
try:
    feed(path(pre + CODE))
    check("an extra press before the code still unlocks", vars_()[0], 1)
    feed(SEQ)
    check("and locks again", vars_()[0], 0)
except AssertionError:
    pass
# a two-level jump (missed frames) starts over
if CODE_LEN >= 4:
    q = path(CODE)
    j = next((k for k in range(1, len(q) - 1) if q[k - 1] != q[k + 1]), None)
    if j is not None:
        feed(q[:j] + q[j + 1:])        # level q[j] missed: a two-level jump
        check("a two-level jump inside the code does not unlock", vars_()[0], 0)

# ---- 2. speed-limit getter ---------------------------------------------------
uc.mem_write(SPD + 0x4A, struct.pack("<H", 250))  # configured limit 25.0 km/h
reset_vars()
check("getter, locked: configured limit", call(SYMS["getter"], r0=SPD), 250)
uc.mem_write(VARS + 4, b"\x01")
check("getter, locked, throttle path: %.1f km/h" % (CAP / 10), call(SYMS["getter"], r0=SPD), CAP)
uc.mem_write(VARS, b"\x01")
check("getter, unlocked: %.1f km/h" % (ULIM / 10), call(SYMS["getter"], r0=SPD), ULIM)
uc.mem_write(VARS + 4, b"\x00")
LOW = max(5, CAP - 10)                            # a configured limit below the throttle cap
uc.mem_write(SPD + 0x4A, struct.pack("<H", LOW))
uc.mem_write(VARS, b"\x00\x00\x00\x00\x01")
check("getter, configured limit below cap stays", call(SYMS["getter"], r0=SPD), LOW)
uc.mem_write(SPD + 0x4A, struct.pack("<H", 250))

# ---- 3. stock taper through the throttle wrapper -------------------------------
# taper: r7 = this+0x24, speed object = [r7+8], floor struct = [this+0x60]
uc.mem_write(RIDE + 0x2C, struct.pack("<I", SPD))
uc.mem_write(RIDE + 0x60, struct.pack("<I", FLOOR))
uc.mem_write(FLOOR + 8, struct.pack("<I", 0))
uc.mem_write(SPD + 0x20, struct.pack("<I", STUB | 1))   # speed method -> stub
uc.mem_write(STUB, bytes.fromhex("00487047"))           # ldr r0,[pc,#0]; bx lr


def set_speed(v):
    uc.mem_write(STUB + 4, struct.pack("<i", v))


def taper_table(fn, unlocked):
    out = {}
    for kmh10 in sorted({0, 30, 49, 50, 60, 69, 70, 100, CAP - 1, CAP + 10, CAP + 19, CAP + 20, 240, 250, 260, 269, 270, 300, FAST, ULIM, ULIM + 10, ULIM + 20}):
        reset_vars()
        uc.mem_write(VARS, bytes([unlocked]))
        set_speed(kmh10)
        out[kmh10] = call(fn, r0=RIDE, r1=0x1000, r2=1)
        check("  thr_override cleared after call", vars_()[4], 0) if fn == SYMS["thr_taper"] and kmh10 == 0 else None
    return out


FAST = min(600, ULIM - 30)                        # well inside the unlocked range
print("\nspeed(0.1 km/h): demand out of 4096")
t_thr_l = taper_table(SYMS["thr_taper"], 0)
t_thr_u = taper_table(SYMS["thr_taper"], 1)
t_pas_l = taper_table(M["taper"], 0)
t_pas_u = taper_table(M["taper"], 1)
print("%6s %10s %10s %10s %10s" % ("speed", "thr lock", "thr unlk", "pas lock", "pas unlk"))
for k in t_thr_l:
    print("%6d %10d %10d %10d %10d" % (k, t_thr_l[k], t_thr_u[k], t_pas_l[k], t_pas_u[k]))
check("throttle locked: full power below %.1f km/h" % (CAP / 10), t_thr_l[CAP - 1], 0x1000)
check("throttle locked: fading at %.1f km/h" % ((CAP + 10) / 10), 0 < t_thr_l[CAP + 10] < 0x1000, True)
check("throttle locked: nothing at %.1f km/h" % ((CAP + 20) / 10), t_thr_l[CAP + 20], 0)
check("throttle unlocked: full power at %.1f km/h" % (FAST / 10), t_thr_u[FAST], 0x1000)
check("pedal assist locked: full power below 25 km/h", t_pas_l[240], 0x1000)
check("pedal assist locked: nothing at 27 km/h", t_pas_l[270], 0)
check("pedal assist unlocked: full power at %.1f km/h" % (FAST / 10), t_pas_u[FAST], 0x1000)
check("unlocked: fading just above the limit",
      0 < t_pas_u[ULIM + 10] < 0x1000 and t_thr_u[ULIM + 10] == t_pas_u[ULIM + 10], True)
check("unlocked: nothing 2 km/h above the %.1f km/h safety limit" % (ULIM / 10),
      (t_pas_u[ULIM + 20], t_thr_u[ULIM + 20]), (0, 0))

# ---- 4. throttle-active wrapper --------------------------------------------------
throttle = [0]
fake[M["thr_fn"]] = lambda: throttle[0]
r9 = RIDE + 0x24                                   # [r9+8] = speed object
for unl, spd, thr, want, label in (
        (0, 30, 2000, 2000, "locked, 3 km/h, lever held -> throttle"),
        (0, CAP + 19, 2000, 2000, "locked, %.1f km/h -> throttle (fading)" % ((CAP + 19) / 10)),
        (0, CAP + 20, 2000, 0, "locked, %.1f km/h -> ignored, pedal assist runs" % ((CAP + 20) / 10)),
        (0, 300, 2000, 0, "locked, 30 km/h -> ignored"),
        (1, 300, 2000, 2000, "unlocked, 30 km/h -> throttle"),
        (0, 30, 0, 0, "lever released -> 0")):
    reset_vars()
    uc.mem_write(VARS, bytes([unl]))
    set_speed(spd)
    throttle[0] = thr
    check("thr_active " + label, call(SYMS["thr_active"], r0=0x12345678, r9=r9), want)
del fake[M["thr_fn"]]

# ---- 5. 0x3203 limit field ------------------------------------------------------
for unl, want in ((0, 2500), (1, ULIM * 10)):
    reset_vars()
    uc.mem_write(VARS, bytes([unl]))
    uc.mem_write(SET + 0xA, struct.pack("<H", 250))
    uc.mem_write(FRAME, bytes(0x20))
    uc.reg_write(UC_ARM_REG_SP, 0x20003000)
    uc.reg_write(UC_ARM_REG_R0, SET)
    uc.reg_write(UC_ARM_REG_R1, 0x20002A40)
    uc.reg_write(UC_ARM_REG_R4, FRAME)
    uc.emu_start(M["fb"][0] | 1, M["fb"][1])
    got = struct.unpack("<H", bytes(uc.mem_read(FRAME + 0xB, 2)))[0]
    keep = (uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R4))
    check("0x3203 limit field %s" % ("unlocked" if unl else "locked"), got, want)
    check("  r0/r1/r4 kept", keep, (SET, 0x20002A40, FRAME))

print("\n%d failure(s)" % fails)
sys.exit(1 if fails else 0)
