"""Bafang M500 / M600 / M510 / M560 firmware patcher: one window for all twenty-one supported
builds (nineteen old-family, two new-family).

Open a firmware (the file picks the build), pick options, press Generate. The
window calls the same bafangpatch.main() as the command line, so every check and
refusal is the same. Accepted inputs: the nineteen official stock files and copies of
them whose identification label was edited (such as the owner's custom M600 48 V
file). On M510 only the unlock, the level speed % fix (where the build has the fault), stop
assist sooner, the throttle tab and the labels are offered. On the M560 F801 1.5 and M510 FC 3.0 F803 82.4 files (new controller
family, version 2.0) only the unlock, with its two display choices. Export settings saves the options to a settings file (JSON); Import settings
loads one back. What has been tried on a bike is listed in the README.
pixeltheme.py dresses the window in its pixel look (or the classic one, by its switch);
the window works the same in both.
"""
import collections
import contextlib
import hashlib
import io
import json
import os
import re
import shlex
import sys
import tempfile
import time
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk

import bafangpatch as pt
import pixeltheme

APP_TITLE = "Bafang M500 / M600 / M510 / M560 firmware patcher"
APP_VERSION = "2.2.0"                    # shown in the window title and Help; the release tag is v + this
RED, GREEN, GREY, AMBER = "#b00020", "#1b7a1b", "#555", "#b06000"
CODE_DEFAULT = "++++----++++----"          # the engine's default uuuudddduuuudddd
CODE_KEYS = "+-\u2212\u2013\u2014"         # + and -, and the minus sign and dashes some keyboards give
# Label text rows: (tick, text field, option), in label order (software, hardware, model).
LABEL_ROWS = (("lab_sw", "lab_sw_v", "--label-sw"), ("lab_hw", "lab_hw_v", "--label-hw"),
              ("lab_md", "lab_md_v", "--label-model"))
# Per-level rows: (tick, base of the row's level fields, option, name in messages). Each level has
# its own field: thr_lvl_v1 .. thr_lvl_v5 for levels 1-5, up to thr_lvl_v9 on a 9-level build
# (M500 Rev. B); fields 6-9 are there on every build but only shown and used on those.
LEVEL_ROWS = (("thr_lvl", "thr_lvl_v", "--throttle-level-pct", "Throttle cap"),
              ("gain", "gain_v", "--pas-level-gain", "Pedal-assist gain"),
              ("pmax", "pmax_v", "--pas-level-max-pct", "Pedal-assist max"),
              ("sw", "sw_v", "--start-window-max-pct", "Start-window cap"))
LEVEL_BASE = {flag: base for flag, base, _, _ in LEVEL_ROWS}
MAX_LEVELS = 9
# What a field takes. kind: "num" one number (decimal comma or dot), "code" + and -, "text" plain
# ASCII. lo/hi: the value range (for code and text, the length range); dec: decimals allowed
# (0 = whole numbers); unit: for messages.
Rule = collections.namedtuple("Rule", "kind lo hi dec unit", defaults=(0, ""))
# Field -> (name in messages, tab index)
# Tabs an M510 build doesn't use (its official app sets those things): hidden while one is open.
# The power tab stays: it holds "stop assist sooner" (its other rows are hidden on M510).
M510_HIDDEN_TABS = (1,)
# New family (M560, M510 FC 3.0): only the unlock so far (with display feedback and the limit
# blink), so only the first tab shows (with a note).
NF_HIDDEN_TABS = (1, 2, 3, 4)
NF_OPTIONS = {"unlock", "fb", "flash"}
FIELD_INFO = dict(
    code=("Unlock code", 0), thr_cap=("Locked throttle speed", 0), ulim=("Unlocked speed limit", 0),
    gap=("Max pause between presses", 0),
    t1=("Charge step 1, charge", 1), p1=("Charge step 1, power", 1), t2=("Charge step 2, charge", 1),
    p2=("Charge step 2, power", 1), t3=("Charge step 3, charge", 1), p3=("Charge step 3, power", 1),
    t4=("Charge step 4, charge", 1), p4=("Charge step 4, power", 1),
    lv_r=("Low-voltage cut, riding", 1), lv_s=("Low-voltage cut, at rest", 1),
    lv_b=("Low-voltage cut, back on", 1), son_v=("Switch-on voltage", 1),
    amps_v=("Battery current limit", 2), spd_v=("Fixed speed limit", 2), swl_v=("Start-window length", 2),
    pa_deg=("Phase advance angle", 2), pa_amps=("Phase advance current", 2),
    thr_min_v=("Throttle threshold", 3), thr_start_v=("Throttle start strength", 3),
    lab_sw_v=("Software version text", 4), lab_hw_v=("Hardware version text", 4), lab_md_v=("Model text", 4))
FIELD_INFO.update({"%s%d" % (base, i): ("%s, level %d" % (name, i), 2)
                   for _, base, _, name in LEVEL_ROWS for i in range(1, MAX_LEVELS + 1)})


def fmt(v):
    return "" if v is None else ("%.1f" % v) if isinstance(v, float) else str(v)


def code_ud(text):
    """The unlock code in the engine's letters: + or u = level up, - or d = level down. The app
    shows + and -; the command line gets u and d, so a code that starts with - stays an option
    value."""
    t = text.strip().lower()
    for ch in "\u2212\u2013\u2014":    # minus sign and dashes that some keyboards or pastes give
        t = t.replace(ch, "-")
    return t.replace("+", "u").replace("-", "d")


def level_count(key):
    """Assist levels of build `key`: 5, or 9 on M500 Rev. B."""
    return pt.MODELS[key]["LEVELS"]


def levels(base, key=None):
    """The level fields of a per-level row on build `key` (without a build: the first five, as
    settings files list them for every option), level 1 first."""
    return ["%s%d" % (base, i) for i in range(1, (level_count(key) if key else 5) + 1)]


def all_levels(base):
    """Every level field of a per-level row (nine)."""
    return ["%s%d" % (base, i) for i in range(1, MAX_LEVELS + 1)]


def split_levels(values):
    """`values` with any per-level row given as one text ("thr_lvl_v": "30,50,70,90,100", as
    tests write it) spread over its level fields; missing levels are empty."""
    out = dict(values)
    for _, base, _, _ in LEVEL_ROWS:
        if base in out:
            parts = [p.strip() for p in out.pop(base).split(",")]
            if len(parts) > MAX_LEVELS:
                raise ValueError("%s: more than %d levels" % (base, MAX_LEVELS))
            out.update(zip(all_levels(base), parts + [""] * (MAX_LEVELS - len(parts))))
    return out


# ---------- settings files (Export settings / Import settings) ----------
# A settings file is JSON: {"format", "version", "build" (the build it was saved for), "settings"}
# plus "app", "build_name" and "saved" for people reading it. "settings" keeps each option's
# on/off (the charge derate's choice) and, for each option that is on, the values it uses.
# Values stay text, as typed (a decimal comma too). Loading starts from the opened build's stock
# fields, so an option a file leaves out is off; an option that is on must carry all its values.
SETTINGS_FORMAT, SETTINGS_VERSION = "bafang-patcher-settings", 4   # 2 adds "flash" to the unlock; 3: "fb" and
#                                                                  # "flash" count on the new family too; 4 adds
#                                                                  # the throttle options (off in older files)
SETTINGS_MAX_BYTES = 64 * 1024           # a real settings file is about 1 KB
SETTINGS_MAX_TEXT = 64                   # the longest value a field takes is 22 characters
DERATE_CHOICES = ("stock", "steps", "warm", "off")
# Characters a settings file may hold in a field, by the field's kind: a number field takes digits
# and a decimal comma or dot; the code + and - (also as u and d, and the minus sign and dashes some
# keyboards give, as the patcher takes it) and spaces; a label text plain ASCII.
SETTINGS_CHARS = dict(num=set("0123456789.,"), code=set(CODE_KEYS + "uUdD "), text={chr(c) for c in range(32, 127)})
# (option, the value that turns its fields on, those fields, words for messages), in tab order.
SETTINGS_OPTIONS = (
    ("unlock", True, ("code", "thr_cap", "ulim", "gap", "fb", "flash"), "key-code unlock"),
    ("spdfix", True, (), "level speed % fix"),
    ("derate", "steps", ("t1", "p1", "t2", "p2", "t3", "p3"), "charge derate"),
    ("lv", True, ("lv_r", "lv_s", "lv_b"), "low-voltage cut"),
    ("son", True, ("son_v",), "switch-on threshold"),
    ("amps", True, ("amps_v",), "current limit"),
    ("spd", True, ("spd_v",), "fixed speed limit"),
) + tuple((flag, True, tuple(levels(base)), words) for (flag, base, _, _), words in zip(
    LEVEL_ROWS, ("throttle levels", "pedal-assist gain", "pedal-assist max", "start-window cap"))) + (
    ("swl", True, ("swl_v",), "start-window length"),
    ("sooner", True, (), "stop assist sooner"),
    ("pa", True, ("pa_deg", "pa_amps"), "phase advance"),
    ("thr_min", True, ("thr_min_v",), "throttle threshold"),
    ("thr_start", True, ("thr_start_v",), "throttle start strength"),
    ("thr_pedal", True, (), "pedal assist with the throttle"),
) + tuple((flag, True, (val,), words) for (flag, val, _), words in zip(
    LABEL_ROWS, ("software version text", "hardware version text", "model text")))


class SettingsError(ValueError):
    """A settings file that can't be loaded; the text says why."""


# What an M510 build offers (bafangpatch refuses the rest there): the unlock with its two display
# choices, the level speed % fix (not on 03.6 and 19.4, where Bafang fixed it, nor on the 5-level
# 05.0 and 01.0, which have no level speed %), stop assist sooner, the throttle tab and the three
# label texts.
M510_OPTIONS = {"unlock", "fb", "flash", "spdfix", "sooner", "thr_min", "thr_start", "thr_pedal", "lab_sw", "lab_hw",
                "lab_md"}


def option_available(key, opt):
    """Whether build `key` has option `opt` (its controls are shown and enabled). "warm" is the
    charge derate's warm-rows choice and "step4" its fourth step (M600 46.2.yy); "spdfix" the
    M510 level speed % fix; "levels" the level numbers over the per-level rows. A per-level row's
    name with "9" after it ("pmax9", "levels9") is its levels 6-9, on a 9-level build only."""
    m = pt.MODELS[key]
    if opt.endswith("9") and opt[:-1] in tuple(LEVEL_BASE) + ("levels",):
        return m["LEVELS"] == 9 and option_available(key, opt[:-1])
    if m["NF"]:                      # fb and flash go with the unlock, where the build has the display block
        return opt in NF_OPTIONS and (opt in m["ONLY"] if opt == "unlock"
                                      else "unlock" in m["ONLY"] and m["NF_BCAST"] is not None)
    if m["ONLY"] is not None:
        return opt in M510_OPTIONS and (opt != "spdfix" or m["SPD_PCT_AT"] is not None)
    return bool({"spdfix": False, "derate": m["DERATE_OK"], "warm": m["DERATE_OK"] and m["DERATE_WARM"] is not None,
                 "step4": m["DERATE_OK"] and m.get("CHG_N") == 4, "son": m["SON"] is not None,
                 "sw": m["START_CAP"] is not None, "swl": m["START_WIN"] is not None,
                 "pa": m["PA_OK"]}.get(opt, True))


def option_fields(key, opt, used):
    """The fields option `opt` uses on build `key`: `used`, plus the charge derate's fourth step
    where the build has four, and a per-level row's levels 6-9 on a 9-level build."""
    if opt in LEVEL_BASE:
        return tuple(levels(LEVEL_BASE[opt], key))
    return used + ("t4", "p4") if opt == "derate" and option_available(key, "step4") else used


def settings_of(fields, key=None):
    """What a settings file keeps of the window's `fields` on build `key`: every option's on/off
    (the charge derate's choice) and the values of the options that are on, in tab order."""
    out = {}
    for opt, on, used, _ in SETTINGS_OPTIONS:
        out[opt] = fields[opt]
        if fields[opt] == on:
            out.update((k, fields[k]) for k in (option_fields(key, opt, used) if key else used))
    return out


def settings_doc(key, fields):
    """The settings file (as a dict) for the window's `fields` on build `key`."""
    return {"format": SETTINGS_FORMAT, "version": SETTINGS_VERSION, "app": APP_TITLE, "app_version": APP_VERSION,
            "build": key,
            "build_name": pt.MODELS[key]["NAME"], "saved": time.strftime("%Y-%m-%d %H:%M"),
            "settings": settings_of(fields, key)}


def _no_constant(name):
    raise ValueError("%s is not a number JSON takes" % name)


def read_settings(raw, key):
    """Check settings file bytes `raw` for loading on build `key`. Returns (fields, build, skipped,
    unused): the fields to set over the stock fields, the build the file was saved for, the words
    of options it turns on that `key` doesn't have (they stay off), and the fields it holds for
    options it leaves off (not loaded). Anything that isn't a settings file the app could have
    written (an option that is on without all its values included) raises SettingsError saying
    what is wrong; then nothing may be loaded. Values outside the build's limits are loaded: the
    window turns them red and Generate refuses them."""
    if len(raw) > SETTINGS_MAX_BYTES:
        raise SettingsError("too large for a settings file (over %d bytes)" % SETTINGS_MAX_BYTES)
    try:
        doc = json.loads(raw.decode("utf-8-sig"), parse_constant=_no_constant)   # -sig: Notepad's BOM
    except UnicodeDecodeError:
        raise SettingsError("not a settings file: not UTF-8 text")
    except json.JSONDecodeError as e:
        raise SettingsError("not a settings file: not JSON (line %d, column %d: %s)" % (e.lineno, e.colno, e.msg))
    except ValueError as e:
        raise SettingsError("not a settings file: %s" % e)
    except RecursionError:
        raise SettingsError("not a settings file: nested too deep")
    if not isinstance(doc, dict) or doc.get("format") != SETTINGS_FORMAT:
        raise SettingsError('not a settings file of this app (no "format": "%s")' % SETTINGS_FORMAT)
    ver = doc.get("version")
    if not isinstance(ver, int) or isinstance(ver, bool) or ver < 1:
        raise SettingsError('"version" must be a whole number from 1')
    if ver > SETTINGS_VERSION:
        raise SettingsError("saved by a newer version of the app (settings version %d; this app reads up to %d)"
                            % (ver, SETTINGS_VERSION))
    build = doc.get("build")
    if not isinstance(build, str) or build not in pt.MODELS:
        raise SettingsError('"build" must be one of %s' % ", ".join(pt.MODELS))
    s = doc.get("settings")
    if not isinstance(s, dict):
        raise SettingsError('no "settings" in it')
    stock, rules = stock_fields(key), field_rules(key)
    unknown = [k for k in s if k not in stock]
    if unknown:
        raise SettingsError("unknown setting%s: %s" % ("s" if len(unknown) > 1 else "", ", ".join(unknown)))
    vals = {}
    for k, v in s.items():
        if k == "derate":
            if v not in DERATE_CHOICES:
                raise SettingsError('"derate" must be one of %s' % ", ".join('"%s"' % c for c in DERATE_CHOICES))
        elif isinstance(stock[k], bool):
            if not isinstance(v, bool):
                raise SettingsError('"%s" must be true or false' % k)
        else:
            if isinstance(v, bool) or not isinstance(v, (str, int, float)):
                raise SettingsError('"%s" must be a text or a number' % k)
            v = v if isinstance(v, str) else repr(v)
            if len(v) > SETTINGS_MAX_TEXT:
                raise SettingsError('"%s" is too long (%d characters)' % (k, len(v)))
            if not set(v) <= SETTINGS_CHARS[rules[k].kind]:
                raise SettingsError('"%s" has characters this field does not take' % k)
        vals[k] = v
    if ver < 2 and vals.get("unlock") is True:
        vals.setdefault("flash", False)       # older files had no limit blink: load them as they were made
    if ver < 3 and vals.get("unlock") is True and pt.MODELS[build]["NF"] and pt.MODELS[key]["NF"]:
        vals.update(fb=False, flash=False)    # a new-family file saved before 3 had neither (its ticks were hidden)
    fields, skipped, unused = {}, [], []
    for opt, on, used, words in SETTINGS_OPTIONS:
        val = vals.get(opt, stock[opt])
        need = option_fields(build, opt, used)          # what the file's own build needs
        missing = [k for k in need if k not in vals] if val == on else []
        if missing:                  # malformed whatever the build: checked before skipping an option
            raise SettingsError('"%s" is on but %s missing: %s'
                                % (opt, "values are" if len(missing) > 1 else "a value is", ", ".join(missing)))
        # the charge derate's choice must exist here too: warm rows, and steps with as many steps
        # that count for the same batteries (every battery, or only one without data); a per-level
        # row needs as many levels
        other_kind = (opt == "derate" and (
            (val == "warm" and not option_available(key, "warm"))
            or (val == "steps" and (option_available(key, "step4") != option_available(build, "step4")
                                    or pt.MODELS[key]["CHG_EVERY"] != pt.MODELS[build]["CHG_EVERY"])))) or (
            opt in LEVEL_BASE and val == on and level_count(key) != level_count(build))
        if val != stock[opt] and (not option_available(key, opt) or other_kind):
            skipped.append(words)
            continue
        used = option_fields(key, opt, used)
        fields[opt] = val
        given = [k for k in used if k in vals]
        if val == on:
            fields.update((k, vals[k]) for k in given)
        else:
            unused += given
    return fields, build, skipped, unused


def code_problem(text):
    """Why `text` can't be an unlock code (as the patcher checks it), or None."""
    code = code_ud(text)
    if not code or any(c not in "ud" for c in code):
        return "use only + and -"
    if not 4 <= len(code) <= 16:
        return "%d presses: need 4 to 16" % len(code)
    if "d" not in code:
        return "needs at least one - (only + could unlock a press early)"
    lv = lo = hi = 0
    for c in code:
        lv += 1 if c == "u" else -1
        lo, hi = min(lo, lv), max(hi, lv)
    if hi - lo > 5:
        return "needs more than 5 levels: shorten the up/down runs"
    return None


def field_rules(key):
    """What each field takes on build `key`: the patcher's own limits (bafangpatch.main and
    apply_unlock). Rules between fields (ordering, unlock speed above the throttle speed) are in
    App.problems."""
    s = pt.stock_values(key)
    rl, rh, sh, bh, snl, snh = s["lv_limits"]
    r = dict(code=Rule("code", 4, 16), thr_cap=Rule("num", 1.0, 4.0, 1, "km/h"),
             ulim=Rule("num", 1.1, 300.0, 1, "km/h"), gap=Rule("num", 0.5, 25.5, 1, "s"),
             lv_r=Rule("num", rl, rh, 2, "V"), lv_s=Rule("num", rl, sh, 2, "V"),
             lv_b=Rule("num", rl + 1.0, bh, 2, "V"), son_v=Rule("num", snl, snh, 2, "V"),
             amps_v=Rule("num", 5.0, s["current_max"] or 5.0, 2, "A"), spd_v=Rule("num", 0.1, 300.0, 1, "km/h"),
             swl_v=Rule("num", 0, pt.START_WIN_MAX_S, 1, "s"),
             pa_deg=Rule("num", 0, 25, 0, "deg"), pa_amps=Rule("num", 1.0, 60.0, 2, "A"),
             thr_min_v=Rule("num", *s["thr_volt_limits"], 2, "V"), thr_start_v=Rule("num", 0, s["thr_start_max"], 1, "%"))
    for i in "1234":
        r["t" + i] = Rule("num", 1, 99, 0, "%")
        r["p" + i] = Rule("num", 0, 100, 1, "%")
    for (_, base, _, _), level_rule in zip(LEVEL_ROWS, (Rule("num", 0, 100, 1, "%"), Rule("num", 1, 60),
                                                         Rule("num", 0, 100, 1, "%"), Rule("num", 0, 100, 1, "%"))):
        r.update((k, level_rule) for k in all_levels(base))
    for (_, val, _), n in zip(LABEL_ROWS, s["label_max"]):
        r[val] = Rule("text", 1, n)
    return r


def _num_parts(t):
    """(whole digits, separator, decimals) of a number text, or None if it has other characters.
    A decimal comma counts as a dot."""
    m = re.fullmatch(r"([0-9]*)(\.?)([0-9]*)", t.replace(",", "."))
    return m.groups() if m else None


def _may_type_num(t, rule):
    p = _num_parts(t)
    if p is None:
        return False
    whole, sep, frac = p
    width = len("%d" % rule.hi)          # whole digits of the maximum; one padding zero more (04.0, 0300)
    if (sep and rule.dec == 0) or len(frac) > rule.dec or len(whole.lstrip("0")) > width or len(whole) > width + 1:
        return False
    return not (whole or frac) or float(whole + "." + (frac or "0")) <= rule.hi


def may_type(text, rule):
    """The typing filter: whether `text` may stand in a field while the rider types. Only the
    characters the field takes, one decimal separator (comma or dot) where it takes decimals and
    no more decimals or characters than it takes, nothing above its maximum. Below the
    minimum is fine while typing (18 is typed through 1): the field turns red instead."""
    if rule.kind == "text":
        return len(text) <= rule.hi and all(" " <= c <= "~" for c in text)
    if rule.kind == "code":
        return len(text) <= rule.hi and all(c in CODE_KEYS for c in text)
    return _may_type_num(text, rule)


def _num_problem(t, rule):
    p = _num_parts(t)
    if p is None or not (p[0] or p[2]):
        return "not a number"
    whole, sep, frac = p
    if sep and rule.dec == 0:
        return "whole numbers only"
    if len(frac) > rule.dec:
        return "at most %d decimal%s" % (rule.dec, "s" if rule.dec > 1 else "")
    if not rule.lo <= float(whole + "." + (frac or "0")) <= rule.hi:
        return "must be %g to %g%s" % (rule.lo, rule.hi, " " + rule.unit if rule.unit else "")
    return None


def value_problem(text, rule):
    """Why a field's text is not a value the patcher takes (complete, within the field's
    limits), or None. Reads the text as Generate sends it: number fields without the spaces
    around them, label texts without trailing spaces."""
    if rule.kind == "text":
        return pt.label_problem(text.rstrip(), rule.hi)
    if rule.kind == "code":
        return code_problem(text)
    return _num_problem(text.strip(), rule)


def stock_fields(key, labels=None):
    """Every field at the stock value of build `key`, every option off. The label text fields
    show `labels` (the opened file's texts) or else the build's stock texts."""
    s = pt.stock_values(key)
    lab = list(labels) if labels else s["labels"]
    # (M510 has no charge-derate option: its hidden fields keep the M600 defaults)
    t = (s["charge_steps"] or pt.CHG_STOCK_3).replace(":", ",").split(",")
    f = dict(
        unlock=False, code=CODE_DEFAULT, thr_cap="4.0", ulim="99.0", gap="3.0", fb=True, flash=True, spdfix=False,
        derate="stock", t1=t[0], p1=t[1], t2=t[2], p2=t[3], t3=t[4], p3=t[5],
        t4=t[6] if len(t) > 6 else "", p4=t[7] if len(t) > 7 else "",
        lv=False, lv_r=fmt(s["lv_ride"]), lv_s=fmt(s["lv_rest"]), lv_b=fmt(s["lv_back"]),
        son=False, son_v=fmt(s["son"]) if s["son"] is not None else "",
        amps=False, amps_v=fmt(s["current"]), spd=False, spd_v="25.0",
        thr_lvl=False, gain=False, pmax=False, sw=False,
        swl=False, swl_v=fmt(s["start_s"] if s["start_s"] is not None else 0.0), sooner=False,
        pa=False, pa_deg=str(s["pa_deg"]), pa_amps=fmt(s["pa_amps"]),
        thr_min=False, thr_min_v=fmt(s["thr_volts"]), thr_start=False, thr_start_v="0", thr_pedal=False,
        lab_sw=False, lab_sw_v=lab[0], lab_hw=False, lab_hw_v=lab[1], lab_md=False, lab_md_v=lab[2])
    for (_, base, _, _), stock in zip(LEVEL_ROWS, (s["thr_levels"], s["pas_gain"], s["pas_max"], s["start_cap"])):
        vals = stock.split(",")      # a 5-level build's levels 6-9 stay empty (not shown, not used)
        f.update(zip(all_levels(base), vals + [""] * (MAX_LEVELS - len(vals))))
    return f


class App(ttk.Frame):
    screen_h = None                      # the screen's height, when not the real one (tests)

    def __init__(self, root):
        super().__init__(root, padding=10)
        self.root = root
        self.inp = None
        self.key = None
        self.labels = None               # the opened file's label texts
        self._rules = {}                 # build -> field_rules(build)
        self.compact = lambda: self.log.configure(height=3)     # done once if the screen is too low for the
        #                                                       # window (fit_view); the pixel look has its own
        self._fit_job = None
        self._sizes = {}                 # widget -> its size at the last <Configure>
        self._row_min = 0                # the height row 0 is held at (fit_view)
        self._asked = 0, 0               # the width and height asked for last, of a window that shows
        self.v = {}
        for k, val in stock_fields("m600").items():
            self.v[k] = tk.BooleanVar(value=val) if isinstance(val, bool) else tk.StringVar(value=val)
        ttk.Style(root).configure("Bad.TEntry", foreground=RED)     # a used value the patcher refuses
        self._build()
        self._wire()
        self.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self._set_enabled(False)
        for w in (self, self.body, self.summary_lbl):       # the window's size, or what is in it, changed
            w.bind("<Configure>", self._sized, add="+")
        # On the window, so these get its widgets' events too. The Tab key can move to a field that is out of
        # sight. (Not on <FocusIn>: a click would then move what is under the pointer, and be lost.)
        for ev in ("<<NextWindow>>", "<<PrevWindow>>"):
            root.bind(ev, lambda e: root.after_idle(lambda: self.see(root.focus_lastfor())))
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):     # the last two: the wheel on Linux
            root.bind(ev, self._wheel)

    # ---------- a window too small for its content ----------
    def _px(self, n):
        """`n` pixels at 100 % screen scaling, at the scaling in use."""
        return round(n * max(1.0, self.winfo_fpixels("1i") / 96))

    def room(self):
        """The highest the window may get: the screen less the title bar and the taskbar."""
        return (self.screen_h or self.winfo_screenheight()) - self._px(90)

    def _rest(self):
        """The height of all that never scrolls: the change line, the buttons and the log."""
        return self.winfo_reqheight() - max(self.pane.winfo_reqheight(), self._row_min)

    def _over(self, w, h):
        """Whether the body needs the side bar and the bottom bar in a pane of `w` x `h`."""
        body_w, body_h = self.body.winfo_reqwidth(), self.body.winfo_reqheight()
        tall = body_h > h - (body_w > w) * self.xbar.winfo_reqheight()
        return tall, body_w > w - tall * self.bar.winfo_reqwidth()

    def _bars(self, w, h):
        """Lay out a pane of `w` x `h`: the scroll bars it needs, and the body as wide as the rest."""
        tall, wide = self._over(w, h)
        for bar, on in ((self.bar, tall), (self.xbar, wide)):
            bar.grid() if on else bar.grid_remove()
        width = max(self.body.winfo_reqwidth(), w - tall * self.bar.winfo_reqwidth())
        self.view.itemconfigure(self._body_item, width=width)
        self.view.configure(scrollregion=(0, 0, width, self.body.winfo_reqheight()))

    def _sized(self, ev):
        if self._sizes.get(ev.widget) != (ev.width, ev.height):      # scrolling only moves the body
            self._sizes[ev.widget] = ev.width, ev.height
            self._fit_soon()

    def _fit_soon(self):
        if not self._fit_job:
            self._fit_job = self.root.after_idle(self.fit_view)

    def fit_view(self, compact=False):
        """Fit the window to its content, but never make it larger than the screen: what doesn't
        fit of the warning, the file and the tabs scrolls (with scroll bars), and the change line,
        the buttons and the log stay in sight below. A window the rider made higher shows more of
        the tabs first; only the height left over goes to the log. With `compact` (a new window, a
        file opened) a window that doesn't fit is first made lower, for good (self.compact)."""
        root, body = self.root, self.body
        if not self.winfo_exists():
            return
        self._fit_job = self._fit_job or True      # the changes made here don't call it again
        self.update_idletasks()
        most = self.winfo_screenwidth() - self._px(20)           # the window's width, less its frame
        pad = 2 * int(str(self.tk.splitlist(self.cget("padding"))[0]))
        if compact:
            root.minsize(min(860, most), min(560, self.room()))
            self.summary_lbl.configure(wraplength=min(820, most - self._px(60)))
            self.update_idletasks()
            if self.winfo_reqwidth() > most:                    # the buttons alone are too wide
                self.import_btn.configure(text="Import...")
                self.export_btn.configure(text="Export...")
                root.maxsize(most, root.maxsize()[1])
            if self.compact and self._over(most - pad, self.room() - self._rest())[0]:
                self.compact()
                self.compact = None
                self.update_idletasks()
        rest = self._rest()
        most_h = max(self.room() - rest, self._px(60))
        tall, wide = self._over(most - pad, most_h)
        ask = min(most_h, body.winfo_reqheight() + wide * self.xbar.winfo_reqheight())
        if tall:
            self._row_min = 0                       # it no longer all fits: let the window shrink
            self.rowconfigure(0, minsize=0)
        ask_w = min(most - pad, body.winfo_reqwidth() + tall * self.bar.winfo_reqwidth())
        self.pane.configure(width=ask_w, height=ask)
        self.update_idletasks()
        shown = root.winfo_ismapped()
        if shown:                                   # what the window really has: the rider may have sized it
            have_w, have_h = root.winfo_width() - pad, root.winfo_height() - rest
        else:
            have_w, have_h = ask_w, ask
        tall, wide = self._over(have_w, have_h)
        need = body.winfo_reqheight() + wide * self.xbar.winfo_reqheight()
        self._row_min = 0 if tall else need         # all in sight: the log gets the height left over
        self.rowconfigure(0, weight=1 if tall else 0, minsize=self._row_min)
        self.rowconfigure(3, weight=0 if tall else 1)
        self._bars(have_w, have_h if tall else need)
        if shown:
            self._keep_on_screen(ask_w > self._asked[0], rest + ask > self._asked[1])
        self._asked = (ask_w, rest + ask) if shown else (0, 0)
        self._fit_job = None

    def _keep_on_screen(self, wider, higher):
        """Move the window left if it got wider and is past the right edge of the (main) screen, and
        up if it got higher and is past the bottom. A width or height the rider set moves nothing."""
        root, screen_w = self.root, self.winfo_screenwidth()
        self.update_idletasks()
        x, y, w, h = root.winfo_x(), root.winfo_y(), root.winfo_width(), root.winfo_height()
        left, top = x, y
        if wider and w in (root.winfo_reqwidth(), root.maxsize()[0]):
            left = min(x, max(0, screen_w - self._px(20) - w))
        if higher and h == root.winfo_reqheight():
            top = min(y, max(0, self.room() - h))
        if ((left, top) != (x, y) and 0 <= x + w // 2 < screen_w
                and y < (self.screen_h or root.winfo_screenheight())):
            root.geometry("+%d+%d" % (left, top))

    def scroll_by(self, px, across=0):
        """Scroll the part that scrolls `px` pixels down and `across` to the right (back if negative)."""
        view, body = self.view, self.body
        view.yview_moveto((view.canvasy(0) + px) / body.winfo_reqheight())
        view.xview_moveto((view.canvasx(0) + across) / max(body.winfo_reqwidth(), view.winfo_width()))

    def see(self, w):
        """Scroll widget `w` into sight, if it is in the part that scrolls."""
        if not str(w).startswith(str(self.body) + "."):
            return
        self.update_idletasks()

        def move(at, size, room):                   # `at`: from the view's edge
            if at < 0:
                return at - 8
            return min(at, max(0, at + size - room + 8)) if at + size > room else 0
        self.scroll_by(move(w.winfo_rooty() - self.view.winfo_rooty(), w.winfo_height(), self.view.winfo_height()),
                       move(w.winfo_rootx() - self.view.winfo_rootx(), w.winfo_width(), self.view.winfo_width()))

    def _wheel(self, ev):
        w = str(ev.widget)
        if w in (str(self.bar), str(self.xbar)) or w.startswith(str(self.log.master)):
            return                       # these scroll by themselves
        px = -self._px(60) * ({4: 1, 5: -1}.get(ev.num) or ev.delta / 120)
        self.scroll_by(*((0, px) if ev.state & 1 else (px,)))        # with Shift: sideways

    # ---------- layout ----------
    def _entry(self, parent, key, width=6):
        """An entry for field `key`, with the typing filter (see may_type)."""
        vcmd = (self.register(lambda action, text, k=key: self._typing(k, action, text)), "%d", "%P")
        e = ttk.Entry(parent, textvariable=self.v[key], width=width, validate="key", validatecommand=vcmd)
        e.bind("<KeyPress>", lambda ev, k=key: self._over_selection(k, ev.char if ev.char.isprintable() else ""))
        e.bind("<<Paste>>", lambda ev, k=key: self._over_selection(k, self._clipboard()))
        self._inputs.append(e)
        self.entries[key] = e
        return e

    def _check(self, parent, key, text):
        c = ttk.Checkbutton(parent, text=text, variable=self.v[key])
        self._inputs.append(c)
        return c

    def _build(self):
        self._inputs = []
        self.entries = {}                # field -> its entry
        warn = ("Accepts the nineteen official controller images (M600 48/43/36 V, M600 for the new bootloader: "
                "48 V 46.2.yy and 43 V 45.4, M500 48/43/36 V, M500 Rev. B 48 V 71.2 and 36 V 55.2-B, M510 FC 1.0: "
                "48 V 03.2, 03.0 and 03.6, 43 V 02.1.0, 04.3 and 05.0, 36 V 16.1, 19.4 and 01.0) and copies "
                "of them with an edited identification label, and the M560 48 V F801 1.5 and M510 FC 3.0 F803 82.4 "
                "files (only the unlock on those so far). Keep the stock file for backup.")
        # The warning, the file and the tabs are in `body`, which scrolls in `view` when the window is
        # too small for them. The pane around the view and its scroll bars has the size fit_view gives
        # it. The change line, the buttons and the log are below it.
        self.pane = ttk.Frame(self)
        self.pane.grid(row=0, column=0, sticky="nsew")
        self.pane.grid_propagate(False)
        self.pane.rowconfigure(0, weight=1)
        self.pane.columnconfigure(0, weight=1)
        self.view = tk.Canvas(self.pane, bd=0, highlightthickness=0)
        self.view.grid(row=0, column=0, sticky="nsew")
        self.body = ttk.Frame(self.view)
        self.body.columnconfigure(0, weight=1)
        self.bar = ttk.Scrollbar(self.pane, command=self.view.yview)
        self.bar.grid(row=0, column=1, sticky="ns")
        self.xbar = ttk.Scrollbar(self.pane, command=self.view.xview, orient="horizontal")
        self.xbar.grid(row=1, column=0, sticky="ew")
        self.view.configure(yscrollcommand=self.bar.set, xscrollcommand=self.xbar.set)
        # Hidden until the window shows: a canvas maps its window item even in a hidden window, and all
        # in it would be drawn again and again while the window is built (a second on Windows).
        self._body_item = self.view.create_window(0, 0, window=self.body, anchor="nw", state="hidden")
        self.view.bind("<Map>", lambda e: self.view.itemconfigure(self._body_item, state="normal"))

        ttk.Label(self.body, text=warn, foreground=RED, wraplength=820).grid(
            row=0, column=0, sticky="w", pady=(0, 8))

        top = ttk.Frame(self.body)
        top.grid(row=1, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self.open_btn = ttk.Button(top, text="Open firmware...", command=self.open_file)
        self.open_btn.grid(row=0, column=0, padx=(0, 8))
        self.path_lbl = ttk.Label(top, text="No file opened", foreground=GREY, wraplength=660)
        self.path_lbl.grid(row=0, column=1, sticky="w")
        self.status_lbl = ttk.Label(top, text="", wraplength=820)
        self.status_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.label_lbl = ttk.Label(top, text="", foreground=GREY, wraplength=820)
        self.label_lbl.grid(row=2, column=0, columnspan=2, sticky="w")

        # Options: one tab per group (keeps the window short enough for a laptop screen)
        self.nb = ttk.Notebook(self.body)
        self.nb.grid(row=2, column=0, sticky="nsew", pady=(8, 4))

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
        ttk.Label(u, text="km/h (1.0-4.0)").grid(row=3, column=2, sticky="w")
        ttk.Label(u, text="Unlocked speed limit").grid(row=4, column=0, sticky="w")
        self._entry(u, "ulim").grid(row=4, column=1, sticky="w")
        ttk.Label(u, text="km/h (above the locked speed, up to 300)").grid(row=4, column=2, sticky="w")
        ttk.Label(u, text="Max pause between presses").grid(row=5, column=0, sticky="w")
        self._entry(u, "gap").grid(row=5, column=1, sticky="w")
        ttk.Label(u, text="s (0.5-25.5)").grid(row=5, column=2, sticky="w")
        fb_check = self._check(u, "fb", "Show the active limit on the display (in its settings: Information > Speed Limit)")
        fb_check.grid(row=6, column=0, columnspan=3, sticky="w")
        flash_check = self._check(u, "flash", "Limit blink on change: after each lock or unlock the speed readout shows "
                                              "the new limit for about 1.5 s")
        flash_check.grid(row=7, column=0, columnspan=3, sticky="w")
        spdfix_check = self.spdfix_check = self._check(
            u, "spdfix", "Fix the level speed % (M510): a level set below 100 % in BESST keeps helping, "
                         "up to that % of the speed limit. Always on with the unlock.")
        spdfix_check.grid(row=8, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.size_lbl = ttk.Label(u, text="", foreground=AMBER, wraplength=760)
        self.size_lbl.grid(row=9, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.nf_lbl = ttk.Label(u, text="On this motor only the unlock is available so far (M560 and M510 FC 3.0 "
                                        "support is still being built).", foreground=GREY, wraplength=760)
        self.nf_lbl.grid(row=10, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.nf_lbl.grid_remove()

        # Battery
        b = ttk.Frame(self.nb, padding=10)
        self.nb.add(b, text=self.TABS[1])
        derate_head = self.derate_head = ttk.Label(b, text="Charge derate (battery without Bafang data):")
        derate_head.grid(row=0, column=0, columnspan=6, sticky="w")
        self.derate_btns = []
        rb = ttk.Radiobutton(b, text="Custom steps (charge % -> power %; charge 99 to 1, falling; power 0-100):",
                             value="steps", variable=self.v["derate"])
        rb.grid(row=1, column=0, columnspan=6, sticky="w")
        self.derate_btns.append(rb)
        steps = ttk.Frame(b)
        steps.grid(row=2, column=0, columnspan=6, sticky="w", padx=(22, 0))
        self.step_entries = []
        step4 = []                       # the fourth step's widgets (M600 46.2.yy only)
        for i, (t, p) in enumerate((("t1", "p1"), ("t2", "p2"), ("t3", "p3"), ("t4", "p4"))):
            lbl = ttk.Label(steps, text="at" if i == 0 else ", at")
            lbl.grid(row=0, column=4 * i)
            e = self._entry(steps, t, 3)
            e.grid(row=0, column=4 * i + 1)
            self.step_entries.append(e)
            lbl2 = ttk.Label(steps, text="% ->")
            lbl2.grid(row=0, column=4 * i + 2)
            pf = ttk.Frame(steps)
            pf.grid(row=0, column=4 * i + 3)
            e2 = self._entry(pf, p, 3)
            e2.pack(side="left")
            self.step_entries.append(e2)
            ttk.Label(pf, text="%").pack(side="left")
            if i == 3:
                step4, step4_inputs = [lbl, e, lbl2, pf], [e, e2]
        self.derate_rb = {}
        for r, (val, text) in enumerate((("stock", "Stock (at 30% -> 74%, 20% -> 37%, 10% -> 30%)"),
                                         ("warm", "Warm rows (as if the battery were 10 C or warmer)"),
                                         ("off", "Off (no charge derate; low-voltage cut still protects)"))):
            rb = ttk.Radiobutton(b, text=text, value=val, variable=self.v["derate"])
            rb.grid(row=3 + r, column=0, columnspan=6, sticky="w")
            self.derate_btns.append(rb)
            self.derate_rb[val] = rb
        derate_sep = ttk.Separator(b)
        derate_sep.grid(row=7, column=0, columnspan=6, sticky="ew", pady=6)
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
        son_check = self._check(sof, "son", "Switch-on: no assist below")
        son_check.pack(side="left")
        son_entry = self._entry(sof, "son_v", 4)
        son_entry.pack(side="left")
        ttk.Label(sof, text="V").pack(side="left")
        self.son_hint = ttk.Label(b, text="", foreground=GREY, wraplength=740)
        self.son_hint.grid(row=12, column=0, columnspan=6, sticky="w", padx=(22, 0))

        # Power and assist. Columns: 0 the ticks; 1-9 one field per level (a single value spans
        # them; 6-9 only on a 9-level build); 10 takes the spare width, so wide notes below don't
        # spread the fields.
        a = ttk.Frame(self.nb, padding=10)
        self.nb.add(a, text=self.TABS[2])
        a.columnconfigure(10, weight=1)
        ttk.Label(a, text="Leave these off unless you know you need them.", foreground=GREY).grid(
            row=0, column=0, columnspan=11, sticky="w", pady=(0, 4))
        self.row_lbl, self.row_entry, self.level_entries = {}, {}, {}

        def single(flag, val, r):            # a one-value row: its field spans the level columns
            self.row_lbl[flag] = self._check(a, flag, "")
            self.row_lbl[flag].grid(row=r, column=0, sticky="w")
            self.row_entry[flag] = self._entry(a, val, 8)
            self.row_entry[flag].grid(row=r, column=1, columnspan=9, sticky="w", padx=(6, 2))

        # Rows are made top to bottom, because the Tab key follows the order widgets are made in
        single("amps", "amps_v", 1)
        single("spd", "spd_v", 2)
        level_heads = []
        for i in range(1, MAX_LEVELS + 1):   # level numbers over the per-level fields
            level_heads.append(ttk.Label(a, text="L%d" % i, foreground=GREY))
            level_heads[-1].grid(row=3, column=i, padx=(6 if i == 1 else 2, 2))
        for r, (flag, base, _, _) in enumerate(LEVEL_ROWS, 4):
            self.row_lbl[flag] = self._check(a, flag, "")
            self.row_lbl[flag].grid(row=r, column=0, sticky="w")
            self.level_entries[flag] = [self._entry(a, k, 4) for k in all_levels(base)]
            for i, e in enumerate(self.level_entries[flag], 1):
                e.grid(row=r, column=i, padx=(6 if i == 1 else 2, 2))
        # 9-level builds (M500 Rev. B): which levels a 5- or 3-level display uses
        self.lv9_hint = ttk.Label(a, foreground=GREY, wraplength=760, text=(
            "This motor has 9 assist levels. A 5-level display uses levels 2, 4, 6, 8 and 9; a 3-level "
            "display uses 3, 5 and 9."))
        self.lv9_hint.grid(row=8, column=0, columnspan=11, sticky="w", padx=(22, 0))
        single("swl", "swl_v", 9)
        self.row_lbl["amps"].configure(text="Battery current limit (A)")
        self.row_lbl["spd"].configure(text="Fixed speed limit (km/h, 0.1-300; not with unlock)")
        self.row_lbl["thr_lvl"].configure(text="Throttle cap per level (%, 0-100, stock 40,55,70,85,100)")
        self.row_lbl["gain"].configure(text="Pedal-assist gain per level (1-60, stock 7,9,11,13,15)")
        self.row_lbl["pmax"].configure(text="Pedal-assist max per level (%, 0-100, stock 35,55,76,88,100)")
        self.row_lbl["sw"].configure(text="Start-window cap per level (%, 0-100, stock 100,100,100,100,100)")
        self.sw_hint = ttk.Label(a, text="", foreground=GREY, wraplength=760)
        self.sw_hint.grid(row=10, column=0, columnspan=11, sticky="w", padx=(22, 0))
        sooner_check = self._check(a, "sooner", "Stop assist sooner when you stop pushing the pedals")
        sooner_check.grid(row=11, column=0, columnspan=11, sticky="w", pady=(4, 0))
        self.sooner_hint = ttk.Label(a, text="", foreground=GREY, wraplength=760)
        self.sooner_hint.grid(row=12, column=0, columnspan=11, sticky="w", padx=(22, 0))

        # Phase advance: risky, drawn in red with its own warning and a confirm on Generate
        pr = 13
        pa_sep = ttk.Separator(a)
        pa_sep.grid(row=pr, column=0, columnspan=11, sticky="ew", pady=6)
        paf = ttk.Frame(a)                   # one line across all columns: tick, then the values
        paf.grid(row=pr + 1, column=0, columnspan=11, sticky="w")
        self.pa_check = tk.Checkbutton(paf, text="RISKY CHANGE - motor phase advance", variable=self.v["pa"],
                                       fg=RED, activeforeground=RED)
        self._inputs.append(self.pa_check)
        self.pa_check.pack(side="left", padx=(0, 12))
        ttk.Label(paf, text="max").pack(side="left")
        self.pa_entries = [self._entry(paf, "pa_deg", 4)]
        self.pa_entries[0].pack(side="left")
        ttk.Label(paf, text="deg (0-25) at").pack(side="left")
        self.pa_entries.append(self._entry(paf, "pa_amps", 5))
        self.pa_entries[1].pack(side="left")
        self.pa_amps_hint = ttk.Label(paf, text="A")
        self.pa_amps_hint.pack(side="left")
        self.pa_warn = tk.Label(a, fg=RED, justify="left", wraplength=780, text=self.PA_RISK)
        self.pa_warn.grid(row=pr + 2, column=0, columnspan=11, sticky="w")

        # Throttle: on every M500, M600 and M510 build
        t = ttk.Frame(self.nb, padding=10)
        self.nb.add(t, text=self.TABS[3])
        t.columnconfigure(2, weight=1)

        def hint(r, text):
            ttk.Label(t, text=text, foreground=GREY, wraplength=760).grid(
                row=r, column=0, columnspan=3, sticky="w", padx=(22, 0), pady=(0, 8))

        for r, (flag, val) in ((0, ("thr_min", "thr_min_v")), (2, ("thr_start", "thr_start_v"))):
            self.row_lbl[flag] = self._check(t, flag, "")
            self.row_lbl[flag].grid(row=r, column=0, sticky="w")
            self.row_entry[flag] = self._entry(t, val, 8)
            self.row_entry[flag].grid(row=r, column=1, sticky="w", padx=6)
        self.row_lbl["thr_min"].configure(text="Throttle threshold (V, %g-%.1f)" % (pt.LEVER_V_MIN, pt.LEVER_V_MAX))
        hint(1, "The voltage from the lever where the throttle starts. 0 = automatic: leave the lever alone for two seconds "
                "after switching on, then it starts just above what the released lever gives (a very light press slowly "
                "fades out). Any other value is fixed: at least 0.1 V above what the released lever gives (most give 0.8 "
                "to 0.9 V; with less, use a fixed one). If it is lower, the bike shows error 05 and gives no help at all "
                "until you flash another file, or the motor may push, or pedal assist may stop, without you touching it.")
        self.row_lbl["thr_start"].configure(text="Throttle start strength (%%, 0-%g, stock 0)" % pt.LEVER_START_MAX)
        hint(3, "How much the throttle gives right after the threshold. While you ride, a higher value makes the "
                "throttle pull earlier. It also makes the bike jump more from a standstill, so go up in small steps. "
                "It hardly changes how far you press before a standing wheel starts to turn.")
        self._check(t, "thr_pedal", "Keep pedal assist on while you use the throttle").grid(
            row=4, column=0, columnspan=3, sticky="w")
        hint(5, "In the original firmware the lever switches pedal assist off as soon as it passes the threshold, so "
                "a light press can leave you with less help. With this on, the motor gives the stronger of the two. "
                "On the M500 and M600 the display's boost then also works while you pedal with the throttle pressed; "
                "on the M510 the throttle still switches boost off (except while locked).")
        self.thr_size_lbl = ttk.Label(t, text="", foreground=AMBER, wraplength=760)
        self.thr_size_lbl.grid(row=6, column=0, columnspan=3, sticky="w")

        # What each build-dependent option shows; a build without the option shows none of it
        # (owner, 2026-12-18: options a build lacks are not shown at all, not greyed out)
        # The warm-rows choice and the fourth step have their own rules ("warm", "step4"); a build
        # without the charge derate hides them with the rest of it.
        derate_rbs = [rb for rb in self.derate_btns if rb is not self.derate_rb["warm"]]
        self.option_widgets = {
            "derate": [derate_head] + derate_rbs + [steps, derate_sep],
            "warm": [self.derate_rb["warm"]],
            "step4": step4,
            "son": [sof, self.son_hint],
            "sw": [self.row_lbl["sw"]] + self.level_entries["sw"][:5] + [self.sw_hint],
            "swl": [self.row_lbl["swl"], self.row_entry["swl"]],
            "pa": [pa_sep, paf, self.pa_warn],
            "spdfix": [spdfix_check],
            "fb": [fb_check],
            "flash": [flash_check],
            "amps": [self.row_lbl["amps"], self.row_entry["amps"]],
            "spd": [self.row_lbl["spd"], self.row_entry["spd"]],
            "levels": level_heads[:5],
            "levels9": level_heads[5:] + [self.lv9_hint],
            "sooner": [sooner_check, self.sooner_hint],
        }
        for flag in ("thr_lvl", "gain", "pmax"):
            self.option_widgets[flag] = [self.row_lbl[flag]] + self.level_entries[flag][:5]
        for flag in LEVEL_BASE:              # levels 6-9: only on a 9-level build
            self.option_widgets[flag + "9"] = self.level_entries[flag][5:]
        self.option_inputs = {
            "derate": derate_rbs + [e for e in self.step_entries if e not in step4_inputs],
            "warm": [self.derate_rb["warm"]],
            "step4": step4_inputs,
            "son": [son_check, son_entry],
            "sw": [self.row_lbl["sw"]] + self.level_entries["sw"][:5],
            "swl": [self.row_lbl["swl"], self.row_entry["swl"]],
            "pa": [self.pa_check] + self.pa_entries,
            "spdfix": [spdfix_check],
            "fb": [fb_check],
            "flash": [flash_check],
            "amps": [self.row_lbl["amps"], self.row_entry["amps"]],
            "spd": [self.row_lbl["spd"], self.row_entry["spd"]],
            "levels": [],
            "levels9": [],
            "sooner": [sooner_check],
        }
        for flag in ("thr_lvl", "gain", "pmax"):
            self.option_inputs[flag] = [self.row_lbl[flag]] + self.level_entries[flag][:5]
        for flag in LEVEL_BASE:
            self.option_inputs[flag + "9"] = self.level_entries[flag][5:]

        # Label texts (what BESST shows)
        lt = ttk.Frame(self.nb, padding=10)
        self.nb.add(lt, text=self.TABS[4])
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
        self.summary_lbl.grid(row=1, column=0, sticky="w")

        # Buttons
        bt = ttk.Frame(self)
        bt.grid(row=2, column=0, sticky="ew", pady=8)
        self.stock_btn = ttk.Button(bt, text="All stock (no changes)", command=self.set_stock)
        self.stock_btn.pack(side="left")
        self.import_btn = ttk.Button(bt, text="Import settings...", command=self.import_settings)
        self.import_btn.pack(side="left", padx=(6, 0))
        self.export_btn = ttk.Button(bt, text="Export settings...", command=self.export_settings)
        self.export_btn.pack(side="left", padx=(6, 0))
        self.help_btn = ttk.Button(bt, text="Help", command=self.show_help)
        self.help_btn.pack(side="left", padx=6)
        self.gen_btn = ttk.Button(bt, text="Generate...", command=self.generate, state="disabled")
        self.gen_btn.pack(side="right")

        # Log
        lf = ttk.LabelFrame(self, text="Log", padding=4)
        lf.grid(row=3, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.log = tk.Text(lf, height=7, width=90, wrap="word", state="disabled", font=("Consolas", 9))
        sb = ttk.Scrollbar(lf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.log.tag_configure("err", foreground=RED)
        self.log.tag_configure("ok", foreground=GREEN)

    TABS = ("Key-code unlock", "Battery", "Power and assist", "Throttle", "Labels")
    # option -> (words for the summary, tab index)
    OPT_INFO = {"--unlock": ("key-code unlock", 0), "--unlock-speed-flash": ("limit blink", 0),
                "--level-speed-fix": ("level speed % fix", 0),
                "--charge-steps": ("charge derate steps", 1),
                "--battery-derate": ("charge derate", 1), "--low-voltage-cut": ("low-voltage cut", 1),
                "--switch-on-empty": ("switch-on threshold", 1), "--current-amps": ("current limit", 2),
                "--speed-cap-kmh": ("fixed speed limit", 2), "--throttle-level-pct": ("throttle levels", 2),
                "--pas-level-gain": ("pedal-assist gain", 2), "--pas-level-max-pct": ("pedal-assist max", 2),
                "--start-window-max-pct": ("start-window cap", 2), "--start-window-s": ("start-window length", 2),
                "--stop-assist-sooner": ("stop assist sooner", 2),
                "--phase-advance-deg": ("PHASE ADVANCE (risky)", 2),
                "--throttle-threshold-v": ("throttle threshold", 3),
                "--throttle-start-pct": ("throttle start strength", 3),
                "--throttle-with-pedal": ("pedal assist with the throttle", 3),
                "--label-sw": ("software version text", 4), "--label-hw": ("hardware version text", 4),
                "--label-model": ("model text", 4)}
    LABEL_NOTE = ("The firmware always sends each text at its stock length, so a field takes up to that many "
                  "plain ASCII characters and shorter text is padded with spaces. Off keeps the opened file's "
                  "text. The serial number and customer number are not in the firmware file. BESST may look "
                  "at the hardware version and model when it offers updates.")

    PA_RISK = ("Risky: too much advance makes the motor hotter and weaker past its best point, can push "
               "voltage up at high revs, and can run rough. Leave off unless you know you need it.")

    def _wire(self):
        self.v["code"].trace_add("write", lambda *a: self.update_hint())
        self.v["unlock"].trace_add("write", lambda *a: self.update_size_note())
        self.v["flash"].trace_add("write", lambda *a: self.update_size_note())     # the blink adds bytes
        self.v["fb"].trace_add("write", lambda *a: self.update_size_note())        # so does feedback (new family)
        self.v["unlock"].trace_add("write", lambda *a: self.update_spdfix())
        self.v["sw"].trace_add("write", lambda *a: self.sw_ticked())
        for k in all_levels("sw_v") + ["thr_min", "thr_min_v", "thr_start", "thr_start_v", "thr_pedal"]:   # these add bytes
            self.v[k].trace_add("write", lambda *a: self.update_size_note())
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
        for w in self._inputs + self.derate_btns + [self.stock_btn, self.import_btn, self.export_btn]:
            w.configure(state=st)
        # Without a file every option shows (all disabled, five levels); with one, only what its
        # build has. A hidden option's inputs are disabled too.
        for opt, widgets in self.option_widgets.items():
            shown = option_available(self.key, opt) if on else not opt.endswith("9")
            for w in widgets:
                w.grid() if shown else w.grid_remove()
            if not shown:
                for w in self.option_inputs[opt]:
                    w.configure(state="disabled")
        # M510: the battery tab holds nothing it takes, so it is not shown (power keeps one row);
        # new family: only the first tab, with a note that nothing can change yet
        m = pt.MODELS[self.key] if on else None
        hide = set(NF_HIDDEN_TABS if m["NF"] else M510_HIDDEN_TABS) if m and m["ONLY"] is not None else set()
        if hide and self.nb.index("current") in hide:
            self.nb.select(0)
        for i in sorted(set(M510_HIDDEN_TABS) | set(NF_HIDDEN_TABS)):
            self.nb.tab(i, state="hidden" if i in hide else "normal")
        self.nf_lbl.grid() if m and m["NF"] else self.nf_lbl.grid_remove()
        self.update_spdfix()
        self.update_summary()

    def update_spdfix(self):
        """The unlock always carries the M510 level speed % fix (options() adds it). With the unlock
        ticked the tick box shows ticked and can't be changed; the rider's own choice (v["spdfix"])
        is left as it was, so unticking the unlock gives it back."""
        if not hasattr(self, "_spdfix_on"):
            self._spdfix_on = tk.BooleanVar(self, value=True)
        if not self.key or not option_available(self.key, "spdfix"):
            self.spdfix_check.configure(variable=self.v["spdfix"])    # state: as _set_enabled left it
            return
        on = bool(self.v["unlock"].get())
        self.spdfix_check.configure(variable=self._spdfix_on if on else self.v["spdfix"],
                                    state="disabled" if on else "normal")

    # ---------- field checks ----------
    def rules(self):
        """field_rules of the opened build."""
        if self.key not in self._rules:
            self._rules[self.key] = field_rules(self.key)
        return self._rules[self.key]

    def _typing(self, key, action, text):
        """Tk key validation of field `key`: `text` is the field as the key or paste would leave
        it. Deleting (action 0) is always allowed, so no field can trap the rider."""
        if action != "1" or not self.key:
            return True
        try:
            return may_type(text, self.rules()[key])
        except Exception:           # a filter bug must never block typing; Generate still checks
            return True

    def _over_selection(self, key, s):
        """A key or paste `s` over selected text: Tk deletes the selection and then inserts,
        checking each step on its own, so a refused key would still wipe the selection. Check
        the whole change first; "break" stops it and keeps the text."""
        e = self.entries[key]
        if not s or not self.key or not e.selection_present():
            return None
        text, a, b = e.get(), e.index("sel.first"), e.index("sel.last")
        try:
            return None if may_type(text[:a] + s + text[b:], self.rules()[key]) else "break"
        except Exception:
            return None

    def _clipboard(self):
        try:
            return self.clipboard_get()
        except tk.TclError:
            return ""

    def used_fields(self):
        """The fields that the ticked options send to the patcher (as options() reads them)."""
        m = pt.MODELS[self.key]
        on = lambda k: self.v[k].get()
        f = []
        if on("unlock"):
            f += ["code", "thr_cap", "ulim", "gap"]
        if m["DERATE_OK"] and on("derate") == "steps":
            f += ["t1", "p1", "t2", "p2", "t3", "p3"] + (["t4", "p4"] if m.get("CHG_N") == 4 else [])
        have = lambda opt: option_available(self.key, opt)
        if have("lv") and on("lv"):
            f += ["lv_r", "lv_s", "lv_b"]
        if m["SON"] and on("son"):
            f.append("son_v")
        f += [flag + "_v" for flag in ("amps", "spd") if have(flag) and on(flag)]
        for flag, base, _, _ in LEVEL_ROWS:
            if have(flag) and on(flag) and (flag != "sw" or m["START_CAP"] is not None):
                f += levels(base, self.key)
        if m["START_WIN"] is not None and on("swl"):
            f.append("swl_v")
        if m["PA_OK"] and on("pa"):
            f += ["pa_deg", "pa_amps"]
        f += [flag + "_v" for flag in ("thr_min", "thr_start") if have(flag) and on(flag)]
        return f + [val for flag, val, _ in LABEL_ROWS if on(flag)]

    def problems(self):
        """(field, why) for every value Generate would send that the patcher refuses: each used
        field against its limits, then the rules between fields. Empty when all is fine."""
        rules, used = self.rules(), self.used_fields()
        out = [(k, value_problem(self.v[k].get(), rules[k])) for k in used]
        out = [(k, why) for k, why in out if why]
        bad = {k for k, _ in out}
        fine = lambda *ks: all(k in used and k not in bad for k in ks)
        num = lambda k: float(self.v[k].get().strip().replace(",", "."))
        if fine("thr_cap", "ulim") and not round(num("thr_cap") * 10) < round(num("ulim") * 10):
            out.append(("ulim", "must be above the locked throttle speed"))
        ts = [k for k in ("t1", "t2", "t3", "t4") if k in used]
        if ts and fine(*ts):
            low = next((b for a, b in zip(ts, ts[1:]) if num(a) <= num(b)), None)
            if low:
                out.append((low, "charge points must fall: " + " > ".join("step %s" % k[1] for k in ts)))
        if fine("lv_r", "lv_s") and not num("lv_r") <= num("lv_s"):
            out.append(("lv_s", "must be at least the riding cut"))
        if fine("lv_s", "lv_b") and not num("lv_s") + 1.0 <= num("lv_b"):
            out.append(("lv_b", "must be at least 1 V above the at-rest cut"))
        if fine("swl_v") and "sw_v1" in used and round(num("swl_v") * 10) == 0:
            out.append(("swl_v", "0 removes the start window, so the start-window cap would do nothing: untick one"))
        if self.v["unlock"].get() and self.v["spd"].get() and option_available(self.key, "spd"):
            out.append(("spd_v", "not with the key-code unlock (both set the speed limit): untick one"))
        return out

    def show_problems(self, bad):
        """Tell why Generate stopped: the log and a message box list every refused value, and
        the first one's tab and field are brought up."""
        lines = ["%s: %s" % (FIELD_INFO[k][0], why) for k, why in bad]
        self.write("")
        self.write("Nothing was written. Fix these values first:", "err")
        for line in lines:
            self.write("  " + line, "err")
        k = bad[0][0]
        self.nb.select(FIELD_INFO[k][1])
        messagebox.showerror(APP_TITLE, "Nothing was written. Fix these values first:\n\n" + "\n".join(lines))
        self.entries[k].focus_set()
        self.see(self.entries[k])

    def changes(self):
        """(words, tab index) of each change Generate would write, in option order."""
        opts = [o.split("=", 1)[0] for o in self.options()] if self.key else []
        return [self.OPT_INFO[o] for o in opts if o in self.OPT_INFO]

    def update_summary(self):
        """Show which changes Generate will write, mark the tabs that hold them, and turn the
        used values that the patcher would refuse red."""
        hit = self.changes()
        tabs = {t for _, t in hit}
        for i, name in enumerate(self.TABS):
            self.nb.tab(i, text=name + (" *" if i in tabs else ""))
        bad = self.problems() if self.key else []
        if not self.key:
            text, col = "", GREY
        elif hit:
            text, col = "Changes to write: " + ", ".join(w for w, _ in hit) + ".", AMBER
        else:
            text, col = "No changes selected: Generate writes an exact copy of the input.", GREY
        if bad:                         # an empty field has no text to turn red: name it too
            empty = any(not self.v[k].get().strip() for k, _ in bad)
            text, col = text + (" Fix the values in red (and the empty fields) before Generate." if empty
                                else " Fix the values in red before Generate."), RED
        self.summary_lbl.configure(text=text, foreground=col)
        red = {k for k, _ in bad}
        for k, e in self.entries.items():
            style = "Bad.TEntry" if k in red else "TEntry"
            if str(e.cget("style")) != style:
                e.configure(style=style)

    def update_hint(self):
        bad = code_problem(self.v["code"].get())
        if bad:
            self.code_hint.configure(text=bad[0].upper() + bad[1:], foreground=RED)
            return
        code = code_ud(self.v["code"].get())
        lv, lo, hi = 0, 0, 0
        for c in code:
            lv += 1 if c == "u" else -1
            lo, hi = min(lo, lv), max(hi, lv)
        starts = [s for s in range(6) if s + lo >= 0 and s + hi <= 5]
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
        Lower values give gentler starts. Not on M500 Rev. B: its start window already keeps
        each level's max, so the max row would change nothing there."""
        if self.v["sw"].get() and self.key and not pt.MODELS[self.key]["START_LEVEL_CAPS"]:
            sw, pmax = levels("sw_v", self.key), levels("pmax_v", self.key)
            try:
                stock = all(float(self.v[k].get().replace(",", ".")) == 100 for k in sw)
            except ValueError:
                stock = False
            if stock:
                for k, src in zip(sw, pmax):
                    self.v[k].set(self.v[src].get())
        self.update_size_note()

    def added_blocks(self, opts):
        """What the options add to the file, as pt.output_size takes it."""
        def arg(opt):
            return opts[opts.index(opt) + 1] if opt in opts else None
        cap = arg("--start-window-max-pct")
        try:
            cap = cap is not None and pt.start_cap_table([float(x) for x in cap.split(",")]) is not None
        except (ValueError, OverflowError):            # not a number, or inf: the patcher refuses it
            cap = True                                 # (100 % everywhere writes nothing)
        try:
            start = float(arg("--throttle-start-pct") or 0) != 0    # 0 is stock and writes nothing
        except ValueError:
            start = True
        try:
            auto = float(arg("--throttle-threshold-v") or 1) == 0   # 0 = automatic, the only one that adds bytes
        except ValueError:
            auto = False
        return dict(unlock="--unlock" in opts, start_cap=cap, flash="--unlock-speed-flash" in opts,
                    display="--no-unlock-display" not in opts, thr_start=start,
                    thr_pedal="--throttle-with-pedal" in opts, thr_auto=auto)

    def out_size(self, opts=None):
        """Size of the file Generate would write, from the options (or the fields)."""
        return pt.output_size(self.key, **self.added_blocks(self.options() if opts is None else opts))

    def update_size_note(self):
        """The note on a file past the largest official one: on the first tab with the unlock ticked,
        on the throttle tab with a throttle option that adds bytes."""
        text, add = "", {}
        if self.key:
            m, add = pt.MODELS[self.key], self.added_blocks(self.options())
            size = pt.output_size(self.key, **add)
            if size > m["SIZE_REF"]:
                # the new family keeps display feedback in a block of its own (the old family in the unlock)
                parts = [words for words, on in (
                    ("the unlock", add["unlock"]),
                    ("display feedback", add["unlock"] and add["display"] and m["NF"]),
                    ("the limit blink", add["unlock"] and add["flash"]),
                    ("the throttle settings", add["thr_start"] or add["thr_pedal"] or add["thr_auto"]),
                    ("the start-window cap", add["start_cap"])) if on]
                text = ("With %s this file is %d bytes, %d more than %s "
                        "(%d); the bootloader might refuse a file this big."
                        % (", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0],
                           size, size - m["SIZE_REF"], m["SIZE_WHAT"], m["SIZE_REF"]))
        self.size_lbl.configure(text=text if add.get("unlock") else "")
        self.thr_size_lbl.configure(text=text if add.get("thr_start") or add.get("thr_pedal") or add.get("thr_auto") else "")

    def apply_fields(self, values, exact=False):
        """Set fields; a per-level row may be given as one text (see split_levels). The values go in
        before the ticks, as a rider types them, so what a tick does with them (ticking the
        start-window cap copies the max row) sees the new values whatever order `values` has.
        With `exact` (a settings file) the ticks go in first, so every field ends at exactly the
        value given."""
        values = split_levels(values)
        ticks = [k for k in values if isinstance(self.v[k], tk.BooleanVar)]
        rest = [k for k in values if k not in ticks]
        for k in (ticks + rest) if exact else (rest + ticks):
            self.v[k].set(values[k])
        self.update_size_note()

    def level_text(self, base):
        """A per-level row as the patcher takes it: the build's levels with commas between, each
        with a decimal comma sent as a dot."""
        return ",".join(self.v[k].get().strip().replace(",", ".") for k in levels(base, self.key))

    def set_stock(self):
        if self.key:
            self.apply_fields(stock_fields(self.key, self.labels))

    def refresh_texts(self):
        s = pt.stock_values(self.key)
        self.refresh_sooner_hint(s)
        if s["throttle"]:
            self.row_lbl["thr_min"].configure(text="Throttle threshold (V, %g-%.1f, stock %.1f)"
                                                   % (s["thr_volt_limits"] + (s["thr_volts"],)))
        if s["only"] is not None:        # M510: only the texts above and the label rows are shown of these
            self.refresh_label_texts(s)
            return
        self.row_lbl["amps"].configure(text="Battery current limit (A, 5-%g, stock %.1f)" % (s["current_max"], s["current"]))
        rl, rh, sh, bh, snl, snh = s["lv_limits"]
        rec_note = (" This build has two slightly different voltage records; your values go into both."
                    if s["lv_records_differ"] else "")
        if s["son"] is not None:
            moves = "The charge estimate's 0% and the switch-on check move with the riding cut."
        else:
            moves = "The charge estimate's 0% moves with the riding cut."
        if s["estimate_v"] > s["lv_ride"] + 0.05:
            moves += (" On this file the estimate already shows 0%% at %.1f V, so with a battery that sends "
                      "no charge data the motor stops helping near %.1f V. Ticking this moves that point down "
                      "to the riding cut." % (s["estimate_v"], s["estimate_v"]))
        self.lv_hint.configure(
            text="Stock %.1f / %.1f / %.1f V. Allowed: riding %g-%g, rest up to %g, back on from rest + 1 to %g V. "
                 "%s%s" % (s["lv_ride"], s["lv_rest"], s["lv_back"], rl, rh, sh, bh, moves, rec_note))
        if s["son"] is not None:
            self.son_hint.configure(text="Stock %.1f V, allowed %g-%g V." % (s["son"], snl, snh))
        steps = s["charge_steps"].split(",")
        self.derate_rb["stock"].configure(text="Stock (%s)" % ", ".join(
            "at %s%% -> %s%%" % tuple(st.split(":")) for st in steps))
        self.derate_head.configure(
            text="Charge derate (every battery; the charge comes from the battery, or from the voltage when it "
                 "sends none):" if s["derate_every"] else "Charge derate (battery without Bafang data):")
        self.row_lbl["thr_lvl"].configure(text="Throttle cap per level (%%, 0-100, stock %s)" % s["thr_levels"])
        self.row_lbl["gain"].configure(text="Pedal-assist gain per level (1-60, stock %s)" % s["pas_gain"])
        self.row_lbl["pmax"].configure(text="Pedal-assist max per level (%%, 0-100, stock %s)" % s["pas_max"])
        self.row_lbl["sw"].configure(text="Start-window cap per level (%%, 0-100, stock %s)" % s["start_cap"])
        self.row_lbl["swl"].configure(text="Start-window length (s, 0-5, stock %.1f; 0 = no window)"
                                            % (s["start_s"] or 0))
        if s["start_level_caps"]:
            self.sw_hint.configure(
                text="Start window: the first seconds after you start or resume pedalling. On this motor each "
                     "level keeps its max there too. The cap can hold a level lower for those seconds (lower is "
                     "gentler). Length 0 goes straight to normal riding.")
        else:
            self.sw_hint.configure(
                text="Start window: the first seconds after you start or resume pedalling. Stock ignores the level "
                     "max there, so a hard push on L1 or L2 gets more than its max. The cap holds each level to the "
                     "% you set (ticking it copies the max row; lower is gentler). Length 0 goes straight to normal "
                     "riding, as on M500 48 V.")
        self.refresh_label_texts(s)
        self.pa_amps_hint.configure(text="A (1-60; stock 15 deg at %.1f A)" % s["pa_amps"] if s["pa"] else "A")

    def refresh_sooner_hint(self, s):
        """The stop-assist-sooner hint names the opened build's stock run-on."""
        turns = ("%.2f" % s["runon_turns"]).rstrip("0").rstrip(".")
        self.sooner_hint.configure(
            text="When you ease off but keep turning the cranks, the assist fades out in 0.5 s and stops after "
                 "half a crank turn (stock on this motor: %.1f s and up to %s crank turn%s%s). It always stops "
                 "at once when the cranks stop." % (s["runon_s"], turns, "" if turns == "1" else "s",
                                                     "; it also keeps a little assist going while the cranks "
                                                     "turn, and this removes that" if s["runon_floor"] else ""))

    def refresh_label_texts(self, s):
        for (flag, _, _), what, text in zip(LABEL_ROWS, ("Software version", "Hardware version", "Model"),
                                            s["labels"]):
            self.row_lbl[flag].configure(text="%s (stock %s)" % (what, text))
        self.update_label_hints()

    def show_help(self):
        w = tk.Toplevel(self.root)
        w.title("Help - version %s" % APP_VERSION)
        t = tk.Text(w, width=90, wrap="none", font=("Consolas", 9))
        t.configure(height=min(40, self.room() // tkfont.Font(w, font=t.cget("font")).metrics("linespace")))
        sb = ttk.Scrollbar(w, command=t.yview)          # the text is longer than the window
        t.configure(yscrollcommand=sb.set)
        t.insert("1.0", "%s, version %s\n\n%s" % (APP_TITLE, APP_VERSION, (pt.__doc__ or "").split("\n", 1)[-1].lstrip("\n")))
        t.configure(state="disabled")
        sb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)

    # ---------- actions ----------
    def open_file(self):
        path = filedialog.askopenfilename(
            title="Open a Bafang M500 / M600 / M510 / M560 controller firmware",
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
            self.fit_view(compact=True)
            return True
        if kind == "patched":
            msg = "This %s file is already patched. Open the original stock file." % info["name"]
        elif kind == "modified" and info.get("nf"):
            msg = "This %s file is not stock: some bytes differ. Open the original stock file." % info["name"]
        elif kind == "modified":
            msg = ("This %s file is not stock: bytes outside the identification label differ. "
                   "Open the original stock file." % info["name"])
        else:
            msg = "Not a supported firmware (%s bytes). Supported: %s." % (
                format(len(d), ","), "; ".join("%s %s" % (m["NAME"], m["STOCK_FILE"]) for m in pt.MODELS.values()))
        self.status_lbl.configure(text=msg, foreground=RED)
        self.write("Refused %s: %s" % (path, msg), "err")
        return False

    def export_settings(self, path=None):
        """Save the options to a settings file: every option's on/off and the values of the options
        that are on, with the opened build. Values in red are saved as they are."""
        if not self.key:
            return False
        if path is None:
            stem = os.path.splitext(os.path.basename(self.inp))[0]
            path = filedialog.asksaveasfilename(
                title="Export settings as", defaultextension=".json", initialdir=os.path.dirname(self.inp),
                initialfile=stem + "-settings.json", filetypes=(("Settings", "*.json"), ("All files", "*.*")))
            if not path:
                return False
        text = json.dumps(settings_doc(self.key, {k: var.get() for k, var in self.v.items()}), indent=2) + "\n"
        tmp = None
        try:                            # write a new temporary file, then swap it in: a failed write keeps the old file
            fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".tmp",
                                       dir=os.path.dirname(os.path.abspath(path)))
            with open(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, path)
        except OSError as e:
            if tmp:
                with contextlib.suppress(OSError):
                    os.remove(tmp)
            self.write("")
            self.write("Settings not exported: %s" % e, "err")
            messagebox.showerror(APP_TITLE, "Settings not exported, nothing written.\n\n%s" % e)
            return False
        hit = self.changes()
        self.write("")
        self.write("Settings exported to %s: %s." % (path, ", ".join(w for w, _ in hit) if hit else "no changes"), "ok")
        bad = self.problems()
        if bad:
            self.write("  Saved as they are: %d value%s in red still need%s fixing before Generate."
                       % (len(bad), "s" if len(bad) > 1 else "", "" if len(bad) > 1 else "s"), "err")
        return True

    def import_settings(self, path=None):
        """Load a settings file over the opened build's stock fields (an option the file leaves out
        is off). A file saved for another build asks first. A file that can't be loaded changes
        nothing; values outside this build's limits load and turn red."""
        if not self.key:
            return False
        if path is None:
            path = filedialog.askopenfilename(
                title="Import settings", initialdir=os.path.dirname(self.inp),
                filetypes=(("Settings", "*.json"), ("All files", "*.*")))
            if not path:
                return False
        try:
            with open(path, "rb") as f:
                raw = f.read(SETTINGS_MAX_BYTES + 1)
            fields, build, skipped, unused = read_settings(raw, self.key)
        except (OSError, SettingsError) as e:
            why = str(e) if isinstance(e, SettingsError) else "cannot read the file: %s" % (e.strerror or e)
            self.write("")
            self.write("Settings not imported from %s: %s. Nothing changed." % (path, why), "err")
            messagebox.showerror(APP_TITLE, "Settings not imported, nothing changed.\n\n%s:\n%s"
                                 % (os.path.basename(path), why))
            return False
        here, there = pt.MODELS[self.key]["NAME"], pt.MODELS[build]["NAME"]
        if build != self.key and not messagebox.askyesno(
                APP_TITLE, "These settings were saved for %s, but the opened firmware is %s.\n\nLimits and "
                "stock values differ between builds: check every value after importing.\n\nImport them anyway?"
                % (there, here), icon="warning", default="no"):
            self.write("")
            self.write("Settings not imported from %s: saved for %s, the opened firmware is %s. Nothing changed."
                       % (path, there, here), "err")
            return False
        self.apply_fields(dict(stock_fields(self.key, self.labels), **fields), exact=True)
        hit = self.changes()
        self.write("")
        self.write("Settings imported from %s (saved for %s): %s." % (
            path, there, ", ".join(w for w, _ in hit) if hit else "no changes"), "ok")
        notes = []
        if skipped:
            notes.append("Not available on %s, left off: %s." % (here, ", ".join(skipped)))
        bad = self.problems()
        if bad:
            notes.append("Fix the values in red before Generate:\n" + "\n".join(
                "%s: %s" % (FIELD_INFO[k][0], why) for k, why in bad))
            self.nb.select(FIELD_INFO[bad[0][0]][1])
            self.see(self.entries[bad[0][0]])
        for n in notes:
            for i, line in enumerate(n.splitlines()):
                self.write(("    " if i else "  ") + line, "err")
        if unused:
            self.write("  Values for options that are off, not imported: %s" % ", ".join(unused))
        if notes:
            messagebox.showwarning(APP_TITLE, "Settings imported.\n\n" + "\n\n".join(notes))
        return True

    def options(self):
        g = lambda k: self.v[k].get().strip()
        n = lambda k: g(k).replace(",", ".")      # one number: a decimal comma or dot
        m = pt.MODELS[self.key]
        o = []
        if self.v["unlock"].get():
            o += ["--unlock", "--unlock-code", code_ud(g("code")), "--throttle-cap-kmh", n("thr_cap"),
                  "--unlock-limit-kmh", n("ulim"), "--unlock-gap-s", n("gap")]
            if not self.v["fb"].get() and option_available(self.key, "fb"):
                o.append("--no-unlock-display")
            if self.v["flash"].get() and option_available(self.key, "flash"):
                o.append("--unlock-speed-flash")
        if option_available(self.key, "spdfix") and (self.v["spdfix"].get() or self.v["unlock"].get()):
            o.append("--level-speed-fix")
        have = lambda opt: option_available(self.key, opt)
        if m["DERATE_OK"]:
            d = self.v["derate"].get()
            if d == "steps":
                o += ["--charge-steps", ",".join("%s:%s" % (n("t" + i), n("p" + i))
                                                 for i in "1234"[:m.get("CHG_N", 3)])]
            elif d == "off" or (d == "warm" and m["DERATE_WARM"] is not None):
                o += ["--battery-derate", d]
        if have("lv") and self.v["lv"].get():
            o += ["--low-voltage-cut", "%s,%s,%s" % (n("lv_r"), n("lv_s"), n("lv_b"))]
        if m["SON"] and self.v["son"].get():
            o += ["--switch-on-empty", n("son_v")]
        for flag, val, opt in (("amps", "amps_v", "--current-amps"), ("spd", "spd_v", "--speed-cap-kmh")):
            if have(flag) and self.v[flag].get():
                o += [opt, n(val)]
        for flag, base, opt, _ in LEVEL_ROWS:
            if have(flag) and self.v[flag].get() and (flag != "sw" or m["START_CAP"] is not None):
                o += [opt, self.level_text(base)]
        if m["START_WIN"] is not None and self.v["swl"].get():
            o += ["--start-window-s", n("swl_v")]
        if have("sooner") and self.v["sooner"].get():
            o.append("--stop-assist-sooner")
        if m["PA_OK"] and self.v["pa"].get():
            o += ["--phase-advance-deg", n("pa_deg")]
            try:
                same = abs(float(n("pa_amps")) - m["PA_AMPS"]) < 1e-9
            except ValueError:
                same = False
            if not same:                 # the stock current is a mov.w; rewrite it only when it changes
                o += ["--phase-advance-amps", n("pa_amps")]
        for flag, opt in (("thr_min", "--throttle-threshold-v"), ("thr_start", "--throttle-start-pct")):
            if have(flag) and self.v[flag].get():
                o += [opt, n(flag + "_v")]
        if have("thr_pedal") and self.v["thr_pedal"].get():
            o.append("--throttle-with-pedal")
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
        size, ref = self.out_size(opts), pt.MODELS[self.key]["SIZE_REF"]
        if size > ref:
            if not messagebox.askyesno(
                    APP_TITLE, "With these options the file is %d bytes, %d more than %s; "
                    "the bootloader might refuse a file this big.\n\nWrite it anyway?"
                    % (size, size - ref, pt.MODELS[self.key]["SIZE_WHAT"]), icon="warning", default="no"):
                return False
        return True

    def generate(self, out=None):
        if not self.inp:
            return False
        bad = self.problems()
        if bad:                         # checked here first; the patcher checks everything again
            self.show_problems(bad)
            return False
        opts = self.options()
        if not self.confirm(opts):
            self.write("Cancelled: nothing was written.", "err")
            return False
        if out is None:
            stem = os.path.splitext(os.path.basename(self.inp))[0]
            out = filedialog.asksaveasfilename(
                title="Save patched firmware as", defaultextension=".bin",
                initialdir=os.path.dirname(self.inp), initialfile=stem + "-patched.bin",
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
        note = [l[6].upper() + l[7:] for l in text.splitlines() if l.startswith("note: ")]
        messagebox.showinfo(APP_TITLE, "Patched firmware written:\n" + "\n\n".join([out] + [n + "." for n in note]))
        return True


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    root.title("%s %s" % (APP_TITLE, APP_VERSION))
    win = pixeltheme.start(root, sys.modules[__name__])     # the saved look; its button switches
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):   # file dropped on the .exe
        win.app.load(sys.argv[1])
    root.mainloop()


if __name__ == "__main__":
    main()
