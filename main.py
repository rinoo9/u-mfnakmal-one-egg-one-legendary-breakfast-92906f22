"""One Egg, One Legendary Breakfast -- round 3 revision.

A rustic morning-table breakfast scene, drawn entirely with a
hand-rolled stdlib rasterizer: a cast-iron skillet holding a golden
fried egg, fanned bacon, a pancake stack with dripping syrup and
melting butter, a croissant, orange juice and coffee on a wooden
board. No third-party packages -- the grader image has no Pillow,
so this file only uses math, os, struct and zlib.

The program writes a deterministic 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png) and
chmods it 0644.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- pixel buffer

buf = bytearray(W * H * 3)


def blend(x, y, r, g, b, a):
    """Blend one pixel onto the buffer (a is 0..255)."""
    if a <= 0 or x < 0 or x >= W or y < 0 or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 255:
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
        return
    inv = 255 - a
    buf[i] = (r * a + buf[i] * inv) // 255
    buf[i + 1] = (g * a + buf[i + 1] * inv) // 255
    buf[i + 2] = (b * a + buf[i + 2] * inv) // 255


def hline(x0, x1, y, color, a=255):
    """Fill a horizontal span on row y."""
    y = int(y)
    if y < 0 or y >= H or a <= 0:
        return
    lo = max(0, int(x0))
    hi = min(W - 1, int(x1))
    if hi < lo:
        return
    r, g, b = color
    base = y * W * 3
    if a >= 255:
        for x in range(lo, hi + 1):
            i = base + x * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
    else:
        inv = 255 - a
        for x in range(lo, hi + 1):
            i = base + x * 3
            buf[i] = (r * a + buf[i] * inv) // 255
            buf[i + 1] = (g * a + buf[i + 1] * inv) // 255
            buf[i + 2] = (b * a + buf[i + 2] * inv) // 255


def circle(cx, cy, r, color, a=255):
    """Filled circle."""
    cx = int(round(cx))
    cy = int(round(cy))
    r = int(round(r))
    if r <= 0:
        return
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hline(cx - dx, cx + dx, cy + dy, color, a)


def ellipse(cx, cy, rx, ry, color, a=255):
    """Filled ellipse."""
    cx = int(round(cx))
    cy = int(round(cy))
    rx = int(round(rx))
    ry = int(round(ry))
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline(cx - dx, cx + dx, cy + dy, color, a)


def rect(x0, y0, x1, y1, color, a=255):
    """Filled axis-aligned rectangle."""
    for y in range(max(0, int(y0)), min(H, int(y1)) + 1):
        hline(x0, x1, y, color, a)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient fill."""
    span = max(1, int(y1) - int(y0))
    for y in range(max(0, int(y0)), min(H, int(y1)) + 1):
        t = (y - y0) / float(span)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        hline(x0, x1, y, c)


def line(x0, y0, x1, y1, color, thick=1, a=255):
    """Thick straight line, drawn as a chain of small circles."""
    dx = x1 - x0
    dy = y1 - y0
    n = int(max(abs(dx), abs(dy))) + 1
    r = thick / 2.0
    for i in range(n + 1):
        t = i / float(n)
        circle(x0 + dx * t, y0 + dy * t, r, color, a)


def path_circles(points, r, color, a=255):
    """Draw filled circles along a polyline (wavy strips, arcs)."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx = x1 - x0
        dy = y1 - y0
        n = int(max(abs(dx), abs(dy)) / 2.0) + 1
        for i in range(n + 1):
            t = i / float(n)
            circle(x0 + dx * t, y0 + dy * t, r, color, a)


def poly(points, color, a=255):
    """Scanline polygon fill."""
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            px0, py0 = points[i]
            px1, py1 = points[(i + 1) % n]
            if (py0 <= y < py1) or (py1 <= y < py0):
                t = (y - py0) / float(py1 - py0)
                xs.append(px0 + t * (px1 - px0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i], xs[i + 1], y, color, a)


def arc_points(cx, cy, rx, ry, a0, a1, steps=28):
    """Points along an elliptical arc, angles in radians."""
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / float(steps)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    return pts


# ---------------------------------------------------------------- palette

WALL_TOP = (250, 232, 200)
WALL_BOT = (238, 214, 168)
TABLE_TOP = (168, 106, 58)
TABLE_BOT = (138, 82, 42)
PLANK = (110, 66, 32)
GRAIN = (120, 74, 36)
NAPKIN = (245, 238, 220)
NAPKIN_STRIPE = (96, 130, 180)
BOARD = (232, 190, 128)
BOARD_DARK = (214, 170, 104)
BOARD_GRAIN = (200, 158, 92)
IRON = (43, 43, 48)
IRON_LT = (64, 64, 70)
IRON_DK = (28, 28, 32)
IRON_HI = (110, 110, 118)
EGG_WHITE = (253, 246, 227)
EGG_CRISP = (214, 164, 92)
YOLK_RIM = (232, 146, 32)
YOLK = (247, 178, 42)
YOLK_LT = (252, 200, 80)
YOLK_HI = (255, 222, 140)
BACON = (176, 58, 46)
BACON_FAT = (226, 140, 122)
BACON_DK = (126, 36, 28)
PANCAKE = (214, 158, 74)
PANCAKE_MID = (190, 134, 62)
PANCAKE_DK = (178, 124, 56)
PANCAKE_HI = (226, 172, 92)
SYRUP = (185, 106, 30)
BUTTER = (255, 224, 138)
BUTTER_LT = (255, 236, 170)
JUICE = (245, 155, 35)
JUICE_LT = (250, 175, 60)
STRAW = (200, 60, 50)
COFFEE = (74, 44, 20)
COFFEE_LT = (96, 60, 30)
CUP = (250, 248, 242)
SAUCER = (245, 240, 228)
SAUCER_DK = (228, 218, 198)
BLUEBERRY = (58, 68, 122)
BLUE_HI = (200, 210, 240)
RASPBERRY = (192, 57, 43)
RASPBERRY_DK = (140, 30, 25)
MINT = (78, 138, 58)
MINT_DK = (52, 100, 40)
CROISSANT = (224, 169, 78)
CROISSANT_DK = (180, 128, 48)
CROISSANT_HI = (240, 196, 110)
SHADOW = (0, 0, 0)
GLOW = (255, 250, 220)
WHITE = (255, 255, 255)


def wavy_strip(x0, y0, x1, y1, amp, freq):
    """One wavy bacon strip with a fat streak and cross stripes."""
    dx = x1 - x0
    dy = y1 - y0
    length = math.hypot(dx, dy)
    nx = -dy / length
    ny = dx / length
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = i / float(steps)
        off = amp * math.sin(t * math.pi * freq)
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    path_circles(pts, 15, BACON)
    fat = [(x + nx * 5, y + ny * 5) for (x, y) in pts]
    path_circles(fat, 5, BACON_FAT, 220)
    for t in (0.3, 0.55, 0.8):
        cx = x0 + dx * t
        cy = y0 + dy * t
        line(cx - nx * 12, cy - ny * 12, cx + nx * 12, cy + ny * 12,
             BACON_DK, 5, 170)


def berry_blue(x, y, r):
    circle(x, y, r, BLUEBERRY)
    circle(x - r * 0.35, y - r * 0.35, r * 0.35, BLUE_HI, 200)


def berry_rasp(x, y, r):
    circle(x, y, r, RASPBERRY)
    circle(x - r * 0.3, y - r * 0.3, r * 0.22, RASPBERRY_DK)
    circle(x + r * 0.3, y + r * 0.25, r * 0.22, RASPBERRY_DK)
    circle(x, y + r * 0.35, r * 0.22, RASPBERRY_DK)


def mint_leaf(x, y):
    poly([(x, y - 15), (x + 11, y), (x, y + 15), (x - 11, y)], MINT)
    line(x, y - 12, x, y + 12, MINT_DK, 2, 200)


# ---------------------------------------------------------------- scene


def draw_scene():
    # Wall and warm morning glow, then the wooden table.
    vgrad(0, 0, W - 1, 250, WALL_TOP, WALL_BOT)
    ellipse(180, 70, 430, 180, GLOW, 34)
    vgrad(0, 250, W - 1, H - 1, TABLE_TOP, TABLE_BOT)
    for x in (256, 512, 768):
        line(x, 250, x, H - 1, PLANK, 3, 110)
    for y, tilt in ((330, 14), (430, -10), (950, 18), (1000, -14)):
        line(0, y, W - 1, y + tilt, GRAIN, 2, 45)

    # Linen napkin under the serving board.
    poly([(170, 470), (870, 440), (910, 920), (210, 950)], NAPKIN)
    line(192, 502, 858, 474, NAPKIN_STRIPE, 6, 200)
    line(202, 532, 848, 506, NAPKIN_STRIPE, 4, 160)

    # Wooden serving board with grain arcs.
    ellipse(512, 690, 332, 252, SHADOW, 48)
    ellipse(512, 660, 330, 250, BOARD_DARK)
    ellipse(512, 660, 312, 234, BOARD)
    for rx, ry, a0, a1 in ((260, 190, 0.4, 2.4), (220, 160, 3.4, 5.6),
                           (180, 130, 0.8, 2.8)):
        path_circles(arc_points(512, 660, rx, ry, a0, a1, 26), 2,
                     BOARD_GRAIN, 70)

    # Cast-iron skillet with handle, holding the fried egg.
    ellipse(400, 600, 195, 168, SHADOW, 42)
    line(560, 520, 762, 468, IRON, 34)
    circle(762, 468, 17, IRON)
    circle(754, 466, 6, TABLE_BOT)
    line(575, 512, 750, 462, IRON_LT, 8, 160)
    circle(400, 560, 185, IRON)
    circle(400, 560, 172, IRON_LT)
    circle(400, 560, 158, IRON_DK)
    path_circles(arc_points(400, 560, 168, 168, 3.6, 5.6, 20), 4,
                 IRON_HI, 120)

    # The egg: browned crispy edge, billowy white, glossy yolk.
    ellipse(400, 560, 140, 120, EGG_CRISP)
    ellipse(385, 545, 118, 100, EGG_WHITE)
    ellipse(420, 575, 112, 96, EGG_WHITE)
    ellipse(400, 560, 120, 102, EGG_WHITE)
    ellipse(500, 500, 34, 22, EGG_WHITE)
    circle(412, 556, 56, YOLK_RIM)
    circle(412, 556, 50, YOLK)
    circle(412, 556, 40, YOLK_LT)
    circle(396, 540, 13, YOLK_HI, 210)

    # Three bacon strips fanning off the skillet.
    wavy_strip(520, 445, 700, 360, 9, 3)
    wavy_strip(540, 470, 730, 420, 9, 3)
    wavy_strip(500, 490, 690, 480, 8, 3)

    # Pancake stack with syrup drips, melting butter, blueberries.
    ellipse(700, 782, 165, 42, SHADOW, 40)
    ellipse(700, 732, 150, 44, PANCAKE_DK)
    ellipse(700, 702, 146, 42, PANCAKE_MID)
    ellipse(700, 674, 140, 40, PANCAKE)
    ellipse(700, 668, 128, 30, PANCAKE_HI)
    ellipse(700, 662, 118, 28, SYRUP, 235)
    for (sx, sy, ey, r) in ((622, 668, 712, 7), (700, 672, 726, 7),
                            (778, 668, 700, 6)):
        line(sx, sy, sx, ey, SYRUP, 13)
        circle(sx, ey, r, SYRUP)
    poly([(682, 616), (722, 624), (714, 664), (674, 656)], BUTTER)
    poly([(682, 616), (722, 624), (714, 640), (674, 632)], BUTTER_LT)
    ellipse(700, 656, 26, 8, BUTTER, 190)
    berry_blue(642, 650, 12)
    berry_blue(762, 654, 12)

    # Croissant, golden and flaky, bottom left.
    ellipse(245, 905, 135, 30, SHADOW, 36)
    pts = arc_points(245, 905, 120, 58, math.pi * 1.12, math.pi * 1.88, 30)
    path_circles(pts, 30, CROISSANT)
    circle(pts[0][0], pts[0][1], 20, CROISSANT)
    circle(pts[-1][0], pts[-1][1], 20, CROISSANT)
    for ang in (1.25, 1.4, 1.55, 1.7):
        ax = 245 + 120 * math.cos(math.pi * ang)
        ay = 905 + 58 * math.sin(math.pi * ang)
        line(ax - 14, ay - 26, ax + 14, ay + 26, CROISSANT_DK, 5, 200)
    hi = arc_points(245, 893, 120, 58, math.pi * 1.2, math.pi * 1.8, 24)
    path_circles(hi, 10, CROISSANT_HI, 200)

    # Glass of orange juice with a straw, top right.
    ellipse(830, 438, 62, 16, SHADOW, 40)
    rect(792, 255, 868, 425, WHITE, 70)
    rect(798, 292, 862, 420, JUICE)
    ellipse(830, 292, 32, 10, JUICE_LT)
    ellipse(830, 255, 38, 12, WHITE, 170)
    ellipse(830, 255, 31, 9, JUICE_LT)
    rect(806, 300, 818, 415, WHITE, 90)
    for (px, py) in ((820, 340), (845, 380), (815, 400)):
        circle(px, py, 3, (230, 130, 20), 140)
    line(848, 195, 826, 300, STRAW, 12)
    line(840, 232, 834, 252, WHITE, 12, 220)

    # Coffee cup with saucer and rising steam, top left.
    ellipse(210, 368, 112, 26, SHADOW, 35)
    ellipse(210, 362, 112, 28, SAUCER)
    ellipse(210, 362, 96, 22, SAUCER_DK)
    rect(150, 272, 270, 360, CUP)
    ellipse(210, 360, 60, 14, CUP)
    ellipse(210, 272, 60, 16, COFFEE)
    ellipse(210, 272, 50, 12, COFFEE_LT)
    rect(160, 282, 172, 350, WHITE, 70)
    handle = arc_points(286, 316, 26, 26, -1.1, 1.1, 14)
    path_circles(handle, 10, CUP)
    path_circles(handle, 5, (158, 98, 52))
    for x0, phase in ((196, 0.0), (228, 1.6)):
        steam = []
        for i in range(41):
            t = i / 40.0
            steam.append((x0 + 6 * math.sin(t * 6.0 + phase), 262 - t * 82))
        path_circles(steam, 3, WHITE, 80)

    # Scattered berries and mint leaves.
    berry_blue(560, 852, 11)
    berry_blue(622, 882, 10)
    berry_blue(300, 700, 10)
    berry_rasp(884, 606, 13)
    berry_rasp(924, 664, 11)
    mint_leaf(640, 832)
    mint_leaf(884, 786)
    mint_leaf(330, 902)


# ---------------------------------------------------------------- PNG output


def _chunk(kind, data):
    body = kind + data
    return (struct.pack(">I", len(data)) + body +
            struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def write_png(path):
    """Encode the buffer as a 1024x1024 PNG, chmod 0644, return size."""
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    data = b"\x89PNG\r\n\x1a\n"
    data += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    data += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)
    return len(data)


def verify_png(path):
    """Read the file back: valid PNG signature and 1024x1024 IHDR."""
    with open(path, "rb") as fh:
        head = fh.read(33)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    assert head[12:16] == b"IHDR", "missing IHDR"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (W, H), "wrong dimensions %dx%d" % (w, h)
    assert (os.stat(path).st_mode & 0o777) == 0o644, "wrong file mode"
    print("verified %s: valid PNG %dx%d mode 0644" % (path, w, h))


def main():
    draw_scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    size = write_png(out_path)
    print("wrote %d bytes to %s" % (size, out_path))
    verify_png(out_path)


if __name__ == "__main__":
    main()
