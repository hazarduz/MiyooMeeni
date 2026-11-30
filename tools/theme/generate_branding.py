#!/usr/bin/env python3
"""Generate MiyooMeeni system artwork (boot, installer, manual, tools).

Uses the palette and drawing helpers from generate_theme.py, so restyling the
theme there and re-running both scripts keeps everything consistent:

    python3 tools/theme/generate_theme.py
    python3 tools/theme/generate_branding.py

Writes into the repository (src/*/res, static/...). Requires Pillow.
"""

import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import generate_theme as T  # noqa: E402
from generate_theme import (ACCENT, ACCENT2, BG, BG2, BG3, LINE, MUTED,  # noqa: E402
                            TEXT, WARN, DANGER, Canvas)

ROOT = T.ROOT
EXO = os.path.join(ROOT, "static/build/miyoo/app/Exo-2-Bold-Italic.ttf")
THEME_EXTRA = os.path.join(ROOT, "static/dist/Themes/MiyooMeeni/skin/extra")
MANUAL = os.path.join(ROOT, "static/packages/App/Quick Guide/App/Manual")


def out(rel):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def save(c, rel, mode="RGBA"):
    im = c.image()
    if mode == "RGB":
        im = im.convert("RGB")
    im.save(out(rel), optimize=True)
    return im


def logo(c, cx, cy, size):
    """'MiyooMeeni' word mark centred on (cx, cy)."""
    f = T.font(c.s(size))
    w1 = c.d.textlength("Miyoo", font=f) / T.SS
    w2 = c.d.textlength("Meeni", font=f) / T.SS
    x = cx - (w1 + w2) / 2
    c.text((x, cy), "Miyoo", size, TEXT, anchor="lm")
    c.text((x + w1, cy), "Meeni", size, ACCENT, anchor="lm")


def wrap(c, text, size, width):
    f = T.font(c.s(size))
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            test = (line + " " + word).strip()
            if c.d.textlength(test, font=f) / T.SS > width and line:
                lines.append(line)
                line = word
            else:
                line = test
        lines.append(line)
    return lines


def paragraph(c, xy, text, size, fill, width, spacing=1.35):
    x, y = xy
    for line in wrap(c, text, size, width):
        c.text((x, y), line, size, fill, anchor="lm")
        y += size * spacing
    return y


def badge(c, x, cy, letter, col, size=30):
    c.ellipse((x, cy - size / 2, x + size, cy + size / 2), fill=col)
    c.text((x + size / 2, cy + 1), letter, size * 0.55, BG)
    return x + size + 8


def footer_hints(c, hints, y=446):
    x = 22
    for letter, label, col in hints:
        x = badge(c, x, y, letter, col, 34)
        c.text((x, y + 1), label, 30, TEXT, anchor="lm")
        x += T.font(c.s(30)).getlength(label) / T.SS + 34


def header(c, title, sub=None):
    c.rect((0, 0, 640, 62), (12, 19, 33))
    c.rect((0, 60, 640, 62), ACCENT + (160,))
    f = T.font(c.s(30))
    w = c.d.textlength("Miyoo", font=f) / T.SS
    c.text((20, 31), "Miyoo", 30, TEXT, anchor="lm")
    c.text((20 + w, 31), "Meeni", 30, ACCENT, anchor="lm")
    w2 = c.d.textlength("MiyooMeeni ", font=f) / T.SS
    c.text((20 + w2, 31), title, 30, MUTED, anchor="lm")
    if sub:
        w3 = c.d.textlength("MiyooMeeni " + title + " ", font=f) / T.SS
        c.text((20 + w3, 31), "- " + sub, 30, TEXT, anchor="lm")


# --------------------------------------------------------------- boot/power --

def power_screen(title, glyphs):
    c = T.background()
    c.rect((0, 0, 640, 44), (12, 19, 33))
    c.text((20, 22), title, 22, TEXT, anchor="lm")
    n = len(glyphs)
    xs = [320] if n == 1 else [230, 410]
    for x, g in zip(xs, glyphs):
        c.ellipse((x - 58, 182, x + 58, 298), outline=ACCENT, width=5)
        g(c, x, 240)
    if n == 2:
        c.text((320, 240), "+", 50, TEXT)
    return c


def g_power(c, x, y):
    c.arc((x - 26, y - 22, x + 26, y + 30), -50, 230, TEXT, 6)
    c.line([(x, y - 30), (x, y)], TEXT, 6)


def g_save(c, x, y):
    c.rrect((x - 26, y - 26, x + 26, y + 26), 6, outline=TEXT, width=5)
    c.rect((x - 14, y - 24, x + 12, y - 8), TEXT)
    c.rrect((x - 16, y + 4, x + 16, y + 24), 3, fill=TEXT)


def boot_screens():
    c = T.background()
    logo(c, 320, 225, 64)
    c.text((320, 285), "custom firmware for Miyoo Mini", 20, MUTED)
    boot = save(c, "src/bootScreen/res/bootScreen.png", "RGB")
    boot.save(os.path.join(THEME_EXTRA, "bootScreen.png"), optimize=True)

    for name, title, glyphs in (
            ("Screen_Off", "Shutting down ...", [g_power]),
            ("Screen_Off_Save", "Saving progress ...", [g_save, g_power]),
            ("splash-saving", "Saving progress ...", [g_save])):
        im = save(power_screen(title, glyphs), f"src/bootScreen/res/{name}.png", "RGB")
        im.save(os.path.join(THEME_EXTRA, f"{name}.png"), optimize=True)

    c = T.background()
    c.rrect((220, 190, 400, 290), 16, outline=TEXT, width=8)
    c.rrect((404, 220, 422, 260), 4, fill=TEXT)
    c.rrect((236, 206, 270, 274), 6, fill=DANGER)
    c.poly([(330, 196), (346, 196), (344, 258), (332, 258)], fill=WARN)
    c.ellipse((330, 266, 346, 282), fill=WARN)
    c.text((320, 330), "Battery low - please charge", 24, TEXT)
    im = save(c, "src/bootScreen/res/lowBat.png", "RGB")
    im.save(os.path.join(THEME_EXTRA, "lowBat.png"), optimize=True)


# ---------------------------------------------------------------- installer --

SLIDES = [
    (T.g_star, "Welcome to MiyooMeeni",
     "Your games, your saves, your theme. Sit back while everything is set up."),
    (T.g_clock, "GameSwitcher",
     "Tap MENU in a game to jump between your recent games instantly."),
    (T.g_gear, "Tweaks",
     "Apps > Tweaks has every setting and tool you need to make it your own."),
    (T.g_grid, "Button shortcuts",
     "Launch GameSwitcher from anywhere and set custom actions for X and Y."),
    (T.g_gamepad, "Game List Options",
     "Press Y in a game list for per-game options, cores and tools."),
    (None, "RomM Sync",
     "Apps > RomM Sync keeps your saves in step with your RomM server and "
     "downloads games from it."),
    (None, "Game Downloader",
     "Drop downloader scripts into App/GameDownloader/scripts and run them "
     "from Apps."),
    (T.g_retro, "Netplay and box art",
     "Play online with friends and scrape box art for whole game lists over Wi-Fi."),
    (None, "Network services",
     "Hotspot, Samba, SSH, FTP and a web file manager - all in Tweaks > Network."),
]


def g_sync(c, x, y, col):
    c.arc((x - 30, y - 30, x + 30, y + 30), 200, 340, ACCENT2, 6)
    c.arc((x - 30, y - 30, x + 30, y + 30), 20, 160, col, 6)
    c.poly([(x + 24, y - 22), (x + 34, y - 4), (x + 14, y - 6)], fill=ACCENT2)
    c.poly([(x - 24, y + 22), (x - 34, y + 4), (x - 14, y + 6)], fill=col)


def g_download(c, x, y, col):
    c.line([(x, y - 28), (x, y + 6)], col, 8)
    c.poly([(x - 18, y), (x + 18, y), (x, y + 18)], fill=col)
    c.line([(x - 28, y + 14), (x - 28, y + 28), (x + 28, y + 28), (x + 28, y + 14)], TEXT, 6)


def g_wifi(c, x, y, col):
    for i, r in enumerate((14, 28, 42)):
        c.arc((x - r, y + 18 - r, x + r, y + 18 + r), 225, 315, col, 6)
    c.ellipse((x - 6, y + 12, x + 6, y + 24), fill=col)


SPECIAL = {"RomM Sync": g_sync, "Game Downloader": g_download, "Network services": g_wifi}


def install_slides():
    for i, (glyph, title, body) in enumerate(SLIDES):
        c = T.background()
        logo(c, 320, 74, 34)
        c.rrect((60, 130, 580, 350), 22, fill=BG2 + (245,), outline=LINE, width=2)
        c.rrect((84, 178, 204, 298), 20, fill=BG3)
        (SPECIAL.get(title) or glyph)(c, 144, 238, ACCENT)
        c.text((228, 182), title, 28, ACCENT, anchor="lm")
        paragraph(c, (228, 226), body, 20, TEXT, 330)
        c.text((548, 330), f"{i + 1}/{len(SLIDES)}", 16, MUTED, anchor="rm")
        save(c, f"src/installUI/res/installSlide{i}.png", "RGB")

    c = T.background()
    logo(c, 320, 210, 72)
    c.text((320, 272), "Installing ...", 24, MUTED)
    save(c, "src/installUI/res/waitingBG.png", "RGB")

    c = Canvas(656, 10, ACCENT + (255,))
    for x in range(-20, 676, 16):
        c.poly([(x, 10), (x + 8, 10), (x + 18, 0), (x + 10, 0)], fill=(255, 150, 128))
    save(c, "src/installUI/res/progress_stripes.png", "RGB")

    # firmware too old
    c = T.background()
    header(c, "information")
    c.text((320, 170), "Firmware 20220419 not detected", 30, TEXT)
    c.text((320, 212), "The installation can't continue.", 22, MUTED)
    c.text((320, 286), "Latest Miyoo firmware:", 20, TEXT)
    c.text((320, 316), "https://lemiyoo.cn/upgrade/mini/", 20, ACCENT2)
    footer_hints(c, [("A", "NEXT", ACCENT)])
    save(c, "static/dist/miyoo/app/.tmp_update/res/firmware.png")

    c = T.background()
    header(c, "installer")
    c.text((320, 170), "Installation complete!", 34, TEXT)
    c.text((320, 214), "Press A and wait for the device to turn off.", 22, MUTED)
    c.rrect((70, 270, 570, 350), 14, fill=BG2, outline=WARN, width=2)
    c.text((320, 298), "IMPORTANT: MiyooMeeni needs the .tmp_update", 18, WARN)
    c.text((320, 324), "folder - do not delete it.", 18, WARN)
    footer_hints(c, [("A", "END", ACCENT)])
    save(c, "static/dist/miyoo/app/.tmp_update/res/install_complete.png")


# ------------------------------------------------------------------- manual --

def manual():
    os.makedirs(MANUAL, exist_ok=True)

    c = T.background()
    header(c, "guide")
    c.text((320, 150), "Thank you", 44, TEXT)
    heart = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
    px = 14
    for r, row in enumerate(heart):
        for k, ch in enumerate(row):
            if ch == "X":
                x = 320 - 3.5 * px + k * px
                y = 200 + r * px
                c.rect((x, y, x + px - 2, y + px - 2), ACCENT)
    c.text((320, 330), "enjoy your MiyooMeeni!", 32, TEXT)
    footer_hints(c, [("A", "NEXT", ACCENT), ("B", "EXIT", MUTED)])
    save(c, os.path.join(MANUAL, "page1.png"), "RGB")

    c = T.background()
    header(c, "guide")
    cols = [
        ("Games", T.g_gamepad, ["50+ verified systems", "Instant resume",
                                "Auto saves and loads", "Ports collection"]),
        ("Expert", T.g_retro, ["50+ experimental cores", "Toggle expert mode"]),
        ("Apps", T.g_grid, ["RomM Sync", "Game Downloader", "Package Manager",
                            "Tweaks and tools", "Activity tracker", "And much more!"]),
    ]
    for i, (name, glyph, items) in enumerate(cols):
        x = 30 + i * 200
        c.rrect((x, 80, x + 180, 248), 18, fill=BG3, outline=ACCENT, width=2)
        glyph(c, x + 90, 142, ACCENT)
        c.text((x + 90, 224), name, 24, TEXT)
        y = 272
        for it in items:
            c.ellipse((x + 6, y - 3, x + 12, y + 3), fill=ACCENT)
            c.text((x + 20, y), it, 16, TEXT, anchor="lm")
            y += 24
    footer_hints(c, [("A", "NEXT", ACCENT), ("B", "BACK", MUTED)])
    save(c, os.path.join(MANUAL, "page2.png"), "RGB")

    # shortcuts diagram
    c = T.background()
    header(c, "guide", "Shortcuts")
    c.text((320, 86), "MENU +", 24, TEXT)
    dx, dy = 234, 116
    c.rrect((dx, dy, dx + 172, dy + 248), 14, outline=LINE, width=2)
    c.rrect((dx + 14, dy + 14, dx + 158, dy + 128), 6, outline=LINE, width=2)

    def btn(box, label):
        c.rrect(box, 6, fill=ACCENT)
        c.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 1), label, 14, BG)
    btn((240, 166, 266, 196), "L")
    btn((268, 166, 296, 196), "L2")
    btn((344, 166, 372, 196), "R2")
    btn((374, 166, 400, 196), "R")
    # dpad
    c.rrect((246, 286, 304, 306), 4, fill=ACCENT)
    c.rrect((265, 267, 285, 325), 4, fill=ACCENT)
    # abxy
    for ox, oy in ((0, -20), (20, 0), (0, 20), (-20, 0)):
        c.ellipse((368 + ox - 11, 296 + oy - 11, 368 + ox + 11, 296 + oy + 11), fill=ACCENT)
    # menu + select/start
    c.ellipse((313, 260, 327, 274), fill=ACCENT)
    c.line([(292, 350), (306, 340)], ACCENT, 6)
    c.line([(318, 350), (332, 340)], ACCENT, 6)

    def label_left(y, text, to, small=None):
        c.text((156, y), text, 18, TEXT, anchor="rm")
        if small:
            c.text((156, y - 20), small, 11, MUTED, anchor="rm")
        c.line([(164, y), to], LINE, 2)

    def label_right(y, text, to):
        c.text((484, y), text, 18, TEXT, anchor="lm")
        c.line([(476, y), to], LINE, 2)
    label_left(130, "Rewind", (253, 166))
    label_left(176, "Load state", (282, 196))
    label_left(226, "Game Switcher", (320, 260), "(TAP)")
    label_left(268, "Exit to menu", (313, 267), "(HOLD)")
    label_left(318, "Save slot - / +", (246, 296))
    label_right(130, "Fast forward", (387, 166))
    label_right(176, "Save state", (358, 196))
    label_right(220, "Toggle FPS", (368, 276))
    label_right(374, "RetroArch menu", (312, 348))
    footer_hints(c, [("A", "NEXT", ACCENT), ("B", "BACK", MUTED)])
    save(c, os.path.join(MANUAL, "page3.png"), "RGB")

    c = T.background()
    header(c, "guide")
    c.text((320, 120), "Need help?", 36, TEXT)
    c.text((320, 170), "Guides, updates and issues:", 22, MUTED)
    c.rrect((90, 196, 550, 246), 12, fill=BG3)
    c.text((320, 221), "github.com/hazarduz/MiyooMeeni", 22, ACCENT2)
    y = 286
    for line in ("RomM Sync: fill in App/RomMSync/romm.conf",
                 "Downloader scripts: App/GameDownloader/scripts",
                 "Network login: meeni / meeni"):
        c.ellipse((92, y - 4, 100, y + 4), fill=ACCENT)
        c.text((112, y), line, 20, TEXT, anchor="lm")
        y += 34
    footer_hints(c, [("A", "EXIT", ACCENT), ("B", "BACK", MUTED)])
    save(c, os.path.join(MANUAL, "page4.png"), "RGB")


# ------------------------------------------------------------ edited images --

def exo(size):
    return ImageFont.truetype(EXO, size)


def battery_monitor():
    for base in ("src/batteryMonitorUI/res",
                 "static/packages/App/Battery Monitor/App/BatteryMonitorUI/res"):
        p = out(base + "/background.png")
        im = Image.open(p).convert("RGBA")
        bg = im.getpixel((100, 10))
        d = ImageDraw.Draw(im)
        d.rectangle((150, 6, 490, 36), fill=bg)
        f = T.font(20)
        d.text((320, 21), "BATTERY MONITOR", font=f, fill=(255, 255, 255), anchor="mm")
        im.convert("RGB").save(p, optimize=True)

        c = Canvas(640, 480, (27, 83, 168, 255))
        c.gradient((0, 0, 640, 480), (32, 92, 178), (20, 64, 140))
        for x in range(0, 640, 32):
            c.rect((x, 0, x, 480), (60, 120, 200))
        for y in range(0, 480, 32):
            c.rect((0, y, 640, y), (60, 120, 200))
        bx, by = 220, 170
        c.rrect((bx, by, bx + 180, by + 100), 14, outline=(220, 236, 255), width=6)
        c.rrect((bx + 184, by + 32, bx + 200, by + 68), 4, fill=(220, 236, 255))
        for i in range(3):
            c.rrect((bx + 16 + i * 52, by + 16, bx + 58 + i * 52, by + 84), 4,
                    fill=(150, 200, 255))
        c.text((320, 120), "BATTERY MONITOR", 30, (240, 246, 255))
        c.text((320, 330), "Collecting data ...", 20, (200, 222, 255))
        c.image().convert("RGB").save(out(base + "/waiting_screen.png"), optimize=True)


def theme_switcher():
    p = out("src/themeSwitcher/res/background.png")
    im = Image.open(p).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((150, 408, 490, 444), fill=(0, 0, 0, 255))
    d.text((320, 427), "MIYOOMEENI", font=exo(28), fill=(255, 255, 255, 255), anchor="mm")
    im.save(p, optimize=True)


def easter():
    cols = [(80, 130, 230), (230, 90, 140), (230, 240, 40)]
    for i, col in enumerate(cols, 1):
        c = Canvas(150, 66, (0, 0, 0, 255))
        c.d.text(c.s((75, 24)), "MIYOO", font=exo(c.s(30)), fill=col, anchor="mm")
        c.ellipse((10, 42, 140, 62), fill=col)
        c.text((75, 52), "MEENI", 13, (0, 0, 0))
        save(c, f"src/easter/res/easter{i}.png", "RGB")


def fallback_skin():
    """Make the stock fallback skin (miyoo/app/skin) match the default theme."""
    src = os.path.join(ROOT, "static/dist/Themes/MiyooMeeni/skin")
    dst = os.path.join(ROOT, "static/build/miyoo/app/skin")
    for rootdir, _, files in os.walk(src):
        for f in files:
            rel = os.path.relpath(os.path.join(rootdir, f), src)
            target = os.path.join(dst, rel)
            if os.path.exists(target):
                shutil.copyfile(os.path.join(rootdir, f), target)


if __name__ == "__main__":
    os.makedirs(THEME_EXTRA, exist_ok=True)
    boot_screens()
    install_slides()
    manual()
    battery_monitor()
    theme_switcher()
    easter()
    fallback_skin()
    print("branding images written")
