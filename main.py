#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — make.fun entry.

Draws a plated one-egg breakfast with code (Pillow only, no network, no
copied photo) and writes it to /output/entry.png.

The dish: one sunny-side-up egg as the hero on a warm ceramic plate, with
buttered toast, cherry tomatoes, avocado and a scatter of herbs — everything
a kitchen already holds, stretched around a single egg.

Deterministic: fixed seed, no timestamps, no I/O besides the output file.
Run it twice and the bytes are identical.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1024
SS = 2  # supersample factor; everything is drawn at 2048 then downscaled
W = SIZE * SS
SEED = 42
OUT = "/output/entry.png"

rng = random.Random(SEED)


# ---------------------------------------------------------------- helpers

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def radial_disc(draw, cx, cy, r, inner, outer, steps=None):
    """Filled disc shaded from `inner` at the centre to `outer` at the edge."""
    if steps is None:
        steps = max(48, int(r // 3))
    for i in range(steps, 0, -1):
        t = i / steps
        draw.ellipse(
            [cx - r * t, cy - r * t, cx + r * t, cy + r * t],
            fill=lerp(inner, outer, 1 - t) + (255,),
        )


def soft_shadow(base, box, blur, alpha=110):
    """Blurred dark ellipse composited under later layers."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=(30, 15, 5, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def blob_points(cx, cy, r, wobble, n=48, phase=0.0):
    """Smooth irregular blob outline around (cx, cy)."""
    pts = []
    for i in range(n):
        ang = 2 * math.pi * i / n
        rr = r * (1 + wobble * math.sin(3 * ang + phase)
                  + 0.6 * wobble * math.sin(7 * ang + phase * 2))
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def leaf(draw, cx, cy, length, angle_deg, color):
    """A simple pointed leaf (two arcs) rotated by angle_deg."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    tip = (cx + dx * length, cy + dy * length)
    base = (cx - dx * length * 0.25, cy - dy * length * 0.25)
    w = length * 0.38
    left = (cx + px * w, cy + py * w)
    right = (cx - px * w, cy - py * w)
    draw.polygon([base, left, tip, right], fill=color + (255,))
    draw.line([base, tip], fill=(46, 94, 44, 255), width=max(2, SS))


def steam(draw, x, y, height, phase):
    """One wavy steam wisp, drawn as a chain of fading dots."""
    steps = 26
    for i in range(steps):
        t = i / steps
        xx = x + 26 * SS * math.sin(2.2 * t * math.pi + phase) * (0.4 + t)
        yy = y - height * t
        r = (10 - 6 * t) * SS
        a = int(70 * (1 - t) * (0.55 + 0.45 * math.sin(t * math.pi)))
        draw.ellipse([xx - r, yy - r, xx + r, yy + r],
                     fill=(255, 255, 255, a))


# ---------------------------------------------------------------- build

def build():
    img = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)

    # --- wooden table: warm vertical gradient + planks + grain ----------
    top = (146, 96, 52)
    bottom = (96, 58, 30)
    for y in range(W):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / W) + (255,))
    plank_h = W // 4
    for i in range(1, 4):
        y = i * plank_h
        d.line([(0, y), (W, y)], fill=(60, 35, 18, 255), width=3 * SS)
        d.line([(0, y + 3 * SS), (W, y + 3 * SS)],
               fill=(170, 118, 66, 255), width=2 * SS)
    # grain: faint long strokes
    for _ in range(260):
        x = rng.uniform(0, W)
        y = rng.uniform(0, W)
        ln = rng.uniform(60, 260) * SS
        a = rng.randint(8, 22)
        d.line([(x, y), (x + ln, y + rng.uniform(-6, 6) * SS)],
               fill=(52, 30, 14, a), width=2 * SS)
    # soft light pool from top-left
    light = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(light)
    radial_disc(ld, W * 0.30, W * 0.22, W * 0.75,
                (255, 214, 150), (255, 214, 150))
    light = light.filter(ImageFilter.GaussianBlur(260 * SS))
    # fade the disc's alpha by rebuilding it as a glow: use it at low alpha
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(40, 0, -1):
        t = i / 40
        gd.ellipse([W * 0.30 - W * 0.62 * t, W * 0.22 - W * 0.62 * t,
                    W * 0.30 + W * 0.62 * t, W * 0.22 + W * 0.62 * t],
                   fill=(255, 205, 140, int(7 * (1 - t) + 2)))
    img.alpha_composite(glow)

    # --- folded linen napkin, bottom-left under the plate ---------------
    nap = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nap)
    nd.polygon([(60 * SS, 730 * SS), (400 * SS, 685 * SS),
                (470 * SS, 845 * SS), (110 * SS, 868 * SS)],
               fill=(122, 138, 106, 255))
    nd.line([(60 * SS, 730 * SS), (400 * SS, 685 * SS)],
            fill=(148, 164, 130, 255), width=6 * SS)
    nd.line([(400 * SS, 685 * SS), (470 * SS, 845 * SS)],
            fill=(98, 114, 84, 255), width=6 * SS)
    img.alpha_composite(nap)

    # --- fork, resting right of the plate -------------------------------
    fork = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fork)
    fx, fy = 905 * SS, 300 * SS
    fd.rounded_rectangle([fx - 9 * SS, fy, fx + 9 * SS, fy + 300 * SS],
                         radius=9 * SS, fill=(188, 186, 180, 255))
    fd.rounded_rectangle([fx - 26 * SS, fy - 95 * SS, fx + 26 * SS, fy + 6 * SS],
                         radius=12 * SS, fill=(198, 196, 190, 255))
    for k in range(-1, 2):
        fd.rounded_rectangle([fx + k * 17 * SS - 4 * SS, fy - 95 * SS,
                              fx + k * 17 * SS + 4 * SS, fy - 28 * SS],
                             radius=4 * SS, fill=(176, 174, 168, 255))
    img.alpha_composite(fork)

    # --- plate -----------------------------------------------------------
    cx, cy = 512 * SS, 470 * SS
    pr = 335 * SS
    soft_shadow(img, [cx - pr, cy - pr + 26 * SS, cx + pr, cy + pr + 26 * SS],
                34 * SS, alpha=120)
    plate = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    radial_disc(pd, cx, cy, pr, (252, 247, 236), (232, 222, 203))
    # rim ring
    pd.ellipse([cx - pr, cy - pr, cx + pr, cy + pr],
               outline=(198, 186, 164, 255), width=5 * SS)
    pd.ellipse([cx - pr * 0.82, cy - pr * 0.82, cx + pr * 0.82, cy + pr * 0.82],
               outline=(214, 203, 182, 255), width=4 * SS)
    # faint blue rim line, hand-painted feel
    pd.ellipse([cx - pr * 0.97, cy - pr * 0.97, cx + pr * 0.97, cy + pr * 0.97],
               outline=(112, 138, 150, 110), width=3 * SS)
    img.alpha_composite(plate)

    # --- toast triangles, bottom-right of the plate ----------------------
    def toast(tx, ty, ang, s):
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        td = ImageDraw.Draw(layer)
        pts = [(tx, ty), (tx + 150 * s, ty + 34 * s), (tx + 96 * s, ty + 128 * s)]
        # crust
        td.polygon(pts, fill=(166, 104, 44, 255))
        inner = [(tx + 12 * s, ty + 10 * s), (tx + 136 * s, ty + 38 * s),
                 (tx + 92 * s, ty + 114 * s)]
        td.polygon(inner, fill=(233, 196, 128, 255))
        # toasted freckles, kept inside the triangle
        def _inside(px, py):
            (x1, y1), (x2, y2), (x3, y3) = pts
            d1 = (px - x2) * (y1 - y2) - (x1 - x2) * (py - y2)
            d2 = (px - x3) * (y2 - y3) - (x2 - x3) * (py - y3)
            d3 = (px - x1) * (y3 - y1) - (x3 - x1) * (py - y1)
            neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
            pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
            return not (neg and pos)

        for _ in range(26):
            px = tx + rng.uniform(14, 130) * s
            py = ty + rng.uniform(12, 108) * s
            if not _inside(px, py):
                continue
            r = rng.uniform(2, 6) * s
            td.ellipse([px - r, py - r, px + r, py + r],
                       fill=(190, 132, 62, rng.randint(90, 170)))
        img.alpha_composite(layer)
        # butter pat melting on top
        bl = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        bx, by = tx + 62 * s, ty + 52 * s
        bd.rounded_rectangle([bx - 20 * s, by - 13 * s, bx + 20 * s, by + 13 * s],
                             radius=6 * s, fill=(250, 214, 110, 255))
        bd.ellipse([bx - 12 * s, by - 8 * s, bx + 2 * s, by + 2 * s],
                   fill=(255, 240, 180, 200))
        img.alpha_composite(bl)

    toast(596 * SS, 560 * SS, 0, SS)
    toast(660 * SS, 620 * SS, 0, SS * 0.92)

    # --- avocado fan, left of the plate ----------------------------------
    avo = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ad = ImageDraw.Draw(avo)
    for k in range(3):
        x0 = (318 + k * 30) * SS
        y0 = 640 * SS
        ad.ellipse([x0 - 26 * SS, y0 - 62 * SS, x0 + 26 * SS, y0 + 62 * SS],
                   fill=(122, 158, 74, 255))
        ad.ellipse([x0 - 17 * SS, y0 - 46 * SS, x0 + 17 * SS, y0 + 46 * SS],
                   fill=(196, 214, 120, 255))
        ad.ellipse([x0 - 8 * SS, y0 - 22 * SS, x0 + 8 * SS, y0 + 22 * SS],
                   fill=(232, 226, 160, 255))
    img.alpha_composite(avo)

    # --- cherry tomato halves, top-right ---------------------------------
    def tomato(tx, ty, s):
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        td = ImageDraw.Draw(layer)
        r = 34 * s
        td.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(198, 52, 38, 255))
        td.ellipse([tx - r * 0.72, ty - r * 0.72, tx + r * 0.72, ty + r * 0.72],
                   fill=(226, 96, 66, 255))
        # flesh + seeds
        td.ellipse([tx - r * 0.55, ty - r * 0.5, tx + r * 0.55, ty + r * 0.5],
                   fill=(240, 130, 96, 255))
        for sx, sy in [(-0.25, -0.12), (0.22, -0.1), (0.0, 0.22)]:
            td.ellipse([tx + sx * r - 6 * s, ty + sy * r - 9 * s,
                        tx + sx * r + 6 * s, ty + sy * r + 9 * s],
                       fill=(248, 214, 170, 255))
        td.ellipse([tx - r * 0.5, ty - r * 0.62, tx - r * 0.08, ty - r * 0.2],
                   fill=(255, 255, 255, 120))
        img.alpha_composite(layer)

    tomato(688 * SS, 330 * SS, SS)
    tomato(742 * SS, 386 * SS, SS * 0.9)

    # --- the egg: sunny-side-up hero, centre-left ------------------------
    egg = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ed = ImageDraw.Draw(egg)
    ex, ey = 470 * SS, 450 * SS
    # soft shadow of the white on the plate
    ed.polygon(blob_points(ex + 5 * SS, ey + 7 * SS, 168 * SS, 0.10),
               fill=(120, 100, 70, 32))
    # white: layered irregular blob, glossy edge
    ed.polygon(blob_points(ex, ey, 168 * SS, 0.10, phase=0.7),
               fill=(250, 246, 236, 255))
    ed.polygon(blob_points(ex, ey, 152 * SS, 0.09, phase=1.9),
               fill=(255, 253, 247, 255))
    # a few small bubbles in the white
    for _ in range(14):
        bx = ex + rng.uniform(-130, 130) * SS
        by = ey + rng.uniform(-120, 120) * SS
        if math.hypot(bx - ex, by - ey) > 95 * SS:
            continue
        r = rng.uniform(2, 5) * SS
        ed.ellipse([bx - r, by - r, bx + r, by + r],
                   fill=(255, 255, 255, 150))
    img.alpha_composite(egg)

    # yolk: domed radial gradient, glossy highlight, soft rim
    yolk = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    yd = ImageDraw.Draw(yolk)
    yx, yy = 478 * SS, 442 * SS
    yr = 88 * SS
    radial_disc(yd, yx, yy, yr, (232, 122, 12), (246, 176, 52))
    yd.ellipse([yx - yr * 0.42, yy - yr * 0.50, yx + yr * 0.18, yy - yr * 0.10],
               fill=(255, 226, 150, 130))
    yd.ellipse([yx - yr * 0.22, yy - yr * 0.34, yx + yr * 0.06, yy - yr * 0.14],
               fill=(255, 244, 200, 160))
    img.alpha_composite(yolk)

    # --- herbs + seasoning on the egg and plate --------------------------
    garn = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(garn)
    leaf(gd, 330 * SS, 350 * SS, 34 * SS, -38, (74, 128, 58))
    leaf(gd, 356 * SS, 330 * SS, 30 * SS, -8, (88, 144, 66))
    leaf(gd, 612 * SS, 330 * SS, 30 * SS, 24, (74, 128, 58))
    leaf(gd, 380 * SS, 560 * SS, 28 * SS, 140, (88, 144, 66))
    leaf(gd, 560 * SS, 580 * SS, 26 * SS, 100, (74, 128, 58))
    # chive snips
    for _ in range(16):
        gx = rng.uniform(360, 590) * SS
        gy = rng.uniform(350, 560) * SS
        ang = rng.uniform(0, 180)
        ln = rng.uniform(10, 20) * SS
        a = math.radians(ang)
        gd.line([(gx, gy), (gx + ln * math.cos(a), gy + ln * math.sin(a))],
                fill=(66, 120, 52, 255), width=3 * SS)
    # paprika dust + black pepper on the white
    for _ in range(70):
        gx = ex + rng.uniform(-150, 150) * SS
        gy = ey + rng.uniform(-140, 140) * SS
        if math.hypot(gx - ex, gy - ey) > 160 * SS:
            continue
        if math.hypot(gx - yx, gy - yy) < 96 * SS:
            continue
        r = rng.uniform(1.5, 3.5) * SS
        col = (196, 74, 32, 200) if rng.random() < 0.6 else (40, 30, 22, 210)
        gd.ellipse([gx - r, gy - r, gx + r, gy + r], fill=col)
    img.alpha_composite(garn)

    # --- steam rising off the hot egg ------------------------------------
    stm = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stm)
    steam(sd, 440 * SS, 330 * SS, 150 * SS, 0.4)
    steam(sd, 500 * SS, 315 * SS, 170 * SS, 2.1)
    steam(sd, 556 * SS, 330 * SS, 140 * SS, 4.0)
    stm = stm.filter(ImageFilter.GaussianBlur(6 * SS))
    img.alpha_composite(stm)

    # --- warm vignette + gentle top light --------------------------------
    vig = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for i in range(30, 0, -1):
        t = i / 30
        vd.ellipse([W * 0.5 - W * 0.72 * t, W * 0.5 - W * 0.72 * t,
                    W * 0.5 + W * 0.72 * t, W * 0.5 + W * 0.72 * t],
                   outline=(40, 20, 8, int(10 * (1 - t) + 2)), width=14 * SS)
    img.alpha_composite(vig)

    # --- caption, small and quiet, on the table below the plate ----------
    cap = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap)
    text = "ONE EGG  ·  ONE LEGENDARY BREAKFAST"
    font = None
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            font = ImageFont.truetype(path, 34 * SS)
            break
    if font is None:
        font = ImageFont.load_default()
    bbox = cd.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    cd.text(((W - tw) / 2 - bbox[0], 908 * SS - bbox[1]), text,
            font=font, fill=(245, 232, 210, 235))
    img.alpha_composite(cap)

    # --- downscale to the final 1024x1024 --------------------------------
    out = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT, format="PNG", optimize=True)
    return OUT


def main():
    path = build()
    size = os.path.getsize(path)
    print(f"wrote {path} ({size} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
