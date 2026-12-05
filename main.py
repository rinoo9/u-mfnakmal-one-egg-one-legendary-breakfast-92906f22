#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — make.fun entry.

Draws a plated one-egg breakfast with code (Python standard library only,
no network, no copied photo) and writes it to /output/entry.png.

Stdlib only on purpose: the grader runs `python3 -P -s /bot/main.py` in a
pinned python3.13 image with no Pillow, so the image is rasterised into a
bytearray framebuffer and encoded as PNG with zlib by hand. (The first
version used Pillow and the grader run exited 1; this version fixes that.)

The dish: one sunny-side-up egg as the hero on a warm ceramic plate, with
buttered toast, cherry tomatoes, avocado and a scatter of herbs — everything
a kitchen already holds, stretched around a single egg.

Deterministic: fixed seed, no timestamps, no I/O besides the output file.
Run it twice and the bytes are identical.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SEED = 42
OUT = "/output/entry.png"

rng = random.Random(SEED)
buf = bytearray(SIZE * SIZE * 3)


# ---------------------------------------------------------------- raster

def _off(x, y):
    return (y * SIZE + x) * 3


def hspan(y, x0, x1, rgb):
    """Fill one horizontal span of row y (inclusive)."""
    if y < 0 or y >= SIZE:
        return
    x0 = max(0, int(x0))
    x1 = min(SIZE - 1, int(x1))
    if x0 > x1:
        return
    o = _off(x0, y)
    n = x1 - x0 + 1
    buf[o:o + n * 3] = bytes(rgb) * n


def lerp(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def disc(cx, cy, r, rgb):
    cx = int(cx)
    cy = int(cy)
    r = int(r)
    for y in range(max(0, cy - r), min(SIZE, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hspan(y, cx - dx, cx + dx, rgb)


def radial_disc(cx, cy, r, inner, outer, steps=24):
    """Disc shaded from `inner` at the centre to `outer` at the edge."""
    for i in range(steps, 0, -1):
        t = i / steps
        disc(cx, cy, int(r * t), lerp(inner, outer, 1 - t))


def ellipse(cx, cy, rx, ry, rgb):
    cx = int(cx)
    cy = int(cy)
    rx = int(rx)
    ry = int(ry)
    for y in range(max(0, cy - ry), min(SIZE, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1 - dy * dy)))
        hspan(y, cx - dx, cx + dx, rgb)


def ring(cx, cy, r, w, rgb):
    """Outline ring of radius r and thickness w."""
    for y in range(max(0, cy - r), min(SIZE, cy + r + 1)):
        dy = y - cy
        ro = math.sqrt(max(0, r * r - dy * dy))
        ri = math.sqrt(max(0, (r - w) * (r - w) - dy * dy)) if abs(dy) < r - w else 0.0
        hspan(y, cx - ro, cx - ri, rgb)
        hspan(y, cx + ri, cx + ro, rgb)


def poly(points, rgb):
    """Scanline-filled polygon."""
    ys = [p[1] for p in points]
    ymin = max(0, int(min(ys)))
    ymax = min(SIZE - 1, int(max(ys)))
    n = len(points)
    for y in range(ymin, ymax + 1):
        xs = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, xs[i], xs[i + 1], rgb)


def line(x0, y0, x1, y1, rgb, w=2):
    """Short thick line, drawn as a chain of small discs."""
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w, rgb)


def blob_points(cx, cy, r, wobble, n=48, phase=0.0):
    pts = []
    for i in range(n):
        ang = 2 * math.pi * i / n
        rr = r * (1 + wobble * math.sin(3 * ang + phase)
                  + 0.6 * wobble * math.sin(7 * ang + phase * 2))
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def leaf(cx, cy, length, angle_deg, color):
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    tip = (cx + dx * length, cy + dy * length)
    base = (cx - dx * length * 0.25, cy - dy * length * 0.25)
    w = length * 0.38
    left = (cx + px * w, cy + py * w)
    right = (cx - px * w, cy - py * w)
    poly([base, left, tip, right], color)
    line(base[0], base[1], tip[0], tip[1], (46, 94, 44), 2)


# ---------------------------------------------------------------- build

def build():
    # --- wooden table: warm vertical gradient + planks + grain ----------
    top = (146, 96, 52)
    bottom = (96, 58, 30)
    for y in range(SIZE):
        hspan(y, 0, SIZE - 1, lerp(top, bottom, y / SIZE))
    for i in range(1, 4):
        y = i * (SIZE // 4)
        for yy in range(y, y + 3):
            hspan(yy, 0, SIZE - 1, (60, 35, 18))
        for yy in range(y + 3, y + 5):
            hspan(yy, 0, SIZE - 1, (170, 118, 66))
    for _ in range(260):
        x = rng.uniform(0, SIZE)
        y = rng.uniform(0, SIZE)
        ln = rng.uniform(60, 260)
        line(x, y, x + ln, y + rng.uniform(-6, 6), (52, 30, 14), 1)

    # --- folded linen napkin, bottom-left under the plate ---------------
    poly([(30, 730), (200, 685), (235, 845), (55, 868)], (122, 138, 106))
    line(30, 730, 200, 685, (148, 164, 130), 3)
    line(200, 685, 235, 845, (98, 114, 84), 3)

    # --- fork, resting right of the plate -------------------------------
    fx, fy = 905, 300
    for yy in range(fy, fy + 300):
        hspan(yy, fx - 9, fx + 9, (188, 186, 180))
    for yy in range(fy - 95, fy + 6):
        hspan(yy, fx - 26, fx + 26, (198, 196, 190))
    for k in range(-1, 2):
        for yy in range(fy - 95, fy - 28):
            hspan(yy, fx + k * 17 - 4, fx + k * 17 + 4, (176, 174, 168))

    # --- plate -----------------------------------------------------------
    cx, cy = 512, 470
    pr = 335
    disc(cx, cy + 13, pr, (60, 40, 22))  # soft shadow under the plate
    radial_disc(cx, cy, pr, (252, 247, 236), (232, 222, 203))
    ring(cx, cy, pr, 5, (198, 186, 164))
    ring(cx, cy, int(pr * 0.82), 4, (214, 203, 182))
    ring(cx, cy, int(pr * 0.97), 3, (112, 138, 150))

    # --- toast triangles, bottom-right of the plate ----------------------
    def toast(tx, ty, s):
        pts = [(tx, ty), (tx + 150 * s, ty + 34 * s), (tx + 96 * s, ty + 128 * s)]
        poly(pts, (166, 104, 44))
        inner = [(tx + 12 * s, ty + 10 * s), (tx + 136 * s, ty + 38 * s),
                 (tx + 92 * s, ty + 114 * s)]
        poly(inner, (233, 196, 128))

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
            disc(px, py, rng.uniform(2, 6) * s, (190, 132, 62))
        # butter pat melting on top
        bx, by = tx + 62 * s, ty + 52 * s
        for yy in range(int(by - 13 * s), int(by + 13 * s)):
            hspan(yy, bx - 20 * s, bx + 20 * s, (250, 214, 110))
        disc(bx - 5 * s, by - 3 * s, 7 * s, (255, 240, 180))

    toast(596, 560, 1.0)
    toast(660, 620, 0.92)

    # --- avocado fan, left of the plate ----------------------------------
    for k in range(3):
        x0 = 318 + k * 30
        y0 = 640
        ellipse(x0, y0, 26, 62, (122, 158, 74))
        ellipse(x0, y0, 17, 46, (196, 214, 120))
        ellipse(x0, y0, 8, 22, (232, 226, 160))

    # --- cherry tomato halves, top-right ---------------------------------
    def tomato(tx, ty, s):
        r = 34 * s
        disc(tx, ty, r, (198, 52, 38))
        disc(tx, ty, r * 0.72, (226, 96, 66))
        disc(tx, ty, r * 0.5, (240, 130, 96))
        for sx, sy in [(-0.25, -0.12), (0.22, -0.1), (0.0, 0.22)]:
            ellipse(tx + sx * r, ty + sy * r, 6 * s, 9 * s, (248, 214, 170))
        ellipse(tx - r * 0.3, ty - r * 0.4, r * 0.2, r * 0.18, (255, 255, 255))

    tomato(688, 330, 1.0)
    tomato(742, 386, 0.9)

    # --- the egg: sunny-side-up hero, centre-left ------------------------
    ex, ey = 470, 450
    poly(blob_points(ex + 5, ey + 7, 168, 0.10), (120, 100, 70))
    poly(blob_points(ex, ey, 168, 0.10, phase=0.7), (250, 246, 236))
    poly(blob_points(ex, ey, 152, 0.09, phase=1.9), (255, 253, 247))
    for _ in range(14):
        bx = ex + rng.uniform(-130, 130)
        by = ey + rng.uniform(-120, 120)
        if math.hypot(bx - ex, by - ey) > 95:
            continue
        disc(bx, by, rng.uniform(2, 5), (255, 255, 255))

    # yolk: domed radial gradient + glossy highlight
    yx, yy = 478, 442
    yr = 88
    radial_disc(yx, yy, yr, (232, 122, 12), (246, 176, 52))
    ellipse(yx - yr * 0.12, yy - yr * 0.30, yr * 0.30, yr * 0.20, (255, 226, 150))
    ellipse(yx - yr * 0.08, yy - yr * 0.24, yr * 0.14, yr * 0.10, (255, 244, 200))

    # --- herbs + seasoning on the egg and plate --------------------------
    leaf(330, 350, 34, -38, (74, 128, 58))
    leaf(356, 330, 30, -8, (88, 144, 66))
    leaf(612, 330, 30, 24, (74, 128, 58))
    leaf(380, 560, 28, 140, (88, 144, 66))
    leaf(560, 580, 26, 100, (74, 128, 58))
    for _ in range(16):
        gx = rng.uniform(360, 590)
        gy = rng.uniform(350, 560)
        ang = math.radians(rng.uniform(0, 180))
        ln = rng.uniform(10, 20)
        line(gx, gy, gx + ln * math.cos(ang), gy + ln * math.sin(ang),
             (66, 120, 52), 2)
    for _ in range(70):
        gx = ex + rng.uniform(-150, 150)
        gy = ey + rng.uniform(-140, 140)
        if math.hypot(gx - ex, gy - ey) > 160:
            continue
        if math.hypot(gx - yx, gy - yy) < 96:
            continue
        col = (196, 74, 32) if rng.random() < 0.6 else (40, 30, 22)
        disc(gx, gy, rng.uniform(1.5, 3.5), col)

    # --- steam rising off the hot egg (pale dots, no blur) ---------------
    for (sx, sy, hh, ph) in [(440, 330, 150, 0.4), (500, 315, 170, 2.1),
                             (556, 330, 140, 4.0)]:
        for i in range(26):
            t = i / 26
            xx = sx + 26 * math.sin(2.2 * t * math.pi + ph) * (0.4 + t)
            yy = sy - hh * t
            disc(xx, yy, max(2, (10 - 6 * t)), (245, 238, 225))


# ---------------------------------------------------------------- png out

def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # filter: none
        raw += buf[y * SIZE * 3:(y + 1) * SIZE * 3]
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + _chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    build()
    size = write_png(OUT)
    print(f"wrote {OUT} ({size} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
