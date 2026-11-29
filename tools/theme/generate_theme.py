#!/usr/bin/env python3
"""Generate the MiyooMeeni default theme.

All artwork is drawn from code so the theme can be restyled by editing the
palette below and re-running:

    python3 tools/theme/generate_theme.py [output_dir]

Default output: static/dist/Themes/MiyooMeeni (copied to SD:/Themes).
Requires Pillow.
"""

import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "static/dist/Themes/MiyooMeeni")
FONT = os.path.join(ROOT, "static/build/miyoo/app/BPreplayBold.otf")

# ------------------------------------------------------------------ palette --
BG = (14, 22, 38)          # deep navy
BG2 = (24, 36, 58)         # raised surface
BG3 = (34, 50, 78)         # card / selection base
LINE = (52, 72, 104)
TEXT = (236, 241, 248)
MUTED = (122, 140, 168)
ACCENT = (255, 112, 87)    # coral
ACCENT2 = (61, 219, 180)   # mint
WARN = (255, 196, 61)
DANGER = (240, 72, 72)

SS = 4  # supersampling factor


def font(size):
    return ImageFont.truetype(FONT, size)


class Canvas:
    """Draw at SS x resolution, downsample on save (cheap anti-aliasing)."""

    def __init__(self, w, h, bg=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.im)

    def s(self, v):
        if isinstance(v, (tuple, list)):
            return [x * SS for x in v]
        return v * SS

    def rrect(self, box, r, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self.s(box), radius=self.s(r), fill=fill,
                                 outline=outline, width=int(self.s(width)) if outline else 0)

    def rect(self, box, fill):
        self.d.rectangle(self.s(box), fill=fill)

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self.s(box), fill=fill, outline=outline,
                       width=int(self.s(width)) if outline else 0)

    def line(self, pts, fill, width=1):
        self.d.line(self.s([c for p in pts for c in p]), fill=fill, width=int(self.s(width)),
                    joint="curve")
        for p in (pts[0], pts[-1]):  # round caps
            r = width / 2
            self.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=fill)

    def arc(self, box, start, end, fill, width):
        self.d.arc(self.s(box), start, end, fill=fill, width=int(self.s(width)))

    def poly(self, pts, fill=None, outline=None, width=1):
        self.d.polygon(self.s([c for p in pts for c in p]), fill=fill)
        if outline:
            self.line(list(pts) + [pts[0]], outline, width)

    def text(self, xy, txt, size, fill, anchor="mm"):
        self.d.text(self.s(xy), txt, font=font(self.s(size)), fill=fill, anchor=anchor)

    def gradient(self, box, top, bottom):
        x0, y0, x1, y1 = self.s(box)
        for y in range(y0, y1):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.d.line([(x0, y), (x1, y)], fill=c)

    def image(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)

    def save(self, name, mode="RGBA"):
        path = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = self.image()
        if mode == "RGB":
            im = im.convert("RGB")
        im.save(path, optimize=True)


def blank(name, w, h, mode="RGBA"):
    c = Canvas(w, h)
    c.save(name, mode)


# --------------------------------------------------------------- backgrounds -

def background(w=640, h=480):
    c = Canvas(w, h, BG + (255,))
    c.gradient((0, 0, w, h), (18, 28, 48), (10, 16, 28))
    # subtle diagonal accent bands
    for i, col in enumerate([(255, 112, 87, 18), (61, 219, 180, 14)]):
        layer = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        off = (i * 90 + 380) * SS
        ld.polygon([(off, h * SS), (off + 120 * SS, h * SS),
                    (off + 420 * SS, 0), (off + 300 * SS, 0)], fill=col)
        c.im.alpha_composite(layer)
    return c


def card(c, box, selected):
    x0, y0, x1, y1 = box
    if selected:
        shadow = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle(c.s((x0 + 2, y0 + 6, x1 + 2, y1 + 6)), radius=c.s(18),
                             fill=(0, 0, 0, 120))
        shadow = shadow.filter(ImageFilter.GaussianBlur(6 * SS))
        c.im.alpha_composite(shadow)
        c.rrect(box, 18, fill=BG3)
        c.rrect(box, 18, outline=ACCENT, width=3)
    else:
        c.rrect(box, 18, fill=BG2 + (230,))


# -------------------------------------------------------------- menu icons ---
# Each draws a glyph centered at (cx, cy) inside roughly an 84px square.

def g_grid(c, cx, cy, col):
    s, gap = 22, 8
    for r in range(3):
        for k in range(3):
            x = cx - (3 * s + 2 * gap) / 2 + k * (s + gap)
            y = cy - (3 * s + 2 * gap) / 2 + r * (s + gap)
            c.rrect((x, y, x + s, y + s), 6, outline=col, width=4)


def star_pts(cx, cy, ro, ri, n=5):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = -math.pi / 2 + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def g_star(c, cx, cy, col):
    c.poly(star_pts(cx, cy + 3, 46, 20), outline=col, width=5)


def g_gamepad(c, cx, cy, col):
    c.rrect((cx - 48, cy - 26, cx + 48, cy + 30), 26, outline=col, width=5)
    # d-pad
    c.line([(cx - 30, cy + 2), (cx - 12, cy + 2)], col, 6)
    c.line([(cx - 21, cy - 7), (cx - 21, cy + 11)], col, 6)
    # buttons
    for dx, dy in ((18, 6), (30, -4)):
        c.ellipse((cx + dx - 5, cy + dy - 5, cx + dx + 5, cy + dy + 5), fill=col)


def g_clock(c, cx, cy, col):
    r = 40
    c.arc((cx - r, cy - r, cx + r, cy + r), -60, 250, col, 5)
    # arrow head at start of arc
    a = math.radians(-60)
    px, py = cx + r * math.cos(a), cy + r * math.sin(a)
    c.poly([(px - 4, py - 14), (px + 12, py - 2), (px - 6, py + 8)], fill=col)
    c.line([(cx, cy - 22), (cx, cy), (cx + 16, cy + 10)], col, 6)


def g_retro(c, cx, cy, col):
    # stylised "space invader" for RetroArch
    px = 8
    pat = ["..X.....X..",
           "...X...X...",
           "..XXXXXXX..",
           ".XX.XXX.XX.",
           "XXXXXXXXXXX",
           "X.XXXXXXX.X",
           "X.X.....X.X",
           "...XX.XX..."]
    w = len(pat[0]) * px
    h = len(pat) * px
    for r, row in enumerate(pat):
        for k, ch in enumerate(row):
            if ch == "X":
                x = cx - w / 2 + k * px
                y = cy - h / 2 + r * px
                c.rect((x, y, x + px - 1, y + px - 1), col)


def gear(c, cx, cy, r, teeth, col, width):
    pts = []
    for i in range(teeth * 4):
        a = i * 2 * math.pi / (teeth * 4)
        rr = r + 7 if (i % 4) in (1, 2) else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts, outline=col, width=width)
    c.ellipse((cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42),
              outline=col, width=width)


def g_gear(c, cx, cy, col):
    gear(c, cx + 8, cy + 8, 28, 8, col, 5)
    gear(c, cx - 26, cy - 26, 14, 6, col, 4)


MENU = {
    "app": g_grid,
    "favorite": g_star,
    "game": g_gamepad,
    "recent": g_clock,
    "retroarch": g_retro,
    "setting": g_gear,
}


def menu_icons():
    for name, glyph in MENU.items():
        for sel in (False, True):
            c = Canvas(156, 328)
            card(c, (8, 14, 148, 314), sel)
            glyph(c, 78, 150, ACCENT if sel else MUTED)
            c.save(f"skin/ic-{name}-{'f' if sel else 'n'}.png")


# ------------------------------------------------------------- small icons ---

def battery(name, w, h, level, col, charging=False):
    c = Canvas(w, h)
    bw = w * 0.82
    pad = max(2, h // 12)
    c.rrect((pad, pad * 2, bw, h - pad * 2), h * 0.18, outline=TEXT, width=max(2, h // 14))
    c.rrect((bw + 1, h * 0.38, w - pad, h * 0.62), 2, fill=TEXT)
    inner = (pad * 3, pad * 4, bw - pad * 2, h - pad * 4)
    if level > 0:
        fw = (inner[2] - inner[0]) * level
        c.rrect((inner[0], inner[1], inner[0] + fw, inner[3]), h * 0.1, fill=col)
    if charging:
        mx, my = bw / 2 + pad, h / 2
        c.poly([(mx + 4, my - h * 0.32), (mx - 8, my + 2), (mx, my + 2),
                (mx - 4, my + h * 0.32), (mx + 8, my - 2), (mx, my - 2)], fill=WARN)
    c.save(name)


def wifi(name, size, bars, col=TEXT, dim=LINE):
    c = Canvas(size, size)
    cx, cy = size / 2, size * 0.78
    for i in range(1, 4):
        r = size * 0.18 * i + size * 0.06
        c.arc((cx - r, cy - r, cx + r, cy + r), 225, 315, col if bars > i else dim, size / 11)
    c.ellipse((cx - size * 0.07, cy - size * 0.07, cx + size * 0.07, cy + size * 0.07),
              fill=col if bars > 0 else dim)
    return c


def simple_icon(name, size, draw, w=None, h=None):
    c = Canvas(w or size, h or size)
    draw(c, size)
    c.save(name)


def i_info(c, s):
    c.ellipse((3, 3, s - 3, s - 3), outline=TEXT, width=4)
    c.line([(s / 2, s * 0.45), (s / 2, s * 0.72)], TEXT, 5)
    c.ellipse((s / 2 - 3, s * 0.27 - 3, s / 2 + 3, s * 0.27 + 3), fill=TEXT)


def i_reset(c, s):
    c.arc((6, 6, s - 6, s - 6), -30, 270, TEXT, 4)
    c.poly([(s / 2 - 2, 0), (s / 2 + 12, 6), (s / 2 - 2, 13)], fill=TEXT)


def i_brightness(c, s):
    m = s / 2
    c.ellipse((m - 9, m - 9, m + 9, m + 9), outline=TEXT, width=4)
    for i in range(8):
        a = i * math.pi / 4
        c.line([(m + 15 * math.cos(a), m + 15 * math.sin(a)),
                (m + 21 * math.cos(a), m + 21 * math.sin(a))], TEXT, 4)


def i_key(c, s):
    m = s / 2
    c.ellipse((4, 4, s - 4, s - 4), outline=TEXT, width=4)
    c.ellipse((m - 9, m - 9, m + 9, m + 9), fill=TEXT)


def i_lang(c, s):
    m = s / 2
    c.ellipse((4, 4, s - 4, s - 4), outline=TEXT, width=4)
    c.d.ellipse(c.s((m - 9, 4, m + 9, s - 4)), outline=TEXT, width=c.s(3))
    c.line([(6, m), (s - 6, m)], TEXT, 3)


def i_power(c, s):
    m = s / 2
    c.arc((6, 8, s - 6, s - 4), -50, 230, TEXT, 4)
    c.line([(m, 4), (m, m)], TEXT, 4)


def i_sound(c, s):
    c.poly([(6, s * 0.38), (16, s * 0.38), (28, s * 0.2), (28, s * 0.8), (16, s * 0.62),
            (6, s * 0.62)], fill=TEXT)
    c.arc((18, 14, s - 6, s - 14), -45, 45, TEXT, 4)


def i_theme(c, s):
    m = s / 2
    c.ellipse((4, 4, s - 4, s - 4), fill=TEXT)
    for i, col in enumerate([ACCENT, ACCENT2, WARN, BG]):
        a = -math.pi / 2 + i * math.pi / 2.3
        x, y = m + 11 * math.cos(a), m + 11 * math.sin(a)
        c.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)


def i_folder(c, s):
    c.rrect((6, 14, 26, 22), 3, fill=ACCENT)
    c.rrect((6, 18, s - 6, s - 10), 5, fill=ACCENT)


def i_check(c, s):
    c.ellipse((4, 4, s - 4, s - 4), fill=ACCENT2)
    c.line([(s * 0.3, s * 0.52), (s * 0.45, s * 0.66), (s * 0.72, s * 0.36)], BG, 5)


def i_lock(c, s):
    c.arc((s * 0.3, 6, s * 0.7, s * 0.6), 180, 360, TEXT, 4)
    c.rrect((s * 0.22, s * 0.42, s * 0.78, s - 6), 5, fill=TEXT)


def i_hotspot(c, s):
    m = s / 2
    c.ellipse((m - 4, m - 4, m + 4, m + 4), fill=TEXT)
    c.arc((m - 11, m - 11, m + 11, m + 11), 200, 340, TEXT, 3)
    c.arc((m - 17, m - 17, m + 17, m + 17), 200, 340, TEXT, 3)
    c.line([(m, m), (m, s - 3)], TEXT, 3)


def i_arrow(direction):
    def draw(c, s):
        m = s / 2
        if direction == "left":
            c.line([(m + 4, m - 8), (m - 4, m), (m + 4, m + 8)], MUTED, 3)
        else:
            c.line([(m - 4, m - 8), (m + 4, m), (m - 4, m + 8)], MUTED, 3)
    return draw


def i_palette(c, s):
    m = s / 2
    c.ellipse((3, 3, s - 3, s - 3), fill=TEXT)
    for i, col in enumerate([ACCENT, ACCENT2, WARN]):
        a = -math.pi * 0.8 + i * 0.75
        x, y = m + 11 * math.cos(a), m + 11 * math.sin(a)
        c.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)


def i_wrench(c, s):
    c.line([(s * 0.3, s * 0.7), (s * 0.62, s * 0.38)], TEXT, 8)
    c.ellipse((s * 0.5, s * 0.15, s * 0.85, s * 0.5), outline=TEXT, width=6)


def button_badge(name, size, letter, col):
    c = Canvas(size, size)
    c.ellipse((1, 1, size - 1, size - 1), fill=col)
    c.text((size / 2, size / 2 + 1), letter, size * 0.55, BG)
    c.save(name)


def pill(name, w, h, label):
    c = Canvas(w, h)
    c.rrect((0, 0, w, h), h / 2, fill=BG3)
    c.ellipse((10, h / 2 - 5, 20, h / 2 + 5), fill=ACCENT)
    c.text((w / 2 + 8, h / 2 + 1), label, 18, TEXT)
    c.save(name)


# ----------------------------------------------------------------- device art -

def device(c, x, y, scale=1.0, labels=False):
    s = scale
    w, h = 150 * s, 230 * s
    c.rrect((x, y, x + w, y + h), 14 * s, fill=(210, 216, 226))
    c.rrect((x + 14 * s, y + 14 * s, x + w - 14 * s, y + 104 * s), 8 * s, fill=BG)
    c.rrect((x + 22 * s, y + 22 * s, x + w - 22 * s, y + 96 * s), 4 * s, fill=BG3)
    # dpad
    dx, dy = x + 40 * s, y + 150 * s
    c.rrect((dx - 22 * s, dy - 7 * s, dx + 22 * s, dy + 7 * s), 3 * s, fill=BG2)
    c.rrect((dx - 7 * s, dy - 22 * s, dx + 7 * s, dy + 22 * s), 3 * s, fill=BG2)
    # ABXY
    bx, by = x + 110 * s, y + 150 * s
    for (ox, oy), col in zip(((0, -16), (16, 0), (0, 16), (-16, 0)),
                             (ACCENT2, DANGER, WARN, (80, 140, 255))):
        cx, cy = bx + ox * s, by + oy * s
        c.ellipse((cx - 8 * s, cy - 8 * s, cx + 8 * s, cy + 8 * s), fill=col)
    # select / start
    for ox in (-14, 14):
        cx = x + w / 2 + ox * s
        c.rrect((cx - 9 * s, y + 200 * s, cx + 9 * s, y + 205 * s), 2 * s, fill=MUTED)


def device_backgrounds():
    c = background()
    device(c, 245, 125, 1.0)
    for i, yy in enumerate((180, 232, 285, 340)):
        c.line([(120, yy), (230, yy)], LINE, 2)
        c.line([(410, yy), (520, yy)], LINE, 2)
    c.save("skin/bg-keysetting.png")

    c = background()
    device(c, 120, 140, 0.9)
    c.rrect((340, 140, 540, 350), 12, fill=BG2, outline=LINE, width=2)
    for i in range(6):
        c.rect((360, 170 + i * 28, 520, 182 + i * 28), LINE)
    c.save("skin/bg-io-testing.png", "RGB")


# ---------------------------------------------------------------- the theme --

def build():
    os.makedirs(os.path.join(OUT, "skin", "extra"), exist_ok=True)

    background().save("skin/background.png", "RGB")
    menu_icons()
    device_backgrounds()

    # list rows / titles / bars
    for name, h in (("bg-list-l.png", 94), ("bg-list-s.png", 60)):
        c = Canvas(640, h, BG3 + (255,))
        c.gradient((0, 0, 640, h), (44, 62, 96), (34, 50, 78))
        c.rect((0, 0, 6, h), ACCENT)
        c.save("skin/" + name, "RGB")

    c = Canvas(640, 60)
    c.gradient((0, 0, 640, 60), (12, 19, 33), (16, 25, 42))
    c.rect((0, 58, 640, 60), (255, 112, 87, 160))
    c.save("skin/bg-title.png")

    c = Canvas(640, 60)
    c.gradient((0, 0, 640, 60), (16, 25, 42), (10, 16, 28))
    c.rect((0, 0, 640, 2), LINE)
    c.save("skin/tips-bar-bg.png")

    for name in ("gs-top-bar.png", "gs-bottom-bar.png"):
        c = Canvas(640, 40, BG + (255,))
        c.gradient((0, 0, 640, 40), (16, 25, 42), (12, 19, 33))
        c.save("skin/extra/" + name, "RGB")
    blank("skin/extra/gs-legend.png", 1, 1)

    # buttons / popups / items
    c = Canvas(232, 68)
    c.rrect((2, 2, 230, 66), 14, fill=ACCENT)
    c.save("skin/bg-button-f.png")

    c = Canvas(160, 60)
    c.rrect((2, 2, 158, 58), 12, fill=ACCENT)
    c.save("skin/bg-keysetting-f.png")

    for i, h in ((1, 70), (2, 130), (3, 190)):
        c = Canvas(320, h)
        c.rrect((0, 0, 320, h), 16, fill=BG2, outline=LINE, width=2)
        c.save(f"skin/bg-pop-menu-{i}.png")

    c = Canvas(640, 330)
    c.rrect((40, 10, 600, 320), 20, fill=BG2 + (250,), outline=LINE, width=2)
    c.save("skin/pop-bg.png")

    c = Canvas(214, 120)
    c.rrect((2, 2, 212, 118), 14, fill=BG3, outline=ACCENT, width=3)
    c.save("skin/bg-ra-list-item.png")

    c = Canvas(154, 170)
    card(c, (6, 6, 148, 162), False)
    c.save("skin/bg-game-item-n.png")
    c = Canvas(154, 170)
    card(c, (6, 6, 148, 162), True)
    c.save("skin/bg-game-item-f.png")

    c = Canvas(212, 304)
    c.rrect((4, 4, 208, 300), 16, fill=BG2)
    g_gamepad(c, 106, 152, LINE)
    c.save("skin/thumb-default.png")

    c = Canvas(256, 364)
    for x in range(256):
        a = int(255 * min(1, x / 90))
        c.d.line([(x * SS, 0), (x * SS + SS - 1, 0)], fill=BG + (a,))
    c.im = c.im.crop((0, 0, 256 * SS, SS)).resize((256 * SS, 364 * SS))
    c.d = ImageDraw.Draw(c.im)
    c.save("skin/preview-bg.png")

    # dividers / dots / numbers
    c = Canvas(640, 4)
    c.rect((20, 1, 620, 2), LINE)
    c.save("skin/div-line-h.png")
    c = Canvas(4, 360)
    c.rect((1, 10, 2, 350), LINE)
    c.save("skin/div-line-v-01.png")
    c = Canvas(24, 14)
    c.rrect((2, 3, 22, 11), 4, fill=ACCENT)
    c.save("skin/dot-a.png")
    c = Canvas(24, 14)
    c.ellipse((8, 3, 16, 11), fill=LINE)
    c.save("skin/dot-n.png")
    c = Canvas(8, 8)
    c.ellipse((0, 0, 8, 8), fill=ACCENT)
    c.save("skin/progress-dot.png")
    c = Canvas(44, 24)
    c.rrect((0, 0, 44, 24), 12, fill=BG3)
    c.save("skin/num-bg.png")
    c = Canvas(90, 14)
    for i in range(10):
        c.text((4.5 + i * 9, 7.5), str(i), 13, MUTED)
    c.save("skin/list-num.png")

    c = Canvas(208, 62)
    c.text((104, 31), "empty", 40, LINE)
    c.save("skin/Empty.png")

    c = Canvas(148, 42)
    c.text((2, 22), "Miyoo", 22, TEXT, anchor="lm")
    c.text((70, 22), "Meeni", 22, ACCENT, anchor="lm")
    c.save("skin/miyoo-topbar.png")

    # top-bar MENU hints
    pill("skin/ic-MENU.png", 105, 35, "MENU")
    pill("skin/ic-MENU+A.png", 124, 35, "MENU+A")

    # favourite mark
    c = Canvas(34, 39)
    c.poly(star_pts(17, 21, 15, 7), fill=WARN)
    c.save("skin/ic-favorite-mark.png")

    # battery
    battery("skin/power-0%-icon.png", 88, 48, 0.0, DANGER)
    battery("skin/power-20%-icon.png", 88, 48, 0.2, DANGER)
    battery("skin/power-50%-icon.png", 88, 48, 0.5, WARN)
    battery("skin/power-80%-icon.png", 88, 48, 0.8, ACCENT2)
    battery("skin/power-full-icon.png", 88, 48, 1.0, ACCENT2)
    battery("skin/ic-power-charge-100%.png", 88, 48, 1.0, ACCENT2, charging=True)
    for i in range(1, 6):
        battery(f"skin/charging-0{i}.png", 192, 96, (i - 1) / 4, ACCENT2, charging=True)

    # buttons
    button_badge("skin/icon-A-54.png", 32, "A", ACCENT)
    button_badge("skin/icon-B-54.png", 32, "B", MUTED)

    # wifi
    for i in range(1, 5):
        wifi(f"skin/icon-wifi-signal-0{i}.png", 46, i).save(f"skin/icon-wifi-signal-0{i}.png")
    wifi("x", 46, 4).save("skin/icon-setting-wifi.png")

    # settings icons
    simple_icon("skin/icon-device-info-48.png", 48, i_info)
    simple_icon("skin/icon-factory-reset-48.png", 48, i_reset, 48, 49)
    simple_icon("skin/icon-brightness-48.png", 48, i_brightness)
    simple_icon("skin/icon-key-setting-48.png", 48, i_key)
    simple_icon("skin/icon-language-48.png", 48, i_lang)
    simple_icon("skin/icon-Shutdown.png", 46, i_power, 47, 46)
    simple_icon("skin/sound-icon.png", 48, i_sound)
    simple_icon("skin/icon-theme.png", 46, i_theme)
    simple_icon("skin/icon-folder.png", 60, i_folder)
    simple_icon("skin/icon-wifi-connected.png", 48, i_check)
    simple_icon("skin/icon-wifi-locked.png", 48, i_lock)
    simple_icon("skin/icon-hotspot-wifi.png", 35, i_hotspot)
    simple_icon("skin/icon-left-arrow-24.png", 24, i_arrow("left"))
    simple_icon("skin/icon-right-arrow-24.png", 24, i_arrow("right"))
    simple_icon("skin/color.png", 44, i_palette)
    blank("skin/icon-game.png", 1, 60)

    c = Canvas(50, 44)
    i_wrench(c, 44)
    c.save("skin/fixit.png")

    c = Canvas(19, 24)
    c.poly([(2, 2), (13, 2), (17, 6), (17, 22), (2, 22)], fill=TEXT)
    c.save("skin/icon-TF.png")

    # button masks (used by the key tester)
    def mask(name, w, h, shape):
        c = Canvas(w, h)
        if shape == "circle":
            c.ellipse((1, 1, w - 1, h - 1), fill=ACCENT + (200,))
        else:
            c.rrect((1, 1, w - 1, h - 1), 5, fill=ACCENT + (200,))
        c.save(name)
    mask("skin/mask-ABXY.png", 31, 31, "circle")
    mask("skin/mask-LR.png", 39, 42, "rect")
    mask("skin/mask-cross-key.png", 28, 28, "rect")
    mask("skin/mask-insert&start.png", 28, 24, "rect")
    mask("skin/mask-menu.png", 18, 18, "circle")

    # preview shown in the theme switcher
    p = background(480, 360)
    sm = Canvas(480, 360)
    sm.im = p.im
    sm.d = ImageDraw.Draw(sm.im)
    sm.rect((0, 0, 480, 44), (12, 19, 33))
    sm.text((20, 23), "MiyooMeeni", 24, TEXT, anchor="lm")
    sm.text((240, 320), "MiyooMeeni default theme", 18, MUTED)
    img = sm.image()
    # paste real menu icons scaled down into the preview cards
    for i, name in enumerate(list(MENU)[:4]):
        ic = Image.open(os.path.join(OUT, f"skin/ic-{name}-{'f' if i == 1 else 'n'}.png"))
        ic = ic.resize((92, 194), Image.LANCZOS)
        img.paste(ic, (40 + i * 104, 80), ic)
    img.save(os.path.join(OUT, "preview.png"), optimize=True)

    font_path = "/mnt/SDCARD/miyoo/app/BPreplayBold.otf"
    hexc = lambda c: "#%02X%02X%02X" % c[:3]
    cfg = {
        "name": "MiyooMeeni",
        "author": "MiyooMeeni",
        "description": "[MiyooMeeni default theme]",
        "hideIconTitle": False,
        "batteryPercentage": {"visible": True, "color": hexc(TEXT), "onleft": True},
        "title": {"font": font_path, "size": 26, "color": hexc(TEXT)},
        "hint": {"font": font_path, "size": 40, "color": hexc(TEXT)},
        "currentpage": {"color": hexc(ACCENT)},
        "total": {"color": hexc(MUTED)},
        "grid": {"font": font_path, "grid1x4": 25, "grid3x4": 18,
                 "color": hexc(MUTED), "selectedcolor": hexc(TEXT)},
        "list": {"font": "/mnt/SDCARD/miyoo/app/wqy-microhei.ttc", "size": 25,
                 "color": hexc(TEXT)},
    }
    with open(os.path.join(OUT, "config.json"), "w") as f:
        json.dump(cfg, f, indent=4)
        f.write("\n")


if __name__ == "__main__":
    build()
    n = sum(len(f) for _, _, f in os.walk(OUT))
    print(f"wrote {n} files to {OUT}")


# ---------------------------------------------------------------- app icons --

def app_icons(root=ROOT):
    """74x74 icons for the MiyooMeeni apps (App/<name>/icon.png)."""
    # RomM Sync: two circular arrows around a cloud
    c = Canvas(74, 74)
    c.rrect((3, 3, 71, 71), 16, fill=BG3)
    c.arc((14, 14, 60, 60), 200, 340, ACCENT2, 5)
    c.arc((14, 14, 60, 60), 20, 160, ACCENT, 5)
    c.poly([(54, 22), (62, 34), (48, 33)], fill=ACCENT2)
    c.poly([(20, 52), (12, 40), (26, 41)], fill=ACCENT)
    c.ellipse((27, 30, 41, 44), fill=TEXT)
    c.ellipse((35, 27, 49, 41), fill=TEXT)
    c.rrect((24, 36, 51, 46), 5, fill=TEXT)
    c.image().save(os.path.join(root, "static/build/App/RomMSync/icon.png"), optimize=True)

    # Game Downloader: down arrow into a cartridge tray
    c = Canvas(74, 74)
    c.rrect((3, 3, 71, 71), 16, fill=BG3)
    c.line([(37, 14), (37, 42)], ACCENT, 7)
    c.poly([(24, 36), (50, 36), (37, 50)], fill=ACCENT)
    c.line([(16, 46), (16, 58), (58, 58), (58, 46)], TEXT, 5)
    c.image().save(os.path.join(root, "static/build/App/GameDownloader/icon.png"), optimize=True)


if __name__ == "__main__" and len(sys.argv) <= 1:
    app_icons()
