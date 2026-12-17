"""Draws the charts in docs/img from the stock M600 48 V image (needs unicorn, matplotlib).

  Put the stock file (below) in firmware/, then: python3 -I docs/img/make_charts.py
"""
import os, sys, io, json, contextlib, importlib.util, struct, tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from matplotlib import font_manager as fm
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = R + "/docs/img/"
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
bp = load("bafangpatch", R + "/bafangpatch.py"); emu = load("emulators", R + "/emu/emulators.py")
SRC = os.path.join(R, "firmware", "CRX10NC4818i132046.7-28-2230-20201121.bin")   # stock M600 48 V image
stock = open(SRC, "rb").read(); M = bp.MODELS["m600"]

def build(opts):
    out = os.path.join(tempfile.gettempdir(), "chart_%d.bin" % abs(hash(tuple(opts))))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        bp.main([SRC, out] + opts)
    bp.ALLOWED = set(bp.MODELS)
    return open(out, "rb").read()

# ---- style ----
fams = {f.name for f in fm.fontManager.ttflist}
plt.rcParams.update({
    "font.family": "Inter" if "Inter" in fams else "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": "#b3b3b3", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": "#e8e8e8", "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.facecolor": "white",
    "axes.facecolor": "white", "legend.frameon": False, "legend.labelcolor": "#191919"})
TXT, TXT2 = "#191919", "#666666"
SEQ = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]     # ordinal blue, levels 1-5
CAT = ["#257de0", "#f47230", "#00b894"]                           # categorical slots 1-3
RING = [pe.withStroke(linewidth=4.2, foreground="white")]

def frame(fig, title, sub):
    fig.text(0.06, 0.955, title, fontsize=14, fontweight="semibold", color=TXT, va="top")
    fig.text(0.06, 0.895, sub, fontsize=9, color=TXT2, va="top", linespacing=1.4)

def end_label(ax, x, y, text, color, dx=40, dy=0):
    ax.plot([x], [y], "o", ms=6, color=color, mec="white", mew=1.5, zorder=5)
    ax.annotate(text, (x, y), xytext=(6, dy), textcoords="offset points", va="center", fontsize=9, color=TXT)

def pct(v): return 100.0 * v / 4096

JUMP = dict(lw=0.9, ls=(0, (2, 2)))      # an instant switch in the firmware: thin dotted connector, not data


def curve(ax, xs, ys, color, thr=2.0, lw_main=2, **kw):
    """Continuous parts thick; where the value switches by more than `thr` between two
    neighbouring samples (one input unit apart in the firmware), a thin dotted connector."""
    start = 0
    for i in range(1, len(xs) + 1):
        if i == len(xs) or abs(ys[i] - ys[i - 1]) > thr:
            ax.plot(xs[start:i], ys[start:i], color=color, lw=lw_main, path_effects=RING, solid_capstyle="round", **kw)
            kw.pop("label", None)
            if i < len(xs):
                ax.plot([xs[i - 1], xs[i]], [ys[i - 1], ys[i]], color=color, **JUMP)
            start = i


def steps(ax, xs, ys, color, lw=2, ring=True, **kw):
    """Step chart: each level a thick horizontal run; the switch between levels a thin dotted riser."""
    runs, start = [], 0
    for i in range(1, len(xs) + 1):
        if i == len(xs) or ys[i] != ys[start]:
            runs.append((xs[start], xs[i] if i < len(xs) else xs[-1], ys[start]))
            start = i
    for k, (x0, x1, y) in enumerate(runs):
        ax.plot([x0, x1], [y, y], color=color, lw=lw, path_effects=RING if ring else None, solid_capstyle="butt", **kw)
        kw.pop("label", None)
        if k + 1 < len(runs):
            ax.plot([x1, x1], [y, runs[k + 1][2]], color=color, lw=min(0.9, lw), ls=JUMP["ls"])

# ---- 1. assist per level, the full chain (normal riding): one panel per level ----
# x: torque signal in mV (CAN notes: 750 mV at rest); second input taken as cadence in rpm.
T = list(range(750, 2401, 5))
CADS = ((80, CAT[0]), (60, CAT[1]))
MAXP = (35, 55, 76, 88, 100)
fig, axs = plt.subplots(1, 5, figsize=(11, 5.2), dpi=200, sharey=True)
fig.subplots_adjust(left=0.06, right=0.985, top=0.72, bottom=0.13, wspace=0.12)
for L, ax in zip(range(1, 6), axs):
    for cad, col in CADS:
        y = [pct(emu.assist(stock, "m600", M, L, t, cad)) for t in T]
        curve(ax, T, y, col, label="%d rpm" % cad)
        ax.text(T[-1], y[-1] + 1.5, "%d %%" % round(y[-1]), ha="right", va="bottom", fontsize=8.5, color=TXT)
    ax.set_title("Level %d  (max %d %%)" % (L, MAXP[L - 1]), fontsize=10.5, color=TXT, loc="left", fontweight="semibold")
    ax.set_xlim(700, 2400); ax.set_ylim(0, 105); ax.set_xticks([1000, 1500, 2000])
    ax.tick_params(labelsize=8)
axs[0].set_ylabel("Assist output, % of full motor demand")
fig.text(0.52, 0.03, "Torque sensor signal, mV  (750 = no force)", ha="center", color=TXT2, fontsize=9.5)
axs[0].legend(loc="upper left", bbox_to_anchor=(0.0, 0.93), fontsize=8.5, handlelength=1.4)
frame(fig, "How each assist level turns pedal force into assist (M600 48 V, stock)",
      "Emulated with the firmware's own code, steady pedalling, up to 10 km/h. Each level climbs, then goes straight to its max\n"
      "once the effort number reaches 150 (dotted = that instant switch). At 60 rpm the low-cadence blend lowers everything.\n"
      "Torque in mV and cadence in rpm as the CAN notes give them; how mV maps to real pedal force is not known.")
fig.savefig(OUT + "m600_48v_assist_levels.png"); plt.close(fig)

# ---- 2. softening level 1: gain vs max, one panel each ----
fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.8), dpi=200, sharey=True)
fig.subplots_adjust(left=0.08, right=0.97, top=0.74, bottom=0.14, wspace=0.12)
base = [pct(emu.assist(stock, "m600", M, 1, t, 80)) for t in T]
for ax, (o, name) in zip(axs, ((["--pas-level-gain", "5,9,11,13,15"], "Gain 7 -> 5  (max stays 35 %)"),
                               (["--pas-level-max-pct", "25,55,76,88,100"], "Max 35 % -> 25 %  (gain stays 7)"))):
    y = [pct(emu.assist(build(o), "m600", M, 1, t, 80)) for t in T]
    curve(ax, T, base, "#b3b3b3", label="Stock")
    curve(ax, T, y, CAT[0], label="Changed")
    same = round(y[-1]) == round(base[-1])
    ax.text(T[-1], base[-1] + 1, ("stock and changed %d %%" if same else "stock %d %%") % round(base[-1]),
            ha="right", va="bottom", fontsize=8.5, color=TXT if same else TXT2)
    if not same:
        ax.text(T[-1], y[-1] + 1, "changed %d %%" % round(y[-1]), ha="right", va="bottom", fontsize=8.5, color=TXT)
    ax.set_title(name, fontsize=10.5, color=TXT, loc="left", fontweight="semibold")
    ax.set_xlim(700, 2400); ax.set_ylim(0, 42); ax.set_xticks([1000, 1500, 2000])
    ax.set_xlabel("Torque sensor signal, mV  (750 = no force)")
axs[0].set_ylabel("Level 1 assist output, % of full motor demand")
axs[0].legend(loc="upper left", fontsize=9)
frame(fig, "Softening level 1: lower its max, not only its gain",
      "Emulated, M600 48 V, steady pedalling at 80 rpm, up to 10 km/h. Gain only changes light pedalling;\n"
      "the max sets the level you ride at once you pedal normally. Judge the feel on the bike.")
fig.savefig(OUT + "m600_48v_level1_gain.png"); plt.close(fig)

# ---- 3. charge derate ----
S = list(range(0, 61))
series = ((-10, "-10 to -1 °C"), (0, "0-9 °C: battery without data"), (20, "10 °C and warmer"))
data = {t: [pct(emu.derate(stock, "m600", x, t, 0)) for x in S] for t, _ in series}
fig, axs = plt.subplots(1, 3, figsize=(8, 4.6), dpi=200, sharey=True)
fig.subplots_adjust(left=0.08, right=0.98, top=0.70, bottom=0.14, wspace=0.1)
for ax, (t, name) in zip(axs, series):
    for t2, _ in series:
        if t2 != t:
            steps(ax, S, data[t2], "#d0d0d0", lw=1.2, ring=False)
    steps(ax, S, data[t], CAT[0])
    ax.set_title(name, fontsize=9.5, color=TXT, loc="left", fontweight="semibold" if t == 0 else "normal")
    ax.set_xlim(0, 60); ax.set_ylim(0, 105); ax.set_xticks([0, 10, 20, 30, 40, 50, 60])
    prev = None
    for x, y in zip(S, data[t]):
        if y != prev and 0 < y < 100:
            ax.annotate("%d" % round(y), (x + 0.5, y), xytext=(0, 4), textcoords="offset points", fontsize=8, color=TXT)
        prev = y
axs[0].set_ylabel("Power available, % of full")
axs[1].set_xlabel("Battery charge, %  (100 % everywhere above 40 %)")
frame(fig, "Power by charge level (charge derate), M600 48 V stock",
      "Emulated, standard capacity class (includes no-data batteries). A battery that sends no data is treated as 0 °C,\n"
      "so it uses the middle panel: 74 % from 30 % charge, 37 % from 20 %, 30 % from 10 %. Grey: the other two bands.\n"
      "Below -10 °C (not shown; only a battery that reports its temperature): 20 / 30 / 50 / 83 %, never full power.")
fig.savefig(OUT + "m600_48v_charge_derate.png"); plt.close(fig)

# ---- 4. temperature fade ----
def fade(fn, slot, t):
    mu = emu._uc(stock); this, r5, sens = 0x20001000, 0x20001800, 0x20001C00
    mu.mem_write(this + 0x64, struct.pack("<I", r5)); mu.mem_write(this + 0x24 + slot, struct.pack("<I", sens))
    mu.mem_write(sens + 0x12, struct.pack("<h", t))
    return pct(emu._call(mu, fn, this, 4096))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 4.6), dpi=200, sharey=True)
fig.subplots_adjust(left=0.08, right=0.97, top=0.73, bottom=0.14, wspace=0.12)
for ax, (fn, slot, rng, name) in ((a1, (0x15696, 0x30, range(60, 101), "Controller (NTC)")),
                                  (a2, (0x15716, 0x34, range(120, 181), "Motor (PT1000)"))):
    xs = list(rng); ys = [fade(fn, slot, t) for t in xs]
    steps(ax, xs, ys, CAT[0])
    ax.set_title(name, fontsize=10, color=TXT, loc="left")
    ax.set_xlabel("Temperature reading, °C"); ax.set_ylim(0, 105); ax.set_xlim(xs[0], xs[-1])
    z = next(x for x, y in zip(xs, ys) if y == 0)
    ax.annotate("off from %d" % z, (z, 0), xytext=(4, 12), textcoords="offset points", fontsize=8.5, color=TXT2)
a1.set_ylabel("Power available, % of full")
frame(fig, "Temperature fade, M600 48 V stock",
      "Emulated. Controller: fades from 70 °C, off from 82 °C. Motor: fades from 130 °C, off from 165 °C.\n"
      "Separate hard limits: controller 90 °C, motor 180 °C. The patcher never changes these.")
fig.savefig(OUT + "m600_48v_temperature_fade.png"); plt.close(fig)

# ---- 5. charge estimate ----
b = emu.Battery(stock, "m600", M)
V = [x / 20 for x in range(38 * 20, 55 * 20 + 1)]
P = [b.table_pct(v) for v in V]
fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
fig.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.14)
curve(ax, V, P, CAT[0], thr=2.0)
for x, lab in ((40.0, "40.0 V riding cut = 0 %"), (54.6, "54.6 V full")):
    ax.axvline(x, color="#b3b3b3", lw=0.8, ls=(0, (3, 3)))
    ax.annotate(lab, (x, 104), xytext=(4 if x < 50 else -4, 0), textcoords="offset points", ha="left" if x < 50 else "right", fontsize=8.5, color=TXT2)
ax.set_xlim(38, 55); ax.set_ylim(0, 108)
ax.set_xlabel("Resting battery voltage, V"); ax.set_ylabel("Charge estimate, %")
frame(fig, "Charge estimate for a battery that sends no data, M600 48 V stock",
      "Emulated voltage-to-charge table. Half the range sits between 46 and 50 V; there is no sag compensation,\n"
      "so under load the estimate drifts down and recovers after a rest.")
fig.savefig(OUT + "m600_48v_charge_estimate.png"); plt.close(fig)
print("ok")
