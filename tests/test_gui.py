#!/usr/bin/env python3
"""GUI tests for bafanggui.pyw: every check drives the real window.

Usage (Linux needs a display; xvfb-run gives a virtual one):
  xvfb-run -a python3 tests/test_gui.py [--fw DIR] [--custom FILE ...]

The window is built, files are opened through App.load(), fields are set through
the window's own variables, and Generate runs App.generate() with the output path
given (the save dialog is skipped). Message boxes are replaced by recorders, so
confirmations can answer yes or no. Every output is compared with the command
line engine run on the same input with options written out by hand here, so a
wrong mapping from field to option shows up as a byte difference.
"""
import argparse
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import os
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
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m          # the GUI does "import bafangpatch": give it this copy
    loader.exec_module(m)
    return m


bp = load("bafangpatch", os.path.join(ROOT, "bafangpatch.py"))
gui = load("bafanggui", os.path.join(ROOT, "bafanggui.pyw"))
TMP = tempfile.mkdtemp(prefix="bafanggui_")
results = []


def check(tid, desc, ok, detail=""):
    results.append((tid, ok))
    print("%-12s %-5s %s%s" % (tid, "PASS" if ok else "FAIL", desc, ("  [%s]" % detail) if detail else ""))
    return ok


# ---- message boxes: record, answer from a queue ----
class Boxes:
    def __init__(self):
        self.calls, self.answers = [], []

    def ask(self, title, msg, **kw):
        self.calls.append(("ask", title, msg))
        return self.answers.pop(0) if self.answers else True

    def info(self, title, msg, **kw):
        self.calls.append(("info", title, msg))

    def error(self, title, msg, **kw):
        self.calls.append(("error", title, msg))

    def kinds(self):
        return [c[0] for c in self.calls]


BOX = Boxes()
gui.messagebox.askyesno = BOX.ask
gui.messagebox.showinfo = BOX.info
gui.messagebox.showerror = BOX.error


def cli(src, opts):
    """The command-line engine, in-process. Returns bytes or None."""
    out = os.path.join(TMP, "cli%d.bin" % len(os.listdir(TMP)))
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            bp.main([src, out] + opts)
    except SystemExit as e:
        if e.code not in (None, 0):
            return None
    finally:
        bp.ALLOWED = set(bp.MODELS)
    with open(out, "rb") as f:
        return f.read()


def run_gui(app, fields, answers=()):
    """Set fields on the opened file, press Generate. Returns (written bytes or None, boxes)."""
    app.apply_fields(dict(gui.stock_fields(app.key), **fields))
    out = os.path.join(TMP, "gui%d.bin" % len(os.listdir(TMP)))
    BOX.calls, BOX.answers = [], list(answers)
    ok = app.generate(out)
    data = None
    if os.path.exists(out):
        with open(out, "rb") as f:
            data = f.read()
    return (data if ok else None), data, list(BOX.calls)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def find_stock(fwdir):
    want = {m["SHA"]: k for k, m in bp.MODELS.items()}
    found, others = {}, []
    for dp, _, fs in os.walk(fwdir):
        for f in sorted(fs):
            if not f.lower().endswith(".bin"):
                continue
            p = os.path.join(dp, f)
            with open(p, "rb") as fh:
                h = sha(fh.read())
            if h in want and want[h] not in found:
                found[want[h]] = p
            elif h not in want:
                others.append(p)
    return found, others


# One case per option: GUI fields -> the options the command line must get.
# Values chosen inside every build's limits (checked against VLIM/CUR_MAX below).
def cases(key):
    s = bp.stock_values(key)
    m = bp.MODELS[key]
    rl, rh, sh, bh, snl, snh = s["lv_limits"]
    ride = round(min(rh, max(rl, s["lv_ride"] + 1.0)), 1)
    rest = round(min(sh, ride + 1.0), 1)
    back = round(min(bh, rest + 2.0), 1)
    son = round(min(snh, max(snl, s["son"] + 1.0)), 1)
    amps = round(min(s["current_max"], s["current"] + 2.0), 1)
    c = [
        ("unlock-default", dict(unlock=True), ["--unlock"]),
        ("unlock-custom", dict(unlock=True, code="ududud", thr_cap="2.5", ulim="45", gap="2.0", fb=False),
         ["--unlock", "--unlock-code", "ududud", "--throttle-cap-kmh", "2.5", "--unlock-limit-kmh", "45",
          "--unlock-gap-s", "2.0", "--no-unlock-display"]),
        ("unlock-plusminus", dict(unlock=True, code="-+-+-+"), ["--unlock", "--unlock-code", "dududu"]),
        ("unlock-mixed", dict(unlock=True, code=" ++U-d\u2212 "), ["--unlock", "--unlock-code", "uuuddd"]),
        ("label-sw", dict(lab_sw=True, lab_sw_v="CRX10NC4810i142015.5"), ["--label-sw", "CRX10NC4810i142015.5"]),
        ("label-hw-short", dict(lab_hw=True, lab_hw_v="CR X10N"), ["--label-hw", "CR X10N"]),
        ("label-model-dash", dict(lab_md=True, lab_md_v="-Q"), ["--label-model=-Q"]),
        ("label-trailing", dict(lab_sw=True, lab_sw_v=s["labels"][0] + "   "), ["--label-sw", s["labels"][0]]),
        ("label-all-stock", dict(lab_sw=True, lab_hw=True, lab_md=True),
         ["--label-sw", s["labels"][0], "--label-hw", s["labels"][1], "--label-model", s["labels"][2]]),
        ("low-voltage", dict(lv=True, lv_r=str(ride), lv_s=str(rest), lv_b=str(back)),
         ["--low-voltage-cut", "%s,%s,%s" % (ride, rest, back)]),
        ("switch-on", dict(son=True, son_v=str(son)), ["--switch-on-empty", str(son)]),
        ("current", dict(amps=True, amps_v=str(amps)), ["--current-amps", str(amps)]),
        ("speed-cap", dict(spd=True, spd_v="32"), ["--speed-cap-kmh", "32"]),
        ("thr-levels", dict(thr_lvl=True, thr_lvl_v="30, 50, 70, 90, 100"),
         ["--throttle-level-pct", "30,50,70,90,100"]),
        ("pas-gain", dict(gain=True, gain_v="8,10,12,14,16"), ["--pas-level-gain", "8,10,12,14,16"]),
        ("pas-max", dict(pmax=True, pmax_v="40,60,80,90,100"), ["--pas-level-max-pct", "40,60,80,90,100"]),
    ]
    if m["START_CAP"]:
        c += [("start-cap", dict(sw=True, sw_v="20, 40, 60, 80, 90"), ["--start-window-max-pct", "20,40,60,80,90"]),
              ("start-len", dict(swl=True, swl_v="1.5"), ["--start-window-s", "1.5"]),
              ("start-off", dict(swl=True, swl_v="0"), ["--start-window-s", "0"]),
              ("start-both", dict(sw=True, sw_v="10,30,50,70,90", swl=True, swl_v="2.0"),
               ["--start-window-max-pct", "10,30,50,70,90", "--start-window-s", "2.0"])]
    if m["DERATE_OK"]:
        c += [("derate-steps", dict(derate="steps", t1="15", p1="74", t2="10", p2="37", t3="5", p3="30"),
               ["--charge-steps", "15:74,10:37,5:30"]),
              ("derate-warm", dict(derate="warm"), ["--battery-derate", "warm"]),
              ("derate-off", dict(derate="off"), ["--battery-derate", "off"])]
    return c


def gui_matches_cli(app, tid, src, fields, opts, answers=()):
    ok_data, _, boxes = run_gui(app, fields, answers)
    want = cli(src, opts)
    return check(tid, "GUI = CLI %s" % " ".join(opts) if opts else "GUI stock fields = CLI no options",
                 ok_data is not None and want is not None and ok_data == want,
                 "" if ok_data == want else "gui %s cli %s" % (ok_data is not None, want is not None))


def test_build(app, key, src, exact):
    m = bp.MODELS[key]
    s = bp.stock_values(key)
    tag = key + ("" if exact else "-cust")
    with open(src, "rb") as f:
        orig = f.read()
    check(tag + "/open", "opens as %s" % m["NAME"], app.load(src) and app.key == key)
    check(tag + "/gen", "Generate enabled", str(app.gen_btn.cget("state")) == "normal")
    st = app.status_lbl.cget("text")
    check(tag + "/status", "status says OK", st.startswith("OK:"), st[:70])
    lbl = app.label_lbl.cget("text")
    check(tag + "/label", "label line shown only for a non-stock label",
          (lbl == "") if exact else (" | ".join(bp.read_labels(orig, key)) in lbl), lbl[:80])
    check(tag + "/owner-btn", "owner preset button only on M600 48 V",
          str(app.owner_btn.cget("state")) == ("normal" if key == "m600" else "disabled"))
    # fields reset to this build's stock values
    f = gui.stock_fields(key)
    check(tag + "/fields", "fields show this build's stock values",
          app.v["amps_v"].get() == f["amps_v"] and app.v["lv_r"].get() == f["lv_r"]
          and app.v["son_v"].get() == f["son_v"] and app.v["unlock"].get() is False)
    # derate / PA widgets follow the build
    der_state = {str(w.cget("state")) for w in app.derate_btns + app.step_entries}
    pa_state = {str(w.cget("state")) for w in [app.pa_check] + app.pa_entries}
    check(tag + "/derate-ui", "derate controls %s" % ("enabled" if m["DERATE_OK"] else "disabled"),
          der_state == ({"normal"} if m["DERATE_OK"] else {"disabled"}), str(der_state))
    check(tag + "/pa-ui", "phase-advance controls %s" % ("enabled" if m["PA_OK"] else "disabled"),
          pa_state == ({"normal"} if m["PA_OK"] else {"disabled"}), str(pa_state))
    if not m["DERATE_OK"]:
        check(tag + "/derate-note", "derate note shown", "Not available" in app.derate_note.cget("text"))
    sw_state = {str(w.cget("state")) for w in (app.row_lbl["sw"], app.row_entry["sw"],
                                                app.row_lbl["swl"], app.row_entry["swl"])}
    check(tag + "/sw-ui", "start-window cap and length %s" % ("enabled" if m["START_CAP"] else "disabled, with a note"),
          sw_state == ({"normal"} if m["START_CAP"] else {"disabled"})
          and ("not available" in app.sw_hint.cget("text")) == (m["START_CAP"] is None), str(sw_state))
    want_s = "%.1f" % (s["start_s"] or 0)
    check(tag + "/sw-stock", "start-window rows off, showing stock values (cap 100 each, length %s s)" % want_s,
          not app.v["sw"].get() and not app.v["swl"].get()
          and app.v["sw_v"].get() == "100,100,100,100,100" and app.v["swl_v"].get() == want_s
          and "stock 100,100,100,100,100" in app.row_lbl["sw"].cget("text")
          and ("stock %s" % want_s) in app.row_lbl["swl"].cget("text"),
          "%s | %s" % (app.v["sw_v"].get(), app.v["swl_v"].get()))
    if m["START_CAP"]:
        app.v["pmax_v"].set("25,45,65,85,95")
        app.v["sw"].set(True)
        check(tag + "/sw-prefill", "ticking the start-window cap copies the max row; summary lists it",
              app.v["sw_v"].get() == "25,45,65,85,95" and "start-window cap" in app.summary_lbl.cget("text"))
        app.set_stock()
        app.v["sw_v"].set("10,20,30,40,50")
        app.v["sw"].set(True)
        check(tag + "/sw-typed", "ticking keeps start-window values the rider typed",
              app.v["sw_v"].get() == "10,20,30,40,50")
        app.set_stock()
        app.v["swl"].set(True)
        check(tag + "/swl-summary", "summary lists the start-window length",
              "start-window length" in app.summary_lbl.cget("text"))
        app.set_stock()

    # label rows: off, showing the opened file's texts; captions name the build's stock texts
    file_lab = bp.read_labels(orig, key)
    check(tag + "/label-ui", "label rows off, showing this file's texts, captions with the stock texts, "
          "counts of %s" % "/".join(map(str, s["label_max"])),
          not any(app.v[f].get() for f, _, _ in gui.LABEL_ROWS)
          and [app.v[v].get() for _, v, _ in gui.LABEL_ROWS] == file_lab
          and all(("stock %s" % t) in app.row_lbl[f].cget("text") for (f, _, _), t in zip(gui.LABEL_ROWS, s["labels"]))
          and all(app.lab_hint[f].cget("text") == "%d of %d" % (len(t), n) if len(t) == n
                  else app.lab_hint[f].cget("text").startswith("%d of %d (+" % (len(t), n))
                  for (f, _, _), n, t in zip(gui.LABEL_ROWS, s["label_max"], file_lab)),
          " | ".join(app.lab_hint[f].cget("text") for f, _, _ in gui.LABEL_ROWS))
    app.v["lab_md"].set(True)
    app.v["lab_md_v"].set("X" * (s["label_max"][2] + 1))
    hint = app.lab_hint["lab_md"]
    check(tag + "/label-hint", "a too long model text turns its hint red; the summary and the Labels tab show it",
          "at most %d" % s["label_max"][2] in hint.cget("text") and str(hint.cget("foreground")) == gui.RED
          and "model text" in app.summary_lbl.cget("text") and app.nb.tab(3, "text").endswith("*"),
          hint.cget("text"))
    app.v["lab_md_v"].set("CR X10N")
    check(tag + "/label-pad", "a short text says how many spaces pad it",
          hint.cget("text") == "7 of %d (+%d spaces)" % (s["label_max"][2], s["label_max"][2] - 7),
          hint.cget("text"))
    app.set_stock()
    check(tag + "/label-reset", "All stock unticks the rows and puts back this file's texts",
          not app.v["lab_md"].get() and app.v["lab_md_v"].get() == file_lab[2])
    check(tag + "/code-default", "unlock code shown as ++++----++++---- with a 16-press hint",
          app.v["code"].get() == "++++----++++----" and app.code_hint.cget("text").startswith("16 presses"),
          app.code_hint.cget("text"))
    app.v["code"].set("+x-")
    check(tag + "/code-bad-hint", "a code with another letter says to use only + and -",
          app.code_hint.cget("text") == "Use only + and -")
    app.set_stock()

    # summary line and tab markers follow the fields
    check(tag + "/summary-none", "summary says no changes after Open",
          app.summary_lbl.cget("text").startswith("No changes") and "*" not in app.nb.tab(0, "text"))
    app.v["unlock"].set(True)
    app.v["lv"].set(True)
    st = app.summary_lbl.cget("text")
    check(tag + "/summary-on", "summary lists unlock and low-voltage cut; tabs marked",
          "key-code unlock" in st and "low-voltage cut" in st and app.nb.tab(0, "text").endswith("*")
          and app.nb.tab(1, "text").endswith("*") and not app.nb.tab(2, "text").endswith("*"), st)
    app.set_stock()
    check(tag + "/summary-reset", "All stock clears the summary and markers",
          app.summary_lbl.cget("text").startswith("No changes")
          and not any(app.nb.tab(i, "text").endswith("*") for i in range(4)))

    # stock fields: output identical to the input
    data, _, boxes = run_gui(app, {})
    check(tag + "/stock", "stock fields write a byte-identical copy", data == orig)
    check(tag + "/stock-box", "success box shown", boxes and boxes[-1][0] == "info", str([b[0] for b in boxes]))

    # each option alone
    for name, fields, opts in cases(key):
        big = "--unlock" in opts and s["unlock_size"] > bp.LARGEST_OFFICIAL
        ok_data, _, boxes = run_gui(app, fields, [True] if big else [])
        want = cli(src, opts)
        check("%s/%s" % (tag, name), "GUI = CLI " + " ".join(opts),
              ok_data is not None and ok_data == want,
              "" if ok_data == want else "gui %s cli %s" % (ok_data is not None, want is not None))
        if "--unlock" in opts and ok_data is not None:
            check("%s/%s-size" % (tag, name), "unlock size %d as the GUI predicts" % s["unlock_size"],
                  len(ok_data) == s["unlock_size"])
            asked = [b for b in boxes if b[0] == "ask"]
            check("%s/%s-sizebox" % (tag, name), "size confirm %s" % ("asked" if big else "not asked"),
                  bool(asked) == big)
    if m["START_CAP"] and bp.output_size(key, True, True) > bp.LARGEST_OFFICIAL:
        both = dict(unlock=True, sw=True, sw_v=f["pmax_v"])     # the cap at the max row's values
        data, written, boxes = run_gui(app, both, [False])
        check(tag + "/sw-size-no", "unlock + start-window cap is %d B (over %d): 'No' writes nothing"
              % (bp.output_size(key, True, True), bp.LARGEST_OFFICIAL),
              data is None and written is None and any(b[0] == "ask" for b in boxes))
        check(tag + "/sw-size-note", "size note names the start-window cap",
              "start-window cap" in app.size_lbl.cget("text"))
        data, _, boxes = run_gui(app, both, [True])
        check(tag + "/sw-size-yes", "'Yes' writes the same as the CLI (cap = the max row)",
              data is not None and data == cli(src, ["--unlock", "--start-window-max-pct", f["pmax_v"]]))
    if s["unlock_size"] > bp.LARGEST_OFFICIAL:
        data, written, boxes = run_gui(app, dict(unlock=True), [False])
        check(tag + "/size-no", "size confirm 'No' writes nothing", data is None and written is None)
        check(tag + "/size-note", "size note shown with unlock on", "untested" in app.size_lbl.cget("text"))

    # phase advance: confirm no -> nothing; yes -> = CLI
    if m["PA_OK"]:
        data, written, boxes = run_gui(app, dict(pa=True, pa_deg="18"), [False])
        check(tag + "/pa-no", "phase advance 'No' writes nothing", data is None and written is None
              and boxes and boxes[0][1] == "RISKY CHANGE")
        data, _, boxes = run_gui(app, dict(pa=True, pa_deg="18"), [True])
        check(tag + "/pa-deg", "phase advance 18 deg = CLI", data is not None
              and data == cli(src, ["--phase-advance-deg", "18"]))
        amps = round(m["PA_AMPS"] - 3.0, 1)
        data, _, boxes = run_gui(app, dict(pa=True, pa_deg="15", pa_amps=str(amps)), [True])
        check(tag + "/pa-amps", "phase advance at %.1f A = CLI" % amps, data is not None
              and data == cli(src, ["--phase-advance-deg", "15", "--phase-advance-amps", str(amps)]))

    # bad values: error box, nothing written
    for name, fields in (("bad-thrcap", dict(unlock=True, thr_cap="9")),
                         ("bad-code", dict(unlock=True, code="uxd")),
                         ("bad-amps", dict(amps=True, amps_v="abc")),
                         ("bad-amps-high", dict(amps=True, amps_v=str(s["current_max"] + 10))),
                         ("bad-lv", dict(lv=True, lv_r="10", lv_s="11", lv_b="12")),
                         ("bad-unlock-speed", dict(unlock=True, spd=True, spd_v="32")),
                         ("bad-levels", dict(thr_lvl=True, thr_lvl_v="40,55,70")),
                         ("bad-code-pm", dict(unlock=True, code="+-")),
                         ("bad-label-long", dict(lab_sw=True, lab_sw_v="X" * (s["label_max"][0] + 1))),
                         ("bad-label-blank", dict(lab_hw=True, lab_hw_v="   ")),
                         ("bad-label-ascii", dict(lab_md=True, lab_md_v="CR X10N \u00e9"))) + (
                         (("bad-start-len", dict(swl=True, swl_v="5.5")),
                          ("bad-start-step", dict(swl=True, swl_v="1.25")),
                          ("bad-start-off-cap", dict(sw=True, swl=True, swl_v="0")),
                          ("bad-start-cap", dict(sw=True, sw_v="35,55,76,88,101")),
                          ("bad-start-cap-inf", dict(sw=True, sw_v="inf,55,76,88,1e309"))) if m["START_CAP"] else ()):
        big = "unlock" in fields and s["unlock_size"] > bp.LARGEST_OFFICIAL
        data, written, boxes = run_gui(app, fields, [True] if big else [])
        check("%s/%s" % (tag, name), "refused with an error, nothing written",
              data is None and written is None and boxes and boxes[-1][0] == "error",
              str([b[0] for b in boxes]))
    # combination: everything this build supports at once
    combo = dict(unlock=True, lv=True, son=True, thr_lvl=True, thr_lvl_v="30,50,70,90,100")
    opts = ["--unlock"]
    if m["DERATE_OK"]:
        combo.update(derate="steps", t1="15", p1="74", t2="10", p2="37", t3="5", p3="30")
        opts += ["--charge-steps", "15:74,10:37,5:30"]
    opts += ["--low-voltage-cut", "%s,%s,%s" % (f["lv_r"], f["lv_s"], f["lv_b"]),
             "--switch-on-empty", f["son_v"], "--throttle-level-pct", "30,50,70,90,100"]
    big = s["unlock_size"] > bp.LARGEST_OFFICIAL
    data, _, _ = run_gui(app, combo, [True] if big else [])
    check(tag + "/combo", "combination = CLI", data is not None and data == cli(src, opts))
    # owner preset
    if key == "m600":
        app.set_stock()
        app.set_owner()
        out = os.path.join(TMP, "owner%d.bin" % len(os.listdir(TMP)))
        BOX.calls, BOX.answers = [], []
        app.generate(out)
        with open(out, "rb") as fh:
            data = fh.read()
        want = cli(src, ["--unlock", "--charge-steps", "15:74,10:37,5:30", "--low-voltage-cut", "39,41,45",
                         "--switch-on-empty", "43"])
        check(tag + "/owner", "owner preset = CLI owner build", data == want, sha(data)[:16])
        return data
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fw", default=FW_DEFAULT)
    ap.add_argument("--custom", nargs="*", default=[])
    a = ap.parse_args()
    found, others = find_stock(a.fw)
    root = gui.tk.Tk()
    root.withdraw()
    app = gui.App(root)
    check("start/disabled", "no file: Generate and options disabled",
          str(app.gen_btn.cget("state")) == "disabled" and str(app.owner_btn.cget("state")) == "disabled"
          and all(str(w.cget("state")) == "disabled" for w in app._inputs))
    for key in bp.MODELS:
        if key not in found:
            check(key + "/found", "stock image found in --fw", False)
            continue
        owner_stock = test_build(app, key, found[key], True)
        if key == "m600":
            owner_m600 = owner_stock
    # custom (label-edited) inputs
    for path in a.custom:
        with open(path, "rb") as f:
            d = f.read()
        info = bp.identify(d)
        key = info["key"]
        check("cust/id", "%s identified as %s (%s)" % (os.path.basename(path), key, info["kind"]),
              info["kind"] in ("custom", "label"))
        owner_c = test_build(app, key, path, False)
        if key == "m600" and owner_c is not None:
            o = bp.MODELS[key]["LABEL"] - bp.FLASH_BASE
            diffs = [i for i in range(len(owner_c)) if owner_c[i] != owner_m600[i]]
            check("cust/owner-label", "owner build of custom file differs from stock's only in the label",
                  len(owner_c) == len(owner_m600) and diffs and all(o <= i < o + bp.LABEL_LEN for i in diffs),
                  "%d bytes differ" % len(diffs))
            check("cust/owner-keeps", "custom label kept in the output",
                  owner_c[o:o + bp.LABEL_LEN] == d[o:o + bp.LABEL_LEN])
    # refused inputs
    src = found.get("m600")
    if src:
        with open(src, "rb") as f:
            d = bytearray(f.read())
        patched = cli(src, ["--unlock"])
        p = os.path.join(TMP, "patched.bin")
        open(p, "wb").write(patched)
        check("ref/patched", "patched file refused at Open",
              not app.load(p) and "already patched" in app.status_lbl.cget("text")
              and str(app.gen_btn.cget("state")) == "disabled")
        mod = bytearray(d)
        mod[0x1000] ^= 0xFF
        p = os.path.join(TMP, "modified.bin")
        open(p, "wb").write(mod)
        check("ref/modified", "one changed code byte refused at Open",
              not app.load(p) and "not stock" in app.status_lbl.cget("text"))
        inplace = cli(src, ["--current-amps", "15"])
        p = os.path.join(TMP, "inplace.bin")
        open(p, "wb").write(inplace)
        check("ref/inplace", "same-size patched file (current changed) refused at Open",
              not app.load(p) and "not stock" in app.status_lbl.cget("text"))
        check("ref/after", "after a refusal every option is disabled",
              all(str(w.cget("state")) == "disabled" for w in app._inputs)
              and str(app.owner_btn.cget("state")) == "disabled")
        p = os.path.join(TMP, "missing.bin")
        check("ref/missing", "missing file reported", not app.load(p) and "Cannot read" in app.status_lbl.cget("text"))
    n_other = 0
    for p in others:
        if app.load(p):
            check("ref/other", "%s refused" % os.path.basename(p), False)
        n_other += 1
    if others:
        check("ref/others", "all %d other motor images in --fw refused" % n_other,
              all(not ok for t, ok in results if t == "ref/other") and n_other > 0)
    # owner button after switching from M600 48 V to another build
    if "m600" in found and "m500" in found:
        app.load(found["m600"])
        app.load(found["m500"])
        check("switch/owner", "owner preset disabled after opening an M500", str(app.owner_btn.cget("state")) == "disabled")
        app.set_owner()   # must do nothing on another build
        check("switch/noop", "owner preset does nothing on M500", app.v["unlock"].get() is False)
    root.destroy()
    fails = [t for t, ok in results if not ok]
    print("\n%d checks, %d passed, %d failed" % (len(results), len(results) - len(fails), len(fails)))
    if fails:
        print("FAILED: " + ", ".join(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
