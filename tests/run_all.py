#!/usr/bin/env python3
"""Full test matrix for bafangpatch.py on all six supported builds.

Usage:
  python3 -I tests/run_all.py [--fw DIR] [--custom FILE ...] [--key m600,m500,...]

--fw      folder searched (recursively) for the stock images; they are picked by
          sha256, so file names don't matter. Default: the repo's
          Firmwares/Official/Motor next to this tool. Every other motor image found
          there must be refused.
--custom  label-edited copies of a stock image (such as the owner's custom M600
          48 V file). Each must be accepted, and every patch of it must equal the
          same patch of stock with only the label kept.
--key     run only these builds.

Every check runs the engine (in-process, the same main() the GUI calls), compares
bytes, or runs the image's own code in Unicorn (pip install unicorn capstone).
See tests/TEST_MATRIX.md for what each check is based on.
"""
import contextlib
import hashlib
import importlib.util
import io
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# Stock images: firmware/ next to the tool (tests/fetch_stock.py fills it), else the
# Bafang_M500_M600 repo's Firmwares/Official/Motor when the tool sits inside that repo.
FW_DEFAULT = next((p for p in (os.path.join(ROOT, "firmware"),
                               os.path.join(os.path.dirname(ROOT), "Firmwares", "Official", "Motor"))
                   if os.path.isdir(p)), os.path.join(ROOT, "firmware"))


def load(name, path):
    """Load a module by path (never put the tool folder on sys.path)."""
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


bp = load("bafangpatch", os.path.join(ROOT, "bafangpatch.py"))
emu = load("emulators", os.path.join(ROOT, "emu", "emulators.py"))
B = bp.FLASH_BASE
TMP = tempfile.mkdtemp(prefix="bafangt_")
results = []


def check(tid, desc, ok, detail="", skip=False):
    status = "SKIP" if skip else ("PASS" if ok else "FAIL")
    results.append((tid, desc, status, detail))
    print("%-9s %-5s %s%s" % (tid, status, desc, ("  [%s]" % detail) if detail else ""))
    return ok


def build(src, opts):
    """Run the engine in-process. Returns (ok, text, data)."""
    out = os.path.join(TMP, "b%d.bin" % len(os.listdir(TMP)))
    buf = io.StringIO()
    ok = True
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            bp.main([src, out] + opts)
    except SystemExit as e:
        ok = e.code in (None, 0)
        if isinstance(e.code, str):
            buf.write(e.code)
    finally:
        bp.ALLOWED = set(bp.MODELS)          # undo --family for the next call
    data = None
    if ok and os.path.exists(out):
        with open(out, "rb") as f:
            data = f.read()
    return ok and data is not None, buf.getvalue(), data


def diff(a, b):
    n = max(len(a), len(b))
    return {i for i in range(n) if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)}


def u32(img, flash):
    return struct.unpack_from("<I", img, flash - B)[0]


def find_stock(fw_dir):
    """{key: path} for the six stock images and a list of other motor images, by sha256."""
    want = {m["SHA"]: k for k, m in bp.MODELS.items()}
    stock, other = {}, []
    for dp, _, fs in os.walk(fw_dir):
        for f in sorted(fs):
            if not f.lower().endswith(".bin"):
                continue
            p = os.path.join(dp, f)
            with open(p, "rb") as fh:
                d = fh.read()
            k = want.get(hashlib.sha256(d).hexdigest())
            if k:
                stock.setdefault(k, p)
            elif d[:1] in (b"\x88", b"\x89", b"\x93") or "motor" in p.lower():
                other.append(p)
    return stock, other


def label_loads(img, m):
    """Addresses inside the label that the code loads with a pc-relative ldr. Every halfword is
    tried as an ldr (16-bit ldr rT,[pc,#i] or 32-bit ldr.w rT,[pc,#+/-i]), so no load is missed;
    words that only look like label pointers (code bytes) are not loaded and drop out."""
    lo, hi = m["LABEL"], m["LABEL"] + bp.LABEL_LEN
    pool = {o + B: struct.unpack_from("<I", img, o)[0] for o in range(0, len(img) - 3, 4)}
    pool = {a: v for a, v in pool.items() if lo <= v < hi}
    refs = set()
    for o in range(0, len(img) - 3, 2):
        h, a = struct.unpack_from("<H", img, o)[0], o + B
        if h & 0xF800 == 0x4800:
            t = ((a + 4) & ~3) + (h & 0xFF) * 4
        elif h in (0xF8DF, 0xF85F):
            i = struct.unpack_from("<H", img, o + 2)[0] & 0xFFF
            t = ((a + 4) & ~3) + (i if h == 0xF8DF else -i)
        else:
            continue
        if t in pool:
            refs.add(pool[t])
    return refs


# per-class test values: (low-voltage cut riding,rest,back-on), switch-on volts
CLASS = {48: ((39.0, 41.0, 45.0), 43.0), 43: ((35.0, 37.0, 42.0), 40.0), 36: ((29.0, 31.0, 35.0), 33.0)}


def vclass(m):
    return {40.0: 48, 36.0: 43, 30.4: 36}[m["V_RIDE_STOCK"]]


def run_variant(key, path):
    m = bp.MODELS[key]
    sv = bp.stock_values(key)
    with open(path, "rb") as f:
        S = f.read()
    t = key.upper()
    print("\n==== %s  %s  (%s)" % (key, m["NAME"], os.path.basename(path)))

    # ---------------- S: stock image facts the patches rely on ----------------
    info = bp.identify(S)
    check(t + "-S1", "identified as official stock %s" % key, info["kind"] == "stock" and info["key"] == key)
    check(t + "-S2", "initial SP = 0x20003000 (top of S32K142 SRAM_U)", u32(S, 0x5000) == 0x20003000)
    vr = m["VARS_RAM"]
    lits = [v for (v,) in struct.iter_unpack("<I", S[:len(S) // 4 * 4]) if vr <= v < vr + 0x28]
    check(t + "-S3", "no literal in the stock image points into the unlock RAM slot 0x%X..+0x28" % vr, not lits,
          ", ".join(hex(v) for v in lits))
    check(t + "-S4", "image ends at 0x%X, unlock block 0x%X..0x%X inside 256 KB flash"
          % (B + len(S), m["UNLOCK_BASE"], m["UNLOCK_BASE"] + len(m["UNLOCK_BLOB"])),
          B + len(S) <= m["UNLOCK_BASE"] and m["UNLOCK_BASE"] + len(m["UNLOCK_BLOB"]) <= 0x40000)
    check(t + "-S5", "unlock RAM slot below the stack", vr + 8 <= 0x20003000 - 0x400)

    # ---------------- R: round trips ----------------
    ok, out, d = build(path, [])
    check(t + "-R1", "no options -> byte-identical", ok and d == S)
    if m["DERATE_OK"]:
        ok, out, d = build(path, ["--charge-steps", sv["charge_steps"]])
        check(t + "-R2", "--charge-steps %s (stock) -> byte-identical" % sv["charge_steps"], ok and d == S)
    ok, out, d = build(path, ["--switch-on-empty", "%.1f" % sv["son"]])
    check(t + "-R3", "--switch-on-empty %.1f (stock) -> byte-identical" % sv["son"], ok and d == S)
    lv_stock = "%.1f,%.1f,%.1f" % (sv["lv_ride"], sv["lv_rest"], sv["lv_back"])
    ok, out, d = build(path, ["--low-voltage-cut", lv_stock])
    if ok:
        # The option also anchors the charge estimate's 0 % and the switch-on check to the
        # riding cut, so with stock volts only those may change (on 48 V builds the
        # estimate's 0 % already sits at the riding cut, so only the switch-on byte moves).
        dd = diff(S, d)
        son = {m["SON"] - B}
        recs = set()
        for rec in m["VOLT_RECS"]:
            recs |= set(range(rec + 24 - B, rec + 40 - B))
        soc = set(range(m["SOC_BP0"] - B, m["SOC_BP0"] - B + 4)) | set(range(m["SOC_SL0"] - B, m["SOC_SL0"] - B + 4)) \
            | set(range(m["SOC_OF0"] - B, m["SOC_OF0"] - B + 2))
        rc = bp.volts_to_counts(sv["lv_ride"])
        allowed_r4 = son | (recs if sv["lv_records_differ"] else set()) | (soc if rc != m["SOC_ORIG"][0] else set())
        tab0 = emu.Battery(d, key, m).table_pct(sv["lv_ride"] + 0.01)
        check(t + "-R4", "--low-voltage-cut %s (stock volts) changes only the switch-on byte%s%s; estimate 0%% "
              "at the riding cut" % (lv_stock, ", the second voltage record" if sv["lv_records_differ"] else "",
                                     ", the estimate's 0 % point" if rc != m["SOC_ORIG"][0] else ""),
              dd <= allowed_r4 and (m["SON"] - B) in dd and tab0 == 0, "%d bytes" % len(dd))
    else:
        check(t + "-R4", "--low-voltage-cut %s (stock) accepted" % lv_stock, False, out.strip()[-80:])

    # ---------------- R: refusals ----------------
    (lr, ls, lb), son_v = CLASS[vclass(m)]
    rl, rh, shi, bh, snl, snh = m["VLIM"]
    bad = [["--switch-on-empty", str(snl - 1)], ["--switch-on-empty", str(snh + 1)],
           ["--low-voltage-cut", "%g,%g,%g" % (rl - 1, ls, lb)], ["--low-voltage-cut", "%g,%g,%g" % (lr, lr - 0.5, lb)],
           ["--low-voltage-cut", "%g,%g,%g" % (lr, ls, ls + 0.5)], ["--low-voltage-cut", "%g,%g,%g" % (lr, ls, bh + 1)],
           ["--current-amps", "4.9"], ["--current-amps", str(m["CUR_MAX"] + 0.5)],
           ["--speed-cap-kmh", "0"], ["--speed-cap-kmh", "301"],
           ["--unlock", "--unlock-code", "ud"], ["--unlock", "--unlock-code", "uuuuuu"],
           ["--unlock", "--unlock-code", "uxud"], ["--unlock", "--unlock-code", "+x-+"],
           ["--unlock", "--unlock-code", "+-"], ["--unlock", "--throttle-cap-kmh", "4.1"],
           ["--unlock", "--throttle-cap-kmh", "6"], ["--unlock", "--unlock-limit-kmh", "3"],
           ["--unlock", "--unlock-gap-s", "0.2"], ["--unlock", "--speed-cap-kmh", "30"],
           ["--throttle-level-pct", "40,55,70,85"], ["--throttle-level-pct", "40,55,70,85,101"],
           ["--pas-level-gain", "0,9,11,13,15"], ["--pas-level-gain", "7,9,11,13,61"],
           ["--pas-level-max-pct", "35,55,76,88"], ["--start-window-max-pct", "35,55,76,88"],
           ["--start-window-max-pct", "35,55,76,88,101"], ["--start-window-s", "5.1"],
           ["--start-window-s", "1.25"], ["--start-window-s", "0", "--start-window-max-pct", "35,55,76,88,100"]]
    for (opt, _, _), (_, n) in zip(bp.LABEL_TEXTS, m["LABEL_SEND"]):
        bad += [[opt, "X" * (n + 1)], [opt, ""], [opt, "   "], [opt, "CR X10N \u00e9"]]
    if m["DERATE_OK"]:
        bad += [["--charge-steps", "10:74,10:37,5:30"], ["--charge-steps", "15:101,10:37,5:30"],
                ["--charge-steps", "15:74,10:37,5:30", "--battery-derate", "off"]]
    else:
        bad += [["--charge-steps", "15:74,10:37,5:30"], ["--battery-derate", "warm"], ["--battery-derate", "off"]]
    if m["PA_OK"]:
        bad += [["--phase-advance-deg", "26"], ["--phase-advance-amps", "0.5"], ["--phase-advance-amps", "61"]]
    else:
        bad += [["--phase-advance-deg", "10"], ["--phase-advance-amps", "15"]]
    refused = [o for o in bad if not build(path, o)[0]]
    missed = [" ".join(o) for o in bad if o not in refused]
    check(t + "-R5", "refuses %d invalid option sets" % len(bad), not missed, "; ".join(missed))
    other = "m500" if bp.family_of(key) == "m600" else "m600"
    ok, out, d = build(path, ["--family", other])
    check(t + "-R6", "--family %s refuses it and names the right family" % other,
          not ok and bp.FAMILY_NAME[bp.family_of(key)] in out)
    ok, out, d = build(path, ["--family", bp.family_of(key)])
    check(t + "-R7", "--family %s accepts it" % bp.family_of(key), ok and d == S)

    # ---------------- I: input classes ----------------
    lab = bytearray(S)
    lo = m["LABEL"] - B
    lab[lo:lo + 20] = b"CRX10NC9999i000000.0"
    lab_p = os.path.join(TMP, "%s-label.bin" % key)
    with open(lab_p, "wb") as f:
        f.write(lab)
    check(t + "-I1", "label-edited copy is accepted as %s (label)" % key, bp.identify(lab)["kind"] == "label")
    ok1, _, a = build(path, ["--unlock"])
    ok2, _, b = build(lab_p, ["--unlock"])
    check(t + "-I2", "patching the label-edited copy = patching stock, label kept",
          ok1 and ok2 and diff(a, b) <= set(range(lo, lo + 20)) and b[lo:lo + 20] == lab[lo:lo + 20])
    mod = bytearray(S)
    mod[0x200] ^= 0x01
    mod_p = os.path.join(TMP, "%s-mod.bin" % key)
    with open(mod_p, "wb") as f:
        f.write(mod)
    ok, out, _ = build(mod_p, [])
    check(t + "-I3", "a copy with one code byte changed is refused", not ok and "not stock" in out)
    pat_p = os.path.join(TMP, "%s-patched.bin" % key)
    with open(pat_p, "wb") as f:
        f.write(a)
    ok, out, _ = build(pat_p, ["--unlock"])
    check(t + "-I4", "an already patched file is refused", not ok and "already patched" in out)
    cur = bytearray(S)
    struct.pack_into("<I", cur, m["CUR_LIMIT"] - B, 500)
    cur_p = os.path.join(TMP, "%s-cur.bin" % key)
    with open(cur_p, "wb") as f:
        f.write(cur)
    ok, out, _ = build(cur_p, [])
    check(t + "-I5", "a copy with the current limit patched in place is refused", not ok)

    # ---------------- C: single-site values ----------------
    amps = min(m["CUR_MAX"], m["CUR_STOCK"] + 1.0)
    ok, out, d = build(path, ["--current-amps", "%g" % amps])
    want = round(amps * 409600 / m["CUR_SCALE"])
    check(t + "-C1", "--current-amps %g writes %d counts at CUR_LIMIT and nothing else" % (amps, want),
          ok and u32(d, m["CUR_LIMIT"]) == want and diff(S, d) <= set(range(m["CUR_LIMIT"] - B, m["CUR_LIMIT"] - B + 4)))
    ok, out, d = build(path, ["--speed-cap-kmh", "32"])
    if ok:
        mu = emu._uc(d)
        mu.mem_write(0x20001000 + 0x4A, struct.pack("<H", 250))
        got = emu._call(mu, m["SPEED_GETTER"], 0x20001000)
    check(t + "-C2", "--speed-cap-kmh 32: the speed-limit getter returns 320 (emulated)", ok and got == 320)
    if m["PA_OK"]:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        ok, out, d = build(path, ["--phase-advance-deg", "10", "--phase-advance-amps", "22.5"])

        def ins(a, n):
            i = next(md.disasm(d[a - B:a - B + n], a))
            return "%s %s" % (i.mnemonic, i.op_str)
        got = (ins(m["PA_MOVS"], 2), ins(m["PA_RSBS"], 4), ins(m["PA_IFULL"][0], 4))
        check(t + "-C3", "phase advance 10 deg / 22.5 A decodes as movs #0xa, rsbs.w #0xa, movw r1 #0x8ca",
              ok and got == ("movs r0, #0xa", "rsbs.w r0, r0, #0xa", "movw r1, #0x8ca"), " / ".join(got))

    # ---------------- A: diff audit ----------------
    singles = {"unlock": ["--unlock"], "lv": ["--low-voltage-cut", "%g,%g,%g" % (lr, ls, lb)],
               "son": ["--switch-on-empty", "%g" % son_v], "amps": ["--current-amps", "%g" % amps],
               "gain": ["--pas-level-gain", "6,9,11,13,15"]}
    if m["DERATE_OK"]:
        singles["charge"] = ["--charge-steps", "15:74,10:37,5:30"]
    foot, img = {}, {}
    for k, o in singles.items():
        ok, out, d = build(path, o)
        img[k], foot[k] = d, (diff(S, d) if d else None)
        check(t + "-A1", "single option %s builds (%s bytes changed)" % (" ".join(o), len(foot[k]) if d else "-"), ok)
    combo_keys = [k for k in ("unlock", "charge", "lv", "son") if k in singles]
    combo_opts = sum((singles[k] for k in combo_keys), [])
    ok, out_combo, combo = build(path, combo_opts)
    cd = diff(S, combo) if ok else set()
    allowed = set().union(*(foot[k] for k in combo_keys if foot[k] is not None))
    check(t + "-A2", "combination (%s) changes only bytes its single options change" % "+".join(combo_keys),
          ok and cd <= allowed, "%d unexpected" % len(cd - allowed))
    mism = [i for i in cd if not any(img[k] and i < len(img[k]) and img[k][i] == combo[i] for k in combo_keys)]
    check(t + "-A3", "every changed byte equals the value its own option writes", ok and not mism, "%d differ" % len(mism))

    # ---------------- U: unlock (emulated) ----------------
    up = os.path.join(TMP, "%s-combo.bin" % key)
    with open(up, "wb") as f:
        f.write(combo)
    tu = os.path.join(ROOT, "unlock", "test_unlock.py")
    r = subprocess.run([sys.executable, "-I", tu, up], capture_output=True, text=True)
    mres = re.search(r"(\d+) failure", r.stdout)
    n_ok = len(re.findall(r" ok$", r.stdout, re.M))
    check(t + "-U1", "unlock emulator suite on the combination (%d checks)" % n_ok,
          mres and mres.group(1) == "0" and n_ok >= 39)
    for code in ("uuuddd", "ddduuu", "ududud"):
        ok, out, d = build(path, ["--unlock", "--unlock-code", code, "--throttle-cap-kmh", "2.5",
                                  "--unlock-limit-kmh", "45"])
        p = os.path.join(TMP, "%s-%s.bin" % (key, code))
        with open(p, "wb") as f:
            f.write(d)
        r = subprocess.run([sys.executable, "-I", tu, p], capture_output=True, text=True)
        mres = re.search(r"(\d+) failure", r.stdout)
        check(t + "-U2", "unlock suite with code %s, cap 2.5 km/h, limit 45 km/h" % code,
              ok and mres and mres.group(1) == "0")
    same = []
    for pm, ud in (("+++---", "uuuddd"), ("---+++", "ddduuu"), ("+-+-+-", "ududud"),
                   ("++++----++++----", None)):
        ok1, _, a1 = build(path, ["--unlock", "--unlock-code=" + pm])
        ok2, _, a2 = build(path, ["--unlock"] + (["--unlock-code", ud] if ud else []))
        same.append(ok1 and ok2 and a1 == a2)
    check(t + "-U5", "codes written with + and - build the same files as u and d (+++---, ---+++, +-+-+-, "
          "and the default ++++----++++----)", all(same), str(same))
    cfg = combo[m["UNLOCK_BASE"] - B:m["UNLOCK_BASE"] - B + 12]
    cap, clen, gap, ulim, bits = struct.unpack_from("<HBBHH", cfg, 4)
    check(t + "-U3", "config block: ULK3, throttle 4.0 km/h, 16 presses, 3.0 s, 99.0 km/h, code 0xF0F0",
          cfg[:4] == b"ULK3" and (cap, clen, gap, ulim, bits) == (40, 16, 30, 990, 0xF0F0))
    ok, out, d = build(path, ["--unlock"])
    big = len(d) > bp.LARGEST_OFFICIAL
    check(t + "-U4", "size with unlock %d B (largest official %d B)%s"
          % (len(d), bp.LARGEST_OFFICIAL, ": the tool prints a size note" if big else ""),
          ok and (("note:" in out) == big))

    # ---------------- B: battery (emulated, checked against stock first) ----------------
    bs = emu.Battery(S, key, m)
    lo_c, hi_c = int((rl - 4) / emu.K), int((bh + 4) / emu.K)
    th = bs.thresholds(lo_c, hi_c)
    rec = m["VOLT_REC_ORIG"][0]
    check(t + "-B0", "emulator on stock: cut/back-on = stored record (rest %d/%d, riding %d)"
          % (rec[0], rec[1], rec[2]), th == {0: (rec[0], rec[1] + 1), 1: (rec[2], rec[3] + 1)}, str(th))
    bc = emu.Battery(combo, key, m)
    th2 = bc.thresholds(lo_c, hi_c)
    K = emu.K
    rest, back, ride = th2[0][0] * K, th2[0][1] * K, th2[1][0] * K
    check(t + "-B1", "rest cut %g V, riding cut %g V, back on %g V" % (ls, lr, lb),
          abs(rest - ls) < 0.03 and abs(ride - lr) < 0.03 and abs(back - lb) < 0.03,
          "rest %.2f, riding %.2f, back %.2f" % (rest, ride, back))
    check(t + "-B2", "riding cut %g V = %.2f V/cell, above the 2.5 V cell minimum"
          % (lr, lr / {48: 13, 43: 12, 36: 10}[vclass(m)]), lr / {48: 13, 43: 12, 36: 10}[vclass(m)] >= 2.5)
    p0, p1 = bc.table_pct(lr + 0.001), bc.table_pct(lr - 0.1)
    check(t + "-B3", "charge estimate 0%% at the riding cut %g V and below" % lr, p0 == 0 and p1 == 0, "%d/%d" % (p0, p1))
    mo = re.search(r"switch-on: starts at 0% \(no assist\) below ([0-9.]+) V", out_combo)
    son_act = float(mo.group(1)) if mo else son_v
    sb, sa = bc.switch_on(son_act - 0.1)[0], bc.switch_on(son_act + 0.1)[0]
    check(t + "-B4", "switch-on (asked %g V, nearest step %.2f V): 0%% (no assist) below, not above"
          % (son_v, son_act), mo is not None and abs(son_act - son_v) < 0.6 and sb == 0 and sa > 0,
          "%d / %d" % (sb, sa))
    s0b, s0a = bs.switch_on(sv["son"] - 0.1)[0], bs.switch_on(sv["son"] + 0.15)[0]
    check(t + "-B5", "emulator on stock: switch-on 0%% below %.1f V, not above" % sv["son"], s0b == 0 and s0a > 0)
    if m["DERATE_OK"]:
        st = {s: round(emu.derate(S, key, s) * 100 / 4096) for s in (10, 11, 20, 21, 30, 31)}
        check(t + "-B6", "emulator on stock: charge steps 30% to 10%, 37% to 20%, 74% to 30%",
              st == {10: 30, 11: 37, 20: 37, 21: 74, 30: 74, 31: 100}, str(st))
        steps = {s: round(emu.derate(combo, key, s) * 100 / 4096) for s in (0, 1, 5, 6, 10, 11, 15, 16, 100)}
        check(t + "-B7", "charge steps: 0%->0, 1-5%->30%, 6-10%->37%, 11-15%->74%, 16%+ ->100%",
              steps == {0: 0, 1: 30, 5: 30, 6: 37, 10: 37, 11: 74, 15: 74, 16: 100, 100: 100}, str(steps))
        for temp, capah in ((20, 0), (-5, 0), (20, 13000)):
            same = all(emu.derate(S, key, s, temp, capah) == emu.derate(combo, key, s, temp, capah)
                       for s in range(0, 101, 3))
            check(t + "-B8", "charge steps change nothing else (battery %d C, capacity %d)" % (temp, capah), same)
        for mode in ("warm", "off"):
            ok, out, d = build(path, ["--battery-derate", mode])
            v = {s: round(emu.derate(d, key, s) * 100 / 4096) for s in (5, 15, 25, 50)}
            want = {"warm": lambda x: x[50] == 100, "off": lambda x: all(val == 100 for val in x.values())}[mode]
            check(t + "-B9", "--battery-derate %s at 0 C: %s" % (mode, v), ok and want(v))
    sim = emu.ChargeSim(combo, key, m, m["V_RIDE_STOCK"] * 1.2)
    start = sim.est()
    low, _ = sim.run(m["V_RIDE_STOCK"] * 1.15, 1500, 3000)
    back2, _ = sim.run(m["V_RIDE_STOCK"] * 1.2, 0, 1500)
    check(t + "-B10", "no-data estimate falls under sag and comes back after rest",
          low < start - 10 and back2 >= start - 2, "%d -> %d -> %d" % (start, low, back2))

    # ---------------- L: per-level assist ----------------
    same = all(emu.pas(S, key, m, L, tq) == emu.pas(combo, key, m, L, tq) for L in range(1, 6) for tq in (1000, 2500))
    check(t + "-L1", "pedal assist per level unchanged in the combination", same)
    same = all(emu.thr(S, key, L) == emu.thr(combo, key, L) for L in range(1, 6))
    check(t + "-L2", "throttle cap per level unchanged in the combination", same)
    ok, out, d = build(path, ["--throttle-level-pct", "50,60,70,80,90"])
    got = [round(emu.thr(d, key, L) * 100 / 4096) for L in range(1, 6)] if ok else None
    check(t + "-L3", "--throttle-level-pct 50,60,70,80,90 gives those caps", got == [50, 60, 70, 80, 90], str(got))
    ok, out, d = build(path, ["--pas-level-gain", "14,18,22,26,30"])
    up_ = all(emu.pas(d, key, m, L, 1000) >= emu.pas(S, key, m, L, 1000) for L in range(1, 6)) if ok else False
    gain = d[m["PAS_GAIN"] - B:m["PAS_GAIN"] - B + 5] if ok else b""
    check(t + "-L4", "--pas-level-gain 14..30 stored and never lowers assist (emulated)",
          ok and list(gain) == [14, 18, 22, 26, 30] and up_)
    # Normal riding runs the PAS curve through the outer function: effort boost, per-level cap,
    # low-cadence blend. The level max must hold over a torque/cadence sweep.
    caps = [1433, 2252, 3112, 3604, 4096]
    top = [max(emu.assist(S, key, m, L, tq, c) for tq in range(760, 4100, 120) for c in (40, 60, 80))
           for L in range(1, 6)]
    check(t + "-L5", "stock: final assist never exceeds the level max 35/55/76/88/100 % (sweep)",
          top == caps, str(top))
    ok, out, d = build(path, ["--pas-level-max-pct", "35,55,76,88,100"])
    check(t + "-L6", "--pas-level-max-pct with the stock values leaves the file byte-identical",
          ok and d == S)
    pct = [25, 40, 60, 70, 80]
    ok, out, d = build(path, ["--pas-level-max-pct", ",".join(map(str, pct))])
    want = [int(p * 4096 / 100) for p in pct]
    hi = [emu.assist(d, key, m, L, 3000) for L in range(1, 6)] if ok else None
    full = [emu.pas(d, key, m, L, 4000) for L in range(1, 6)] if ok else None
    top = [max(emu.assist(d, key, m, L, tq, c) for tq in range(760, 4100, 120) for c in (40, 60, 80))
           for L in range(1, 6)] if ok else None
    light = all(emu.assist(d, key, m, L, 1000) == emu.assist(S, key, m, L, 1000) for L in range(1, 6)) if ok else False
    check(t + "-L7", "--pas-level-max-pct 25,40,60,70,80: cap, high-effort and full-load values all moved, "
          "light pedalling unchanged (emulated)", hi == want and full == want and top == want and light,
          "cap %s full %s sweep %s" % (hi, full, top))

    # ---------------- W: start window (cap and length) ----------------
    # After pedalling starts or resumes, the outer function's state 1 runs for 300 ticks of
    # 10 ms with the curve alone, capped only at 4096. --start-window-max-pct calls an appended
    # routine that caps it per level; --start-window-s changes the tick count (0: idle goes
    # straight to riding, as on M500 48 V). Emulated with the whole outer function.
    if m["START_CAP"]:
        sc, sw, si = m["START_CAP"] - B, m["START_WIN"] - B, m["START_IDLE"] - B
        vals = (-1, 0, 819, 1433, 2000, 3276, 4095, 4096, 4097, 6000)

        def first(img, cap):         # every level's first window tick = min(curve, cap)
            return all(emu.start_window(img, key, m, L, x, ticks=2)[1] == min(x, cap[L])
                       for L in range(7) for x in vals)

        def ticks(img):
            return emu.start_window(img, key, m, 1, 3000)[0]

        def riding(img):
            return all(emu.assist(img, key, m, L, tq) == emu.assist(S, key, m, L, tq)
                       for L in range(1, 6) for tq in (1200, 3000))
        check(t + "-W1", "stock bytes: window cap 0x%X (4096), window compare 0x%X (300 ticks), idle -> window 0x%X"
              % (m["START_CAP"], m["START_WIN"], m["START_IDLE"]),
              S[sc:sc + 14] == bp.PAS_L5_CAP_ORIG and S[sw:sw + 4] == bp.START_WIN_ORIG
              and S[si:si + 6] == bp.START_IDLE_ORIG)
        check(t + "-W2", "emulator on stock: the window lasts 300 ticks (3.0 s) and caps only at 4096, every level",
              ticks(S) == 300 and first(S, [4096] * 7))
        pct = [20, 40, 60, 80, 90]
        ok, out, d = build(path, ["--start-window-max-pct", ",".join(map(str, pct))])
        cap = [4096] + [int(p * 4096 / 100) for p in pct] + [4096]
        end = bp.output_size(key, start_cap=True)
        dd = diff(S, d) if ok else set()
        check(t + "-W3", "--start-window-max-pct 20,40,60,80,90 caps each level in the window (level 0 and 6 "
              "keep 4096), still 300 ticks; only the site and the appended block change (emulated)",
              ok and first(d, cap) and ticks(d) == 300
              and len(d) == end and dd <= set(range(sc, sc + 14)) | set(range(len(S), end)),
              "%s bytes" % (len(d) if d else "-"))
        check(t + "-W4", "normal riding unchanged by the start-window cap (emulated)", ok and riding(d))
        p2 = os.path.join(TMP, "%s-sw.bin" % key)
        with open(p2, "wb") as f:
            f.write(d)
        ok2, out2, _ = build(p2, [])
        check(t + "-W5", "a file carrying the start-window block is refused as already patched",
              not ok2 and "already patched" in out2)
        ok, out, d = build(path, ["--unlock", "--start-window-max-pct", "35,55,76,88,100"])
        cap = [4096, 1433, 2252, 3112, 3604, 4096, 4096]
        p3 = os.path.join(TMP, "%s-unlock-sw.bin" % key)
        with open(p3, "wb") as f:
            f.write(d)
        r = subprocess.run([sys.executable, "-I", tu, p3], capture_output=True, text=True)
        mres = re.search(r"(\d+) failure", r.stdout)
        big = ok and len(d) > bp.LARGEST_OFFICIAL
        check(t + "-W6", "with --unlock (block after the unlock block, %s B%s): window cap and unlock suite both pass"
              % (len(d) if d else "-", ", size note printed" if big else ""),
              ok and first(d, cap) and mres and mres.group(1) == "0" and len(d) == bp.output_size(key, True, True)
              and (("note:" in out) == big))
        same = []
        for opts in (["--start-window-max-pct", "100,100,100,100,100"], ["--start-window-s", "3.0"],
                     ["--start-window-s", "3", "--start-window-max-pct", "100,100,100,100,100"]):
            ok, out, d = build(path, opts)
            same.append(ok and d == S)
        check(t + "-W7", "stock values (cap 100 on every level, length 3.0 s) leave the file byte-identical",
              all(same), str(same))
        res = {}
        for secs in ("0.1", "1.5", "5"):
            ok, out, d = build(path, ["--start-window-s", secs])
            res[secs] = ok and diff(S, d) <= set(range(sw, sw + 4)) and len(d) == len(S) and ticks(d), ok and riding(d)
        check(t + "-W8", "--start-window-s 0.1 / 1.5 / 5: only the window compare changes; the window lasts "
              "10 / 150 / 500 ticks, riding unchanged (emulated)",
              [v[0] for v in res.values()] == [10, 150, 500] and all(v[1] for v in res.values()), str(res))
        ok, out, d = build(path, ["--start-window-s", "0"])
        check(t + "-W9", "--start-window-s 0: only the idle byte changes (idle code then as on M500 48 V: "
              "movs r0,#2), no window ticks, riding unchanged (emulated)",
              ok and diff(S, d) == {si} and d[si:si + 6] == bytes.fromhex("022084f86c00")
              and ticks(d) == 0 and riding(d))
        ok, out, d = build(path, ["--start-window-s", "2", "--start-window-max-pct", ",".join(map(str, pct))])
        cap = [4096] + [int(p * 4096 / 100) for p in pct] + [4096]
        check(t + "-W10", "--start-window-s 2 with the cap 20..90: 200 ticks, capped per level (emulated)",
              ok and ticks(d) == 200 and first(d, cap) and len(d) == bp.output_size(key, start_cap=True))
    else:
        ok, out, d = build(path, ["--start-window-max-pct", "35,55,76,88,100"])
        ok2, out2, _ = build(path, ["--start-window-s", "2"])
        check(t + "-W1", "no start window on this build: --start-window-max-pct and --start-window-s are "
              "refused with a note; the emulated outer function goes straight from idle to riding",
              not ok and "no start window" in out and not ok2 and "no start window" in out2
              and emu.start_window(S, key, m, 1, 3000)[0] == 0)

    # ---------------- T: label texts (BESST replies, emulated) ----------------
    lo = m["LABEL"] - B
    sends = m["LABEL_SEND"]
    stock_txt = [S[lo + 64 * i:lo + 64 * (i + 1)] for i in range(3)]
    check(t + "-T1", "stock label = %s; each text fills its reply length %s exactly (movs r0,#N at %s), "
          "the rest of each 64-byte field is zero"
          % (" | ".join(m["LABEL_STOCK"]), "/".join(str(n) for _, n in sends),
             "/".join("0x%X" % a for a, _ in sends)),
          all(stock_txt[i] == m["LABEL_STOCK"][i].encode().ljust(64, b"\0") and len(m["LABEL_STOCK"][i]) == n
              and S[a - B:a - B + 2] == bytes([n, 0x20]) for i, (a, n) in enumerate(sends)))
    want = {m["LABEL"] + 64 * i + j for i in range(3) for j in (0, 8)}
    got = label_loads(S, m)
    check(t + "-T2", "only the BESST replies read the label: the code loads just +0 and +8 of each text",
          got == want, " ".join("+0x%X" % (a - m["LABEL"]) for a in sorted(got)))
    subs = (0x6001, 0x6000, 0x6002)
    rep_s = [emu.label_reply(S, key, i) for i in range(3)]
    check(t + "-T3", "emulated replies on stock: 0x6001 / 0x6000 / 0x6002 send the three texts at their fixed length",
          all(r == (n, m["LABEL_STOCK"][i].encode(), subs[i]) for i, (r, (_, n)) in enumerate(zip(rep_s, sends))),
          str([(hex(r[2]), r[0], len(r[1])) for r in rep_s]))
    opts = sum(([o, txt] for (o, _, _), txt in zip(bp.LABEL_TEXTS, m["LABEL_STOCK"])), [])
    ok, out, d = build(path, opts)
    check(t + "-T4", "the stock texts written back leave the file byte-identical", ok and d == S)
    new = ["Z" * n for _, n in sends]
    new[0] = ("CRX10NC4810i142015.5" + "Z" * 20)[:sends[0][1]]
    ok, out, d = build(path, sum(([o, txt] for (o, _, _), txt in zip(bp.LABEL_TEXTS, new)), []))
    txt_bytes = set().union(*(set(range(lo + 64 * i, lo + 64 * i + n)) for i, (_, n) in enumerate(sends)))
    rep_n = [emu.label_reply(d, key, i) for i in range(3)] if ok else []
    check(t + "-T5", "full-length new texts: only the text bytes change, the replies send them (emulated), "
          "and the output opens as a label-edited copy",
          ok and diff(S, d) <= txt_bytes and bp.identify(d)["kind"] == "label"
          and rep_n == [(n, new[i].encode(), subs[i]) for i, (_, n) in enumerate(sends)])
    short = ["X1", "CR X10N", "A"]
    ok, out, d = build(path, sum(([o, txt] for (o, _, _), txt in zip(bp.LABEL_TEXTS, short)), []))
    rep_p = [emu.label_reply(d, key, i) for i in range(3)] if ok else []
    check(t + "-T6", "short texts are padded with spaces to the fixed length; the replies send text + spaces "
          "with the same total (emulated); the output lists the new label",
          ok and rep_p == [(n, short[i].ljust(n).encode(), subs[i]) for i, (_, n) in enumerate(sends)]
          and bp.read_labels(d, key) == [x.ljust(n) for x, (_, n) in zip(short, sends)]
          and all(d[lo + 64 * i + n:lo + 64 * (i + 1)] == bytes(64 - n) for i, (_, n) in enumerate(sends)))
    ok, out, d = build(path, ["--label-hw", "CR X10N"])
    ok2, out2, d2 = build(path, ["--label-model=-Q"])
    check(t + "-T7", "one text alone changes only its field; a text starting with - works as --label-model=-Q",
          ok and diff(S, d) <= set(range(lo + 64, lo + 64 + sends[1][1]))
          and ok2 and diff(S, d2) <= set(range(lo + 128, lo + 128 + sends[2][1]))
          and d2[lo + 128:lo + 130] == b"-Q")

    def broken(txt):                  # hardware version written straight in, zero-padded
        b = bytearray(S)
        b[lo + 64:lo + 128] = txt.ljust(64, b"\0")
        try:
            r = emu.label_reply(b, key, 1)
            return r[0] != len(r[1])
        except Exception:             # the reply ran off (memcpy with a negative length)
            return True
    check(t + "-T8", "why texts keep the reply length: a 7-character text crashes the emulated reply and "
          "a 21-character one announces 18 but sends 21",
          broken(b"CR X10N") and broken(b"CR X10N.500.FC 3.2 AB"))
    return S


def run_custom(path, stock):
    """A label-edited copy (the owner's custom file): accepted, and every patch equals
    the stock patch with the label kept."""
    with open(path, "rb") as f:
        C = f.read()
    info = bp.identify(C)
    name = os.path.basename(path)
    print("\n==== custom input %s" % name)
    if not check("CUST-1", "%s identified as %s (%s)" % (name, info.get("key"), info["kind"]),
                 info["kind"] in ("custom", "label") and info["key"] in stock):
        return
    key = info["key"]
    m = bp.MODELS[key]
    S = stock[key]
    lo = m["LABEL"] - B
    check("CUST-2", "differs from stock %s only inside the label" % key,
          diff(S, C) <= set(range(lo, lo + bp.LABEL_LEN)), "label: %s" % " | ".join(info["labels"]))
    (lr, ls, lb), son_v = CLASS[vclass(m)]
    sets = [["--unlock"], ["--unlock", "--charge-steps", "15:74,10:37,5:30", "--low-voltage-cut",
                           "%g,%g,%g" % (lr, ls, lb), "--switch-on-empty", "%g" % son_v],
            ["--current-amps", "20"], ["--phase-advance-deg", "12"], ["--pas-level-gain", "8,10,12,14,16"]]
    sp = os.path.join(TMP, "stock-%s.bin" % key)
    with open(sp, "wb") as f:
        f.write(S)
    for o in sets:
        ok1, _, a = build(sp, o)
        ok2, out, b = build(path, o)
        same = ok1 and ok2 and len(a) == len(b) and a[:lo] == b[:lo] and a[lo + bp.LABEL_LEN:] == b[lo + bp.LABEL_LEN:] \
            and b[lo:lo + bp.LABEL_LEN] == C[lo:lo + bp.LABEL_LEN]
        check("CUST-3", "%s: same as stock with the custom label kept" % " ".join(o), same)
        if o[0] == "--unlock" and len(o) > 1:
            p = os.path.join(TMP, "custom-combo.bin")
            with open(p, "wb") as f:
                f.write(b)
            r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "unlock", "test_unlock.py"), p],
                               capture_output=True, text=True)
            mres = re.search(r"(\d+) failure", r.stdout)
            check("CUST-4", "unlock emulator suite on the patched custom file", mres and mres.group(1) == "0")
    opts = sum(([o, txt] for (o, _, _), txt in zip(bp.LABEL_TEXTS, m["LABEL_STOCK"])), [])
    ok, out, d = build(path, opts)
    lens = [len(x) for x in info["labels"]]
    same_len = lens == [n for _, n in m["LABEL_SEND"]]
    check("CUST-5", "writing the stock texts into the custom file gives %s"
          % ("back the official stock file" if same_len else "the stock label (custom texts had other lengths)"),
          ok and (d == S if same_len else bp.read_labels(d, key) == list(m["LABEL_STOCK"])),
          "custom text lengths %s" % lens)


def main():
    args = sys.argv[1:]

    def opt(name, n=1):
        if name not in args:
            return None
        i = args.index(name)
        vals = []
        for a in args[i + 1:]:
            if a.startswith("--"):
                break
            vals.append(a)
        return vals
    fw = (opt("--fw") or [FW_DEFAULT])[0]
    customs = opt("--custom") or []
    keys = (opt("--key") or [",".join(bp.MODELS)])[0].split(",")
    stock_paths, others = find_stock(fw)
    print("stock images found in %s: %s" % (fw, ", ".join(sorted(stock_paths)) or "none"))
    missing = [k for k in keys if k not in stock_paths]
    check("FW-1", "all requested stock images found (%s)" % ",".join(keys), not missing, "missing " + ",".join(missing))
    stock = {}
    for k in keys:
        if k in stock_paths:
            stock[k] = run_variant(k, stock_paths[k])
    if others:
        print("\n==== other images in %s" % fw)
        acc = []
        for p in others:
            with open(p, "rb") as f:
                d = f.read()
            if bp.detect_model(d)[0] is not None:
                acc.append(os.path.basename(p))
        check("FW-2", "all %d other motor images in the firmware folder are refused" % len(others), not acc,
              ", ".join(acc))
    for c in customs:
        run_custom(c, stock)
    fails = [r for r in results if r[2] == "FAIL"]
    skips = [r for r in results if r[2] == "SKIP"]
    print("\n%d checks, %d passed, %d failed, %d skipped" % (len(results), len(results) - len(fails) - len(skips),
                                                          len(fails), len(skips)))
    for r in fails:
        print("FAILED: %s %s %s" % (r[0], r[1], r[3]))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
