#!/usr/bin/env python3
"""Generate the artwork for the layoffos-splash Plymouth theme.

Everything is drawn procedurally so the images can be regenerated and tweaked
from code. Run from the repository root:

    python3 scripts/splash/make-assets.py

Output: packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/*.png
(logo.png is not touched). Design canvas is 1920x1080; the script scales it
to the real screen with "cover" fitting. Requires Pillow.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash"
W, H = 1920, 1080
SS = 2  # supersampling factor for anti-aliased shapes

# Scene geometry (design coordinates) — keep in sync with layoffos-splash.script
HORIZON_Y = 772      # water line; the sun rises from behind it
DECK_Y = 702         # road deck
TOWER_L_X = 560
TOWER_R_X = 1240
TOWER_TOP_Y = 318

BRIDGE = (24, 14, 46, 255)        # deep violet silhouette
BRIDGE_EDGE = (58, 30, 84, 255)   # faint rim light on the sun side
WATER_TOP = (34, 18, 56)
WATER_BOTTOM = (6, 6, 18)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_rgb(c1, c2, t):
    return tuple(int(round(lerp(x, y, t))) for x, y in zip(c1, c2))


def gradient(size, stops, noise=0.0, seed=7):
    """Vertical gradient through (position, rgb) stops. Rows are identical, so
    a full-resolution image still compresses to a few KiB."""
    w, h = size
    rnd = random.Random(seed)
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        col = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                col = lerp_rgb(c0, c1, (t - p0) / (p1 - p0))
                break
        if noise == 0.0:
            img.paste(col, (0, y, w, y + 1))
        else:
            for x in range(w):
                n = rnd.uniform(-noise, noise)
                px[x, y] = tuple(max(0, min(255, int(c + n))) for c in col)
    return img


def radial(size, stops):
    """Radial RGBA gradient: stops are (radius 0..1, (r, g, b, a))."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c, y - c) / c
            if r > 1:
                continue
            for i in range(len(stops) - 1):
                r0, c0 = stops[i]
                r1, c1 = stops[i + 1]
                if r0 <= r <= r1:
                    t = (r - r0) / (r1 - r0)
                    t = t * t * (3 - 2 * t)  # smoothstep
                    px[x, y] = tuple(int(round(lerp(a, b, t))) for a, b in zip(c0, c1))
                    break
    return img


def rounded_bar(w, h, colors, alpha=255):
    """Horizontal pill, gradient left→right through `colors`."""
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    grad = Image.new("RGBA", big.size)
    gp = grad.load()
    for x in range(big.width):
        t = x / max(1, big.width - 1)
        seg = t * (len(colors) - 1)
        i = min(int(seg), len(colors) - 2)
        col = lerp_rgb(colors[i], colors[i + 1], seg - i)
        for y in range(big.height):
            gp[x, y] = (*col, alpha)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=big.height // 2, fill=255)
    big.paste(grad, (0, 0), mask)
    return big.resize((w, h), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------- sky layers

def make_skies():
    # Night: indigo zenith to plum horizon
    night = gradient((W, H), [
        (0.00, (7, 10, 30)),
        (0.45, (24, 20, 66)),
        (0.72, (62, 34, 96)),
        (1.00, (110, 50, 110)),
    ])
    night.save(OUT / "sky-night.png", optimize=True)
    # Dawn: blue zenith to tangerine horizon (cross-faded in as boot progresses)
    dawn = gradient((W, H), [
        (0.00, (30, 44, 104)),
        (0.40, (98, 74, 150)),
        (0.62, (214, 110, 140)),
        (0.80, (255, 150, 102)),
        (1.00, (255, 196, 120)),
    ], seed=11)
    dawn.save(OUT / "sky-dawn.png", optimize=True)


# ---------------------------------------------------------- bridge + scenery

def parabola(x0, y0, x1, y1, sag, steps=80):
    """Points along a hanging cable from (x0, y0) to (x1, y1) with mid-sag."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = lerp(x0, x1, t)
        y = lerp(y0, y1, t) + sag * 4 * t * (1 - t)
        pts.append((x, y))
    return pts


def make_bridge():
    s = SS
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def S(pts):
        return [(x * s, y * s) for x, y in pts]

    # Headlands: Marin on the left, a low city ridge on the right
    left_hill = [(-20, HORIZON_Y + 2)]
    for i in range(0, 61):
        x = i * 9
        y = HORIZON_Y - 150 * math.exp(-((x - 120) / 230) ** 2) - 30 * math.sin(x / 47) * math.exp(-x / 300)
        left_hill.append((x, y))
    left_hill += [(560, HORIZON_Y + 2)]
    d.polygon(S(left_hill), fill=(16, 9, 34, 255))

    right_hill = [(1380, HORIZON_Y + 2)]
    for i in range(0, 61):
        x = 1380 + i * 10
        y = HORIZON_Y - 46 * math.exp(-((x - 1720) / 260) ** 2) - 10
        right_hill.append((x, y))
    right_hill += [(1940, HORIZON_Y + 2)]
    d.polygon(S(right_hill), fill=(20, 11, 40, 255))
    # Tiny skyline on the right ridge
    rnd = random.Random(3)
    x = 1560
    while x < 1900:
        bw = rnd.randint(14, 34)
        bh = rnd.randint(18, 78)
        d.rectangle(S([(x, HORIZON_Y - 40 - bh), (x + bw, HORIZON_Y)]), fill=(20, 11, 40, 255))
        x += bw + rnd.randint(2, 8)

    # Water (opaque so the sun is hidden below the horizon)
    for y in range(HORIZON_Y, H + 1):
        t = (y - HORIZON_Y) / (H - HORIZON_Y)
        col = lerp_rgb(WATER_TOP, WATER_BOTTOM, t ** 0.7)
        d.line([(0, y * s), (W * s, y * s)], fill=(*col, 255), width=s)
    # Gentle shimmer lines on the water
    rnd = random.Random(5)
    for _ in range(70):
        y = rnd.uniform(HORIZON_Y + 6, H - 10)
        x = rnd.uniform(0, W)
        ln = rnd.uniform(20, 120) * (0.4 + (y - HORIZON_Y) / (H - HORIZON_Y))
        a = int(rnd.uniform(10, 30))
        d.line(S([(x, y), (x + ln, y)]), fill=(150, 110, 200, a), width=s)

    # Towers (side-on: tapered columns with portal notches)
    for tx in (TOWER_L_X, TOWER_R_X):
        top_w, base_w = 26, 40
        d.polygon(S([
            (tx - top_w / 2, TOWER_TOP_Y), (tx + top_w / 2, TOWER_TOP_Y),
            (tx + base_w / 2, HORIZON_Y + 6), (tx - base_w / 2, HORIZON_Y + 6),
        ]), fill=BRIDGE)
        # Art-deco stepped crown
        d.rectangle(S([(tx - top_w / 2 - 3, TOWER_TOP_Y + 10), (tx + top_w / 2 + 3, TOWER_TOP_Y + 22)]), fill=BRIDGE)
        # Portal openings: show the sky through the tower
        for py in (380, 470, 570):
            hw = lerp(top_w, base_w, (py - TOWER_TOP_Y) / (HORIZON_Y - TOWER_TOP_Y)) / 2 - 7
            d.rectangle(S([(tx - hw, py), (tx + hw, py + 34)]), fill=(0, 0, 0, 0))
        # Rim light on the right edge (sun is to the right)
        d.line(S([(tx + top_w / 2, TOWER_TOP_Y), (tx + base_w / 2, HORIZON_Y)]), fill=BRIDGE_EDGE, width=2 * s)

    # Deck and truss
    d.rectangle(S([(-10, DECK_Y), (W + 10, DECK_Y + 12)]), fill=BRIDGE)
    d.rectangle(S([(-10, DECK_Y + 12), (W + 10, DECK_Y + 20)]), fill=(24, 14, 46, 210))
    for x in range(-10, W + 10, 16):
        d.line(S([(x, DECK_Y + 12), (x + 8, DECK_Y + 20)]), fill=BRIDGE, width=s)
    # Approach piers
    for px_ in (180, 360, 1450, 1640, 1820):
        d.rectangle(S([(px_ - 6, DECK_Y + 20), (px_ + 6, HORIZON_Y + 4)]), fill=BRIDGE)

    # Main cables: anchorage → tower → mid-span sag → tower → anchorage
    cables = [
        parabola(-60, DECK_Y - 8, TOWER_L_X, TOWER_TOP_Y + 6, 40),
        parabola(TOWER_L_X, TOWER_TOP_Y + 6, TOWER_R_X, TOWER_TOP_Y + 6, DECK_Y - 18 - (TOWER_TOP_Y + 6)),
        parabola(TOWER_R_X, TOWER_TOP_Y + 6, W + 60, DECK_Y - 8, 40),
    ]
    for c in cables:
        d.line(S(c), fill=BRIDGE, width=4 * s, joint="curve")
        # Suspender ropes
        for i in range(0, len(c), 2):
            x, y = c[i]
            if y < DECK_Y - 4:
                d.line(S([(x, y), (x, DECK_Y)]), fill=(24, 14, 46, 170), width=s)

    img = img.resize((W, H), Image.Resampling.LANCZOS)

    # Warm deck lamps, softly glowing
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x in range(30, W, 64):
        gd.ellipse((x - 3, DECK_Y - 4, x + 3, DECK_Y + 2), fill=(255, 196, 120, 255))
    glow_blur = glow.filter(ImageFilter.GaussianBlur(4))
    img = Image.alpha_composite(img, glow_blur)
    img = Image.alpha_composite(img, glow)
    img.save(OUT / "bridge.png", optimize=True)


# ------------------------------------------------------------- small sprites

def make_sun():
    radial(440, [
        (0.00, (255, 248, 220, 255)),
        (0.22, (255, 226, 150, 255)),
        (0.26, (255, 190, 110, 170)),
        (0.55, (255, 140, 90, 60)),
        (1.00, (255, 110, 90, 0)),
    ]).save(OUT / "sun.png", optimize=True)
    # Reflection streak on the water
    ref = Image.new("RGBA", (220, 160), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ref)
    rnd = random.Random(9)
    for i in range(22):
        y = 4 + i * 7
        half = 100 * (1 - i / 26) * rnd.uniform(0.55, 1.0)
        a = int(200 * (1 - i / 24))
        rd.line((110 - half, y, 110 + half, y), fill=(255, 190, 120, a), width=3)
    ref.filter(ImageFilter.GaussianBlur(1.2)).save(OUT / "glint.png", optimize=True)


def make_star():
    radial(14, [
        (0.0, (255, 255, 255, 255)),
        (0.3, (220, 225, 255, 200)),
        (1.0, (200, 210, 255, 0)),
    ]).save(OUT / "star.png", optimize=True)


def make_beacon():
    radial(22, [
        (0.0, (255, 230, 220, 255)),
        (0.25, (255, 70, 70, 255)),
        (1.0, (255, 40, 40, 0)),
    ]).save(OUT / "beacon.png", optimize=True)


def make_halo():
    radial(380, [
        (0.0, (255, 220, 200, 120)),
        (0.45, (255, 170, 190, 50)),
        (1.0, (200, 140, 255, 0)),
    ]).save(OUT / "halo.png", optimize=True)


def make_plane():
    """A pink-slip paper aeroplane, nose pointing right."""
    s = 4
    w, h = 84, 48
    img = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def S(pts):
        return [(x * s, y * s) for x, y in pts]

    nose = (82, 20)
    d.polygon(S([nose, (4, 4), (34, 22)]), fill=(255, 205, 222, 255))        # top wing
    d.polygon(S([nose, (34, 22), (18, 44)]), fill=(236, 150, 182, 255))      # lower wing (shaded)
    d.polygon(S([nose, (34, 22), (30, 30)]), fill=(204, 110, 150, 255))      # keel
    d.line(S([nose, (4, 4)]), fill=(255, 236, 244, 255), width=s)
    d.line(S([nose, (34, 22)]), fill=(180, 90, 130, 255), width=s)
    # Centre on a square canvas: Plymouth rotates within the image's own
    # bounds, so a non-square sprite would clip during the loop-the-loop.
    sq = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    sq.alpha_composite(img.resize((w, h), Image.Resampling.LANCZOS), ((96 - w) // 2, (96 - h) // 2))
    sq.save(OUT / "plane.png", optimize=True)


def make_progress():
    rounded_bar(280, 6, [(255, 255, 255), (255, 255, 255)], alpha=46).save(OUT / "track.png", optimize=True)
    rounded_bar(280, 6, [(255, 176, 102), (255, 120, 150), (190, 130, 255)]).save(OUT / "fill.png", optimize=True)


def make_password_ui():
    w, h = 360, 48
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=h * SS // 2,
                        fill=(20, 12, 40, 150), outline=(255, 255, 255, 120), width=2 * SS)
    big.resize((w, h), Image.Resampling.LANCZOS).save(OUT / "entry.png", optimize=True)
    radial(12, [(0.0, (255, 255, 255, 255)), (0.75, (255, 255, 255, 255)), (1.0, (255, 255, 255, 0))]).save(
        OUT / "bullet.png", optimize=True)


def make_extras():
    # Tiny pink-slip paper sheet (square 32x32 for unclipped Plymouth rotation)
    s = 4
    img = Image.new("RGBA", (32 * s, 32 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8 * s, 6 * s, 24 * s, 26 * s), radius=2 * s, fill=(255, 194, 214, 235))
    d.line([(11 * s, 11 * s), (21 * s, 11 * s)], fill=(212, 108, 146, 220), width=2 * s)
    d.line([(11 * s, 15 * s), (19 * s, 15 * s)], fill=(212, 108, 146, 180), width=s)
    d.line([(11 * s, 19 * s), (17 * s, 19 * s)], fill=(212, 108, 146, 160), width=s)
    img.resize((32, 32), Image.Resampling.LANCZOS).save(OUT / "slip.png", optimize=True)

    # Soft coffee steam wisp
    radial(32, [
        (0.0, (255, 248, 240, 150)),
        (0.5, (255, 235, 220, 60)),
        (1.0, (255, 230, 210, 0)),
    ]).save(OUT / "steam.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    make_skies()
    make_bridge()
    make_sun()
    make_star()
    make_beacon()
    make_halo()
    make_plane()
    make_progress()
    make_password_ui()
    make_extras()
    for p in sorted(OUT.glob("*.png")):
        print(f"{p.stat().st_size / 1024:7.1f} KiB  {p.name}")


if __name__ == "__main__":
    main()
