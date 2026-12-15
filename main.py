#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Pure-stdlib procedural cartoon. Renders at 2x with a tiny scanline
rasterizer, box-downscales for anti-aliasing, encodes a 1024x1024 PNG
with zlib+struct. Deterministic, no network, no external assets.
"""
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor
W = SIZE * SS
MAX_BYTES = 1024 * 1024     # 1 MiB

# ---- palette (limited, punchy) -------------------------------------------
INK    = (38, 32, 48)
WALL   = (246, 214, 165)
WALL_D = (236, 193, 138)
FLOOR  = (172, 102, 70)
TEAL   = (22, 132, 130)
TEAL_D = (14, 98, 104)
TEAL_L = (44, 164, 154)
CORAL  = (233, 93, 72)
CORAL_D = (198, 63, 53)
MUSTARD = (242, 178, 64)
GOLD   = (233, 165, 72)
GOLD_D = (197, 124, 43)
GOLD_L = (249, 198, 112)
CREAM  = (255, 239, 206)
WHITE  = (255, 252, 244)
SHADE  = (224, 219, 205)
PINK   = (246, 168, 138)
RED    = (201, 48, 57)

fb = bytearray(W * W * 3)


def _span(y, x0, x1, c):
    if y < 0 or y >= W:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    fb[i:(y * W + x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
    for y in range(int(round(y0 * SS)), int(round(y1 * SS)) + 1):
        _span(y, xa, xb, c)


def ellipse(cx, cy, rx, ry, c):
    cyi, ryi = cy * SS, ry * SS
    for y in range(int(cyi - ryi), int(cyi + ryi) + 1):
        t = (y - cyi) / ryi
        if abs(t) > 1:
            continue
        dx = rx * SS * math.sqrt(1 - t * t)
        _span(y, int(round(cx * SS - dx)), int(round(cx * SS + dx)), c)


def ellipse_o(cx, cy, rx, ry, fill, lw=6):
    ellipse(cx, cy, rx, ry, INK)
    ellipse(cx, cy, rx - lw, ry - lw, fill)


def poly(pts, c):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(round(xs[i])), int(round(xs[i + 1])), c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


def rrect_o(x0, y0, x1, y1, r, fill, lw=6):
    rrect(x0, y0, x1, y1, r, INK)
    rrect(x0 + lw, y0 + lw, x1 - lw, y1 - lw, max(2, r - lw), fill)


def line(p0, p1, w, c):
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, c)


def polyline(pts, w, c, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(seq, seq[1:]):
        line(a, b, w, c)


def poly_o(pts, fill, lw=6):
    poly(pts, fill)
    polyline(pts, lw, INK, closed=True)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(8, int(abs(a1 - a0) * 24))
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, w, c)


def rot_ellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                    cy + ex * math.sin(a) + ey * math.cos(a)))
    poly(pts, c)
    return pts


def feather(cx, cy, length, width, deg, fill=WHITE):
    """A little down feather: pointed-oval vane + shaft."""
    a = math.radians(deg)
    pts = []
    for i in range(25):
        t = i / 24                       # 0..1 along feather
        along = (t - 0.5) * length
        half = width * math.sin(math.pi * (0.12 + 0.8 * t)) * (1 - 0.55 * t)
        pts.append((cx + along * math.cos(a) - half * math.sin(a),
                    cy + along * math.sin(a) + half * math.cos(a)))
    for i in range(24, -1, -1):
        t = i / 24
        along = (t - 0.5) * length
        half = width * math.sin(math.pi * (0.12 + 0.8 * t)) * (1 - 0.55 * t)
        pts.append((cx + along * math.cos(a) + half * math.sin(a),
                    cy + along * math.sin(a) - half * math.cos(a)))
    poly_o(pts, fill, lw=4)
    tip = (cx + length * 0.52 * math.cos(a), cy + length * 0.52 * math.sin(a))
    base = (cx - length * 0.52 * math.cos(a), cy - length * 0.52 * math.sin(a))
    line(base, tip, 4, SHADE)


def puff(cx, cy, rx, ry, fill=WHITE):
    ellipse_o(cx, cy, rx, ry, fill, lw=5)


# ---- tiny stroke font (only the glyphs the caption needs) -----------------
FONT = {
    'I': [[(0.6, 0), (3.4, 0)], [(2, 0), (2, 6)], [(0.6, 6), (3.4, 6)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    'X': [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    'P': [[(0, 6), (0, 0), (2.9, 0), (4, 1.1), (4, 2.6), (2.9, 3.6), (0, 3.6)]],
    'L': [[(0, 0), (0, 6), (4, 6)]],
    'O': [[(1.1, 0), (2.9, 0), (4, 1.2), (4, 4.8), (2.9, 6), (1.1, 6),
           (0, 4.8), (0, 1.2), (1.1, 0)]],
    'D': [[(0, 6), (0, 0), (2.4, 0), (4, 1.6), (4, 4.4), (2.4, 6), (0, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'S': [[(3.6, 1.1), (2.6, 0.1), (1.2, 0), (0.1, 1.1), (0.7, 2.7),
           (3.2, 3.7), (4, 4.8), (3, 6), (1.2, 6), (0.2, 5)]],
    'W': [[(0, 0), (0.9, 6), (2, 2.4), (3.1, 6), (4, 0)]],
    ' ': [],
}


def text(s, cx, cy, unit=6.6, w=7, c=INK):
    adv = 5.1 * unit
    x = cx - (len(s) * adv - 1.1 * unit) / 2
    y = cy - 3 * unit
    for ch in s:
        if ch == '.':
            ellipse(x + 2 * unit, y + 5.6 * unit, unit * 0.55, unit * 0.55, c)
        else:
            for stroke in FONT[ch]:
                polyline([(x + px * unit, y + py * unit) for px, py in stroke], w, c)
        x += adv


# ---- scene -----------------------------------------------------------------
def draw():
    # wall + floor
    rect(0, 0, SIZE, SIZE, WALL)
    for x in range(64, SIZE, 128):                    # subtle wallpaper stripes
        rect(x, 0, x + 26, 852, WALL_D)
    rect(0, 852, SIZE, SIZE, FLOOR)
    rect(0, 842, SIZE, 858, INK)
    for x in range(-200, SIZE, 220):                  # floor boards
        line((x, SIZE), (x + 130, 858), 5, (146, 84, 56))
    ellipse(512, 945, 430, 66, CORAL_D)               # rug
    ellipse(512, 945, 392, 54, MUSTARD)
    ellipse(512, 945, 330, 42, CORAL)

    # crooked picture frame (storytelling: it felt the blast too)
    fr = [(96, 108), (318, 78), (348, 268), (126, 298)]
    poly_o(fr, MUSTARD, lw=8)
    inner = [(122, 126), (300, 102), (324, 250), (146, 274)]
    poly_o(inner, CREAM, lw=5)
    # bone portrait inside the frame
    line((188, 204), (258, 180), 40, INK)
    line((188, 204), (258, 180), 28, MUSTARD)
    for bx, by in ((180, 186), (184, 216), (264, 164), (268, 194)):
        ellipse_o(bx, by, 23, 23, MUSTARD, lw=5)
    line((150, 108), (196, 52), 5, INK)               # hanging wire, askew

    # explosion tick-marks around the seat (behind sofa front)
    for ang in range(-160, -15, 18):
        a = math.radians(ang)
        cx, cy = 512, 700
        line((cx + 300 * math.cos(a), cy + 210 * math.sin(a)),
             (cx + 345 * math.cos(a), cy + 245 * math.sin(a)), 9, CORAL)

    # sofa body
    rrect_o(96, 424, 928, 800, 70, TEAL, lw=8)        # backrest
    rrect_o(132, 456, 404, 668, 46, TEAL_L, lw=6)     # back cushion L
    rrect_o(620, 456, 892, 668, 46, TEAL_L, lw=6)     # back cushion R
    rrect_o(404, 448, 620, 668, 46, MUSTARD, lw=6)    # back cushion C
    for bx, by in ((268, 560), (756, 560)):           # cushion buttons
        ellipse(bx, by, 11, 11, TEAL_D)
    rrect_o(178, 676, 846, 856, 40, TEAL_D, lw=8)     # seat base
    rrect_o(196, 652, 424, 772, 38, MUSTARD, lw=7)    # seat cushion L
    rrect_o(600, 652, 828, 772, 38, MUSTARD, lw=7)    # seat cushion R
    for bx, by in ((310, 712), (714, 712)):
        ellipse(bx, by, 10, 10, GOLD_D)
    rrect_o(62, 552, 216, 842, 58, TEAL, lw=8)        # arm L
    rrect_o(808, 552, 962, 842, 58, TEAL, lw=8)       # arm R
    ellipse_o(139, 566, 78, 40, TEAL_L, lw=6)
    ellipse_o(885, 566, 78, 40, TEAL_L, lw=6)
    rect(150, 850, 186, 896, INK)                     # legs
    rect(838, 850, 874, 896, INK)

    # the exploded centre cushion: torn flaps folded outward
    flap_l = [(452, 646), (356, 668), (318, 742), (372, 726), (352, 792),
              (448, 776), (478, 706)]
    flap_r = [(572, 646), (668, 668), (706, 742), (652, 726), (672, 792),
              (576, 776), (546, 706)]
    poly_o(flap_l, CORAL_D, lw=7)
    poly_o(flap_r, CORAL_D, lw=7)
    torn = [(452, 646), (486, 676), (512, 652), (540, 678), (572, 646),
            (560, 730), (512, 756), (464, 730)]
    poly_o(torn, CREAM, lw=6)                         # ripped-open innards
    for i in range(5):                                # burst stitching
        line((380 + i * 18, 700 + i * 14), (398 + i * 18, 712 + i * 14), 6, CREAM)
        line((644 - i * 18, 700 + i * 14), (626 - i * 18, 712 + i * 14), 6, CREAM)

    # feathers already airborne (behind the dog)
    feather(196, 392, 92, 26, -32)
    feather(848, 404, 96, 27, 24)
    feather(150, 512, 76, 22, 38)
    feather(884, 528, 78, 22, -42)
    feather(300, 300, 70, 20, 18)
    feather(724, 330, 66, 19, -18)

    # back row of fluff the dog is enthroned in: many small round puffs,
    # scalloped like real stuffing, leaving the coral cushions visible
    for cx, cy, r in ((330, 676, 52), (410, 646, 56), (512, 632, 60),
                      (614, 646, 56), (694, 676, 52), (282, 724, 48),
                      (742, 724, 48)):
        puff(cx, cy, r, r * 0.86)

    # ---- the culprit ------------------------------------------------------
    # tail curling out to the right, very pleased with itself
    tail = [(656, 800), (776, 792), (848, 712), (838, 616)]
    polyline(tail, 66, INK)
    polyline(tail, 50, GOLD)
    ellipse_o(838, 608, 34, 42, GOLD_L, lw=6)

    ellipse_o(376, 796, 102, 78, GOLD, lw=7)          # haunch L
    ellipse_o(648, 796, 102, 78, GOLD, lw=7)          # haunch R
    ellipse_o(512, 656, 182, 196, GOLD, lw=8)         # proud upright body
    ellipse(512, 692, 108, 142, CREAM)                # chest
    arc(512, 692, 108, 142, math.radians(35), math.radians(145), 6, GOLD_D)

    # torn cushion flaps re-drawn in front of the haunches so the burst
    # seat reads on both sides of the dog
    poly_o(flap_l, CORAL, lw=7)
    poly_o(flap_r, CORAL, lw=7)
    for i in range(4):
        line((384 + i * 18, 698 + i * 15), (402 + i * 18, 710 + i * 15), 6, CREAM)
        line((640 - i * 18, 698 + i * 15), (622 - i * 18, 710 + i * 15), 6, CREAM)
    # ripped-open centre of the cushion, peeking between the front legs:
    # jagged torn edge, not a neat envelope flap
    poly_o([(448, 730), (470, 706), (488, 734), (508, 708), (526, 736),
            (546, 710), (576, 732), (560, 762), (574, 792), (512, 818),
            (452, 794), (464, 762)], CREAM, lw=6)
    # cream torn lining along each flap's inner edge
    polyline([(452, 652), (470, 700), (452, 740), (466, 772)], 10, CREAM)
    polyline([(572, 652), (554, 700), (572, 740), (558, 772)], 10, CREAM)

    # front legs planted straight and proud in front of the chest
    rrect_o(424, 648, 486, 824, 30, GOLD_L, lw=7)
    rrect_o(538, 648, 600, 824, 30, GOLD_L, lw=7)

    # ears first, then head
    rot_ellipse(362, 408, 58, 122, 16, INK)
    rot_ellipse(362, 408, 50, 114, 16, GOLD_D)
    rot_ellipse(662, 408, 58, 122, -16, INK)
    rot_ellipse(662, 408, 50, 114, -16, GOLD_D)
    ellipse_o(512, 382, 168, 152, GOLD, lw=8)         # head
    ellipse(512, 330, 128, 92, GOLD_L)                # forehead light
    # soft head tuft: three rounded bumps
    for tx, ty, tr in ((474, 240, 30), (512, 226, 34), (550, 240, 30)):
        ellipse_o(tx, ty, tr, tr * 0.8, GOLD_L, lw=6)
    ellipse(512, 262, 120, 40, GOLD_L)

    # collar + tag
    arc(512, 470, 128, 96, math.radians(28), math.radians(152), 30, RED)
    ellipse_o(512, 560, 24, 24, MUSTARD, lw=6)
    ellipse(512, 560, 7, 7, INK)

    # muzzle
    ellipse_o(512, 456, 94, 64, CREAM, lw=6)
    ellipse_o(512, 428, 36, 26, INK, lw=4)            # nose
    ellipse(500, 419, 11, 7, WHITE)
    line((512, 452), (512, 472), 7, INK)
    # smug, lopsided, totally-innocent smile
    arc(528, 458, 44, 30, math.radians(18), math.radians(128), 8, INK)
    ellipse(430, 452, 26, 15, PINK)                   # blush
    ellipse(594, 452, 26, 15, PINK)

    # side-eye: pupils slid away, lids low, brows raised in innocence
    for ex, brow_y in ((444, 318), (580, 306)):
        ellipse_o(ex, 378, 32, 23, WHITE, lw=6)
        ellipse(ex + 13, 374, 13, 15, INK)            # pupil looking away
        ellipse(ex + 17, 368, 4, 5, WHITE)
        arc(ex, 382, 34, 26, math.radians(180), math.radians(345), 9, INK)
        arc(ex, brow_y + 26, 36, 30, math.radians(195), math.radians(330), 9, GOLD_D)

    # front fluff: scalloped mound of small puffs spilling off the seat,
    # paws resting on top of the evidence
    for cx, cy, r in ((300, 800, 54), (392, 830, 58), (512, 848, 62),
                      (632, 830, 58), (724, 800, 54), (252, 748, 44),
                      (772, 748, 44), (348, 768, 46), (676, 768, 46),
                      (452, 812, 44), (572, 812, 44)):
        puff(cx, cy, r, r * 0.84)
    ellipse_o(455, 838, 46, 30, CREAM, lw=6)          # paw L on fluff
    ellipse_o(569, 838, 46, 30, CREAM, lw=6)          # paw R on fluff
    for px, py in ((440, 826), (464, 824), (554, 824), (578, 826)):
        line((px, py), (px + 1, py + 18), 6, INK)     # toe lines

    # foreground feathers + stray fluff balls
    feather(238, 612, 84, 24, -52)
    feather(800, 640, 88, 25, 48)
    feather(392, 168, 72, 21, 30)
    feather(128, 700, 68, 20, -14)
    feather(902, 716, 70, 20, 16)
    for cx, cy, r in ((238, 424, 17), (792, 440, 18), (340, 540, 19),
                      (692, 548, 20), (176, 300, 19), (862, 300, 21),
                      (139, 540, 24), (330, 912, 30), (700, 918, 34),
                      (520, 928, 26)):
        puff(cx, cy, r, r * 0.82)
    # retriever feathering: soft fur strokes on ears and chest
    for fx, fy, dx in ((352, 420, -8), (366, 470, -6), (672, 420, 8),
                       (658, 470, 6)):
        arc(fx, fy, 26, 44, math.radians(60), math.radians(130), 6, GOLD)
    for fx in (468, 512, 556):
        arc(fx, 640, 24, 30, math.radians(30), math.radians(150), 6, GOLD_L)
    # the giveaway: one feather stuck on his head, one on his nose
    feather(428, 232, 78, 22, 34)
    feather(552, 414, 52, 15, 24)

    # speech bubble: the official statement
    poly_o([(648, 238), (612, 322), (700, 262)], WHITE, lw=6)
    ellipse_o(768, 158, 222, 98, WHITE, lw=7)
    text("IT EXPLODED", 768, 128)
    text("ON ITS OWN.", 768, 188)


# ---- output ------------------------------------------------------------------
def downscale():
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * row
        r1 = r0 + row
        o = y * SIZE * 3
        for x in range(SIZE):
            i = x * 6
            j = o + x * 3
            out[j] = (fb[r0 + i] + fb[r0 + i + 3] + fb[r1 + i] + fb[r1 + i + 3]) >> 2
            out[j + 1] = (fb[r0 + i + 1] + fb[r0 + i + 4] +
                          fb[r1 + i + 1] + fb[r1 + i + 4]) >> 2
            out[j + 2] = (fb[r0 + i + 2] + fb[r0 + i + 5] +
                          fb[r1 + i + 2] + fb[r1 + i + 5]) >> 2
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    rgb = downscale()
    assert len(rgb) == SIZE * SIZE * 3, "framebuffer size mismatch"
    png = encode_png(rgb)
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", png[16:24])
    assert (w, h) == (SIZE, SIZE), f"dimensions {w}x{h}, want {SIZE}x{SIZE}"
    assert len(png) <= MAX_BYTES, f"PNG {len(png)} bytes exceeds 1 MiB"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print(f"wrote {path}: {w}x{h}, {len(png)} bytes")


if __name__ == "__main__":
    main()
