#!/usr/bin/env python3
"""Draw the pixel-art PNGs of the app's pixel look (pixeltheme.py) into this folder.

Usage:
  python3 pixel/make_art.py --title-font PressStart2P-Regular.ttf

Needs Pillow and the Press Start 2P font (SIL Open Font License, from the google/fonts
repository) for the title. The app itself needs neither: it loads the PNGs written here.
Every picture is drawn at "art" size, one art pixel per image pixel; the app enlarges
them by a whole number (2x on a normal screen) so the pixels stay sharp. All art here
is original, drawn by this script.
"""
import argparse
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
HORIZON = 52               # art rows of sky above the ground (pixeltheme.HEADER)
STRIP_W, STRIP_H = 1000, 58
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
CLEAR = (0, 0, 0, 0)

SKY = ["#120a2a", "#1f1046", "#33145e", "#561c6e", "#842871", "#b6386d", "#e05a55", "#ff8f4c", "#ffb85a"]
P = dict(star="#fff3c4", star2="#b9a6ff", sun="#ffe08a", sun2="#ffc35e", sun_gap="#e05a55",
         cloud="#d9506e", cloud_hi="#ff9d7a", far="#6b2b78", far_hi="#b14a7d", mid="#43205f",
         mid_hi="#9a3f73", near="#2a1543", tree="#170c2b", ground="#1b1030", ground2="#24143c",
         tuft="#3b1f56", tuft2="#55306e")
# Widget colours (pixeltheme.py uses the same face and outline)
FACE, OUTLINE, WELL, GOLD, GOLD_SH, LINE = "#1d1a3d", "#07061a", "#0d0c1f", "#ffcf5a", "#b8792e", "#3a3470"


def rgba(c):
    if isinstance(c, tuple):
        return c
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


class Art:
    """A picture drawn pixel by pixel."""

    def __init__(self, w, h, bg=CLEAR):
        self.im = Image.new("RGBA", (w, h), rgba(bg))
        self.px = self.im.load()
        self.w, self.h = w, h

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = rgba(c)

    def get(self, x, y):
        return self.px[x, y] if 0 <= x < self.w and 0 <= y < self.h else CLEAR

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        """Bresenham line with a square brush w pixels wide."""
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err, o = dx + dy, -(w // 2)
        while True:
            self.rect(x0 + o, y0 + o, x0 + o + w - 1, y0 + o + w - 1, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                if x * x + y * y <= r * r + r * 0.8:
                    self.put(cx + x, cy + y, c)

    def ring(self, cx, cy, r0, r1, c):
        for y in range(-r1, r1 + 1):
            for x in range(-r1, r1 + 1):
                if r0 * r0 + r0 * 0.8 < x * x + y * y <= r1 * r1 + r1 * 0.8:
                    self.put(cx + x, cy + y, c)

    def save(self, name):
        self.im.save(os.path.join(HERE, name + ".png"))


def dither(art, y0, y1, top, bottom):
    """Blend two colours from row y0 to y1 with a 4x4 ordered dither (the 90s gradient)."""
    n = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / n * 16
        for x in range(art.w):
            art.put(x, y, bottom if BAYER[y % 4][x % 4] < t else top)


def ground_px(x, y):
    return P["ground2"] if BAYER[y % 4][x % 4] < 3 else P["ground"]


def ridge(art, base, points, color, lit, shift=0):
    """Hills from (x, height) points, filled down to row `base`, lit on the side facing the sun."""
    pts = sorted(points)
    tops = []
    for x in range(art.w):
        for (xa, ha), (xb, hb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                tops.append(round(ha + (hb - ha) * (x - xa) / max(1, xb - xa)))
                break
        else:
            tops.append(pts[-1][1])
    for x, hgt in enumerate(tops):
        art.rect(x, base - hgt, x, base, color)
        if x + 1 >= len(tops) or tops[x + 1] <= hgt:
            art.put(x, base - hgt, lit)
            if (x + shift) % 3 == 0:
                art.put(x, base - hgt + 1, lit)
    return tops


def pine(art, x, y, h, c):
    for i in range(h):
        half = (i * 2) // 5 + (1 if i % 3 == 2 else 0)
        art.rect(x - half, y - h + i, x + half, y - h + i, c)
    art.rect(x, y, x, y + 1, c)


def hills(points, w, seed):
    """Control points across the whole strip: the first ones by hand, then repeated with a shift."""
    rnd = random.Random(seed)
    out, x = [], 0
    while x <= w:
        out.append((x, points[len(out) % len(points)] + rnd.randint(-2, 2)))
        x += rnd.randint(26, 40)
    return out + [(w, points[0])]


def sky_strip():
    """The header: dithered sunset sky, stars, clouds, the sun, three ranges of hills, pines and
    the first ground rows. The title and the bike are separate pictures laid on top."""
    a = Art(STRIP_W, STRIP_H)
    span = HORIZON - 10                    # the warm colours end just above the hills
    band = span // (len(SKY) - 1)
    for i in range(len(SKY) - 1):
        dither(a, i * band, (i + 1) * band if i < len(SKY) - 2 else span, SKY[i], SKY[i + 1])
    a.rect(0, span, a.w - 1, HORIZON, SKY[-1])
    rnd = random.Random(7)
    for _ in range(a.w // 6):
        a.put(rnd.randrange(a.w), rnd.randrange(int(HORIZON * 0.45)), P["star"] if rnd.random() < 0.4 else P["star2"])
    for _ in range(10):
        x, y = rnd.randrange(a.w), rnd.randrange(int(HORIZON * 0.35))
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            a.put(x + dx, y + dy, P["star"])
    sx, sy, sr = 292, HORIZON - 24, 13     # between the title and the bike on a normal-width window
    a.disc(sx, sy, sr + 2, P["sun2"])
    a.disc(sx, sy, sr, P["sun"])
    for k, y in enumerate(range(sy + 2, sy + sr + 3, 3)):
        for t in range(1 + k // 2):
            for x in range(sx - sr - 2, sx + sr + 3):
                if a.get(x, y + t)[:3] in (rgba(P["sun"])[:3], rgba(P["sun2"])[:3]):
                    a.put(x, y + t, P["sun_gap"])
    for i in range(14):
        cx, cy, ln = 20 + i * 71 + rnd.randint(-15, 15), rnd.randint(int(HORIZON * 0.25), int(HORIZON * 0.62)), rnd.randint(24, 46)
        a.rect(cx, cy, cx + ln, cy + 1, P["cloud"])
        a.rect(cx + 6, cy - 1, cx + ln - 10, cy - 1, P["cloud"])
        a.rect(cx + 2, cy + 2, cx + ln - 4, cy + 2, P["cloud_hi"])
    ridge(a, HORIZON, hills([12, 20, 14, 26, 16, 22, 12, 24, 15, 27, 17, 24, 14, 19], a.w, 1), P["far"], P["far_hi"])
    ridge(a, HORIZON, hills([7, 13, 8, 15, 9, 13, 6, 14, 9, 16, 10, 14], a.w, 2), P["mid"], P["mid_hi"], 1)
    near = ridge(a, HORIZON, hills([4, 6, 3, 5, 3, 5, 3, 5], a.w, 3), P["near"], P["mid_hi"], 2)
    for x in range(3, a.w, 7):
        pine(a, x, HORIZON - near[x] + 2, 5 + (x * 37) % 6, P["tree"])
    for y in range(HORIZON + 1, a.h):
        for x in range(a.w):
            a.put(x, y, ground_px(x, y))
    for x in range(0, a.w, 3):             # grass along the horizon
        y = HORIZON + 1 + (x * 13) % 5
        a.put(x, y, P["tuft"])
        a.put(x, y - 1, P["tuft2"] if x % 2 else P["tuft"])
    a.save("scene_sky")


def ground_tile():
    """32 x 32 ground that tiles below the header (the dither has a period of 4)."""
    a = Art(32, 32)
    for y in range(32):
        for x in range(32):
            a.put(x, y, ground_px(x, y))
    rnd = random.Random(3)
    for _ in range(12):
        x, y = rnd.randrange(31), rnd.randrange(32)
        a.put(x, y, P["tuft"] if rnd.random() < 0.7 else P["tuft2"])
        if rnd.random() < 0.3:
            a.put(x + 1, y, P["tuft"])
    a.save("ground")


def title(font_path):
    """BAFANG M500 / M600 / M510 / M560 over FIRMWARE PATCHER: gold gradient, dark outline and drop shadow."""
    a = Art(272, 34)

    def text(xy, s, size, colors, outline):     # draws on the current `a`
        f = ImageFont.truetype(font_path, size)
        mask = Image.new("L", (a.w, a.h), 0)
        ImageDraw.Draw(mask).text(xy, s, font=f, fill=255, fontmode="1")
        m = mask.load()
        pts = [(x, y) for y in range(a.h) for x in range(a.w) if m[x, y]]
        top, bot = min(y for _, y in pts), max(y for _, y in pts)
        if outline:
            for x, y in pts:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        a.put(x + dx, y + dy, OUTLINE)
        for x, y in pts:                    # drop shadow
            for dx, dy in ((2, 2), (1, 2), (2, 1)):
                a.put(x + dx, y + dy, "#0b0a14")
        if outline:
            for x, y in pts:
                a.put(x - 1, y - 1, OUTLINE)
        for x, y in pts:
            t = (y - top) / max(1, bot - top)
            a.put(x, y, colors[min(len(colors) - 1, int(t * len(colors)))])

    gold = ["#fff6c8", "#ffe28a", "#ffc65c", "#ff9b4a", "#ff7148", "#e8505a"]
    text((1, 1), "BAFANG M500 / M600 / M510 / M560", 8, ["#ffd36b"], False)
    text((1, 14), "FIRMWARE PATCHER", 16, gold, True)
    a.save("title")
    a = Art(350, 13)                        # one line, for the slim header on small screens
    text((2, 2), "BAFANG M500/M600/M510/M560 FIRMWARE PATCHER", 8, gold[1:5], True)
    a.save("title_small")


def bike(a, ox, oy, rim_light="#ffb070"):
    """The eMTB, facing right: full suspension with a coil shock, mid-drive motor at the bottom
    bracket, battery in the down tube, display on the bar. (ox, oy) is the rear axle; the
    tyres touch row oy + 13."""
    O = "#0b0a14"
    FR, FR_HI, FR_SH = "#2bd6c6", "#9af8ee", "#178b82"
    TYRE, KNOB, RIM, SPOKE, ROTOR = "#16151d", "#2c2a36", "#b8c2d6", "#59607a", "#d3d7e2"
    BAT, BAT_HI, LED = "#2c2c3a", "#4c4c62", "#6dff8a"
    MOT, MOT_HI, MOT_ACC = "#383848", "#61617a", "#ffb347"
    SILVER, BLACK, SPRING = "#d8dce6", "#1d1c28", "#ff7a3d"

    def L(x0, y0, x1, y1, c, w=1):
        a.line(ox + x0, oy + y0, ox + x1, oy + y1, c, w)

    def on_circle(cx, r, deg):
        return ox + cx + round(math.cos(math.radians(deg)) * r), oy + round(math.sin(math.radians(deg)) * r)

    for cx in (0, 46):                      # wheels: tyre with knobs, rim, spokes, brake rotor
        a.ring(ox + cx, oy, 11, 13, O)
        a.ring(ox + cx, oy, 10, 12, TYRE)
        for deg in range(0, 360, 20):
            a.put(*on_circle(cx, 13, deg), KNOB)
        a.ring(ox + cx, oy, 9, 10, RIM)
        for dx, dy in ((9, 0), (-9, 0), (0, 9), (0, -9), (6, 6), (-6, -6), (6, -6), (-6, 6)):
            L(cx, 0, cx + dx, dy, SPOKE)
        a.ring(ox + cx, oy, 2, 4, ROTOR)
        a.disc(ox + cx, oy, 1, O)
        for deg in range(200, 340, 12):
            a.put(*on_circle(cx, 12, deg), "#3d2a3e")
        for deg in range(225, 300, 10):
            a.put(*on_circle(cx, 13, deg), rim_light)
    L(0, 0, 17, 2, O, 3)                    # chain stay, seat stay, rocker
    L(0, 0, 17, 2, FR_SH)
    L(0, 0, 11, -14, O, 3)
    L(0, 0, 11, -14, FR)
    L(11, -14, 16, -16, O, 3)
    L(11, -14, 16, -16, FR_SH)
    L(15, -16, 24, -18, O, 4)               # coil shock
    L(15, -16, 24, -18, SILVER, 2)
    for i in range(17, 23, 2):
        y = -16 - (i - 15) * 2 // 9
        a.put(ox + i, oy + y - 1, SPRING)
        a.put(ox + i, oy + y, SPRING)
        a.put(ox + i + 1, oy + y + 1, "#b8461f")
    L(17, 1, 12, -19, O, 4)                 # seat tube, dropper post, saddle
    L(17, 1, 12, -19, FR, 2)
    L(12, -19, 10, -27, O, 3)
    L(12, -19, 10, -27, BLACK)
    L(12, -20, 11, -23, SILVER)
    a.rect(ox + 4, oy - 30, ox + 14, oy - 28, O)
    a.rect(ox + 5, oy - 29, ox + 13, oy - 29, BLACK)
    a.rect(ox + 5, oy - 31, ox + 10, oy - 31, O)
    a.put(ox + 4, oy - 31, O)
    a.rect(ox + 6, oy - 30, ox + 11, oy - 30, "#3a3346")
    L(12, -18, 36, -22, O, 4)               # top tube
    L(12, -18, 36, -22, FR, 2)
    L(13, -19, 35, -23, FR_HI)
    L(38, -17, 19, 0, O, 6)                 # down tube with the battery and its charge light
    L(38, -17, 19, 0, FR, 4)
    L(36, -16, 21, -3, BAT, 2)
    L(35, -16, 22, -4, BAT_HI)
    a.put(ox + 34, oy - 13, LED)
    a.put(ox + 33, oy - 12, LED)
    L(37, -24, 39, -15, O, 4)               # head tube
    L(37, -24, 39, -15, FR, 2)
    L(37, -24, 38, -20, FR_HI)
    L(39, -15, 41, -11, O, 4)               # fork: stanchions, lowers, crown
    L(39, -15, 41, -11, SILVER, 2)
    L(41, -11, 46, 0, O, 4)
    L(41, -11, 46, 0, BLACK, 2)
    a.rect(ox + 37, oy - 16, ox + 41, oy - 15, O)
    a.rect(ox + 38, oy - 16, ox + 40, oy - 16, FR_SH)
    L(37, -24, 41, -25, O, 3)               # stem, riser bar, grip, display
    L(37, -24, 41, -25, BLACK)
    L(41, -25, 39, -28, O, 3)
    L(41, -25, 39, -28, BLACK)
    a.rect(ox + 37, oy - 30, ox + 40, oy - 28, O)
    a.rect(ox + 38, oy - 29, ox + 39, oy - 29, "#3a3346")
    a.rect(ox + 42, oy - 29, ox + 45, oy - 26, O)
    a.rect(ox + 43, oy - 28, ox + 44, oy - 27, "#5ee7ff")
    a.rect(ox + 12, oy - 4, ox + 24, oy + 6, O)     # mid-drive motor
    a.rect(ox + 13, oy - 3, ox + 23, oy + 5, MOT)
    a.rect(ox + 13, oy - 3, ox + 23, oy - 3, MOT_HI)
    a.rect(ox + 13, oy - 3, ox + 13, oy + 4, MOT_HI)
    a.rect(ox + 15, oy + 3, ox + 21, oy + 3, MOT_ACC)
    for x, y in ((12, -4), (24, -4), (12, 6), (24, 6)):
        a.put(ox + x, oy + y, CLEAR)
    a.ring(ox + 18, oy + 2, 2, 4, "#8890a4")         # chainring, crank, pedal
    a.disc(ox + 18, oy + 2, 1, O)
    L(18, 2, 22, 9, O, 3)
    L(18, 2, 22, 9, BLACK)
    a.rect(ox + 20, oy + 9, ox + 25, oy + 10, O)
    a.rect(ox + 21, oy + 9, ox + 24, oy + 9, "#8890a4")
    L(14, -20, 34, -24, rim_light)          # sunset light on the top edges
    for x, y in ((37, -25), (6, -31), (7, -31)):
        a.put(ox + x, oy + y, rim_light)


def bikes():
    a = Art(76, 48)
    bike(a, 14, 33)
    im = a.im.crop(a.im.getbbox())
    im.save(os.path.join(HERE, "bike.png"))
    # the same bike flat in two dim tones, for the background of the roomy tabs
    m = Art(im.width, im.height)
    src = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, al = src[x, y]
            if al:
                m.put(x, y, "#25214b" if r + g + b < 120 else "#2b2656")
    m.save("bike_mark")


# ---------- widgets: small sprites the app slices into nine parts ----------
def bevel(n, outline, face, hi, sh, notch=True):
    a = Art(n, n)
    a.rect(0, 0, n - 1, n - 1, outline)
    a.rect(1, 1, n - 2, n - 2, face)
    a.rect(1, 1, n - 2, 1, hi)
    a.rect(1, 1, 1, n - 2, hi)
    a.rect(1, n - 2, n - 2, n - 2, sh)
    a.rect(n - 2, 1, n - 2, n - 2, sh)
    if notch:                               # cut corners
        for x, y in ((0, 0), (n - 1, 0), (0, n - 1), (n - 1, n - 1)):
            a.put(x, y, CLEAR)
        for x, y in ((1, 1), (n - 2, 1), (1, n - 2), (n - 2, n - 2)):
            a.put(x, y, outline)
    return a


def panel():
    """Game-window frame: dark outline, shaded gold border, dark line, face with a light top line."""
    n = 12
    a = Art(n, n)
    a.rect(0, 0, n - 1, n - 1, OUTLINE)
    a.rect(1, 1, n - 2, n - 2, GOLD)
    a.rect(1, n - 2, n - 2, n - 2, GOLD_SH)
    a.rect(n - 2, 1, n - 2, n - 2, GOLD_SH)
    a.rect(2, 2, n - 3, n - 3, OUTLINE)
    a.rect(3, 3, n - 4, n - 4, FACE)
    a.rect(3, 3, n - 4, 3, LINE)
    for x, y in ((0, 0), (n - 1, 0), (0, n - 1), (n - 1, n - 1)):
        a.put(x, y, CLEAR)
    for x, y in ((1, 1), (n - 2, 1), (1, n - 2), (n - 2, n - 2)):
        a.put(x, y, OUTLINE)
    return a


def tab(selected):
    n = 12
    face, hi = (FACE, GOLD) if selected else ("#2b2660", "#6a62b8")
    a = Art(n, n)
    a.rect(0, 0, n - 1, n - 1, OUTLINE)
    a.rect(1, 1, n - 2, n - 1, hi)
    a.rect(2, 2, n - 3, n - 1, OUTLINE if selected else face)
    a.rect(3, 3, n - 4, n - 1, face)
    a.put(0, 0, CLEAR)
    a.put(n - 1, 0, CLEAR)
    a.put(1, 1, OUTLINE)
    a.put(n - 2, 1, OUTLINE)
    if selected:                            # open at the bottom, into the page
        a.rect(2, n - 1, n - 3, n - 1, face)
    return a


def check(on, disabled=False, tick="#6dff8a"):
    a = Art(8, 8)
    a.rect(0, 0, 7, 7, "#3d3870" if disabled else "#8a80e0")
    a.rect(1, 1, 6, 6, "#25233f" if disabled else WELL)
    a.rect(1, 1, 6, 1, "#05040d")
    a.rect(1, 1, 1, 6, "#05040d")
    if on:
        for x, y in ((2, 4), (3, 5), (4, 4), (5, 3), (6, 2), (2, 3), (3, 4), (4, 3), (5, 2)):
            a.put(x, y, "#5a577e" if disabled else tick)
    return a


def radio(on, disabled=False):
    a = Art(9, 9)
    for y in range(9):
        half = 4 - abs(4 - y)
        for x in range(4 - half, 5 + half):
            edge = x in (4 - half, 4 + half) or y in (0, 8)
            a.put(x, y, ("#3d3870" if disabled else "#8a80e0") if edge else ("#25233f" if disabled else WELL))
    if on:
        for y in range(2, 7):
            half = 2 - abs(4 - y)
            a.rect(4 - half, y, 4 + half, y, "#5a577e" if disabled else GOLD)
        if not disabled:
            a.put(4, 3, "#fff6c8")
    return a


def caution():
    """Warning sign for the banner's backup notice."""
    a = Art(11, 10)
    for y in range(10):
        half = y // 2 + (1 if y >= 1 else 0)
        for x in range(5 - half, 6 + half):
            a.put(x, y, "#120a04" if x in (5 - half, 5 + half) or y == 9 else "#ffb02e")
    a.rect(5, 3, 5, 6, "#120a04")
    a.put(5, 8, "#120a04")
    return a


def speaker(muted):
    """Speaker with sound waves, or with a red cross when the music is muted."""
    a = Art(11, 9)
    body = "#ffcf5a"
    a.rect(1, 3, 2, 5, body)
    for i in range(4):                      # the cone widens to the right
        a.rect(3 + i, 3 - i, 3 + i, 5 + i, body)
    if muted:
        for i in range(4):
            a.put(7 + i, 2 + i, "#ff5a6e")
            a.put(10 - i, 2 + i, "#ff5a6e")
    else:
        a.rect(8, 3, 8, 5, body)
        a.put(9, 1, body)
        a.rect(10, 2, 10, 6, body)
        a.put(9, 7, body)
    return a


def sign(plus):
    a = Art(7, 7)
    a.rect(0, 2, 6, 4, OUTLINE)
    a.rect(1, 3, 5, 3, GOLD)
    if plus:
        a.rect(2, 0, 4, 6, OUTLINE)
        a.rect(3, 1, 3, 5, GOLD)
        a.rect(1, 3, 5, 3, GOLD)
    return a


def meter(level):
    """Five bars rising left to right, the first `level` of them lit."""
    a = Art(14, 7)
    lit = ("#ffe28a", "#ffcf5a", "#ffb347", "#ff9b4a", "#ff7148")
    for i in range(5):
        x, h = i * 3, 3 + i
        a.rect(x, 7 - h, x + 1, 6, lit[i] if i < level else "#3a3470")
    return a


def widgets():
    speaker(False).save("speaker")
    speaker(True).save("speaker_muted")
    sign(False).save("minus")
    sign(True).save("plus")
    for level in range(1, 6):
        meter(level).save("volume%d" % level)
    panel().save("panel")
    tab(False).save("tab")
    tab(True).save("tab_selected")
    caution().save("caution")
    for name, colors in (("button", ("#3b3577", "#7a70d6", "#1a1736")),
                         ("button_active", ("#4b43a3", "#9a90f0", "#221e4a")),
                         ("button_pressed", ("#2a255a", "#14122c", "#5c54b0")),
                         ("button_disabled", ("#2a2747", "#3a3760", "#1e1c36")),
                         ("accent", ("#e8602f", "#ffb07a", "#8e2f14")),
                         ("accent_active", ("#ff7a3d", "#ffd0a0", "#a83a18")),
                         ("accent_pressed", ("#b8461f", "#6e2410", "#ff9a66")),
                         ("accent_disabled", ("#4a3040", "#5e4050", "#2e1d28"))):
        bevel(10, OUTLINE, *colors).save(name)
    bevel(8, OUTLINE, WELL, "#05040d", "#3d3870", notch=False).save("field")
    bevel(8, "#5ee7ff", WELL, "#05040d", "#3d3870", notch=False).save("field_focus")
    bevel(8, OUTLINE, "#1c1a36", "#14122a", "#2e2b52", notch=False).save("field_disabled")
    check(False).save("check")
    check(True).save("check_on")
    check(False, True).save("check_disabled")
    check(True, True).save("check_on_disabled")
    check(True, tick="#ff5a6e").save("check_on_risky")
    radio(False).save("radio")
    radio(True).save("radio_on")
    radio(False, True).save("radio_disabled")
    radio(True, True).save("radio_on_disabled")


# ---------- the app's icon: the eMTB in front of the sunset ----------
def badge(n, gold):
    """Square icon background, n art pixels: dark rounded frame (and a gold line inside it on
    the large icon), dithered sunset sky with the sun, ground at the bottom. Returns the art
    and the ground row the tyres stand on."""
    a = Art(n, n)
    ground = n - max(3, n // 8)
    sky = [SKY[1], SKY[3], SKY[4], SKY[5], SKY[6], SKY[7], SKY[8]]
    band = max(1, (ground - 1) // (len(sky) - 1))
    for i in range(len(sky) - 1):
        if n > 16:
            dither(a, 1 + i * band, ground if i == len(sky) - 2 else 1 + (i + 1) * band, sky[i], sky[i + 1])
    if n <= 16:                             # too small for a dither: three plain bands
        for y in range(1, ground):
            a.rect(0, y, n - 1, y, SKY[2] if y < n // 3 else SKY[4] if y < 2 * n // 3 else SKY[6])
    sr = max(2, n // 6)
    sx, sy = n // 2, ground - sr - max(1, n // 10)
    if n > 16:                              # at 16 pixels the sun would only blur the bike
        a.disc(sx, sy, sr + 1, P["sun2"])
        a.disc(sx, sy, sr, P["sun"])
    if n >= 32:
        for k, y in enumerate(range(sy + 2, sy + sr + 2, 3)):
            for x in range(sx - sr - 1, sx + sr + 2):
                if a.get(x, y)[:3] in (rgba(P["sun"])[:3], rgba(P["sun2"])[:3]):
                    a.put(x, y, P["sun_gap"])
        rnd = random.Random(5)
        for _ in range(n // 4):
            a.put(rnd.randrange(2, n - 2), rnd.randrange(2, n // 3), P["star"] if rnd.random() < 0.5 else P["star2"])
    for y in range(ground, n):
        for x in range(n):
            a.put(x, y, ground_px(x, y) if n >= 32 else P["ground"])
    a.rect(0, ground - 1, n - 1, ground - 1, P["tuft2"])
    r = max(1, n // 12)                     # rounded corners
    for y in range(n):
        for x in range(n):
            dx = max(r - x, x - (n - 1 - r), 0)
            dy = max(r - y, y - (n - 1 - r), 0)
            if dx * dx + dy * dy > r * r:
                a.put(x, y, CLEAR)
            elif x in (0, n - 1) or y in (0, n - 1) or dx * dx + dy * dy > (r - 1) * (r - 1) and (dx or dy):
                a.put(x, y, OUTLINE)
            elif gold and (x in (1, n - 2) or y in (1, n - 2) or dx * dx + dy * dy > (r - 2) * (r - 2) and (dx or dy)):
                a.put(x, y, GOLD)
    return a, ground


def mini_bike(a, n, ground):
    """The same eMTB drawn small for the 16, 24 and 32 pixel icons: outlined teal frame, the
    battery in the down tube, the motor at the bottom bracket, fork, saddle, bar, display."""
    O, FR, FR_HI, TYRE, RIM = "#0b0a14", "#2bd6c6", "#9af8ee", "#2c2a36", "#b8c2d6"
    k = n / 32
    q = lambda v: round(v * k)
    wr = 4 if n < 32 else 5                 # wheel radius
    ry = ground - wr - 1                    # axles; the tyres stand on the ground row
    span = q(17)                            # wheelbase
    rx = (n - span) // 2
    fx = rx + span
    bb = (rx + q(7), ry + (n > 16))         # bottom bracket
    seat = (rx + q(4), ry - q(9))
    head = (fx - q(3), ry - q(10))
    big = n >= 24
    for cx in (rx, fx):                     # wheels
        a.ring(cx, ry, wr - 1, wr, O)
        if big:
            a.ring(cx, ry, wr - 2, wr - 1, TYRE)
            a.ring(cx, ry, wr - 3, wr - 2, RIM)
        else:
            a.ring(cx, ry, wr - 2, wr - 1, RIM)
        a.put(cx, ry, O)
    tubes = [((rx, ry), bb, FR, 1), ((rx, ry), seat, FR, 1), (bb, seat, FR, 1), (seat, head, FR, 1),
             (head, bb, FR, 2 if big else 1)]
    fork = (head, (fx, ry), "#d8dce6", 1)
    for (x0, y0), (x1, y1), c, w in tubes + [fork]:        # dark outline first, colour on top
        a.line(x0, y0, x1, y1, O, w + (2 if big else 0))
    for (x0, y0), (x1, y1), c, w in tubes + [fork]:
        a.line(x0, y0, x1, y1, c, w)
    if big:
        a.line(seat[0] + 1, seat[1] - 1, head[0] - 1, head[1] - 1, FR_HI)
        mx, my = (head[0] + bb[0]) // 2, (head[1] + bb[1]) // 2
        a.line(head[0] - 1, head[1] + 2, bb[0] + 2, bb[1] - 2, "#2c2c3a")   # battery
        a.put(mx, my, "#6dff8a")
    m = 2 if big else 1                     # motor
    a.rect(bb[0] - m, bb[1] - m, bb[0] + m, bb[1] + m, O)
    a.rect(bb[0] - m + 1, bb[1] - m + 1, bb[0] + m - 1 + (not big), bb[1] + m - 1 + (not big), "#61617a")
    if big:
        a.put(bb[0], bb[1] + m, "#ffb347")
    sx, sy = seat                           # post and saddle
    a.line(sx, sy, sx - 1, sy - q(3), O)
    a.rect(sx - q(3), sy - q(3) - 1, sx + 1, sy - q(3) - 1 + big, O)
    hx, hy = head                           # stem, bar and display
    a.line(hx, hy, hx + 1, hy - q(3), O)
    a.rect(hx - 1, hy - q(3) - 1, hx + 2, hy - q(3) - 1 + big, O)
    if big:
        a.put(hx + 2, hy - q(3), "#5ee7ff")


def tiny_bike(a):
    """The eMTB at 16 pixels, placed pixel by pixel (the badge's tyres stand on row 13)."""
    O, FR, RIM, SIL, MOT = "#0b0a14", "#2bd6c6", "#b8c2d6", "#d8dce6", "#61617a"
    for cx in (4, 11):                      # wheels: dark tyre, light rim, hub
        a.ring(cx, 10, 2, 3, O)
        a.ring(cx, 10, 1, 2, RIM)
        a.put(cx, 10, O)
    for x in range(5, 12):                  # top tube
        a.put(x, 5, FR)
    for x, y in ((6, 6), (6, 7), (7, 8), (10, 6), (9, 7), (8, 8), (5, 10), (5, 9)):
        a.put(x, y, FR)                     # seat tube, down tube, stays
    for y in range(6, 10):                  # fork
        a.put(11, y, SIL)
    a.rect(6, 9, 8, 10, MOT)                # motor
    a.put(7, 11, "#ffb347")
    a.rect(3, 3, 5, 3, O)                   # saddle and post
    a.put(5, 4, O)
    a.rect(11, 3, 13, 3, O)                 # bar, stem and display
    a.put(11, 4, O)
    a.put(13, 2, "#5ee7ff")


def icon():
    """icon.ico (16-256 pixels, for the exe) and icon_N.png (for the window): the large ones
    show the header's eMTB in front of the sunset, the small ones a simplified one."""
    bike_im = Image.open(os.path.join(HERE, "bike.png"))
    a, ground = badge(85, gold=True)
    a.im.alpha_composite(bike_im, ((85 - bike_im.width) // 2, ground - bike_im.height + 1))
    big = Image.new("RGBA", (256, 256), CLEAR)
    big.paste(a.im.resize((255, 255), Image.NEAREST), (0, 0))
    images = {256: big}
    for n in (128, 64, 48):
        images[n] = big.resize((n, n), Image.LANCZOS)
    for n in (32, 24, 16):
        a, ground = badge(n, gold=False)
        if n == 16:
            tiny_bike(a)
        else:
            mini_bike(a, n, ground)
        images[n] = a.im
    for n in (16, 32, 48, 256):
        images[n].save(os.path.join(HERE, "icon_%d.png" % n))
    order = sorted(images, reverse=True)
    images[256].save(os.path.join(HERE, "icon.ico"), sizes=[(n, n) for n in order],
                     append_images=[images[n] for n in order[1:]])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--title-font", required=True, help="PressStart2P-Regular.ttf")
    a = ap.parse_args()
    sky_strip()
    ground_tile()
    title(a.title_font)
    bikes()
    widgets()
    icon()


if __name__ == "__main__":
    main()
