"""Bafang M500 / M600 firmware patcher: one window for all six supported builds.

Open a firmware (the file picks the build), pick options, press Generate. The
window calls the same bafangpatch.main() as the command line, so every check and
refusal is the same. Accepted inputs: the six official stock files and copies of
them whose identification label was edited (such as the owner's custom M600 48 V
file). Nothing here has been tested on a bike.
"""
import contextlib
import hashlib
import io
import os
import shlex
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import bafangpatch as pt

APP_TITLE = "Bafang M500 / M600 firmware patcher"
RED, GREEN, GREY, AMBER = "#b00020", "#1b7a1b", "#555", "#b06000"
CODE_DEFAULT = "++++----++++----"          # the engine's default uuuudddduuuudddd
# Label text rows: (tick, text field, option), in label order (software, hardware, model).
LABEL_ROWS = (("lab_sw", "lab_sw_v", "--label-sw"), ("lab_hw", "lab_hw_v", "--label-hw"),
              ("lab_md", "lab_md_v", "--label-model"))
# The owner's current M600 48 V build (Dec 2026). Offered as a preset on M600 48 V files.
OWNER_PRESET = dict(unlock=True, derate="steps", t1="15", p1="74", t2="10", p2="37", t3="5", p3="30",
                    lv=True, lv_r="39", lv_s="41", lv_b="45", son=True, son_v="43")


def fmt(v):
    return ("%.1f" % v) if isinstance(v, float) else str(v)


def code_ud(text):
    """The unlock code in the engine's letters: + or u = level up, - or d = level down. The app
    shows + and -; the command line gets u and d, so a code that starts with - stays an option
    value."""
    t = text.strip().lower()
    for ch in "\u2212\u2013\u2014":    # minus sign and dashes that some keyboards or pastes give
        t = t.replace(ch, "-")
    return t.replace("+", "u").replace("-", "d")


def stock_fields(key, labels=None):
    """Every field at the stock value of build `key`, every option off. The label text fields
    show `labels` (the opened file's texts) or else the build's stock texts."""
    s = pt.stock_values(key)
    lab = list(labels) if labels else s["labels"]
    t = s["charge_steps"].replace(":", ",").split(",")
    return dict(
        unlock=False, code=CODE_DEFAULT, thr_cap="4.0", ulim="99.0", gap="3.0", fb=True,
        derate="stock", t1=t[0], p1=t[1], t2=t[2], p2=t[3], t3=t[4], p3=t[5],
        lv=False, lv_r=fmt(s["lv_ride"]), lv_s=fmt(s["lv_rest"]), lv_b=fmt(s["lv_back"]),
        son=False, son_v=fmt(s["son"]),
        amps=False, amps_v=fmt(s["current"]), spd=False, spd_v="25.0",
        thr_lvl=False, thr_lvl_v=s["thr_levels"], gain=False, gain_v=s["pas_gain"],
        pmax=False, pmax_v=s["pas_max"], sw=False, sw_v=s["start_cap"],
        swl=False, swl_v=fmt(s["start_s"] if s["start_s"] is not None else 0.0),
        pa=False, pa_deg=str(s["pa_deg"]), pa_amps=fmt(s["pa_amps"]) if s["pa_amps"] else "",
        lab_sw=False, lab_sw_v=lab[0], lab_hw=False, lab_hw_v=lab[1], lab_md=False, lab_md_v=lab[2])


class App(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=10)
        self.root = root
        self.inp = None
        self.key = None
        self.labels = None               # the opened file's label texts
        self.v = {}
        for k, val in stock_fields("m600").items():
            self.v[k] = tk.BooleanVar(value=val) if isinstance(val, bool) else tk.StringVar(value=val)
        self._build()
        self._wire()
        self.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self._set_enabled(False)

    # ---------- layout ----------
    def _entry(self, parent, key, width=6):
        e = ttk.Entry(parent, textvariable=self.v[key], width=width)
        self._inputs.append(e)
        return e

    def _check(self, parent, key, text):
        c = ttk.Checkbutton(parent, text=text, variable=self.v[key])
        self._inputs.append(c)
        return c

    def _build(self):
        self._inputs = []
        warn = ("Accepts the six official M500/M600 controller images (M600 48/43/36 V, M500 48/43/36 V) "
                "and copies of them with an edited identification label. Not tested on a bike yet: keep "
                "the stock file and a way to re-flash it ready.")
        ttk.Label(self, text=warn, foreground=RED, wraplength=820).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        top = ttk.Frame(self)
        top.grid(row=1, column=0, columnspan=2, sticky="ew")
        top.columnconfigure(1, weight=1)
        ttk.Button(top, text="Open firmware...", command=self.open_file).grid(row=0, column=0, padx=(0, 8))
        self.path_lbl = ttk.Label(top, text="No file opened", foreground=GREY)
        self.path_lbl.grid(row=0, column=1, sticky="w")
        self.status_lbl = ttk.Label(top, text="", wraplength=820)
        self.status_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.label_lbl = ttk.Label(top, text="", foreground=GREY, wraplength=820)
        self.label_lbl.grid(row=2, column=0, columnspan=2, sticky="w")

        # Options: one tab per group (keeps the window short enough for a laptop screen)
        self.nb = ttk.Notebook(self)
        self.nb.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(8, 4))

        # Unlock
        u = ttk.Frame(self.nb, padding=10)
        self.nb.add(u, text=self.TABS[0])
        u.columnconfigure(0, pad=10)
        self._check(u, "unlock", "Enable (every switch-on starts locked)").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(u, text="Code (+ = up, - = down)").grid(row=1, column=0, sticky="w")
        self._entry(u, "code", 20).grid(row=1, column=1, columnspan=2, sticky="w")
        self.code_hint = ttk.Label(u, text="", foreground=GREY, wraplength=760)
        self.code_hint.grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Label(u, text="Locked throttle: full up to").grid(row=3, column=0, sticky="w")
        self._entry(u, "thr_cap").grid(row=3, column=1, sticky="w")
        ttk.Label(u, text="km/h (max 4.0)").grid(row=3, column=2, sticky="w")
        ttk.Label(u, text="Unlocked speed limit").grid(row=4, column=0, sticky="w")
        self._entry(u, "ulim").grid(row=4, column=1, sticky="w")
        ttk.Label(u, text="km/h").grid(row=4, column=2, sticky="w")
        ttk.Label(u, text="Max pause between presses").grid(row=5, column=0, sticky="w")
        self._entry(u, "gap").grid(row=5, column=1, sticky="w")
        ttk.Label(u, text="s").grid(row=5, column=2, sticky="w")
        self._check(u, "fb", "Show the active limit on the display").grid(row=6, column=0, columnspan=3, sticky="w")
        self.size_lbl = ttk.Label(u, text="", foreground=AMBER, wraplength=760)
        self.size_lbl.grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 0))

        # Battery
        b = ttk.Frame(self.nb, padding=10)
        self.nb.add(b, text=self.TABS[1])
        ttk.Label(b, text="Charge derate (battery without Bafang data):").grid(row=0, column=0, columnspan=6, sticky="w")
        self.derate_btns = []
        rb = ttk.Radiobutton(b, text="Custom steps (charge % -> power %):", value="steps", variable=self.v["derate"])
        rb.grid(row=1, column=0, columnspan=6, sticky="w")
        self.derate_btns.append(rb)
        steps = ttk.Frame(b)
        steps.grid(row=2, column=0, columnspan=6, sticky="w", padx=(22, 0))
        self.step_entries = []
        for i, (t, p) in enumerate((("t1", "p1"), ("t2", "p2"), ("t3", "p3"))):
            ttk.Label(steps, text="at" if i == 0 else ", at").grid(row=0, column=4 * i)
            e = self._entry(steps, t, 3)
            e.grid(row=0, column=4 * i + 1)
            self.step_entries.append(e)
            ttk.Label(steps, text="% ->").grid(row=0, column=4 * i + 2)
            pf = ttk.Frame(steps)
            pf.grid(row=0, column=4 * i + 3)
            e = self._entry(pf, p, 3)
            e.pack(side="left")
            self.step_entries.append(e)
            ttk.Label(pf, text="%").pack(side="left")
        for r, (val, text) in enumerate((("stock", "Stock (at 30% -> 74%, 20% -> 37%, 10% -> 30%)"),
                                         ("warm", "Warm rows (as if the battery were 10 C or warmer)"),
                                         ("off", "Off (no charge derate; low-voltage cut still protects)"))):
            rb = ttk.Radiobutton(b, text=text, value=val, variable=self.v["derate"])
            rb.grid(row=3 + r, column=0, columnspan=6, sticky="w")
            self.derate_btns.append(rb)
        self.derate_note = ttk.Label(b, text="", foreground=AMBER, wraplength=760)
        self.derate_note.grid(row=6, column=0, columnspan=6, sticky="w")
        ttk.Separator(b).grid(row=7, column=0, columnspan=6, sticky="ew", pady=6)
        self._check(b, "lv", "Low-voltage cut").grid(row=8, column=0, columnspan=6, sticky="w")
        lvf = ttk.Frame(b)
        lvf.grid(row=9, column=0, columnspan=6, sticky="w", padx=(22, 0))
        ttk.Label(lvf, text="riding").pack(side="left")
        self._entry(lvf, "lv_r", 4).pack(side="left")
        ttk.Label(lvf, text="V, at rest").pack(side="left")
        self._entry(lvf, "lv_s", 4).pack(side="left")
        ttk.Label(lvf, text="V, back on above").pack(side="left")
        self._entry(lvf, "lv_b", 4).pack(side="left")
        ttk.Label(lvf, text="V").pack(side="left")
        self.lv_hint = ttk.Label(b, text="", foreground=GREY, wraplength=740)
        self.lv_hint.grid(row=10, column=0, columnspan=6, sticky="w", padx=(22, 0))
        sof = ttk.Frame(b)
        sof.grid(row=11, column=0, columnspan=6, sticky="w", pady=(4, 0))
        self._check(sof, "son", "Switch-on: no assist below").pack(side="left")
        self._entry(sof, "son_v", 4).pack(side="left")
        ttk.Label(sof, text="V").pack(side="left")
        self.son_hint = ttk.Label(b, text="", foreground=GREY, wraplength=740)
        self.son_hint.grid(row=12, column=0, columnspan=6, sticky="w", padx=(22, 0))

        # Power and assist
        a = ttk.Frame(self.nb, padding=10)
        self.nb.add(a, text=self.TABS[2])
        ttk.Label(a, text="Leave these off unless you know you need them.", foreground=GREY).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.row_lbl, self.row_entry = {}, {}
        rows = (("amps", "amps_v"), ("spd", "spd_v"), ("thr_lvl", "thr_lvl_v"), ("gain", "gain_v"), ("pmax", "pmax_v"),
                ("sw", "sw_v"), ("swl", "swl_v"))
        for r, (flag, val) in enumerate(rows, 1):
            self.row_lbl[flag] = self._check(a, flag, "")
            self.row_lbl[flag].grid(row=r, column=0, sticky="w")
            self.row_entry[flag] = self._entry(a, val, 18)
            self.row_entry[flag].grid(row=r, column=1, sticky="w", padx=6)
        self.row_lbl["amps"].configure(text="Battery current limit (A)")
        self.row_lbl["spd"].configure(text="Fixed speed limit (km/h, 0.1-300; not with unlock)")
        self.row_lbl["thr_lvl"].configure(text="Throttle cap per level 1-5 (%, stock 40,55,70,85,100)")
        self.row_lbl["gain"].configure(text="Pedal-assist gain per level 1-5 (1-60, stock 7,9,11,13,15)")
        self.row_lbl["pmax"].configure(text="Pedal-assist max per level 1-5 (%, stock 35,55,76,88,100)")
        self.row_lbl["sw"].configure(text="Start-window cap per level 1-5 (%, stock 100,100,100,100,100)")
        self.sw_hint = ttk.Label(a, text="", foreground=GREY, wraplength=760)
        self.sw_hint.grid(row=len(rows) + 1, column=0, columnspan=2, sticky="w", padx=(22, 0))

        # Phase advance: risky, drawn in red with its own warning and a confirm on Generate
        pr = len(rows) + 2
        ttk.Separator(a).grid(row=pr, column=0, columnspan=2, sticky="ew", pady=6)
        self.pa_check = tk.Checkbutton(a, text="RISKY CHANGE - motor phase advance", variable=self.v["pa"],
                                       fg=RED, activeforeground=RED)
        self._inputs.append(self.pa_check)
        self.pa_check.grid(row=pr + 1, column=0, sticky="w")
        paf = ttk.Frame(a)
        paf.grid(row=pr + 1, column=1, sticky="w", padx=6)
        ttk.Label(paf, text="max").pack(side="left")
        self.pa_entries = [self._entry(paf, "pa_deg", 4)]
        self.pa_entries[0].pack(side="left")
        ttk.Label(paf, text="deg (0-25) at").pack(side="left")
        self.pa_entries.append(self._entry(paf, "pa_amps", 5))
        self.pa_entries[1].pack(side="left")
        self.pa_amps_hint = ttk.Label(paf, text="A")
        self.pa_amps_hint.pack(side="left")
        self.pa_warn = tk.Label(a, fg=RED, justify="left", wraplength=780, text=self.PA_RISK)
        self.pa_warn.grid(row=pr + 2, column=0, columnspan=2, sticky="w")

        # Label texts (what BESST shows)
        lt = ttk.Frame(self.nb, padding=10)
        self.nb.add(lt, text=self.TABS[3])
        ttk.Label(lt, text="Texts BESST shows for the motor. Nothing else in the firmware uses them.",
                  foreground=GREY).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.lab_hint = {}
        for r, (flag, val, _) in enumerate(LABEL_ROWS, 1):
            self.row_lbl[flag] = self._check(lt, flag, "")
            self.row_lbl[flag].grid(row=r, column=0, sticky="w")
            self.row_entry[flag] = self._entry(lt, val, 28)
            self.row_entry[flag].grid(row=r, column=1, sticky="w", padx=6)
            self.lab_hint[flag] = ttk.Label(lt, text="", foreground=GREY)
            self.lab_hint[flag].grid(row=r, column=2, sticky="w")
        ttk.Label(lt, text=self.LABEL_NOTE, foreground=GREY, wraplength=780, justify="left").grid(
            row=len(LABEL_ROWS) + 1, column=0, columnspan=3, sticky="w", pady=(6, 0))

        # What Generate will change, across all tabs
        self.summary_lbl = ttk.Label(self, text="", wraplength=820)
        self.summary_lbl.grid(row=3, column=0, columnspan=2, sticky="w")

        # Buttons
        bt = ttk.Frame(self)
        bt.grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
        self.stock_btn = ttk.Button(bt, text="All stock (no changes)", command=self.set_stock)
        self.stock_btn.pack(side="left")
        self.owner_btn = ttk.Button(bt, text="My M600 48 V build", command=self.set_owner)
        self.owner_btn.pack(side="left", padx=6)
        ttk.Button(bt, text="Help", command=self.show_help).pack(side="left")
        self.gen_btn = ttk.Button(bt, text="Generate...", command=self.generate, state="disabled")
        self.gen_btn.pack(side="right")

        # Log
        lf = ttk.LabelFrame(self, text="Log", padding=4)
        lf.grid(row=5, column=0, columnspan=2, sticky="nsew")
        self.rowconfigure(5, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.log = tk.Text(lf, height=7, width=90, wrap="word", state="disabled", font=("Consolas", 9))
        sb = ttk.Scrollbar(lf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.log.tag_configure("err", foreground=RED)
        self.log.tag_configure("ok", foreground=GREEN)

    TABS = ("Key-code unlock", "Battery", "Power and assist", "Labels")
    # option -> (words for the summary, tab index)
    OPT_INFO = {"--unlock": ("key-code unlock", 0), "--charge-steps": ("charge derate steps", 1),
                "--battery-derate": ("charge derate", 1), "--low-voltage-cut": ("low-voltage cut", 1),
                "--switch-on-empty": ("switch-on threshold", 1), "--current-amps": ("current limit", 2),
                "--speed-cap-kmh": ("fixed speed limit", 2), "--throttle-level-pct": ("throttle levels", 2),
                "--pas-level-gain": ("pedal-assist gain", 2), "--pas-level-max-pct": ("pedal-assist max", 2),
                "--start-window-max-pct": ("start-window cap", 2), "--start-window-s": ("start-window length", 2),
                "--phase-advance-deg": ("PHASE ADVANCE (risky)", 2),
                "--label-sw": ("software version text", 3), "--label-hw": ("hardware version text", 3),
                "--label-model": ("model text", 3)}
    LABEL_NOTE = ("The firmware always sends each text at its stock length, so a field takes up to that many "
                  "plain ASCII characters and shorter text is padded with spaces. Off keeps the opened file's "
                  "text. The serial number and customer number are not in the firmware file. Untested: BESST "
                  "may look at the hardware version and model when it offers updates.")

    PA_RISK = ("Risky: too much advance makes the motor hotter and weaker past its best point, can push "
               "voltage up at high revs, and can run rough. Leave off unless you know you need it.")

    def _wire(self):
        self.v["code"].trace_add("write", lambda *a: self.update_hint())
        self.v["unlock"].trace_add("write", lambda *a: self.update_size_note())
        self.v["sw"].trace_add("write", lambda *a: self.sw_ticked())
        self.v["sw_v"].trace_add("write", lambda *a: self.update_size_note())
        for flag, val, _ in LABEL_ROWS:
            for k in (flag, val):
                self.v[k].trace_add("write", lambda *a: self.update_label_hints())
        for var in self.v.values():
            var.trace_add("write", lambda *a: self.update_summary())
        self.update_hint()

    # ---------- helpers ----------
    def write(self, text, tag=None):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_enabled(self, on):
        """Enable the option widgets for the opened build (or disable all without a file)."""
        st = "normal" if on else "disabled"
        for w in self._inputs + self.derate_btns:
            w.configure(state=st)
        self.stock_btn.configure(state=st)
        if on:
            m = pt.MODELS[self.key]
            if not m["DERATE_OK"]:
                for w in self.derate_btns + self.step_entries:
                    w.configure(state="disabled")
            if not m["PA_OK"]:
                for w in [self.pa_check] + self.pa_entries:
                    w.configure(state="disabled")
            if m["START_CAP"] is None:
                for w in (self.row_lbl["sw"], self.row_entry["sw"], self.row_lbl["swl"], self.row_entry["swl"]):
                    w.configure(state="disabled")
        self.owner_btn.configure(state="normal" if on and self.key == "m600" else "disabled")
        self.update_summary()

    def update_summary(self):
        """Show which changes Generate will write, and mark the tabs that hold them."""
        opts = [o.split("=", 1)[0] for o in self.options()] if self.key else []
        hit = [self.OPT_INFO[o] for o in opts if o in self.OPT_INFO]
        tabs = {t for _, t in hit}
        for i, name in enumerate(self.TABS):
            self.nb.tab(i, text=name + (" *" if i in tabs else ""))
        if not self.key:
            text, col = "", GREY
        elif hit:
            text, col = "Changes to write: " + ", ".join(w for w, _ in hit) + ".", AMBER
        else:
            text, col = "No changes selected: Generate writes an exact copy of the input.", GREY
        self.summary_lbl.configure(text=text, foreground=col)

    def update_hint(self):
        code = code_ud(self.v["code"].get())
        if not code or any(c not in "ud" for c in code):
            self.code_hint.configure(text="Use only + and -", foreground=RED)
            return
        lv, lo, hi = 0, 0, 0
        for c in code:
            lv += 1 if c == "u" else -1
            lo, hi = min(lo, lv), max(hi, lv)
        starts = [s for s in range(6) if s + lo >= 0 and s + hi <= 5]
        if not 4 <= len(code) <= 16:
            self.code_hint.configure(text="%d presses: need 4 to 16" % len(code), foreground=RED)
        elif not starts:
            self.code_hint.configure(text="Needs more than 5 levels: shorten the up/down runs", foreground=RED)
        else:
            self.code_hint.configure(
                text="%d presses, short presses only. Start from level %s (switch-on level is 1)."
                     % (len(code), " or ".join(map(str, starts)) if len(starts) <= 2
                        else "%d to %d" % (starts[0], starts[-1])),
                foreground=GREY if 1 in starts else AMBER)

    def update_label_hints(self):
        """Characters used of each text's fixed length, or why the text can't be used."""
        if not self.key:
            return
        for (flag, val, _), n in zip(LABEL_ROWS, pt.stock_values(self.key)["label_max"]):
            text = self.v[val].get().rstrip()
            bad = pt.label_problem(text, n)
            if bad:
                msg = bad
            elif len(text) < n:
                msg = "%d of %d (+%d space%s)" % (len(text), n, n - len(text), "s" if n - len(text) > 1 else "")
            else:
                msg = "%d of %d" % (n, n)
            self.lab_hint[flag].configure(text=msg, foreground=RED if bad and self.v[flag].get() else GREY)

    def sw_ticked(self):
        """Ticking the start-window cap while it still shows the stock 100s fills in the max
        row's values (the max then holds from the first second); values the rider typed stay.
        Lower values give gentler starts."""
        if self.v["sw"].get():
            try:
                stock = all(float(x) == 100 for x in self.v["sw_v"].get().split(","))
            except ValueError:
                stock = False
            if stock:
                self.v["sw_v"].set(self.v["pmax_v"].get())
        self.update_size_note()

    def out_size(self, opts=None):
        """Size of the file Generate would write, from the options (or the fields)."""
        if opts is None:
            opts = self.options()
        cap = "--start-window-max-pct" in opts
        if cap:
            try:
                pct = [float(x) for x in opts[opts.index("--start-window-max-pct") + 1].split(",")]
                cap = pt.start_cap_table(pct) is not None   # 100 % everywhere writes nothing
            except (ValueError, OverflowError):            # not a number, or inf: the patcher refuses it
                pass
        return pt.output_size(self.key, "--unlock" in opts, cap)

    def update_size_note(self):
        text = ""
        if self.key and self.v["unlock"].get():
            size = self.out_size()
            if size > pt.LARGEST_OFFICIAL:
                text = ("With the unlock%s this file is %d bytes, %d more than the largest official image "
                        "(%d). Whether the bootloader accepts it is untested."
                        % (" and the start-window cap" if size != pt.stock_values(self.key)["unlock_size"] else "",
                           size, size - pt.LARGEST_OFFICIAL, pt.LARGEST_OFFICIAL))
        self.size_lbl.configure(text=text)

    def apply_fields(self, values):
        for k, val in values.items():
            self.v[k].set(val)
        self.update_size_note()

    def set_stock(self):
        if self.key:
            self.apply_fields(stock_fields(self.key, self.labels))

    def set_owner(self):
        if self.key == "m600":
            self.apply_fields(dict(stock_fields(self.key, self.labels), **OWNER_PRESET))
            self.write("Loaded the owner's M600 48 V build: unlock, charge steps 15:74,10:37,5:30, "
                       "low-voltage cut 39/41/45 V, switch-on 43 V.")

    def refresh_texts(self):
        s = pt.stock_values(self.key)
        self.row_lbl["amps"].configure(text="Battery current limit (A, 5-%g, stock %.1f)" % (s["current_max"], s["current"]))
        rl, rh, sh, bh, snl, snh = s["lv_limits"]
        rec_note = (" This build has two slightly different voltage records; your values go into both."
                    if s["lv_records_differ"] else "")
        self.lv_hint.configure(
            text="Stock %.1f / %.1f / %.1f V. Allowed: riding %g-%g, rest up to %g, back on from rest + 1 to %g V. "
                 "The charge estimate's 0%% and the switch-on check move with the riding cut.%s"
                 % (s["lv_ride"], s["lv_rest"], s["lv_back"], rl, rh, sh, bh, rec_note))
        self.son_hint.configure(text="Stock %.1f V, allowed %g-%g V." % (s["son"], snl, snh))
        self.row_lbl["swl"].configure(text="Start-window length (s, 0-5, stock %.1f; 0 = no window)"
                                            % (s["start_s"] or 0))
        self.sw_hint.configure(
            text="Start window: the first seconds after you start or resume pedalling. Stock uses the assist "
                 "curve alone there and ignores the level max, so a hard push on L1 or L2 gets more than its "
                 "max. The cap holds each level to the % you set (ticking it fills in the max row, so the max "
                 "holds from the first second; lower values give gentler starts). Length 0 goes straight to "
                 "normal riding, as on M500 48 V." if s["start_window"] else
                 "Start window: not available on this build: " + s["start_note"] + ".")
        self.derate_note.configure(text="" if s["derate"] else "Not available on this build: " + s["derate_note"])
        for (flag, _, _), what, text in zip(LABEL_ROWS, ("Software version", "Hardware version", "Model"),
                                            s["labels"]):
            self.row_lbl[flag].configure(text="%s (stock %s)" % (what, text))
        self.update_label_hints()
        if s["pa"]:
            self.pa_amps_hint.configure(text="A (stock 15 deg at %.1f A)" % s["pa_amps"])
            self.pa_warn.configure(text=self.PA_RISK)
        else:
            self.pa_amps_hint.configure(text="A")
            self.pa_warn.configure(text="Not available on this build: " + s["pa_note"])

    def show_help(self):
        w = tk.Toplevel(self.root)
        w.title("bafangpatch help")
        t = tk.Text(w, width=90, height=40, wrap="none", font=("Consolas", 9))
        t.insert("1.0", pt.__doc__ or "")
        t.configure(state="disabled")
        t.pack(fill="both", expand=True)

    # ---------- actions ----------
    def open_file(self):
        path = filedialog.askopenfilename(
            title="Open a Bafang M500 / M600 controller firmware",
            filetypes=(("Firmware", "*.bin"), ("All files", "*.*")))
        if path:
            self.load(path)

    def load(self, path):
        self.inp = None
        self.key = None
        self.labels = None
        self.gen_btn.configure(state="disabled")
        self._set_enabled(False)
        self.path_lbl.configure(text=path)
        self.label_lbl.configure(text="")
        self.update_size_note()
        try:
            with open(path, "rb") as f:
                d = f.read()
        except OSError as e:
            self.status_lbl.configure(text="Cannot read the file: %s" % e, foreground=RED)
            return False
        info = pt.identify(d)
        kind = info["kind"]
        if kind in ("stock", "custom", "label"):
            self.inp, self.key, self.labels = path, info["key"], info["labels"]
            name = info["name"]
            text = {"stock": "unmodified stock %s (%s bytes)" % (name, format(len(d), ",")),
                    "custom": "%s, %s" % (name, info["note"]),
                    "label": "%s with an edited identification label; the code is stock" % name}[kind]
            self.status_lbl.configure(text="OK: " + text, foreground=GREEN)
            if kind != "stock":
                self.label_lbl.configure(text="Label in this file: " + " | ".join(info["labels"]))
            self.apply_fields(stock_fields(self.key, self.labels))
            self.refresh_texts()
            self._set_enabled(True)
            self.update_size_note()
            self.gen_btn.configure(state="normal")
            self.write("Opened %s: %s. Fields set to its stock values." % (path, text), "ok")
            return True
        if kind == "patched":
            msg = "This %s file is already patched. Open the original stock file." % info["name"]
        elif kind == "modified":
            msg = ("This %s file is not stock: bytes outside the identification label differ. "
                   "Open the original stock file." % info["name"])
        else:
            msg = "Not a supported firmware (%s bytes). Supported: %s." % (
                format(len(d), ","), "; ".join("%s %s" % (m["NAME"], m["STOCK_FILE"]) for m in pt.MODELS.values()))
        self.status_lbl.configure(text=msg, foreground=RED)
        self.write("Refused %s: %s" % (path, msg), "err")
        return False

    def options(self):
        g = lambda k: self.v[k].get().strip()
        m = pt.MODELS[self.key]
        o = []
        if self.v["unlock"].get():
            o += ["--unlock", "--unlock-code", code_ud(g("code")), "--throttle-cap-kmh", g("thr_cap"),
                  "--unlock-limit-kmh", g("ulim"), "--unlock-gap-s", g("gap")]
            if not self.v["fb"].get():
                o.append("--no-unlock-display")
        if m["DERATE_OK"]:
            d = self.v["derate"].get()
            if d == "steps":
                o += ["--charge-steps", "%s:%s,%s:%s,%s:%s" % tuple(g(k) for k in ("t1", "p1", "t2", "p2", "t3", "p3"))]
            elif d in ("warm", "off"):
                o += ["--battery-derate", d]
        if self.v["lv"].get():
            o += ["--low-voltage-cut", "%s,%s,%s" % (g("lv_r"), g("lv_s"), g("lv_b"))]
        if self.v["son"].get():
            o += ["--switch-on-empty", g("son_v")]
        for flag, val, opt in (("amps", "amps_v", "--current-amps"), ("spd", "spd_v", "--speed-cap-kmh"),
                               ("thr_lvl", "thr_lvl_v", "--throttle-level-pct"),
                               ("gain", "gain_v", "--pas-level-gain"), ("pmax", "pmax_v", "--pas-level-max-pct")):
            if self.v[flag].get():
                o += [opt, g(val).replace(" ", "")]
        if m["START_CAP"] is not None and self.v["sw"].get():
            o += ["--start-window-max-pct", g("sw_v").replace(" ", "")]
        if m["START_WIN"] is not None and self.v["swl"].get():
            o += ["--start-window-s", g("swl_v")]
        if m["PA_OK"] and self.v["pa"].get():
            o += ["--phase-advance-deg", g("pa_deg")]
            try:
                same = abs(float(g("pa_amps")) - m["PA_AMPS"]) < 1e-9
            except ValueError:
                same = False
            if not same:                 # the stock current is a mov.w; rewrite it only when it changes
                o += ["--phase-advance-amps", g("pa_amps")]
        for flag, val, opt in LABEL_ROWS:    # "=" keeps a text that starts with - a value
            if self.v[flag].get():
                o.append(opt + "=" + self.v[val].get().rstrip())
        return o

    def confirm(self, opts):
        """Extra confirmations before writing. Returns False to stop."""
        if "--phase-advance-deg" in opts:
            if not messagebox.askyesno(
                    "RISKY CHANGE", "You changed the motor phase advance.\n\nToo much advance makes the motor "
                    "hotter and weaker past its best point, can push voltage up at high revs, and can run "
                    "rough.\n\nWrite the file with this change?", icon="warning", default="no"):
                return False
        size = self.out_size(opts)
        if size > pt.LARGEST_OFFICIAL:
            if not messagebox.askyesno(
                    APP_TITLE, "With these options the file is %d bytes, %d more than the largest official image. "
                    "Whether the bootloader accepts it is untested.\n\nWrite it anyway?"
                    % (size, size - pt.LARGEST_OFFICIAL), icon="warning", default="no"):
                return False
        return True

    def generate(self, out=None):
        if not self.inp:
            return False
        opts = self.options()
        if not self.confirm(opts):
            self.write("Cancelled: nothing was written.", "err")
            return False
        if out is None:
            stem = os.path.splitext(os.path.basename(self.inp))[0]
            out = filedialog.asksaveasfilename(
                title="Save patched firmware as", defaultextension=".bin",
                initialdir=os.path.dirname(self.inp), initialfile=stem + "-patched-UNTESTED.bin",
                filetypes=(("Firmware", "*.bin"),))
            if not out:
                return False
        argv = [self.inp, out] + opts
        self.write("")
        self.write("Command line: python bafangpatch.py " + " ".join(shlex.quote(x) for x in
                                                                    ["IN.bin", "OUT.bin"] + opts))
        buf = io.StringIO()
        code = 0
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                pt.main(argv)
        except SystemExit as e:
            if e.code is None or e.code == 0:
                code = 0
            elif isinstance(e.code, int):
                code = e.code
            else:                       # sys.exit("message"): the patcher's refusal text
                code = 1
                buf.write(str(e.code) + "\n")
        except Exception as e:  # unexpected: show it, never leave a half-written file unexplained
            code = 1
            buf.write("Error: %r\n" % (e,))
        text = buf.getvalue().strip()
        if code:
            self.write(text or "Failed", "err")
            messagebox.showerror(APP_TITLE, "Nothing was written.\n\n" + (text.splitlines()[-1] if text else ""))
            return False
        self.write(text)
        with open(out, "rb") as f:
            data = f.read()
        self.write("Written: %s (%d bytes, sha256 %s...)" % (out, len(data), hashlib.sha256(data).hexdigest()[:16]),
                   "ok")
        note = [l[6:] for l in text.splitlines() if l.startswith("note: ")]
        messagebox.showinfo(APP_TITLE, "Patched firmware written:\n%s\n\n%sNot tested on a bike yet."
                            % (out, (note[0] + ".\n\n") if note else ""))
        return True


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    root.title(APP_TITLE)
    app = App(root)
    root.minsize(860, 560)
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):   # file dropped on the .exe
        app.load(sys.argv[1])
    root.mainloop()


if __name__ == "__main__":
    main()
