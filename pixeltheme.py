"""The window's pixel look: a 90s pixel-art skin for bafanggui.App, with a switch back to the
classic look.

It only restyles. The fields, checks, tabs and engine calls are App's own, so the window
works the same in both looks. The pixel look is ttk's "clam" theme with image elements:
every panel, button, field, tab, tick box and radio button is a small sprite from pixel/,
cut in nine parts and enlarged by a whole number (2x on a normal screen, more on high-DPI
screens) so the pixels stay sharp. The main frame's background is a sunset scene with an
eMTB on the ridge; the panels sit on it with gaps where the ground shows. The roomy tabs
(Key-code unlock, Labels) also show a large dim eMTB at the bottom right. Text uses the
bundled VT323 and Jersey 10 fonts (SIL Open Font License, pixel/fonts/). On a screen too
short for the window, the header turns into a slim title line and the log gets shorter; what
still doesn't fit scrolls (App.fit_view, in both looks). The scene scrolls with the panels on
it; the rows below them (the change line, the buttons, the log) stand on plain ground.

The pixel look also plays background music (pixel/music.pcmz, an original synthwave loop
from pixel/make_music.py, packed without loss) at a low volume, with mute, quieter and louder buttons at the
right end of the tab row. It plays on Windows only (winsound); elsewhere the buttons work
but stay silent. The Classic look is silent. The level is in the sound itself: each level
plays a copy of the loop scaled to it, so no Windows volume setting is touched.

The look and the music settings are kept in look.json (in %APPDATA%\\BafangPatcher, or
~/.config/BafangPatcher elsewhere). Switching rebuilds the window and keeps the opened
file, every field, the tab and the log. If the pictures or fonts can't be loaded, the
window keeps the classic look (or falls back to the system fonts) and says so in the log.
"""
import array
import atexit
import ctypes
import ctypes.util
import itertools
import json
import os
import shutil
import sys
import tempfile
import tkinter as tk
import wave
import zlib
from tkinter import font as tkfont, ttk

BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))   # the exe unpacks here
ART = os.path.join(BASE, "pixel")
FONT_FILES = {"VT323": "VT323-Regular.ttf", "Jersey 10": "Jersey10-Regular.ttf"}
LOOKS = ("pixel", "classic")
HEADER = 52              # art rows of scene above the first panel (pixel/make_art.py HORIZON)
SLIM = 20                # the slim header on a screen too short for the full one
GAP = 3                  # art pixels of ground between the panels
ROOMY_TABS = (0, 4)      # tabs with room for the dim eMTB: Key-code unlock and Labels
NAMED_FONTS = ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkCaptionFont", "TkMenuFont")
FACE, OUTLINE, WELL = "#1d1a3d", "#07061a", "#0d0c1f"
TEXT, DIM, FIELD_TEXT, GOLD, CYAN, SOFT = "#f2ecff", "#5f5a8e", "#7ff6ff", "#ffcf5a", "#9ee8ff", "#b9b2ee"
# The app's note colours (bafanggui RED, GREEN, GREY, AMBER), readable on the dark panels
COLOURS = dict(RED="#ff5a6e", GREEN="#6dff8a", GREY="#a49dd6", AMBER="#ffb347")
SPRITES = ("panel", "tab", "tab_selected", "caution", "field", "field_focus", "field_disabled",
           "check", "check_on", "check_disabled", "check_on_disabled", "check_on_risky",
           "radio", "radio_on", "radio_disabled", "radio_on_disabled",
           "button", "button_active", "button_pressed", "button_disabled",
           "accent", "accent_active", "accent_pressed", "accent_disabled",
           "scene_sky", "ground", "title", "title_small", "bike",
           "speaker", "speaker_muted", "minus", "plus", "volume1", "volume2", "volume3", "volume4", "volume5")
SETTINGS = dict(look="pixel", volume=2, muted=False)    # what look.json holds, and the defaults
VOLUMES = (0.06, 0.125, 0.25, 0.5, 1.0)                  # music levels 1-5: sample scale, 6 dB apart
# Framed sprites (ttk 9-slice image elements) and their border in art pixels. ttk fills a
# frame's middle and edges by drawing the sprite's middle again and again: with a 2-4 pixel
# middle a page-sized panel took thousands of draws per redraw, which made the window very
# slow to open and redraw on Windows. Their middles are repeated to MIDDLE art pixels at load
# (the same pattern, so the frames look the same) and ttk draws them in a few large pieces.
FRAMED = dict(panel=4, tab=4, tab_selected=4, field=2, field_focus=2, field_disabled=2,
              **{b + st: 4 for b in ("button", "accent") for st in ("", "_active", "_pressed", "_disabled")})
MIDDLE = 64
ICON_SIZES = (16, 32, 48, 256)          # pixel/icon_N.png, the window's icon (the exe has pixel/icon.ico)


def load_music(path):
    """(sample rate, 16-bit samples) of the music file at `path` (pixel/music.pcmz, written by
    pixel/make_music.py, lossless): b"PCMZ", the rate (uint16 LE), the sample count (uint32
    LE), then a zlib stream of each sample's second difference (mod 2^16), low bytes first,
    then high bytes. ValueError if the file is not one or is cut."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 10 or data[:4] != b"PCMZ":
        raise ValueError("not a music file")
    rate, count = int.from_bytes(data[4:6], "little"), int.from_bytes(data[6:10], "little")
    try:
        planes = zlib.decompress(data[10:])
    except zlib.error:
        raise ValueError("the music file is cut or broken") from None
    if not rate or len(planes) != 2 * count:
        raise ValueError("the music file is cut or broken")
    raw = bytearray(2 * count)
    raw[0::2], raw[1::2] = planes[:count], planes[count:]
    d2 = array.array("H", raw)
    if sys.byteorder == "big":
        d2.byteswap()
    pcm = array.array("H", map((0xFFFF).__and__, itertools.accumulate(itertools.accumulate(d2))))
    return rate, array.array("h", pcm.tobytes())


def config_path():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "BafangPatcher", "look.json")


def load_settings(path):
    """The look and music settings kept in `path`; the default for anything missing or odd."""
    out = dict(SETTINGS)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, RecursionError):
        return out
    if not isinstance(data, dict):
        return out
    if data.get("look") in LOOKS:
        out["look"] = data["look"]
    if type(data.get("volume")) is int and 1 <= data["volume"] <= len(VOLUMES):
        out["volume"] = data["volume"]
    if type(data.get("muted")) is bool:
        out["muted"] = data["muted"]
    return out


def save_settings(path, settings):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f)
    except OSError:
        pass                 # a read-only profile only means the settings aren't remembered


class Music:
    """The background music: pixel/music.pcmz unpacked and looped by winsound, so Windows only
    (elsewhere, or with no sound device, it stays silent). The level is baked into the sound:
    level n plays a WAV copy of the loop with its samples scaled by VOLUMES[n - 1], written
    once per run to a temporary folder. No Windows volume (the app's or anyone else's) is
    changed, and the level heard is always the level shown. Changing the level starts the
    loop again."""

    def __init__(self):
        self.available = sys.platform == "win32"
        self.playing = False
        self.level = None
        self.folder = None
        self.track = None            # (sample rate, samples) once decoded

    def play(self, level):
        """Play the loop at `level` (1-5); a new level replaces the one playing."""
        if not self.available or (self.playing and level == self.level):
            return
        try:
            import winsound
            winsound.PlaySound(self.file(level), winsound.SND_FILENAME | winsound.SND_ASYNC
                               | winsound.SND_LOOP | winsound.SND_NODEFAULT)
        except (ImportError, RuntimeError, OSError, EOFError, wave.Error, ValueError):
            self.available = self.playing = False        # no sound device or no good file: silent
            return
        self.playing, self.level = True, level

    def stop(self):
        if self.playing:
            import winsound
            winsound.PlaySound(None, 0)
            self.playing = False

    def file(self, level):
        """The WAV copy of the music scaled to `level` (made on first use)."""
        if self.folder is None:
            self.folder = tempfile.mkdtemp(prefix="BafangPatcher-music-")
            atexit.register(self.close)
        path = os.path.join(self.folder, "level%d.wav" % level)
        if not os.path.isfile(path):
            if self.track is None:
                self.track = load_music(os.path.join(ART, "music.pcmz"))
            rate, pcm = self.track
            k = VOLUMES[level - 1]
            if k != 1.0:
                pcm = array.array("h", [round(x * k) for x in pcm])
            if sys.byteorder == "big":
                pcm = array.array("h", pcm)
                pcm.byteswap()
            with wave.open(path + ".part", "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm.tobytes())
            os.replace(path + ".part", path)
        return path

    def close(self):
        """Stop and remove the scaled copies (at exit)."""
        self.stop()
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)
            self.folder = None


def load_fonts(root):
    """Make the bundled fonts known to this process (not installed on the PC) and return the
    families Tk can use: {name: family}, with a system font for any that didn't load."""
    for name, file in FONT_FILES.items():
        path = os.path.join(ART, "fonts", file)
        if not os.path.isfile(path):
            continue
        try:
            if sys.platform == "win32":
                ctypes.windll.gdi32.AddFontResourceExW(path, 0x10, 0)     # FR_PRIVATE: this process only
            elif sys.platform.startswith("linux"):
                fc = ctypes.CDLL(ctypes.util.find_library("fontconfig") or "libfontconfig.so.1")
                fc.FcConfigAppFontAddFile(None, path.encode())
        except (OSError, AttributeError):
            pass
    have = set(tkfont.families(root))
    fixed = tkfont.nametofont("TkFixedFont", root).actual("family")
    plain = tkfont.nametofont("TkDefaultFont", root).actual("family")
    return {"VT323": "VT323" if "VT323" in have else fixed,
            "Jersey 10": "Jersey 10" if "Jersey 10" in have else plain}


def set_icon(root):
    """Give the window and its taskbar button the app's icon (the eMTB in front of the
    sunset), in both looks. Returns the pictures (keep them), or [] if they can't be loaded."""
    try:
        pics = [tk.PhotoImage(master=root, file=os.path.join(ART, "icon_%d.png" % n)) for n in ICON_SIZES]
        root.iconphoto(True, *pics)
    except (tk.TclError, OSError):
        return []
    return pics


def start(root, gui, config=None, music=None):
    """Build the window in the saved look and return its Window (the App is Window.app)."""
    win = Window(root, gui, config, music)
    win.icon = set_icon(root)
    win.build(win.settings["look"])
    return win


class Window:
    """bafanggui's App in one of the two looks; switch() rebuilds it in the other one."""

    def __init__(self, root, gui, config=None, music=None):
        self.root, self.gui = root, gui
        self.config = config or config_path()
        self.settings = load_settings(self.config)
        self.music = music or Music()
        self.style = ttk.Style(root)
        self.app = None
        self.look = None
        self.error = None            # why the pixel look could not be made, if it couldn't
        self.art = None              # pictures, fonts and sizes of the pixel look, once made
        self.header = HEADER         # art rows above the first panel: HEADER or SLIM
        self._painted = None
        self._paint_job = None
        self.first = True            # no window shown yet
        self.classic = dict(theme=self.style.theme_use(), bg=root.cget("bg"),
                            colours={k: getattr(gui, k) for k in COLOURS},
                            fonts={n: tkfont.nametofont(n, root).configure() for n in NAMED_FONTS})

    # ---------- building ----------
    def build(self, look, state=None):
        """Make the App in `look` ("pixel" or "classic"); `state` (from _state) is put back."""
        if look == "pixel" and not self._make_art():
            look = "classic"
        self.look = look
        if look == "pixel":
            self._wear_pixel()
        else:
            self._wear_classic()
        # Until the scene is drawn once it is a 1x1 placeholder, and ttk would tile that over the
        # whole window, a draw per pixel (seconds on Windows). So the first pixel window stays
        # hidden until the scene is drawn at its size, and the first window of all until it is no
        # higher than the screen.
        hidden = self.first or (look == "pixel" and self.art["pics"]["scene"].width() < 2)
        self.first = False
        if hidden:
            self.root.withdraw()
        self.app = self.gui.App(self.root)
        if look == "pixel":
            self.app.compact = self._compact if self.header == HEADER else None     # else it is compact already
            self._dress(self.app)
            self._hud(self.app)
            if not self.settings["muted"]:     # once the window is up: a level's sound takes a moment to make
                self.root.after_idle(self._start_music)
        else:
            self.music.stop()
        self.app.look_btn = ttk.Button(self.app.stock_btn.master, command=self.switch,
                                       text="Classic look" if look == "pixel" else "Pixel look")
        self.app.look_btn.pack(side="left", padx=6)
        if state:
            self._restore(state)
        if self.error:
            self.app.write("Pixel look not available, classic look kept: " + self.error, "err")
        self.root.geometry("")       # fit the window to the new look
        self.app.fit_view(compact=True)
        if hidden:
            self.root.update_idletasks()
            if look == "pixel":
                a = self.app
                self.paint((a.body.winfo_reqwidth(), a.body.winfo_reqheight()),
                           (a.winfo_reqwidth(), a.winfo_reqheight()))
            self.root.deiconify()
        return self.app

    def _compact(self):
        """The lower pixel window for a screen too short for the full one (App.fit_view does it):
        the slim header, text two pixels smaller and a shorter log."""
        self.header = SLIM
        self._wear_pixel()
        self._space(self.app)
        self._painted = None
        self._paint_soon()

    def _space(self, a):
        """The gaps between the panels and the log's height, full or compact."""
        z, full = self.art["z"], self.header == HEADER
        gap = (GAP if full else GAP - 1) * z
        a.path_lbl.master.grid_configure(pady=(self.header * z, gap))
        a.nb.grid_configure(pady=0)
        for w, above in ((a.summary_lbl, gap), (a.stock_btn.master, 0)):
            w.grid_configure(padx=6 * z, pady=(above, gap))
        a.log.master.grid_configure(padx=6 * z)
        a.log.configure(height=4 if full else 3)

    def switch(self):
        """Rebuild the window in the other look, keeping the file, fields, tab and log."""
        state = self._state()
        self.app.destroy()
        self.build("classic" if self.look == "pixel" else "pixel", state)
        self.settings["look"] = self.look
        save_settings(self.config, self.settings)

    # ---------- music ----------
    def _start_music(self):
        if self.look == "pixel" and not self.settings["muted"]:
            self.music.play(self.settings["volume"])

    def toggle_mute(self):
        self.settings["muted"] = not self.settings["muted"]
        if self.settings["muted"]:
            self.music.stop()
        else:
            self.music.play(self.settings["volume"])
        self._show_music()
        save_settings(self.config, self.settings)

    def change_volume(self, step):
        """One level quieter (-1) or louder (+1), within levels 1-5; muted stays muted."""
        self.settings["volume"] = min(len(VOLUMES), max(1, self.settings["volume"] + step))
        if not self.settings["muted"]:
            self.music.play(self.settings["volume"])
        self._show_music()
        save_settings(self.config, self.settings)

    def _hud(self, a):
        """The music buttons at the right end of the tab row: mute, quieter, the level, louder."""
        z, pic = self.art["z"], self.art["pics"]
        hud = ttk.Frame(a.body, style="Hud.TFrame", padding=(2 * z, 2 * z, 3 * z, 2 * z))
        a.music_btn = ttk.Button(hud, style="Icon.TButton", command=self.toggle_mute)
        a.quieter_btn = ttk.Button(hud, style="Icon.TButton", image=pic["minus"],
                                   command=lambda: self.change_volume(-1))
        a.volume_lbl = ttk.Label(hud, style="Hud.TLabel")
        a.louder_btn = ttk.Button(hud, style="Icon.TButton", image=pic["plus"],
                                  command=lambda: self.change_volume(1))
        for w in (a.music_btn, a.quieter_btn, a.volume_lbl, a.louder_btn):
            w.pack(side="left", padx=(z, 0))
        hud.place(in_=a.nb, relx=1.0, x=-z, y=0, anchor="ne")
        a.music_hud = hud
        self._show_music()

    def _show_music(self):
        a, pic = self.app, self.art["pics"]
        a.music_btn.configure(image=pic["speaker_muted" if self.settings["muted"] else "speaker"])
        a.volume_lbl.configure(image=pic["volume%d" % self.settings["volume"]])

    def _state(self):
        a = self.app
        return dict(path=a.inp, values={k: v.get() for k, v in a.v.items()}, tab=a.nb.index("current"),
                    log=a.log.dump("1.0", "end-1c", text=True, tag=True))

    def _restore(self, state):
        a = self.app
        if state["path"] and a.load(state["path"]):
            a.apply_fields(state["values"])
            for k, value in state["values"].items():     # exactly as they were (a tick can fill a row)
                if not isinstance(a.v[k], tk.BooleanVar):
                    a.v[k].set(value)
        a.nb.select(state["tab"])
        a.log.configure(state="normal")
        a.log.delete("1.0", "end")
        tags = []
        for kind, value, _ in state["log"]:
            if kind == "tagon":
                tags.append(value)
            elif kind == "tagoff" and value in tags:
                tags.remove(value)
            elif kind == "text":
                a.log.insert("end", value, tuple(t for t in tags if t != "sel"))
        a.log.see("end")
        a.log.configure(state="disabled")

    # ---------- the two looks ----------
    def _wear_classic(self):
        c = self.classic
        self.style.theme_use(c["theme"])
        for name, cfg in c["fonts"].items():
            tkfont.nametofont(name, self.root).configure(**cfg)
        for k, v in c["colours"].items():
            setattr(self.gui, k, v)
        self.root.configure(bg=c["bg"])

    def _wear_pixel(self):
        s = self.art["s"]
        self.art["body"].configure(size=-round((18 if self.header == HEADER else 16) * s))
        self.style.theme_use("pixel")
        body = self.art["body"].actual()
        for name in NAMED_FONTS:
            tkfont.nametofont(name, self.root).configure(family=body["family"], size=self.art["body"].cget("size"),
                                                         weight="normal", slant="roman")
        for k, v in COLOURS.items():
            setattr(self.gui, k, v)
        self.root.configure(bg=OUTLINE)

    def _make_art(self):
        """Load the pictures and fonts and make the "pixel" ttk theme, once. False (and
        self.error) if that fails."""
        if self.art is not None:
            return bool(self.art)
        try:
            dpi = self.root.winfo_fpixels("1i")
            s = max(1.0, round(dpi / 96.0 * 4) / 4)  # screen scale in quarter steps (1.5 at 150 %)
            z = max(2, int(2 * s + 0.25))            # art pixel size: 2 at 100-125 %, 3 at 150 %, 4 at 200 %
            pics, sizes = {}, {}
            for name in SPRITES:
                raw = tk.PhotoImage(master=self.root, file=os.path.join(ART, name + ".png"))
                if name in FRAMED:
                    sizes[name] = (raw.width() * z, raw.height() * z)     # what the element asks for
                    raw = self._widen(raw, FRAMED[name])
                pics[name] = raw.zoom(z)
            raw = tk.PhotoImage(master=self.root, file=os.path.join(ART, "bike_mark.png"))
            pics["bike_mark"] = raw.zoom(2 * z)       # the background bike is twice as coarse
            pics["scene"] = tk.PhotoImage(master=self.root, width=1, height=1)
            pics["floor"] = tk.PhotoImage(master=self.root, width=1, height=1)
            fam = load_fonts(self.root)
            self.art = dict(z=z, s=s, pics=pics, sizes=sizes,   # named fonts, so the compact size can change them
                            body=tkfont.Font(self.root, name="PixelBody", family=fam["VT323"], size=-round(18 * s)),
                            big=tkfont.Font(self.root, name="PixelBig", family=fam["Jersey 10"], size=-round(20 * s)))
            self._make_theme()
        except (OSError, tk.TclError) as e:
            self.art, self.error = False, str(e)
            return False
        return True

    def _widen(self, raw, b):
        """A framed sprite with its middle (inside border b) repeated to about MIDDLE pixels
        each way: corners kept, edges and middle tiled from the sprite's own, so ttk's tiling
        of the result draws exactly what it drew from the small sprite."""
        w, h = raw.width(), raw.height()
        mw, mh = w - 2 * b, h - 2 * b
        W, H = 2 * b + -(-MIDDLE // mw) * mw, 2 * b + -(-MIDDLE // mh) * mh     # whole repeats
        out = tk.PhotoImage(master=self.root, width=W, height=H)
        copy = lambda frm, to: self.root.tk.call(out, "copy", raw, "-from", *frm, "-to", *to)
        copy((0, 0, b, b), (0, 0))                                   # corners
        copy((w - b, 0, w, b), (W - b, 0))
        copy((0, h - b, b, h), (0, H - b))
        copy((w - b, h - b, w, h), (W - b, H - b))
        copy((b, 0, w - b, b), (b, 0, W - b, b))                     # edges, tiled
        copy((b, h - b, w - b, h), (b, H - b, W - b, H))
        copy((0, b, b, h - b), (0, b, b, H - b))
        copy((w - b, b, w, h - b), (W - b, b, W, H - b))
        copy((b, b, w - b, h - b), (b, b, W - b, H - b))             # middle, tiled
        return out

    def _make_theme(self):
        a, st = self.art, self.style
        z, s, pic, big, body = a["z"], a["s"], a["pics"], "PixelBig", "PixelBody"
        px = lambda n: round(n * s)
        before = st.theme_use()
        st.theme_create("pixel", parent="clam")
        st.theme_use("pixel")       # configure, map, layout and element_create work on the theme in use

        def element(name, base, states=(), border=0, **kw):
            if base in a["sizes"]:      # a widened framed sprite asks for its original size
                kw["width"], kw["height"] = a["sizes"][base]
            st.element_create(name, "image", pic[base], *[(spec, pic[p]) for spec, p in states],
                              border=border * z, **kw)

        def framed(style, elem, inner):
            st.layout(style, [(elem, {"sticky": "nsew", "children": inner})])

        st.configure(".", background=FACE, foreground=TEXT, font=body, bordercolor=OUTLINE, lightcolor=FACE,
                     darkcolor=FACE, troughcolor=WELL, focuscolor=GOLD, selectbackground=CYAN,
                     selectforeground=OUTLINE, insertcolor=CYAN, fieldbackground=WELL, arrowcolor=GOLD)
        st.map(".", foreground=[("disabled", DIM)], background=[("disabled", FACE)])
        # panels, the summary strip, the log frame and the scene behind them
        element("Px.panel", "panel", border=4)
        st.layout("Panel.TFrame", [("Px.panel", {"sticky": "nsew"})])
        st.layout("TLabelframe", [("Px.panel", {"sticky": "nsew"})])
        st.configure("TLabelframe", padding=(5 * z, 3 * z))
        st.configure("TLabelframe.Label", font=big, foreground=GOLD, background=FACE)
        element("Px.strip", "field", border=2)
        framed("Strip.TLabel", "Px.strip", [("Label.padding", {"sticky": "nsew", "children": [
            ("Label.label", {"sticky": "nsew"})]})])
        st.configure("Strip.TLabel", background=WELL, foreground=CYAN, padding=(6 * z, 3 * z))
        st.element_create("Px.scene", "image", pic["scene"], sticky="nsew")
        st.layout("Scene.TFrame", [("Px.scene", {"sticky": "nsew"})])
        st.element_create("Px.floor", "image", pic["floor"], sticky="nsew")
        st.layout("Floor.TFrame", [("Px.floor", {"sticky": "nsew"})])
        st.element_create("Px.mark", "image", pic["bike_mark"], sticky="se")
        st.layout("Mark.TFrame", [("Frame.border", {"sticky": "nsew", "children": [("Px.mark", {"sticky": "se"})]})])
        # buttons (Generate is the orange accent)
        for base, style in (("button", "TButton"), ("accent", "Accent.TButton")):
            element("Px." + base, base, [("disabled", base + "_disabled"), ("pressed", base + "_pressed"),
                                         ("active", base + "_active")], border=4, padding=(4 * z, 5 * z // 2))
            framed(style, "Px." + base, [("Button.focus", {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
            st.configure(style, font=big, padding=(px(6), 0, px(6), 1), foreground=TEXT, anchor="center",
                         focusthickness=1)
            st.map(style, foreground=[("disabled", DIM)])
        # entries: dark well, cyan text, cyan frame with the focus, red text for a refused value
        element("Px.field", "field", [("disabled", "field_disabled"), ("focus", "field_focus")], border=2)
        framed("TEntry", "Px.field", [("Entry.padding", {"sticky": "nsew", "children": [
            ("Entry.textarea", {"sticky": "nsew"})]})])
        st.configure("TEntry", padding=(3 * z, 0, 2 * z, 0), foreground=FIELD_TEXT)
        st.map("TEntry", foreground=[("disabled", DIM)])
        st.configure("Bad.TEntry", foreground=COLOURS["RED"])
        # the music buttons: small icon buttons in a dark well
        element("Px.icon", "button", [("disabled", "button_disabled"), ("pressed", "button_pressed"),
                                      ("active", "button_active")], border=4, padding=(2 * z, 2 * z))
        framed("Icon.TButton", "Px.icon", [("Button.focus", {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
        st.configure("Icon.TButton", padding=0, anchor="center", focusthickness=1)
        st.layout("Hud.TFrame", [("Px.strip", {"sticky": "nsew"})])
        st.configure("Hud.TFrame", background=WELL)
        st.configure("Hud.TLabel", background=WELL, padding=(z, 0))
        # tick boxes and radio buttons
        for kind in ("check", "radio"):
            element("Px." + kind, kind, [("selected disabled", kind + "_on_disabled"),
                                         ("disabled", kind + "_disabled"), ("selected", kind + "_on")],
                    sticky="")
            cls = "Checkbutton" if kind == "check" else "Radiobutton"
            st.layout("T" + cls, [(cls + ".padding", {"sticky": "nsew", "children": [
                ("Px." + kind, {"side": "left", "sticky": ""}),
                (cls + ".focus", {"side": "left", "sticky": "w", "children": [
                    (cls + ".label", {"sticky": "nsew"})]})]})])
            st.configure("T" + cls, padding=(0, px(2)), focusthickness=1)
            st.map("T" + cls, background=[("active", FACE)],
                   foreground=[("disabled", DIM), ("active", "#ffffff")])
        # notebook: gold-edged tabs, the selected one opens into the page
        element("Px.tab", "tab", [("selected", "tab_selected")], border=4, padding=(4 * z, 3 * z, 4 * z, z))
        element("Px.client", "panel", border=4)
        st.layout("TNotebook", [("Px.client", {"sticky": "nsew"})])
        st.configure("TNotebook", tabmargins=(2 * z, 0, 0, 0), padding=(z, z))
        st.layout("TNotebook.Tab", [("Px.tab", {"sticky": "nsew", "children": [
            ("Notebook.padding", {"side": "top", "sticky": "nsew", "children": [
                ("Notebook.focus", {"side": "top", "sticky": "nsew", "children": [
                    ("Notebook.label", {"side": "top", "sticky": ""})]})]})]})])
        st.configure("TNotebook.Tab", font=big, padding=(px(4), 0), foreground=SOFT, focusthickness=1)
        st.map("TNotebook.Tab", foreground=[("selected", GOLD)], expand=[("selected", (0, px(3), 0, 0))])
        st.configure("TSeparator", background="#3a3470")
        for way in ("Vertical", "Horizontal"):
            st.configure(way + ".TScrollbar", background="#3b3577", troughcolor=WELL, bordercolor=OUTLINE,
                         lightcolor="#7a70d6", darkcolor="#1a1736", arrowcolor=GOLD, gripcount=0, arrowsize=px(16))
        st.theme_use(before)

    def _dress(self, a):
        """Put the App's own rows on the scene as panels (only layout and colours change)."""
        z, pic, big, body = self.art["z"], self.art["pics"], "PixelBig", "PixelBody"
        top, buttons = a.path_lbl.master, a.stock_btn.master
        warn = a.body.grid_slaves(row=0)[0]     # the banner (backup notice)
        a.body.configure(style="Scene.TFrame", padding=(6 * z, 0))
        a.configure(style="Floor.TFrame", padding=(0, 0, 0, 6 * z))
        a.view.configure(bg=OUTLINE)
        for w in top.grid_slaves():             # the warning moves into the file panel
            w.grid_configure(row=int(w.grid_info()["row"]) + 1)
        warn.grid_forget()
        warn.configure(foreground=GOLD, image=pic["caution"], compound="left")
        warn.grid(in_=top, row=0, column=0, columnspan=2, sticky="w", pady=(0, 3 * z))
        warn.lift()                             # it was made before the panel: bring it in front
        top.configure(style="Panel.TFrame", padding=(6 * z, 4 * z))
        top.grid_configure(sticky="ew")
        a.summary_lbl.configure(style="Strip.TLabel")
        a.summary_lbl.grid_configure(sticky="ew")
        buttons.configure(style="Panel.TFrame", padding=(5 * z, 3 * z))
        a.gen_btn.configure(style="Accent.TButton")
        for i, page in enumerate(a.nb.tabs()):
            if i in ROOMY_TABS:
                a.nametowidget(page).configure(style="Mark.TFrame")
        a.log.configure(bg=OUTLINE, fg=CYAN, insertbackground=CYAN, selectbackground="#3b3577", font=body,
                        relief="flat", highlightthickness=0, bd=3 * z)
        self._space(a)
        a.log.tag_configure("err", foreground=COLOURS["RED"])
        a.log.tag_configure("ok", foreground=COLOURS["GREEN"])
        a.pa_check.configure(bg=FACE, activebackground=FACE, fg=COLOURS["RED"], activeforeground="#ff8a98",
                             disabledforeground=DIM, font=big, image=pic["check"], selectimage=pic["check_on_risky"],
                             compound="left", indicatoron=False, relief="flat", offrelief="flat", bd=0,
                             highlightthickness=0, selectcolor=FACE, padx=z)
        a.pa_warn.configure(bg=FACE, font=body)
        self._painted = None
        for w in (a, a.body):
            w.bind("<Configure>", lambda e: self._paint_soon(), add="+")
        self._paint_soon()

    # ---------- the scene behind the panels ----------
    def _paint_soon(self):
        if self._paint_job:
            self.root.after_cancel(self._paint_job)
        self._paint_job = self.root.after(15, self.paint)

    def paint(self, size=None, window=None):
        """Draw the scene at the size of the part that scrolls (or `size`, before it is shown):
        ground, the sky strip on top (its left part; repeated past its width), the title at the
        left, the eMTB standing on the first panel at the right. The slim header shows the
        strip's lowest rows and the one-line title. The plain ground under the rows below is
        drawn at the window's size (or `window`)."""
        self._paint_job = None
        a = self.app
        if self.look != "pixel" or a is None or not a.winfo_exists():
            return
        w, h = size or (a.body.winfo_width(), a.body.winfo_height())
        W, H = window or (a.winfo_width(), a.winfo_height())
        if min(w, h, W, H) < 2:
            return
        z, pic = self.art["z"], self.art["pics"]
        scene, floor, call = pic["scene"], pic["floor"], self.root.tk.call
        if (W, H) != (floor.width(), floor.height()):
            floor.configure(width=W, height=H)
            call(floor, "copy", pic["ground"], "-to", 0, 0, W, H)
            a.configure(style="Floor.TFrame")      # ttk redraws an image element only when told
        if (w, h) == self._painted:
            return
        scene.blank()
        scene.configure(width=w, height=h)
        sky, bike, cut = pic["scene_sky"], pic["bike"], (HEADER - self.header) * z
        call(scene, "copy", pic["ground"], "-to", 0, 0, w, h)
        call(scene, "copy", sky, "-from", 0, cut, sky.width(), sky.height(),
             "-to", 0, 0, w, min(h, sky.height() - cut))
        if self.header == HEADER:
            call(scene, "copy", pic["title"], "-to", 6 * z, 7 * z)
            call(scene, "copy", bike, "-to", max(0, w - bike.width() - 8 * z), HEADER * z - bike.height())
        else:
            call(scene, "copy", pic["title_small"], "-to", 5 * z, 4 * z)
        self._painted = (w, h)
        a.body.configure(style="Scene.TFrame")
