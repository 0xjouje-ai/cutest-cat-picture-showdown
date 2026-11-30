#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — procedural kitten portrait.

Draws ONE picture of a cat, as endearing as possible, entirely in code
(Python + Pillow, no image files, no network, no image-generation API).
A tiny cream-and-ginger kitten sits in a cardboard box, front paws draped
over the rim, big amber eyes looking straight at the viewer, mid happy
blink, with floating hearts and soft warm light.

Deterministic: the same PNG bytes on every run (fixed geometry, no
randomness, no timestamps in the file).

Usage:  python3 main.py            # writes /output/entry.png
        OUTPUT_PATH=out.png python3 main.py   # override for local testing
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersampling factor
W = H = 1024               # final size
CW, CH = W * S, H * S      # working canvas

# ---------------------------------------------------------------- palette
CREAM = (255, 243, 224)
GINGER = (245, 178, 110)
GINGER_DARK = (228, 148, 74)
GINGER_LIGHT = (252, 205, 150)
PINK = (255, 178, 190)
PINK_DEEP = (244, 130, 152)
PINK_NOSE = (255, 138, 158)
AMBER = (214, 138, 32)
AMBER_LIGHT = (240, 178, 66)
BROWN = (120, 72, 40)
BOX = (198, 139, 78)
BOX_DARK = (168, 110, 56)
BOX_LIGHT = (219, 165, 102)
INK = (74, 48, 32)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(size, top, bottom):
    """Vertical gradient image."""
    w, h = size
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        px[0, y] = lerp(top, bottom, y / max(h - 1, 1))
    return img.resize((w, h))


def radial_glow(size, center, radius, color, alpha=110):
    """Soft radial glow on a transparent layer."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 48
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(alpha * (1 - i / steps) ** 2)
        d.ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                  fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(radius / 18))


def heart(d, cx, cy, s, fill):
    """A plump heart centred at (cx, cy), size s."""
    # two circles + a triangle, drawn as one filled shape
    d.ellipse([cx - s * 0.52, cy - s * 0.55, cx - s * 0.02, cy + s * 0.05], fill=fill)
    d.ellipse([cx + s * 0.02, cy - s * 0.55, cx + s * 0.52, cy + s * 0.05], fill=fill)
    d.polygon([(cx - s * 0.55, cy - s * 0.08), (cx + s * 0.55, cy - s * 0.08),
               (cx, cy + s * 0.62)], fill=fill)


def paw(d, cx, cy, s, fill):
    """A small paw print."""
    d.ellipse([cx - s * 0.16, cy - s * 0.28, cx + s * 0.16, cy + s * 0.02], fill=fill)
    for dx, dy in ((-0.34, -0.42), (0, -0.52), (0.34, -0.42)):
        d.ellipse([cx + dx * s - s * 0.11, cy + dy * s - s * 0.11,
                   cx + dx * s + s * 0.11, cy + dy * s + s * 0.11], fill=fill)


def soft_ellipse(img, box, fill, blur):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=fill)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


def draw():
    img = vgrad((CW, CH), (255, 232, 214), (255, 205, 168)).convert("RGBA")

    # warm glow behind the kitten
    img.alpha_composite(radial_glow((CW, CH), (CW // 2, int(CH * 0.46)),
                                    int(CW * 0.52), (255, 244, 214), 130))

    # soft bokeh dots in the background
    bokeh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for (x, y, r, a) in [(0.12, 0.16, 46, 60), (0.88, 0.12, 60, 55),
                         (0.93, 0.42, 38, 50), (0.06, 0.55, 52, 45),
                         (0.82, 0.82, 44, 40), (0.16, 0.86, 36, 45),
                         (0.5, 0.08, 30, 55), (0.30, 0.30, 26, 40)]:
        bd.ellipse([x * CW - r, y * CH - r, x * CW + r, y * CH + r],
                   fill=(255, 255, 255, a))
    img.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(18)))

    # faint paw prints drifting in the background
    bg = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bgd = ImageDraw.Draw(bg)
    paw(bgd, int(CW * 0.10), int(CH * 0.30), 52, (255, 255, 255, 46))
    paw(bgd, int(CW * 0.90), int(CH * 0.62), 46, (255, 255, 255, 40))
    paw(bgd, int(CW * 0.84), int(CH * 0.24), 40, (255, 255, 255, 38))
    img.alpha_composite(bg)

    d = ImageDraw.Draw(img)

    # ---- floor shadow under the box
    soft_ellipse(img, [CW * 0.16, CH * 0.905, CW * 0.84, CH * 0.965],
                 (120, 70, 40, 90), 26)

    # ---- cardboard box (front face, open top)
    # front face
    d.polygon([(CW * 0.235, CH * 0.668), (CW * 0.765, CH * 0.668),
               (CW * 0.735, CH * 0.905), (CW * 0.265, CH * 0.905)], fill=BOX)
    # inner shadow just below the rim (depth of the open box)
    d.polygon([(CW * 0.235, CH * 0.668), (CW * 0.765, CH * 0.668),
               (CW * 0.758, CH * 0.700), (CW * 0.242, CH * 0.700)], fill=BOX_DARK)
    # top rim highlight
    d.line([(CW * 0.235, CH * 0.668), (CW * 0.765, CH * 0.668)],
           fill=BOX_LIGHT, width=10)
    # corrugated lines + tape strip
    for x in (0.33, 0.42, 0.58, 0.67):
        d.line([(CW * x, CH * 0.710), (CW * (x - 0.008), CH * 0.895)],
               fill=BOX_DARK, width=4)
    d.rectangle([CW * 0.490, CH * 0.700, CW * 0.510, CH * 0.905], fill=BOX_DARK)
    # little heart sticker on the box
    heart(d, int(CW * 0.355), int(CH * 0.800), 62, PINK_DEEP)

    # ---- kitten body (sitting in the box, chest above the rim)
    cx = CW // 2
    body_top = int(CH * 0.585)
    d.ellipse([cx - 300, body_top, cx + 300, int(CH * 0.760)], fill=CREAM)
    # soft shadow under the chin
    soft_ellipse(img, [cx - 200, body_top - 10, cx + 200, body_top + 130],
                 (232, 170, 110, 70), 30)

    # ---- head
    hx, hy, hr = cx, int(CH * 0.415), 400
    # head circle
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=CREAM)
    # ginger cap: smooth arc across the top, dipping to a soft point
    # between the eyes (drawn as a polygon over the head circle)
    cap_pts = []
    for a in range(180, 361, 4):
        r = math.radians(a)
        cap_pts.append((hx + hr * math.cos(r), hy + hr * math.sin(r)))
    # bottom edge of the cap: gentle curve dipping down at the centre
    # (ordered right-to-left so the polygon does not self-intersect)
    for f in range(40, -1, -1):
        t = f / 40
        x = hx - hr * 0.92 + t * hr * 1.84
        dip = 50 * math.sin(t * math.pi)          # dips lowest mid-face
        cap_pts.append((x, hy - hr * 0.58 + dip))
    d.polygon(cap_pts, fill=GINGER)
    # forehead stripes, short and following the cap
    for dx, wdt, rot in ((-168, 44, -14), (-58, 50, -5), (58, 50, 5), (168, 44, 14)):
        top_y = hy - hr + 95
        bot_y = hy - hr + 235
        cxp = hx + dx
        d.polygon([(cxp - wdt // 2, top_y), (cxp + wdt // 2, top_y),
                   (cxp + wdt // 4, bot_y), (cxp - wdt // 4, bot_y)],
                  fill=GINGER_DARK)

    # ears: upright rounded triangles, drawn after the head so the
    # whole ear shows, sitting on the top of the head
    for sgn in (-1, 1):
        tip = (hx + sgn * 270, hy - 540)
        base_l = (hx + sgn * 150, hy - 260)
        base_r = (hx + sgn * 390, hy - 260)
        d.polygon([base_l, tip, base_r], fill=GINGER)
        inner_tip = (hx + sgn * 268, hy - 462)
        inner_l = (hx + sgn * 196, hy - 296)
        inner_r = (hx + sgn * 344, hy - 296)
        d.polygon([inner_l, inner_tip, inner_r], fill=PINK)

    # ---- eyes: big, round, amber, looking at you
    for sgn in (-1, 1):
        ex = hx + sgn * 165
        ey = hy - 40
        # eye white / outline
        d.ellipse([ex - 118, ey - 128, ex + 118, ey + 128], fill=(255, 255, 255))
        d.ellipse([ex - 118, ey - 128, ex + 118, ey + 128], outline=GINGER_DARK, width=6)
        # iris
        d.ellipse([ex - 92, ey - 100, ex + 92, ey + 100], fill=AMBER)
        d.ellipse([ex - 92, ey - 100, ex + 92, ey + 100], outline=AMBER_LIGHT, width=8)
        # pupil
        d.ellipse([ex - 48, ey - 62, ex + 48, ey + 62], fill=(43, 28, 18))
        # sparkle highlights
        d.ellipse([ex - 62, ey - 82, ex - 2, ey - 22], fill=(255, 255, 255))
        d.ellipse([ex + 28, ey + 34, ex + 62, ey + 68], fill=(255, 255, 255, 230))
    # happy lower lids (slight upward curve under each eye)
    for sgn in (-1, 1):
        ex = hx + sgn * 165
        ey = hy - 40
        d.arc([ex - 118, ey - 128, ex + 118, ey + 128], 15, 165, fill=GINGER_DARK, width=5)

    # ---- blush
    soft_ellipse(img, [hx - 330, hy + 110, hx - 190, hy + 190], (255, 150, 170, 120), 22)
    soft_ellipse(img, [hx + 190, hy + 110, hx + 330, hy + 190], (255, 150, 170, 120), 22)

    # ---- nose, mouth, tongue
    d.polygon([(hx - 46, hy + 128), (hx + 46, hy + 128), (hx, hy + 168)], fill=PINK_NOSE)
    # little "w" mouth under the nose: two U-curves side by side
    d.arc([hx - 58, hy + 150, hx, hy + 210], 0, 180, fill=BROWN, width=7)
    d.arc([hx, hy + 150, hx + 58, hy + 210], 0, 180, fill=BROWN, width=7)
    # tiny tongue peeking out just below the mouth, attached to it
    d.rounded_rectangle([hx - 40, hy + 196, hx + 40, hy + 250], radius=36, fill=PINK_DEEP)

    # ---- whiskers (thin, soft grey-brown, from the muzzle)
    for sgn in (-1, 1):
        for i, (dy, bend) in enumerate(((150, 30), (185, 8), (220, -22))):
            y0 = hy + dy
            x0 = hx + sgn * 175
            x1 = hx + sgn * 395
            pts = []
            for t in range(0, 21):
                f = t / 20
                pts.append((x0 + (x1 - x0) * f,
                            y0 + bend * math.sin(f * math.pi * 0.9) - (i - 1) * 10 * f))
            d.line(pts, fill=(196, 164, 138), width=4)

    # ---- front paws draped over the box rim
    for sgn in (-1, 1):
        px = cx + sgn * 180
        py = int(CH * 0.672)
        d.rounded_rectangle([px - 100, py - 34, px + 100, py + 104], radius=62, fill=CREAM)
        d.rounded_rectangle([px - 100, py - 34, px + 100, py + 104], radius=62,
                            outline=GINGER_DARK, width=4)
        # toe beans
        for dx in (-48, 0, 48):
            d.ellipse([px + dx - 15, py + 56, px + dx + 15, py + 86], fill=PINK)

    # ---- floating hearts around the kitten
    heart(d, int(CW * 0.135), int(CH * 0.300), 74, PINK_DEEP)
    heart(d, int(CW * 0.865), int(CH * 0.285), 60, PINK)
    heart(d, int(CW * 0.915), int(CH * 0.520), 44, PINK_DEEP)
    heart(d, int(CW * 0.085), int(CH * 0.520), 40, PINK)
    heart(d, int(CW * 0.205), int(CH * 0.130), 46, PINK)
    heart(d, int(CW * 0.800), int(CH * 0.110), 52, PINK_DEEP)

    # ---- soft vignette
    vig = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-CW * 0.25, -CH * 0.25, CW * 1.25, CH * 1.25],
               outline=(150, 80, 40, 42), width=int(CW * 0.22))
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(60)))

    return img.convert("RGB").resize((W, H), Image.LANCZOS)


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img = draw()
    img.save(out, format="PNG", optimize=True)
    print(f"wrote {out}: {img.size[0]}x{img.size[1]}, "
          f"{os.path.getsize(out)} bytes")


if __name__ == "__main__":
    main()
