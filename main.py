#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Caught Red-Handed: The Guilty Cat -- "IT WAS THE DOG."

Original program-drawn image, stdlib only. A big orange tabby frozen
beside a toppled red mug, one paw still raised over the spill, coffee
pawprints convicting him while the caption denies everything.
Rasterizer: scanline fills / ellipses / polygons / stamped capsules on
a 2x supersampled canvas, box-downsampled to 1024x1024, hand-written
PNG encoder (zlib/struct). Deterministic, no network, no RNG.
"""
import math
import os
import struct
import zlib

SS = 2
S = 1024 * SS

WALL = (255, 240, 214)
WALL_SHADE = (250, 226, 190)
TABLE = (203, 146, 92)
TABLE_EDGE = (163, 108, 64)
TABLE_LINE = (178, 122, 74)
FUR = (244, 164, 84)
FUR_DARK = (216, 124, 52)
FUR_LIGHT = (255, 205, 140)
CREAM = (255, 236, 204)
PINK = (244, 150, 150)
NOSE = (222, 92, 92)
OUTLINE = (110, 66, 34)
INK = (74, 44, 26)
EYE_GREEN = (70, 140, 84)
WHITE = (255, 255, 255)
MUG_RED = (206, 52, 48)
MUG_DARK = (164, 36, 34)
COFFEE = (92, 54, 30)
COFFEE_LIGHT = (128, 82, 46)
SWEAT = (110, 180, 230)
PAPER = (252, 250, 242)
PAPER_LINE = (150, 175, 205)

rows = None
_pat = {}


def _pat_of(col):
    p = _pat.get(col)
    if p is None:
        p = bytes(col) * S
        _pat[col] = p
    return p


def _run(y, x0, x1, col):
    if y < 0 or y >= S or x1 <= x0:
        return
    x0 = max(0, x0)
    x1 = min(S, x1)
    if x1 > x0:
        rows[y][x0 * 3:x1 * 3] = _pat_of(col)[: (x1 - x0) * 3]


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS)):
        _run(y, int(x0 * SS), int(x1 * SS), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rot == 0.0:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _run(y, int(cx - dx), int(cx + dx), col)
    else:
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.hypot(rx, ry)
        for y in range(int(cy - ext), int(cy + ext) + 1):
            # solve for x range: sample endpoints via quadratic
            dy = y - cy
            # (ca*dx + sa*dy)^2/rx^2 + (-sa*dx + ca*dy)^2/ry^2 = 1
            A = (ca / rx) ** 2 + (sa / ry) ** 2
            B = 2 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
            C = (sa * dy / rx) ** 2 + (ca * dy / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            _run(y, int(cx + (-B - sq) / (2 * A)), int(cx + (-B + sq) / (2 * A)), col)


def polygon(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _run(y, int(xs[i]), int(xs[i + 1]), col)


def capsule(x0, y0, x1, y1, r, col):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(2.0, r * 0.4)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, col)


def arc(cx, cy, rx, ry, a0, a1, r, col):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(2.0, r * 0.4)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a), r, r, col)


def polyline(pts, r, col):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col)
    for x, y in pts:
        ellipse(x, y, r, r, col)


def rounded_rect(x0, y0, x1, y1, rad, col):
    rect(x0 + rad, y0, x1 - rad, y1, col)
    rect(x0, y0 + rad, x1, y1 - rad, col)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        ellipse(cx, cy, rad, rad, col)


# ---- stroke font (unit box 0.62 wide x 1 tall, y down) ----
def _oval(cx=0.31, rx=0.29):
    return [[(cx + rx * math.cos(a), 0.5 + 0.5 * math.sin(a))
             for a in [i * math.pi / 10 for i in range(21)]]]


GLYPHS = {
    "A": [[(0, 1), (0.31, 0), (0.62, 1)], [(0.13, 0.66), (0.49, 0.66)]],
    "C": [[(0.56, 0.16), (0.32, 0.0), (0.09, 0.17), (0.0, 0.5),
           (0.09, 0.83), (0.32, 1.0), (0.56, 0.84)]],
    "D": [[(0, 0), (0, 1)], [(0, 0), (0.34, 0), (0.58, 0.24),
                              (0.58, 0.76), (0.34, 1), (0, 1)]],
    "E": [[(0.56, 0), (0, 0), (0, 1), (0.56, 1)], [(0, 0.5), (0.46, 0.5)]],
    "G": [[(0.56, 0.16), (0.32, 0.0), (0.09, 0.17), (0.0, 0.5),
           (0.09, 0.83), (0.32, 1.0), (0.56, 0.9), (0.56, 0.56),
           (0.36, 0.56)]],
    "H": [[(0, 0), (0, 1)], [(0.62, 0), (0.62, 1)], [(0, 0.5), (0.62, 0.5)]],
    "I": [[(0.31, 0), (0.31, 1)], [(0.08, 0), (0.54, 0)],
          [(0.08, 1), (0.54, 1)]],
    "M": [[(0, 1), (0, 0), (0.31, 0.55), (0.62, 0), (0.62, 1)]],
    "N": [[(0, 1), (0, 0), (0.62, 1), (0.62, 0)]],
    "O": _oval(),
    "P": [[(0, 1), (0, 0), (0.42, 0), (0.6, 0.17), (0.6, 0.42),
           (0.42, 0.58), (0, 0.58)]],
    "R": [[(0, 1), (0, 0), (0.42, 0), (0.6, 0.17), (0.6, 0.42),
           (0.42, 0.58), (0, 0.58)], [(0.34, 0.58), (0.62, 1)]],
    "S": [[(0.56, 0.13), (0.33, 0.0), (0.11, 0.1), (0.05, 0.32),
           (0.2, 0.48), (0.45, 0.55), (0.58, 0.7), (0.5, 0.92),
           (0.28, 1.0), (0.05, 0.88)]],
    "T": [[(0, 0), (0.62, 0)], [(0.31, 0), (0.31, 1)]],
    "U": [[(0, 0), (0, 0.74), (0.12, 0.95), (0.31, 1.0), (0.5, 0.95),
           (0.62, 0.74), (0.62, 0)]],
    "W": [[(0, 0), (0.14, 1), (0.31, 0.34), (0.48, 1), (0.62, 0)]],
    "0": _oval(0.31, 0.26),
    "1": [[(0.16, 0.2), (0.38, 0), (0.38, 1)], [(0.14, 1), (0.56, 1)]],
    "4": [[(0.46, 1), (0.46, 0), (0.02, 0.68), (0.62, 0.68)]],
    "-": [[(0.05, 0.5), (0.57, 0.5)]],
    ".": [],
    " ": [],
}


def text_width(text, size):
    return len(text) * 0.74 * size - 0.12 * size


def draw_text(text, cx, top, size, thick, col):
    x = cx - text_width(text, size) / 2
    for ch in text:
        if ch == ".":
            ellipse(x + 0.31 * size, top + 0.94 * size,
                    thick * 1.15, thick * 1.15, col)
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx * size, top + gy * size) for gx, gy in stroke]
            polyline(pts, thick, col)
        x += 0.74 * size


def pawprint(cx, cy, scale, col, rot=0.0):
    ellipse(cx, cy, 26 * scale, 20 * scale, col, rot)
    for dx, dy in ((-30, -20), (-10, -30), (12, -30), (32, -18)):
        ca, sa = math.cos(rot), math.sin(rot)
        ellipse(cx + (dx * ca - dy * sa) * scale,
                cy + (dx * sa + dy * ca) * scale,
                10 * scale, 13 * scale, col, rot)


def draw():
    global rows
    rows = [bytearray(bytes(WALL) * S) for _ in range(S)]

    # wall shading + table
    rect(0, 0, 1024, 250, WALL_SHADE)
    rect(0, 690, 1024, 1024, TABLE)
    rect(0, 690, 1024, 706, TABLE_LINE)
    rect(0, 948, 1024, 1024, TABLE_EDGE)
    for gy in (760, 830, 900):
        rect(0, gy, 1024, gy + 5, TABLE_LINE)

    # caption + counter
    draw_text("IT WAS THE DOG.", 512, 40, 88, 11, INK)
    rounded_rect(62, 182, 962, 244, 30, WHITE)
    rounded_rect(68, 188, 956, 238, 26, WALL)
    draw_text("1 MUG DOWN - 4 PAWPRINTS - 0 DOGS HERE", 512, 198, 30, 4.2, INK)

    # notebook, bottom right, about to be soaked
    polygon([(742, 884), (996, 856), (1006, 1006), (756, 1024)], OUTLINE)
    polygon([(750, 890), (990, 863), (999, 1000), (763, 1016)], PAPER)
    for i in range(4):
        capsule(782, 916 + i * 26, 962, 896 + i * 26, 3.5, PAPER_LINE)

    # coffee puddle (under mug, spreading right + toward viewer)
    ellipse(806, 856, 205, 58, COFFEE)
    ellipse(648, 884, 138, 44, COFFEE)
    ellipse(936, 828, 112, 40, COFFEE)
    ellipse(770, 842, 130, 34, COFFEE_LIGHT)
    ellipse(920, 940, 60, 26, COFFEE)          # reaches notebook corner
    capsule(884, 896, 884, 972, 13, COFFEE)    # drip off table edge
    ellipse(884, 990, 15, 20, COFFEE)


    # ---- tail, puffed, left side ----
    tail_pts = [(196, 856), (128, 796), (104, 706), (118, 612), (158, 540)]
    for i, (tx, ty) in enumerate(tail_pts):
        ellipse(tx, ty, 66, 66, OUTLINE)
    for i, (tx, ty) in enumerate(tail_pts):
        ellipse(tx, ty, 58, 58, FUR_DARK if i % 2 else FUR)

    # ---- body ----
    ellipse(402, 772, 238, 218, OUTLINE)
    ellipse(402, 772, 228, 208, FUR)
    ellipse(402, 818, 142, 150, CREAM)
    for sx, sy in ((238, 700), (228, 780), (566, 700)):
        capsule(sx, sy, sx + 44, sy + 16, 13, FUR_DARK)

    # planted paw in the evidence
    ellipse(292, 950, 92, 46, OUTLINE)
    ellipse(292, 946, 84, 40, FUR_LIGHT)
    for dx in (-46, 0, 46):
        capsule(292 + dx, 922, 292 + dx, 946, 5, OUTLINE)
    ellipse(292, 972, 70, 16, COFFEE)  # coffee soaking the planted paw

    # ---- ears, flattened sideways (guilty) ----
    polygon([(252, 330), (84, 268), (168, 478)], OUTLINE)
    polygon([(552, 330), (720, 268), (636, 478)], OUTLINE)
    polygon([(244, 344), (112, 292), (182, 458)], FUR)
    polygon([(560, 344), (692, 292), (622, 458)], FUR)
    polygon([(228, 362), (152, 326), (196, 432)], PINK)
    polygon([(576, 362), (652, 326), (608, 432)], PINK)

    # ---- head ----
    ellipse(402, 478, 222, 208, OUTLINE)
    ellipse(402, 478, 212, 198, FUR)
    # forehead stripes
    for dx in (-72, 0, 72):
        capsule(402 + dx, 292, 402 + dx, 348, 14, FUR_DARK)
    capsule(238, 420, 292, 438, 12, FUR_DARK)
    capsule(566, 420, 512, 438, 12, FUR_DARK)

    # sweat drops (caught!)
    for sx, sy in ((168, 330), (640, 316)):
        polygon([(sx, sy - 34), (sx - 17, sy + 12), (sx + 17, sy + 12)], SWEAT)
        ellipse(sx, sy + 12, 17, 15, SWEAT)

    # huge eyes glancing sideways at the mug
    for ex in (318, 486):
        ellipse(ex, 472, 60, 70, OUTLINE)
        ellipse(ex, 472, 54, 64, WHITE)
        ellipse(ex + 24, 488, 34, 40, EYE_GREEN)
        ellipse(ex + 28, 492, 19, 26, INK)
        ellipse(ex + 20, 476, 8, 8, WHITE)
    # raised guilty eyebrows
    arc(318, 398, 56, 30, math.pi * 1.08, math.pi * 1.92, 9, OUTLINE)
    arc(486, 398, 56, 30, math.pi * 1.08, math.pi * 1.92, 9, OUTLINE)

    # muzzle, nose, forced grin with teeth
    ellipse(402, 588, 118, 74, CREAM)
    polygon([(374, 540), (430, 540), (402, 574)], NOSE)
    rounded_rect(322, 584, 482, 636, 22, OUTLINE)
    rounded_rect(330, 590, 474, 630, 17, WHITE)
    for dx in (-36, 0, 36):
        capsule(402 + dx, 592, 402 + dx, 628, 4, OUTLINE)
    capsule(332, 610, 472, 610, 4, OUTLINE)

    # drooping whiskers
    for sx, sy, ex, ey in ((300, 566, 196, 592), (300, 596, 204, 640),
                           (504, 566, 608, 592), (504, 596, 600, 640)):
        capsule(sx, sy, ex, ey, 5, OUTLINE)

    # ---- raised arm + paw, caught mid-knock ----
    capsule(548, 716, 688, 576, 56, OUTLINE)
    capsule(548, 716, 688, 576, 47, FUR)
    capsule(596, 664, 640, 620, 13, FUR_DARK)
    ellipse(706, 552, 66, 62, OUTLINE)
    ellipse(706, 552, 58, 54, FUR_LIGHT)
    for dx, dy in ((-34, -26), (0, -38), (34, -26)):
        ellipse(706 + dx, 552 + dy, 15, 18, PINK)
    ellipse(706, 566, 26, 20, PINK)
    # coffee dripping off the guilty paw
    capsule(742, 596, 742, 648, 8, COFFEE)
    ellipse(742, 666, 12, 17, COFFEE)
    ellipse(676, 612, 10, 14, COFFEE)

    # ---- toppled red mug, on its side, mouth toward viewer-right ----
    arc(726, 740, 52, 46, math.pi * 0.55, math.pi * 1.75, 17, MUG_DARK)  # handle
    polygon([(694, 740), (852, 684), (904, 820), (742, 884)], OUTLINE)
    polygon([(702, 744), (846, 692), (894, 814), (748, 872)], MUG_RED)
    polygon([(702, 744), (846, 692), (862, 736), (718, 788)], MUG_DARK)
    ellipse(872, 754, 40, 66, WHITE, rot=-0.42)      # rim
    ellipse(872, 754, 30, 54, COFFEE, rot=-0.42)     # coffee still inside
    ellipse(864, 732, 12, 20, COFFEE_LIGHT, rot=-0.42)
    # splash droplets flying from the rim
    for sx, sy, r in ((938, 682, 13), (966, 738, 10), (928, 626, 9)):
        ellipse(sx, sy, r, r * 1.3, COFFEE)

    # pawprint trail in front: mug -> cat, convicting him
    pawprint(742, 962, 0.82, COFFEE, -0.35)
    pawprint(648, 986, 0.88, COFFEE, 0.3)
    pawprint(552, 960, 0.82, COFFEE, -0.3)
    pawprint(458, 986, 0.88, COFFEE, 0.25)

    return rows


def encode_png(rows):
    # box-downsample 2x2 -> 1024
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = rows[2 * y], rows[2 * y + 1]
        for x in range(1024):
            i = x * 6
            raw.append((r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2)
            raw.append((r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2)
            raw.append((r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)
    print("entry.png", len(data), "bytes, 1024x1024")


if __name__ == "__main__":
    main()
