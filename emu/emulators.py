"""Unicorn emulators for the battery, charge-derate and per-level assist code of
every supported M500 / M600 build. Each function runs the image's own code.

Ported from the M600-46.7-only m600-toolkit emulators. Per-build function
addresses were found by signature search against 46.7 and by following the BL
calls between them; the M500 48/43 V builds keep two object pointers 4 bytes
further on (CAN +0x80 instead of +0x7C, sensor list +0x20/+0x24 instead of
+0x1C/+0x20), and M500 36 V keeps the PAS config pointer at +0x98 instead of
+0x9C. M600 46.2.yy (new bootloader) has the M500 48 V object layout, keeps the
voltage config pointer at +0x50 (not +0x3C), reads the charge for its rewritten
derate from the battery object's +0x3C (not +0x2C), and its switch-on function
no longer checks the voltage. M600 43 V 45.4 and M500 Rev. B (forum files) keep the
estimate block of the CAN sub-object at +0x2E8 (not +0x2D4) and the charge-table
pointer at +0x76C / +0x5CC (not +0x5B8); 45.4 also moved the derate's temperature
and capacity fields 0x10 further on, filters rising voltages in its charge table
(cleared before each call here) and starts its no-data estimate from a value that
the startup code copies to RAM (set here). On the M510 (FC 1.0) builds only the label
replies, the speed taper (the level speed % fix; on the 5-level 05.0 and 01.0 a taper with no
level speed %) and the assist run-on tables are emulated: with the unlock and the throttle
options, which this file doesn't cover, these are all the patcher changes there. Our tests
check every emulator against the stock values stored in each image before they trust it for
patched images.

Load this file by path (importlib), never by putting its folder on sys.path.
"""
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R6, UC_ARM_REG_R7,
                               UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

B = 0x4FE0                       # file offset = flash - B
STOP = 0x3FF00                   # unused flash, used as return address
K = 9842 / 4096 / 100            # volts per voltage count

# BESST replies with the label texts (software version 0x6001, hardware version 0x6000,
# model 0x6002): each is a long transfer whose steps the CAN state machine calls from a step
# table: start (sends the fixed total length), then 8 bytes from +0, 8 bytes from +8 and the
# rest (text length - 16 bytes from +16). M500 48/43 V send their 14-character model as 8
# bytes, then a fixed 6 in the end frame. Frame builders (start, middle, end), the CAN send
# and the bookkeeping calls are stubbed; memcpy and strlen run from the image.
_LBL_M600 = dict(steps=((0x75F8, 0x7630, 0x7698, 0x76FC), (0x7780, 0x77BC, 0x781A, 0x7876),
                        (0x78FA, 0x7932, 0x7990, 0x79EC)),
                 start=0x6056, mid=0x60A0, end=0x6100, check=0x7530, stubs=(0x5E64, 0x6ECE, 0x6F10, 0x5860))
_LBL_M500 = dict(steps=((0x766A, 0x76A4, 0x7710, 0x7774), (0x7800, 0x783A, 0x789A, 0x78F8),
                        (0x797E, 0x79B8, 0x7A18, 0x7A82)),
                 start=0x608A, mid=0x60D4, end=0x6134, check=0x75A0, stubs=(0x5E9A, 0x6F3E, 0x6F76, 0x586A))
_LBL_M600N = dict(steps=((0x7636, 0x7676, 0x76E4, 0x7748), (0x77D4, 0x780E, 0x786E, 0x78CC),
                         (0x7952, 0x798C, 0x79EC, 0x7A56)),
                  start=0x605E, mid=0x60A8, end=0x6108, check=0x756C, stubs=(0x5E66, 0x6F7C, 0x6FB4, 0x583E))
# M510 (FC 1.0): the same steps at the same addresses on 03.2, 02.1.0, 16.1 and 03.0 June (memcpy and strlen differ
# but run from the image); CAN object +0x80 as on M500 48 V.
_LBL_M510 = dict(steps=((0xB602, 0xB642, 0xB6A2, 0xB700), (0xB786, 0xB7C0, 0xB830, 0xB898),
                        (0xB91E, 0xB958, 0xB9B8, 0xBA22)),
                 start=0x9CA6, mid=0x9CF0, end=0x9DB0, check=0xB47E, stubs=(0xADC0, 0x9ACA, 0xADF8, 0x9418))
# M510 boot 91 (forum files, never in the repo): the same steps, moved.
# M510 Rev_E 5-level builds (05.0, 01.0): the same steps, moved; frame builders shared by both.
_LBL_M510E_43 = dict(steps=((0x7A26, 0x7A66, 0x7AC6, 0x7B24),
                            (0x7BAA, 0x7BE4, 0x7C54, 0x7CBC),
                            (0x7D42, 0x7D7C, 0x7DDC, 0x7E46)),
                     start=0x615A, mid=0x61A4, end=0x6264, check=0x78A2, stubs=(0x71E0, 0x5F7E, 0x7218, 0x58CC))
_LBL_M510E_36 = dict(steps=((0x7A4A, 0x7A8A, 0x7AEA, 0x7B48),
                            (0x7BCE, 0x7C08, 0x7C78, 0x7CE0),
                            (0x7D66, 0x7DA0, 0x7E00, 0x7E6A)),
                     start=0x615A, mid=0x61A4, end=0x6264, check=0x78C6, stubs=(0x7204, 0x5F7E, 0x723C, 0x58CC))
_LBL_M510N_43 = dict(steps=((0xB60A, 0xB64A, 0xB6AA, 0xB708), (0xB78E, 0xB7C8, 0xB828, 0xB886),
                            (0xB90C, 0xB946, 0xB9A6, 0xBA10)),
                     start=0x9D06, mid=0x9D50, end=0x9E10, check=0xB486, stubs=(0xADC4, 0x9B1E, 0xADFC, 0x9472))
_LBL_M510N = dict(steps=((0xBF92, 0xBFD2, 0xC032, 0xC090), (0xC116, 0xC150, 0xC1B0, 0xC20E),
                         (0xC294, 0xC2CE, 0xC32E, 0xC398)),
                  start=0xA6A2, mid=0xA6EC, end=0xA7AC, check=0xBE0E, stubs=(0xB82C, 0xA4E2, 0xB864, 0x9E32))
_LBL_M510N_36 = dict(steps=((0xBF86, 0xBFC6, 0xC026, 0xC084), (0xC10A, 0xC144, 0xC1A4, 0xC202),
                            (0xC288, 0xC2C2, 0xC322, 0xC38C)),
                     start=0xA6CE, mid=0xA718, end=0xA7D8, check=0xBE02, stubs=(0xB820, 0xA4E2, 0xB858, 0x9E32))
# M600 43 V 45.4 (boot 93) and M500 Rev. B 71.2 / 55.2-B (boot 92): forum files, never in the repo.
_LBL_M643N = dict(steps=((0x77AE, 0x7800, 0x7860, 0x78C4), (0x794A, 0x7984, 0x79E4, 0x7A42),
                         (0x7AC8, 0x7B02, 0x7B62, 0x7BCC)),
                  start=0x60AE, mid=0x60F8, end=0x6158, check=0x7688, stubs=(0x5EE2, 0x7098, 0x70D0, 0x588E))
_LBL_M500N = dict(steps=((0x784C, 0x788C, 0x78F0, 0x794E), (0x79D4, 0x7A0E, 0x7A6E, 0x7ACC),
                         (0x7B52, 0x7B8C, 0x7BEC, 0x7C56)),
                  start=0x60AE, mid=0x60F8, end=0x61B8, check=0x7772, stubs=(0x5EB2, 0x70F0, 0x7128, 0x5882))
_LBL_M536N = dict(steps=((0x7850, 0x7890, 0x78F4, 0x7952), (0x79D8, 0x7A12, 0x7A72, 0x7AD0),
                         (0x7B56, 0x7B90, 0x7BF0, 0x7C5A)),
                  start=0x60AE, mid=0x60F8, end=0x61B8, check=0x7776, stubs=(0x5EB2, 0x70F4, 0x712C, 0x5882))
_M600 = dict(vcut=0x95EA, vback=0x9632, soc_tab=0x6164, son=0x572E, est=0x6286, est2=0x645E,
             derate=0x151F6, pas=0x13CA2, tq=0x13C20, band=0x13BE8, thrcap=0xAADE, state=0x94E0,
             can_sub=0x7C, can_vobj=0x1C, can_iobj=0x20, pas_cfg=0x9C,
             post=0x14444, post_end=0x145DC, effort=0x200001C8, outer=(0x1430E, 0x14600), label=_LBL_M600,
             vcfg=0x3C, soc_at=0x2C)
_M500 = dict(_M600, vcut=0x96EA, vback=0x9732, soc_tab=0x6198, son=0x5730, est=0x62BC, est2=0x6496,
             derate=0x154AE, pas=0x13F5A, tq=0x13ED8, band=0x13EA0, thrcap=0xAE46, state=0x95E0,
             can_sub=0x80, can_vobj=0x20, can_iobj=0x24, post=0x146FC, post_end=0x14894,
             outer=(0x145C6, 0x148B8), label=_LBL_M500)
SITES = {
    "m600": _M600, "m643": _M600, "m636": _M600,
    "m500": _M500,
    "m543": dict(_M500, derate=None, pas=0x13E8E, tq=0x13E0C, band=0x13DD4, thrcap=0xADFE,
                 post=0x14630, post_end=0x147C8, outer=(0x144FA, 0x147EC)),
    "m536": dict(_M600, derate=0x15316, pas=0x13E46, tq=0x13DC4, band=0x13D8C, pas_cfg=0x98,
                 post=0x14584, post_end=0x146F6, effort=0x200001C4, outer=(0x144A0, 0x1471A)),
    "m600n": dict(_M500, vcut=0x96BE, vback=0x9706, soc_tab=0x616C, son=0x5730, est=0x6290, est2=0x6472,
                  derate=0x1526A, pas=0x13D1E, tq=0x13C9C, band=0x13C64, thrcap=0xADD6, state=0x95B4,
                  post=0x144C0, post_end=0x14658, effort=0x20000228, outer=(0x1438A, 0x1467C),
                  label=_LBL_M600N, vcfg=0x50, soc_at=0x3C, son_sets=False),
    "m643n": dict(_M500, vcut=0x9B42, vback=0x9B8A, soc_tab=0x61BC, son=0x5754, est=0x6348, est2=0x656C,
                  derate=0x15776, pas=0x1422C, tq=0x141AA, band=0x14172, thrcap=0xD096, state=0x9A38,
                  post=0x149D4, post_end=0x14B6C, effort=0x20000228, outer=(0x14896, 0x14B90),
                  label=_LBL_M643N, vcfg=0x50, soc_at=0x3C, soc_ptr=0x76C, est_at=0x2E8, temp_at=0x38, cap_at=0x28,
                  soc_ram=(0x20000A84, 0x20000A88, 0x20000A8C, 0x2000293C), ram_init=((0x1FFFC50C, b"\x01"),)),
    "m500n": dict(_M500, vcut=0x99AA, vback=0x99F2, soc_tab=0x621C, son=0x5774, est=0x6340, est2=0x6522,
                  derate=0x15B36, pas=0x141DA, tq=0x14158, band=0x14120, thrcap=0xB0C2, state=0x98A0,
                  post=0x14E40, post_end=0x14F2C, effort=0x20000228, outer=(0x14C66, 0x14F50),
                  label=_LBL_M500N, vcfg=0x50, soc_at=0x3C, son_sets=False, soc_ptr=0x5CC, est_at=0x2E8),
    "m536n": dict(_M500, vcut=0x99AE, vback=0x99F6, soc_tab=0x621C, son=0x5774, est=0x6340, est2=0x6522,
                  derate=0x15B6A, pas=0x1420E, tq=0x1418C, band=0x14154, thrcap=0xB0C6, state=0x98A4,
                  post=0x14E74, post_end=0x14F60, effort=0x20000228, outer=(0x14C9A, 0x14F84),
                  label=_LBL_M536N, vcfg=0x50, soc_at=0x3C, son_sets=False, soc_ptr=0x5CC, est_at=0x2E8),
    # M510: speed taper (this, demand), the function the throttle and pedal paths call
    "m510": dict(label=_LBL_M510, can_sub=0x80, taper=0x192D0),
    "m510_43": dict(label=_LBL_M510, can_sub=0x80, taper=0x192CC),
    "m510_36": dict(label=_LBL_M510, can_sub=0x80, taper=0x18764),     # boot 90, 36 V 16.1 (forum file)
    "m510e": dict(label=_LBL_M510, can_sub=0x80, taper=0x18744),
    # 5-level Rev_E builds: a taper with no level speed %; its struct sits at this+0x28 / +0x2C
    # (9-level M510: +0x30), speed object at struct+8, floor pointer at struct+0x3C
    "m510e_43": dict(label=_LBL_M510E_43, can_sub=0x80, taper=0x168D8, t_off=0x28),
    "m510e_36": dict(label=_LBL_M510E_36, can_sub=0x80, taper=0x1758C, t_off=0x2C),     # forum file
    "m510n_43": dict(label=_LBL_M510N_43, can_sub=0x80, taper=0x19214),
    # 03.6 and 19.4: Bafang rewrote the taper (the level speed % is already handled right)
    "m510n": dict(label=_LBL_M510N, can_sub=0x84, taper=0x19084),
    "m510n_36": dict(label=_LBL_M510N_36, can_sub=0x84, taper=0x19194),
}

# Assist run-on ("stop assist sooner"): the function that clears the assist flag after N cadence
# edges without pedal force (edges table, byte per band), and the assist output ramp (fade-out
# time table, ms per band). obj = [this+obj], cfg = [obj+cfg] (the PAS config block); band = the
# field the band loop compares (speed, or cadence on the 48-pulse M510 builds); st = last pin
# level, new pin level, edge counter; tgt = the ramp target (this+tgt, families A and B; family C
# takes it as an argument); stub = a getter the edge function calls (C only).
_RN_A = dict(fam="A", obj=0x64, cfg=0x9C, band=0x8A, st=0x70, base=0x80, tgt=0x34)
_RN_B = dict(fam="B", obj=0x80, cfg=0xC8, band=0x8A, st=0x70, base=0x80, tgt=0x44)
_RN_C = dict(fam="C", obj=0x80, cfg=0xC0, band=0x86, st=0x60, base=0x78)
RUNON = {
    "m600": dict(_RN_A, edge_fn=0x13A98, ramp_fn=0x14248), "m643": dict(_RN_A, edge_fn=0x13A98, ramp_fn=0x14248),
    "m636": dict(_RN_A, edge_fn=0x13A98, ramp_fn=0x14248), "m600n": dict(_RN_A, edge_fn=0x13B14, ramp_fn=0x142C4),
    "m500": dict(_RN_A, edge_fn=0x13D50, ramp_fn=0x14500), "m543": dict(_RN_A, edge_fn=0x13C84, ramp_fn=0x14434),
    "m536": dict(_RN_A, cfg=0x98, edge_fn=0x13C3C, ramp_fn=0x143DA),
    "m510": dict(_RN_B, edge_fn=0x1725C, ramp_fn=0x17E64), "m510_43": dict(_RN_B, edge_fn=0x17258, ramp_fn=0x17E60),
    "m510n_43": dict(_RN_B, edge_fn=0x17164, ramp_fn=0x17D6C),
    "m510e": dict(_RN_C, edge_fn=0x170A0, ramp_fn=0x17330, stub=0xED20),
    # 5-level Rev_E builds: the 03.0 June code with the PAS config pointer at obj+0xB8
    "m510e_43": dict(_RN_C, cfg=0xB8, edge_fn=0x15620, ramp_fn=0x158B0, stub=0xB150),
    "m510e_36": dict(_RN_C, cfg=0xB8, edge_fn=0x16224, ramp_fn=0x164B4, stub=0xBBD4),
    "m510_36": dict(_RN_C, edge_fn=0x170B8, ramp_fn=0x17348, stub=0xED28),   # the 03.0 June code, moved
    "m510n": dict(_RN_C, edge_fn=0x17982, ramp_fn=0x17C42, stub=0xF6A6),     # edges banded by speed (+0x84)
    "m510n_36": dict(_RN_C, edge_fn=0x17AF8, ramp_fn=0x17D88, stub=0xF6A4),
    # 45.4: the edge function wants three strong calls and reads a torque getter (stubbed)
    "m643n": dict(_RN_A, edge_fn=0x13FEC, ramp_fn=0x147D0, stub=0x9FEC),
    "m500n": dict(_RN_A, edge_fn=0x13FC0, ramp_fn=0x14BA0), "m536n": dict(_RN_A, edge_fn=0x13FF4, ramp_fn=0x14BD4),
}


# New family (GD32F303), booted whole by emu/gd32.py. The pilot pair keeps every variable below at
# the same RAM address [emulated on both]. The engine's gd560 / gd510 builds (MODELS) use them too.
_NF = dict(
    limits=0x2000133C,            # speed-limit struct: +0x26 pedal, +0x28 throttle, +0x2A walk limit,
                                  # +0x36 / +0x38 / +0x3C taper band edges, +0x3A taper floor
    level=0x200039F8,             # level byte the display frame 0x6300 sets (0xFF = walk)
    banks=(0x08038000, 0x08039000, 0x0803A800, 0x0803B800),   # settings banks: CRC-32 word + 0x285 halfwords
    bank_len=0x50E,
    bank_mode6=49, bank_mode5=213,  # bank halfwords (counting the CRC word) loaded into +0x28 / +0x2A
    limit_rec=0x0803C000,         # flash record a 0x3203 speed-limit write goes to
    factory_rec=0x0803A000, factory_len=0xE7,   # record start-up never writes (erased in the emulator)
    copy_rec=0x0803C800, copy_from=0xA5, copy_len=0x21,
                                  # while copy_rec is erased or its last halfword isn't 1..64, start-up erases
                                  # its page and copies factory halfwords 0xA5..0xC5 into it
    # the unlock (2.0 gap 1; hook sites in bafangpatch.MODELS NF_HOOKS): inputs the tests force where
    # the drive-mode choice is called, and what they read back
    mode=0x20000FB4,              # drive mode: 1 idle, 5 walk, 6 throttle, 7 pedal
    fault=0x20000ED8, stop=0x20003724,   # fault word and stop flag: 0 to let the modes run (no sensors here)
    throttle=0x20003746,          # throttle demand the drive-mode choice reads
    pedal=0x200012CE,             # pedal demand
    speed=0x2000375C,             # a signed speed word the drive-mode choice also reads (its idle path checks > 0)
    arb_speed=0x20003C50,         # wheel speed (0.01 km/h) the drive-mode choice compares with the walk limit
                                  # (6.00 km/h) and the throttle's minimum start speed; the unlock's cut-off reads it
    taper_speed=0x20003762,       # the same wheel speed, copied later in the main loop, for the speed taper
    taper_limit=0x72, taper_factor=0xC2,   # limits struct: the limit the taper picked, its factor (0x1000 = full)
    vars=0x20009000,              # the unlock's state: unlocked, presses, last level, idle frames, -, blink, history
    # the status broadcaster (display feedback and limit blink; hook site in bafangpatch.MODELS NF_BCAST):
    # +0x18 pointer to one tick counter (u16) per broadcast-table row, +0x1C pointer to the table
    # header (+4 its row count), +0x20 pointer to a pointer to the table (18-byte rows: index,
    # code u16, 1, length, 0, period u32 in main-loop ticks, data pointer, enable-flag pointer),
    # +0x25 (unaligned) pointer to the frame being built: code u16, id halfword (0x02F8 for a
    # broadcast), length, data
    bcaster=0x20003670,
)
NF_SITES = {
    "gd560": dict(_NF, name="M560 48 V F801 1.5 20 Ah (Europe 0x73)",
                  file="MMG5300C4825F801001.5_20Ah_20241129.bin",
                  sha="1bff912c1cf2d2ef1819412f35ae14f84e18b11a3059996e3d555f06e2dccb21",
                  default_limits=(4500, 4500, 500)),
    "gd510": dict(_NF, name="M510 FC 3.0 48 V F803 82.4 (0x72)",
                  file="MMG522C4814F803082.4_202504141.bin",
                  sha="60f5d266d8210cb52bef10ee10d5393256479321867a6b5641d7164f6f44d0c1",
                  default_limits=(3200, 3200, 500)),
}


def _uc(img):
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    mu.mem_map(0, 0x40000)
    mu.mem_write(B, bytes(img[:0x40000 - B]))
    mu.mem_map(0x1FFF0000, 0x20000)          # SRAM and scratch objects
    return mu


def _call(mu, fn, r0, r1=None, hooks=None, count=200000):
    mu.reg_write(UC_ARM_REG_SP, 0x2000F000)
    mu.reg_write(UC_ARM_REG_R0, r0 & 0xFFFFFFFF)
    if r1 is not None:
        mu.reg_write(UC_ARM_REG_R1, r1 & 0xFFFFFFFF)
    mu.reg_write(UC_ARM_REG_LR, STOP | 1)
    mu.emu_start(fn | 1, STOP, count=count)
    return mu.reg_read(UC_ARM_REG_R0)


# ---------------------------------------------------------------- battery voltage
VOBJ, CAN, SUB = 0x20001000, 0x20002000, 0x20003000


class Battery:
    """Voltage monitor (cut / back-on checks), charge-estimate table, switch-on check
    and the no-data charge-estimate loop of one image."""

    def __init__(self, img, key, model):
        self.s, self.m = SITES[key], model
        self.mu = _uc(img)
        self.est_at = self.s.get("est_at", 0x2D4)
        for at, v in self.s.get("ram_init", ()):     # .data values the startup code copies to RAM
            self.mu.mem_write(at, v)

    def setup(self, counts, mode):
        mu, s = self.mu, self.s
        mu.mem_write(VOBJ + s["vcfg"], struct.pack("<I", self.m["VOLT_CFG"]))
        mu.mem_write(VOBJ + 0x10, bytes([0, mode]))           # record 0, mode (0 rest, 1 riding)
        mu.mem_write(VOBJ + 0x18, struct.pack("<i", counts))  # measured voltage
        mu.mem_write(CAN + s["can_sub"], struct.pack("<I", SUB))
        mu.mem_write(SUB + self.s.get("soc_ptr", 0x5B8), struct.pack("<I", self.m["SOC_CFG"]))
        mu.mem_write(CAN + 0x3C + s["can_vobj"], struct.pack("<I", VOBJ))

    def thresholds(self, lo, hi):
        """{mode: (cut, back)}: lowest count that is not below the cut, lowest that is back on."""
        res = {}
        for mode in (0, 1):
            cut = back = None
            for c in range(lo, hi):
                self.setup(c, mode)
                if cut is None and _call(self.mu, self.s["vcut"], VOBJ) == 0:
                    cut = c
                if back is None and _call(self.mu, self.s["vback"], VOBJ) == 1:
                    back = c
                if cut is not None and back is not None:
                    break
            res[mode] = (cut, back)
        return res

    def soc_tab(self):
        """The charge table's % for the measured voltage (45.4: its rising-voltage filter reset,
        so the table answers directly)."""
        for at in self.s.get("soc_ram", ()):
            self.mu.mem_write(at, bytes(4))
        return _call(self.mu, self.s["soc_tab"], CAN)

    def table_pct(self, volts):
        self.setup(int(volts / K + 0.5), 0)
        return self.soc_tab()

    def switch_on(self, volts):
        """(estimate at switch-on, voltage-table %) for a pack at `volts`."""
        self.setup(int(volts / K + 0.5), 0)
        _call(self.mu, self.s["son"], CAN)
        return self.mu.mem_read(SUB + self.est_at + 0x16, 1)[0], self.soc_tab()


class ChargeSim:
    """The no-data charge estimate as the main loop runs it (est, then est2 with 20)."""
    SYS, IOBJ, ICFG = 0x20004000, 0x20004100, 0x20004200

    def __init__(self, img, key, model, volts):
        self.b = Battery(img, key, model)
        mu, s = self.b.mu, self.b.s
        self.b.setup(int(volts / K + 0.5), 0)
        mu.mem_write(CAN + 0x3C + 8, struct.pack("<I", self.SYS))
        mu.mem_write(CAN + 0x3C + s["can_iobj"], struct.pack("<I", self.IOBJ))
        mu.mem_write(self.IOBJ + 0x40, struct.pack("<I", self.ICFG))
        mu.mem_write(self.ICFG + 4, struct.pack("<i", 4096))
        mu.mem_write(SUB + 0x1FA, b"\x01")                    # set at boot
        _call(mu, s["son"], CAN)
        if not s.get("son_sets", True):      # no switch-on estimate: the first loops after power-up set it
            self.run(volts, 0, 30)

    def est(self):
        return self.b.mu.mem_read(SUB + self.b.est_at + 0x16, 1)[0]

    def run(self, volts, current, loops):
        mu, s = self.b.mu, self.b.s
        out = raw = None
        for _ in range(loops):
            mu.mem_write(VOBJ + 0x18, struct.pack("<i", int(volts / K + 0.5)))
            mu.mem_write(self.IOBJ + 0x14, struct.pack("<i", current))
            if mu.mem_read(SUB + 0x1F9, 1)[0] == 0:           # no Bafang battery frame
                _call(mu, s["est"], CAN)
            _call(mu, s["est2"], CAN, 20)
            out, raw = mu.mem_read(VOBJ + s["soc_at"], 1)[0], mu.mem_read(SUB + self.b.est_at + 0x18, 1)[0]
        return out, raw


# ---------------------------------------------------------------- charge derate
def derate(img, key, soc, temp=0, cap=0, demand=4096):
    """Output of the charge-derate stage for a demand of `demand` (of 4096). M600 46.2.yy reads
    the charge only (temperature and capacity are fetched but not used), as M500 Rev. B does."""
    s = SITES[key]
    fn = s["derate"]
    if fn is None:
        raise ValueError("no charge-derate emulation for " + key)
    mu = _uc(img)
    this, vobj, scr = 0x20001000, 0x20002000, 0x20003000
    mu.mem_write(this + 0x24 + 0xC, struct.pack("<I", vobj))
    mu.mem_write(this + 0x64, struct.pack("<I", scr))
    mu.mem_write(vobj + s["soc_at"], bytes([soc]))
    mu.mem_write(vobj + s.get("temp_at", 0x28) + 0x10, struct.pack("<h", temp))
    mu.mem_write(vobj + 0x10 + s.get("cap_at", 0x18), struct.pack("<H", cap))
    return _call(mu, fn, this, demand, count=5000)


# ---------------------------------------------------------------- per-level assist
def _fake(mu, table):
    def code(uc, addr, size, ud):
        if addr in table:
            v = table[addr](uc)
            if v is not None:
                uc.reg_write(UC_ARM_REG_R0, v)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    mu.hook_add(UC_HOOK_CODE, code)


def pas(img, key, model, level, torque, boost=4096):
    """Pedal-assist demand (of 4096) at `level` for torque helper output `torque`."""
    s = SITES[key]
    mu = _uc(img)
    obj, r5 = 0x20001000, 0x20002000
    _fake(mu, {s["tq"]: lambda uc: torque, s["band"]: lambda uc: boost})
    mu.mem_write(obj + 0x64, struct.pack("<I", r5))
    mu.mem_write(r5 + s["pas_cfg"], struct.pack("<I", model["PAS_CFG"]))
    mu.mem_write(r5, bytes([level]))
    return _call(mu, s["pas"], obj, 0, count=500000)


def _post(img, key, level, torque, cadence, pas_out):
    """Run the outer assist function from its effort update to the end of its per-level
    limits, with the PAS curve output already stored. The effort smoothing factor is read
    from a scratch config set to 4096/4096, so the estimate lands on its steady value for
    this torque and cadence in one pass. M500 36 V reads the cadence from r0 (the getter's
    return value); the others read the smoothed copy at +0x8C."""
    s = SITES[key]
    mu = _uc(img)
    r4, r6, r7 = 0x20003000, 0x20004000, 0x20005000
    mu.mem_write(r4, bytes([level]))
    mu.mem_write(r4 + 0x86, struct.pack("<H", torque))
    mu.mem_write(r4 + 0x8C, struct.pack("<H", cadence))
    mu.mem_write(r6 + 8, struct.pack("<i", pas_out))
    mu.mem_write(r7 + 0xFC, struct.pack("<I", 40960))
    mu.mem_write(s["effort"], bytes(4))
    for reg, v in ((UC_ARM_REG_R0, cadence), (UC_ARM_REG_R4, r4), (UC_ARM_REG_R6, r6),
                   (UC_ARM_REG_R7, r7), (UC_ARM_REG_SP, 0x2000F000)):
        mu.reg_write(reg, v)
    mu.emu_start(s["post"] | 1, s["post_end"], count=5000)
    out = struct.unpack("<i", bytes(mu.mem_read(r6 + 8, 4)))[0]
    eff = struct.unpack("<i", bytes(mu.mem_read(s["effort"], 4)))[0]
    return out, eff


def assist(img, key, model, level, torque, cadence=80, boost=4096):
    """Final pedal-assist demand (of 4096) in normal riding at `level`: the PAS curve, then
    the outer function's effort boost, per-level cap and (not on M500 36 V) the low-cadence
    blend, with the effort estimate settled for steady pedalling at `cadence`."""
    return _post(img, key, level, torque, cadence, pas(img, key, model, level, torque, boost))[0]


def effort(img, key, torque, cadence):
    """The outer function's steady effort estimate for `torque` and `cadence`."""
    return _post(img, key, 1, torque, cadence, 0)[1]


def thr(img, key, level):
    """Throttle cap (of 4096) at assist `level`."""
    s = SITES[key]
    mu = _uc(img)

    def state(uc):                    # fills [r0] with the state word; level in bits 6..9
        uc.mem_write(uc.reg_read(UC_ARM_REG_R0), struct.pack("<I", level << 6))
        return None
    _fake(mu, {s["state"]: state})
    return _call(mu, s["thrcap"], 0x20001000, count=10000)


# ---------------------------------------------------------------- start window
def start_window(img, key, model, level=1, curve=4096, ticks=1000):
    """Run the outer assist function (SITES "outer", called every 10 ms on the bike) tick by
    tick from idle while pedalling goes on, with every function it calls from the original
    image stubbed: the PAS curve returns `curve`, the others 0. Code appended after the image
    (the start-window cap routine) runs for real. Returns (window, out): the ticks spent in
    the start window (state 1) before normal riding (state 2), 0 when idle goes straight to
    riding, and the assist value the first window tick stores (None without a window).
    window is None when the window is still running after `ticks` ticks (ticks=2 is enough
    for `out`)."""
    s = SITES[key]
    lo, hi = s["outer"]
    mu = _uc(img)
    r5, r4 = 0x20001000, 0x20003000

    def stub(uc, addr, size, ud):
        uc.reg_write(UC_ARM_REG_R0, (curve if addr == s["pas"] else 0) & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    mu.hook_add(UC_HOOK_CODE, stub, None, 0, lo - 1)
    mu.hook_add(UC_HOOK_CODE, stub, None, hi, model["SIZE"] + B - 1)
    mu.mem_write(r5 + 0x64, struct.pack("<I", r4))
    mu.mem_write(r4, bytes([level]))
    mu.mem_write(r4 + 0x6E, b"\x01\x01")               # both "pedalling" flags set
    mu.mem_write(r4 + 0x7C, struct.pack("<I", 100))     # start check: helper (stub 0) < 100
    window, out = 0, None
    for _ in range(ticks):
        before = mu.mem_read(r4 + 0x6C, 1)[0]
        _call(mu, lo, r5, count=10000)
        after = mu.mem_read(r4 + 0x6C, 1)[0]
        if before == 1:
            window += 1
            if out is None:
                out = struct.unpack("<i", bytes(mu.mem_read(r5 + 0x2C + 8, 4)))[0]
        if after == 2:
            return window, out
    return None, out


# ---------------------------------------------------------------- label texts (BESST replies)
def label_reply(img, key, field):
    """Run the image's own BESST reply for label text `field` (0 software version, 1 hardware
    version, 2 model): its long-transfer steps in order, as the CAN state machine calls them
    after each acknowledge. Returns (total, data, sub): the total length the start frame
    announces, the bytes handed to the data frames (in order), and the sub id (0x60xx)."""
    s = SITES[key]
    lb = s["label"]
    mu = _uc(img)
    obj, sub = 0x20001000, 0x20002000
    mu.mem_write(obj + s["can_sub"], struct.pack("<I", sub))
    got = dict(total=None, sub=None, data=b"", done=False)

    def word(uc, i):                  # i-th stacked argument of the stubbed call
        return struct.unpack("<I", bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_SP) + 4 * i, 4)))[0]

    def start(uc):                    # [sp] = 0x60, [sp+4] = total length, r3 = sub
        got["total"], got["sub"] = word(uc, 1), (word(uc, 0) << 8) | uc.reg_read(UC_ARM_REG_R3)

    def mid(uc):                      # [sp] = 8 data bytes
        got["data"] += bytes(uc.mem_read(word(uc, 0), 8))

    def end(uc):                      # [sp] = length, [sp+4] = data
        got["data"] += bytes(uc.mem_read(word(uc, 1), word(uc, 0)))
        got["done"] = True
    table = {lb["start"]: start, lb["mid"]: mid, lb["end"]: end, lb["check"]: lambda uc: 1}
    table.update({a: (lambda uc: 0) for a in lb["stubs"]})
    _fake(mu, table)
    for fn in lb["steps"][field]:
        _call(mu, fn, obj, count=20000)
        if got["done"]:
            break
    return got["total"], got["data"], got["sub"]


# ---------------------------------------------------------------- assist run-on
GPIO = 0x400FF100                 # the cadence pin's port (PDIR at +0x10) on every build


def _runon_mu(img, key, model, speed, cadence):
    r = RUNON[key]
    mu = _uc(img)
    mu.mem_map(GPIO & ~0xFFF, 0x1000)
    this, obj = 0x20001000, 0x20001400
    mu.mem_write(this + r["obj"], struct.pack("<I", obj))
    mu.mem_write(obj + r["cfg"], struct.pack("<I", model["RUNON_CFG"]))
    for at, v in ((0x84, speed), (0x86, cadence), (0x8A, speed)):
        mu.mem_write(obj + at, struct.pack("<H", v))
    return mu, r, this, obj


def runon_edges(img, key, model, speed=400, cadence=120, limit=400):
    """Cadence edges with no pedal force before the assist flag clears (32 or 48 edges per crank
    turn): the flag is set with a strong push, then the cranks turn on with no force. `speed`
    (0.1 km/h) and `cadence` (rpm) pick the band; the defaults pick the last one."""
    mu, r, this, obj = _runon_mu(img, key, model, speed, cadence)
    if r.get("stub"):
        _fake(mu, {r["stub"]: lambda uc: 0x1000})
    pin = struct.unpack_from("<H", bytes(img), model["RUNON_CFG"] - B + 8)[0]
    for _ in range(6):                # 03.6 wants three strong calls in a row
        flag = _call(mu, r["edge_fn"], this, 3000) & 0xFF
    if flag != 1:
        return None
    level = 0
    for n in range(1, limit + 1):
        level ^= 1
        mu.mem_write(GPIO + 0x10, struct.pack("<I", level << pin))
        if _call(mu, r["edge_fn"], this, 0) & 0xFF == 0:
            return n
    return limit


def runon_fade(img, key, model, speed=400, cadence=120, limit=2000):
    """Milliseconds (100 Hz calls) for the assist output ramp to fall from full to 0 once its
    target drops to 0; the band as in runon_edges."""
    mu, r, this, obj = _runon_mu(img, key, model, speed, cadence)
    ramp = obj + 0x4C                 # up step, down step, target, output
    full = 0x1000 << 8 if r["fam"] == "C" else 0x1000      # family C keeps 8 more fraction bits
    mu.mem_write(ramp + 8, struct.pack("<ii", full, full))
    for n in range(1, limit + 1):
        if r["fam"] == "C":           # (this, target, up-time scale)
            mu.reg_write(UC_ARM_REG_R2, 0x1000)
            out = _call(mu, r["ramp_fn"], this, 0)
        else:                         # (this, mode); target at this+tgt
            out = _call(mu, r["ramp_fn"], this, 0)
        if out & 0xFFFF == 0:
            return n * 10
    return None


def floor_036(img, key, model, target):
    """M510 03.6 only: run the assist target clamp of its pedalling state (from the 0..4096 clamp
    to the call that uses the target) on `target`; returns the target it goes on with."""
    mu = _uc(img)
    r7 = 0x20001000
    mu.mem_write(r7 + 8, struct.pack("<i", target))
    mu.reg_write(UC_ARM_REG_R7, r7)
    a, b = model["FLOOR_AT"] - 0x1C, model["FLOOR_AT"] + 6        # 0x181B2 .. 0x181D4 on 03.6
    mu.reg_write(UC_ARM_REG_SP, 0x2000F000)
    mu.emu_start(a | 1, b, count=1000)
    return struct.unpack("<i", bytes(mu.mem_read(r7 + 8, 4)))[0]


# ---------------------------------------------------------------- M510 speed taper
def m510_taper(img, key, level, pct, speed, limit=250, demand=4096, floor=0):
    """Run an M510 build's speed taper: (this, demand) -> the demand after the speed limit.
    The limit is the speed object's +0x4A (0.1 km/h), scaled by the level's speed % (byte
    0x70 + level - 1 of the block at [this+0x70]); the speed comes from the object's method at
    +0x20; the level is bits 6-9 of the word at [[this+0x34]+0x1C]; [this+0x6C]+8 is the floor
    used just above the limit. `pct` is one value for every level or a list of nine. The offsets
    are for the 9-level builds (struct at this+0x30); the 5-level builds (t_off) read only the
    speed object and the floor, and no level speed %."""
    s = SITES[key]
    mu = _uc(img)
    this, spd, lvobj, flo, par, stub = 0x20001000, 0x20001100, 0x20001200, 0x20001280, 0x20001300, 0x20001400
    o = s.get("t_off", 0x30)
    for at, v in ((o + 8, spd), (o + 4, lvobj), (o + 0x3C, flo), (o + 0x40, par)):
        mu.mem_write(this + at, struct.pack("<I", v))
    mu.mem_write(spd + 0x4A, struct.pack("<H", limit))
    mu.mem_write(spd + 0x20, struct.pack("<I", stub | 1))
    mu.mem_write(stub, bytes.fromhex("00487047") + struct.pack("<i", speed))   # ldr r0,[pc]; bx lr
    mu.mem_write(lvobj + 0x1C, struct.pack("<II", level << 6, 0))
    mu.mem_write(flo + 8, struct.pack("<I", floor))
    mu.mem_write(par + 0x70, bytes(pct if isinstance(pct, (list, tuple)) else [pct] * 9))
    return _call(mu, s["taper"], this, demand)
