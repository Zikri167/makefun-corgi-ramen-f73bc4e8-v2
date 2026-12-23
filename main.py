#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Pure-stdlib procedural illustration. Renders a 1024x1024 PNG.
The gag: one heroic noodle escapes the cup, spirals up the chopsticks,
loops around the glass helmet like Saturn's ring, and ends in the
corgi's happily slurping mouth. Toppings orbit the cup like planets.
"""
import math
import os
import random
import struct
import sys
import zlib

SS = 2                      # supersampling factor
W = H = 1024
SW, SH = W * SS, H * SS
BUF = bytearray(SW * SH * 3)
CLIP = None                 # (cx, cy, r) in supersampled coords


def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= SH:
        return
    if CLIP is not None:
        cx, cy, r = CLIP
        dy = y - cy
        if abs(dy) >= r:
            return
        half = int(math.sqrt(r * r - dy * dy))
        x0 = max(x0, cx - half)
        x1 = min(x1, cx + half)
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        BUF[i:i + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = col
        for k in range(i, i + n * 3, 3):
            BUF[k] = int(BUF[k] * ia + r * a)
            BUF[k + 1] = int(BUF[k + 1] * ia + g * a)
            BUF[k + 2] = int(BUF[k + 2] * ia + b * a)


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        half = int(rx * math.sqrt(1 - t * t))
        _span(yy, int(cx - half), int(cx + half), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def poly(points, col, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, int(nodes[i]), int(nodes[i + 1]), col, alpha)


def smooth(points, closed=True, steps=10):
    """Catmull-Rom smoothing through points."""
    pts = list(points)
    if closed:
        ext = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        ext = [pts[0]] + pts + [pts[-1], pts[-1]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i:i + 4]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
    if not closed:
        out.append(pts[-1])
    return out


def blob(points, col, alpha=255):
    poly(smooth(points, True, 8), col, alpha)


def line(p1, p2, width, col, alpha=255):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(2, int(dist / max(2.0, width * 0.35)))
    for s in range(steps + 1):
        t = s / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2, col, alpha)


def stroke(points, width, col, alpha=255, closed=False):
    pts = list(points)
    if closed and pts:
        pts = pts + [pts[0]]
    for a, b in zip(pts, pts[1:]):
        line(a, b, width, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255, rot=0.0, wobble=0.0):
    pts = []
    steps = max(8, int(abs(a1 - a0) * 40))
    cr, sr = math.cos(rot), math.sin(rot)
    for s in range(steps + 1):
        t = a0 + (a1 - a0) * s / steps
        w = 1.0 + wobble * math.sin(t * 9)
        x, y = rx * w * math.cos(t), ry * w * math.sin(t)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    stroke(pts, width, col, alpha)
    return pts


def heart(cx, cy, s, col, alpha=255):
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, col, alpha)


def sparkle(cx, cy, s, col, alpha=255):
    poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
          (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
          (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
          (cx - s * 0.22, cy - s * 0.22)], col, alpha)


# ---- palette -------------------------------------------------------------
INK = (43, 32, 40)
CREAM = (255, 243, 222)
SUIT = (250, 246, 238)
SUIT_SHADE = (214, 205, 190)
TEAL = (18, 96, 104)
TEAL_D = (10, 58, 68)
ORANGE = (232, 138, 60)
ORANGE_L = (247, 178, 96)
ORANGE_D = (196, 102, 38)
PINK = (248, 150, 160)
RED = (214, 48, 49)
RED_D = (164, 30, 38)
NOODLE = (250, 199, 84)
NOODLE_D = (214, 150, 44)
NAVY = (10, 18, 54)
EARTH = (52, 128, 214)
GREEN = (74, 184, 110)


def background(rng):
    top, bot = (9, 52, 62), (22, 110, 108)
    for y in range(SH):
        t = y / SH
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(y, 0, SW - 1, col)
    # warm diagonal light wash
    poly([(0, 1024), (0, 700), (620, 1024)], (255, 190, 110), 42)
    poly([(1024, 0), (1024, 330), (700, 0)], (120, 220, 220), 30)
    # cabin panel seams + rivets
    for x in (64, 960):
        rect(x, 0, 4, 1024, (6, 40, 48), 120)
    rect(0, 952, 1024, 4, (6, 40, 48), 110)
    for x in (64, 960):
        for y in range(60, 1000, 120):
            circle(x + 2, y, 6, (140, 200, 200), 130)
            circle(x, y - 2, 2.5, (220, 250, 250), 160)
    # control panel, top-left
    blob([(36, 44), (210, 44), (222, 56), (222, 150), (210, 162),
          (36, 162), (24, 150), (24, 56)], TEAL_D)
    blob([(40, 52), (206, 52), (214, 60), (214, 146), (206, 154),
          (40, 154), (32, 146), (32, 60)], (16, 80, 88))
    for i, c in enumerate([(255, 90, 90), (255, 200, 80), (110, 230, 150)]):
        circle(66 + i * 44, 84, 13, c)
        circle(62 + i * 44, 80, 4, (255, 255, 255), 200)
    for i in range(4):
        rect(52 + i * 40, 118, 26, 10, (140, 220, 220), 170)
    # floating cabin sparkles + broth droplets
    for _ in range(26):
        x, y = rng.uniform(20, 1004), rng.uniform(20, 1004)
        sparkle(x, y, rng.uniform(4, 10), (255, 240, 200), rng.randint(60, 150))
    for x, y, r in [(120, 470, 11), (950, 430, 9), (80, 880, 13), (560, 120, 8)]:
        circle(x, y, r, (255, 176, 84), 210)
        circle(x - r * 0.35, y - r * 0.35, r * 0.32, (255, 255, 255), 220)


def porthole(rng):
    global CLIP
    cx, cy = 748, 258
    circle(cx + 8, cy + 12, 238, (4, 34, 42), 160)          # drop shadow
    circle(cx, cy, 236, (196, 210, 208))                    # metal rim
    circle(cx, cy, 236, (0, 0, 0), 0)
    arc(cx, cy, 222, 222, math.pi * 0.9, math.pi * 1.7, 16, (240, 248, 246), 200)
    arc(cx, cy, 222, 222, -math.pi * 0.15, math.pi * 0.55, 16, (120, 140, 140), 160)
    circle(cx, cy, 202, NAVY)
    CLIP = (cx * SS, cy * SS, 202 * SS)
    # deep-space gradient blobs
    ellipse(cx - 60, cy - 70, 190, 130, (26, 36, 96), 160)
    ellipse(cx + 90, cy + 40, 150, 110, (16, 60, 90), 120)
    for _ in range(90):
        x = cx + rng.uniform(-195, 195)
        y = cy + rng.uniform(-195, 195)
        if math.hypot(x - cx, y - cy) < 196:
            r = rng.uniform(1.2, 3.2)
            circle(x, y, r, (255, 255, 255), rng.randint(120, 255))
    sparkle(cx - 120, cy - 110, 13, (255, 255, 255), 230)
    sparkle(cx + 140, cy - 60, 9, (200, 230, 255), 220)
    # little moon, top-right
    circle(cx + 118, cy - 128, 30, (238, 232, 210))
    circle(cx + 132, cy - 138, 26, NAVY)
    # Earth rising along the bottom of the window
    ex, ey, er = cx - 6, cy + 292, 272
    circle(ex, ey, er + 14, (110, 200, 255), 90)            # atmosphere glow
    circle(ex, ey, er, EARTH)
    ellipse(ex - 60, ey - er + 70, 200, 90, (96, 168, 238), 130)
    # continents
    blob([(ex - 196, ey - 168), (ex - 150, ey - 222), (ex - 84, ey - 238),
          (ex - 52, ey - 196), (ex - 88, ey - 160), (ex - 70, ey - 118),
          (ex - 128, ey - 104), (ex - 178, ey - 126)], GREEN)
    blob([(ex - 150, ey - 200), (ex - 104, ey - 222), (ex - 78, ey - 188),
          (ex - 116, ey - 164), (ex - 152, ey - 172)], (52, 160, 92))
    blob([(ex + 36, ey - 232), (ex + 118, ey - 248), (ex + 182, ey - 198),
          (ex + 158, ey - 150), (ex + 96, ey - 168), (ex + 78, ey - 128),
          (ex + 34, ey - 158), (ex + 16, ey - 198)], (88, 196, 118))
    blob([(ex + 84, ey - 214), (ex + 140, ey - 220), (ex + 152, ey - 184),
          (ex + 104, ey - 176)], (52, 160, 92))
    blob([(ex - 36, ey - 118), (ex + 26, ey - 132), (ex + 58, ey - 92),
          (ex + 6, ey - 66), (ex - 44, ey - 82)], GREEN)
    # puffy clouds
    for x, y, s in [(ex - 168, ey - 228, 38), (ex + 96, ey - 236, 44),
                    (ex - 16, ey - 196, 34), (ex + 196, ey - 158, 30),
                    (ex - 226, ey - 150, 28), (ex + 30, ey - 120, 30)]:
        ellipse(x, y, s, s * 0.36, (255, 255, 255), 235)
        ellipse(x - s * 0.4, y - s * 0.16, s * 0.5, s * 0.3, (255, 255, 255), 235)
        ellipse(x + s * 0.42, y - s * 0.12, s * 0.46, s * 0.28, (255, 255, 255), 235)
    arc(ex, ey, er - 4, er - 4, math.pi * 1.15, math.pi * 1.85, 7,
        (190, 235, 255), 200)
    ellipse(ex + 190, ey - 150, 90, 130, (8, 16, 52), 90)  # terminator shade
    CLIP = None
    # rim bolts
    for i in range(10):
        t = i / 10 * 2 * math.pi + 0.31
        x, y = cx + 219 * math.cos(t), cy + 219 * math.sin(t)
        circle(x, y, 11, (110, 130, 132))
        circle(x - 3, y - 3, 4, (235, 245, 245))


def noodle_ring(front):
    """Saturn ring of noodle around the helmet; drawn in two halves."""
    cx, cy, rx, ry, rot = 385, 500, 348, 90, -0.24
    a0, a1 = (0.02, math.pi - 0.02) if front else (math.pi + 0.02, 2 * math.pi - 0.02)
    arc(cx, cy, rx, ry, a0, a1, 30, NOODLE_D, 255, rot, 0.016)
    arc(cx, cy, rx, ry, a0, a1, 20, NOODLE, 255, rot, 0.016)
    arc(cx, cy - 5, rx, ry, a0, a1, 6, (255, 232, 160), 220, rot, 0.016)


def backpack_and_tether():
    # tether snaking to a wall hook
    pts = smooth([(215, 640), (120, 560), (150, 450), (70, 380), (84, 300)],
                 False, 12)
    stroke(pts, 13, (90, 110, 112))
    stroke(pts, 7, (190, 205, 205))
    circle(84, 292, 17, (150, 170, 170))
    circle(84, 292, 8, TEAL_D)
    # backpack
    blob([(116, 600), (220, 582), (242, 634), (232, 826), (214, 858),
          (126, 858), (100, 826), (98, 642)], TEAL)
    blob([(124, 624), (208, 610), (222, 650), (216, 816), (202, 838),
          (134, 838), (116, 816), (114, 654)], (26, 128, 134))
    rect(138, 660, 58, 16, (255, 200, 80))
    circle(152, 716, 15, RED)
    circle(186, 716, 15, (110, 230, 150))
    rect(140, 754, 56, 12, (170, 230, 230), 200)
    rect(140, 778, 56, 12, (170, 230, 230), 140)


def tail():
    blob([(238, 800), (150, 770), (108, 820), (140, 880), (225, 880)],
         ORANGE)
    blob([(150, 795), (118, 822), (142, 862), (185, 858), (180, 812)],
         CREAM)
    arc(150, 752, 62, 34, math.pi * 1.05, math.pi * 1.75, 7, (190, 235, 230), 150)
    arc(122, 792, 56, 30, math.pi * 1.0, math.pi * 1.7, 7, (190, 235, 230), 120)


def body():
    # suit torso, leaning with the diagonal composition
    blob([(268, 612), (500, 600), (560, 690), (548, 880), (500, 928),
          (292, 932), (232, 884), (226, 700)], SUIT)
    blob([(470, 612), (540, 690), (532, 872), (492, 916), (452, 916),
          (478, 760)], SUIT_SHADE, 150)
    # belly shading + suit seams
    ellipse(385, 830, 128, 92, (255, 252, 244), 160)
    arc(385, 760, 150, 130, math.pi * 0.15, math.pi * 0.85, 6,
        SUIT_SHADE, 200)
    # chest control panel
    blob([(318, 716), (452, 716), (464, 728), (464, 812), (452, 824),
          (318, 824), (306, 812), (306, 728)], TEAL)
    blob([(326, 724), (444, 724), (456, 734), (456, 804), (444, 816),
          (326, 816), (314, 804), (314, 734)], (20, 116, 124))
    for i, c in enumerate([(255, 90, 90), (255, 205, 80), (110, 230, 150),
                           (120, 200, 255)]):
        circle(348 + i * 40, 752, 13, c)
        circle(344 + i * 40, 748, 4, (255, 255, 255), 220)
    rect(332, 780, 106, 13, (170, 235, 235), 210)
    rect(332, 800, 70, 10, (170, 235, 235), 140)
    # mission patch: paw print on a red disc, left of the chest panel
    circle(262, 772, 32, RED)
    arc(262, 772, 28, 28, 0, 2 * math.pi, 4, CREAM)
    ellipse(262, 782, 12, 9.5, CREAM)
    for dx, dy in [(-16, -8), (-5.5, -14), (5.5, -14), (16, -8)]:
        ellipse(262 + dx, 772 + dy, 5, 7, CREAM)
    # legs + chunky boots, paddling in zero-g
    blob([(292, 880), (368, 880), (374, 946), (300, 952), (282, 920)], SUIT)
    blob([(420, 880), (496, 876), (522, 930), (512, 958), (436, 950),
          (414, 916)], SUIT)
    blob([(282, 934), (376, 930), (388, 958), (376, 982), (292, 984),
          (272, 962)], RED)
    blob([(428, 934), (518, 940), (534, 966), (518, 990), (440, 984),
          (420, 960)], RED)
    rect(284, 962, 96, 9, RED_D)
    rect(432, 964, 92, 9, RED_D)
    circle(330, 948, 7, CREAM)
    circle(476, 954, 7, CREAM)


def paw(cx, cy, s, flip=1):
    """Orange paw with visible pink beans, toes up."""
    ellipse(cx, cy, 44 * s, 50 * s, ORANGE)
    ellipse(cx - 10 * s * flip, cy - 14 * s, 30 * s, 34 * s, ORANGE_L, 170)
    for dx, dy, r in [(-30, -34, 13), (-10, -44, 14), (12, -44, 14),
                      (31, -33, 13)]:
        circle(cx + dx * s * flip, cy + dy * s, r * s, ORANGE)
        ellipse(cx + dx * s * flip, cy + (dy + 4) * s, r * 0.52 * s,
                r * 0.68 * s, PINK)
    ellipse(cx, cy + 14 * s, 19 * s, 15 * s, PINK)
    ellipse(cx - 6 * s, cy + 9 * s, 6 * s, 4 * s, (255, 210, 215), 220)


def arms():
    # left arm waving, paw beans to camera
    stroke(smooth([(262, 690), (196, 668), (158, 628)], False, 10), 62, SUIT)
    stroke(smooth([(262, 700), (200, 680), (166, 644)], False, 10), 20,
           SUIT_SHADE, 130)
    line((176, 640), (206, 676), 17, RED)
    paw(138, 578, 1.05)
    # right arm reaching to the chopsticks
    stroke(smooth([(516, 712), (588, 706), (638, 692)], False, 10), 60, SUIT)
    line((560, 682), (566, 728), 17, RED)


def head():
    # ears
    blob([(252, 330), (196, 158), (218, 128), (268, 142), (348, 238),
          (340, 330)], ORANGE)
    blob([(518, 330), (574, 158), (552, 128), (502, 142), (422, 238),
          (430, 330)], ORANGE)
    blob([(256, 300), (228, 182), (246, 168), (282, 196), (322, 258),
          (314, 308)], PINK)
    blob([(514, 300), (542, 182), (524, 168), (488, 196), (448, 258),
          (456, 308)], PINK)
    blob([(240, 210), (226, 160), (252, 176), (282, 226)], ORANGE_D, 120)
    blob([(530, 210), (544, 160), (518, 176), (488, 226)], ORANGE_D, 120)
    # big round face
    ellipse(385, 418, 218, 192, ORANGE)
    ellipse(330, 330, 150, 105, ORANGE_L, 150)              # soft top light
    ellipse(552, 470, 62, 120, ORANGE_D, 110)               # side shade
    ellipse(218, 470, 56, 112, ORANGE_D, 80)
    # white forehead blaze flowing into the muzzle
    blob([(385, 232), (424, 300), (430, 400), (470, 500), (440, 586),
          (385, 606), (330, 586), (300, 500), (340, 400), (346, 300)], CREAM)
    ellipse(385, 528, 128, 88, CREAM)
    ellipse(385, 500, 104, 66, (255, 250, 238), 170)
    # cheek fluff tufts
    for sx in (-1, 1):
        blob([(385 + sx * 196, 452), (385 + sx * 248, 486),
              (385 + sx * 200, 512), (385 + sx * 238, 548),
              (385 + sx * 182, 552)], ORANGE)
    # blush, big and unashamed
    ellipse(238, 508, 56, 32, (250, 120, 140), 165)
    ellipse(532, 508, 56, 32, (250, 120, 140), 165)
    ellipse(232, 500, 30, 16, (255, 160, 170), 150)
    ellipse(526, 500, 30, 16, (255, 160, 170), 150)
    # happy closed eyes (∩ ∩) + brows
    arc(296, 438, 40, 34, math.pi * 1.08, math.pi * 1.92, 15, INK)
    arc(474, 438, 40, 34, math.pi * 1.08, math.pi * 1.92, 15, INK)
    arc(296, 392, 34, 22, math.pi * 1.15, math.pi * 1.85, 9, ORANGE_D)
    arc(474, 392, 34, 22, math.pi * 1.15, math.pi * 1.85, 9, ORANGE_D)
    # nose
    blob([(352, 482), (418, 482), (408, 518), (385, 528), (362, 518)], INK)
    ellipse(372, 494, 11, 6, (255, 255, 255), 210)
    # slurp mouth: open, tongue out, noodle incoming
    ellipse(385, 562, 46, 38, (122, 44, 52))
    ellipse(385, 556, 38, 30, (86, 28, 40))
    blob([(356, 566), (414, 566), (408, 598), (385, 608), (362, 598)],
         (250, 128, 148))
    line((385, 574), (385, 594), 5, (226, 96, 120))
    arc(385, 540, 52, 40, math.pi * 0.12, math.pi * 0.88, 7, INK, 160)
    # freckles
    for x, y in [(300, 528), (322, 540), (470, 528), (448, 540)]:
        circle(x, y, 4, ORANGE_D, 170)


def helmet():
    cx, cy, r = 385, 408, 274
    # glass tint + sheen
    circle(cx, cy, r, (170, 225, 240), 36)
    blob([(cx - 210, cy - 150), (cx - 90, cy - 238), (cx + 30, cy - 252),
          (cx - 60, cy - 120), (cx - 150, cy - 60)], (255, 255, 255), 52)
    arc(cx, cy, r - 26, r - 26, math.pi * 1.12, math.pi * 1.52, 20,
        (255, 255, 255), 190)
    arc(cx, cy, r - 44, r - 44, math.pi * 1.18, math.pi * 1.42, 9,
        (255, 255, 255), 150)
    sparkle(cx - 196, cy - 176, 16, (255, 255, 255), 230)
    circle(cx + 208, cy + 150, 8, (255, 255, 255), 120)
    # metal rim
    arc(cx, cy, r, r, 0, 2 * math.pi, 20, (206, 218, 216))
    arc(cx, cy, r, r, math.pi * 1.05, math.pi * 1.65, 20, (244, 250, 248))
    arc(cx, cy, r, r, -math.pi * 0.1, math.pi * 0.5, 20, (138, 158, 158))
    arc(cx, cy, r - 14, r - 14, 0, 2 * math.pi, 5, TEAL, 200)
    # collar
    ellipse(cx, cy + r - 14, 168, 34, (160, 178, 178))
    ellipse(cx, cy + r - 22, 168, 30, (226, 236, 234))
    ellipse(cx, cy + r - 22, 126, 20, (196, 210, 210))
    for dx in (-128, -64, 0, 64, 128):
        circle(cx + dx, cy + r - 14, 8, TEAL)
        circle(cx + dx - 3, cy + r - 17, 3, (255, 255, 255), 220)


def slurp_strand():
    """The final stretch: ring -> mouth, with slurp motion lines."""
    pts = smooth([(596, 540), (540, 566), (478, 574), (428, 562)], False, 12)
    stroke(pts, 17, NOODLE_D)
    stroke(pts, 11, NOODLE)
    stroke([(x, y - 3) for x, y in pts], 4, (255, 232, 160), 220)
    for x, y, dx, dy in [(520, 516, 34, -8), (540, 606, 36, 6),
                         (486, 620, 28, 12)]:
        line((x, y), (x + dx, y + dy), 7, CREAM, 190)


def egg(cx, cy, s, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(33):
        t = i / 32 * 2 * math.pi
        x, y = 40 * s * math.cos(t), 30 * s * math.sin(t)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    poly(pts, (255, 252, 246))
    circle(cx + 4 * s, cy - 2 * s, 17 * s, (255, 166, 40))
    circle(cx - 2 * s, cy - 8 * s, 6 * s, (255, 214, 120))


def narutomaki(cx, cy, s):
    circle(cx, cy, 34 * s, (255, 252, 246))
    pts = []
    for i in range(61):
        t = i / 60 * 4.4 * math.pi
        r = 3 + 24 * s * i / 60
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    stroke(pts, 8 * s, (250, 130, 160))


def cup_and_toppings():
    cx = 772
    # dashed orbit ring for the planet-toppings
    for i in range(46):
        t = i / 46 * 2 * math.pi
        if i % 2 == 0:
            circle(cx + 222 * math.cos(t), 796 + 158 * math.sin(t), 4.5,
                   (255, 240, 210), 170)
    # cup body
    blob([(612, 694), (932, 694), (902, 900), (880, 926), (664, 926),
          (642, 900)], RED)
    blob([(852, 694), (932, 694), (902, 900), (880, 926), (826, 926),
          (842, 800)], RED_D, 170)
    blob([(632, 710), (676, 710), (664, 900), (652, 896)], (255, 140, 130), 130)
    # white label band + RAMEN
    poly([(626, 792), (918, 792), (906, 884), (638, 884)], CREAM)
    poly([(626, 792), (918, 792), (916, 806), (628, 806)], (255, 205, 90))
    word = "RAMEN"
    glyphs = {
        "R": [[(0, 1), (0, 0), (0.62, 0), (0.8, 0.22), (0.62, 0.46), (0, 0.46)],
              [(0.42, 0.46), (0.82, 1)]],
        "A": [[(0, 1), (0.42, 0), (0.84, 1)], [(0.2, 0.62), (0.64, 0.62)]],
        "M": [[(0, 1), (0, 0), (0.42, 0.52), (0.84, 0), (0.84, 1)]],
        "E": [[(0.78, 0), (0, 0), (0, 1), (0.78, 1)], [(0, 0.5), (0.62, 0.5)]],
        "N": [[(0, 1), (0, 0), (0.84, 1), (0.84, 0)]],
    }
    gw, gh, gap = 40, 56, 14
    total = len(word) * gw + (len(word) - 1) * gap
    x0, y0 = cx - total / 2, 810
    for i, ch in enumerate(word):
        ox = x0 + i * (gw + gap)
        for seg in glyphs[ch]:
            stroke([(ox + px * gw, y0 + py * gh) for px, py in seg], 10, RED_D)
    # rim + broth
    ellipse(cx, 694, 168, 46, (255, 226, 200))
    ellipse(cx, 694, 152, 38, (244, 138, 52))
    ellipse(cx - 30, 686, 96, 24, (255, 172, 84), 200)
    for rx, ry, a0 in [(110, 26, 0.2), (76, 18, 2.4), (44, 11, 4.2)]:
        arc(cx, 694, rx, ry, a0, a0 + 3.6, 8, NOODLE)
    egg(cx - 92, 688, 0.72, -0.3)
    narutomaki(cx + 96, 690, 0.62)
    for x, y in [(cx - 20, 706), (cx + 40, 680), (cx + 128, 704)]:
        arc(x, y, 9, 6, 0, 2 * math.pi, 5, (70, 190, 110))
    # noodle tornado rising to the chopsticks
    pts = []
    for i in range(81):
        t = i / 80
        ang = t * 5.2 * math.pi
        wdt = 58 * (1 - t) + 16
        pts.append((cx + 6 + wdt * math.cos(ang), 688 - t * 118))
    stroke(pts, 15, NOODLE_D)
    stroke(pts, 9, NOODLE)
    stroke([(x - 3, y - 2) for x, y in pts], 3.5, (255, 232, 160), 200)
    # strand from tornado top up to the helmet ring
    pts2 = smooth([(cx + 16, 574), (742, 512), (722, 462), (716, 424)],
                  False, 12)
    stroke(pts2, 16, NOODLE_D)
    stroke(pts2, 10, NOODLE)
    # chopsticks gripped by the right paw
    line((646, 676), (806, 566), 13, (146, 92, 52))
    line((646, 676), (806, 566), 6, (196, 138, 84))
    line((652, 700), (826, 602), 13, (146, 92, 52))
    line((652, 700), (826, 602), 6, (196, 138, 84))
    paw(648, 688, 0.78, flip=-1)
    # orbiting planet-toppings
    egg(938, 648, 0.95, 0.5)
    narutomaki(586, 884, 0.95)
    for x, y in [(902, 918), (930, 890), (876, 942)]:
        arc(x, y, 15, 11, 0, 2 * math.pi, 8, (70, 190, 110))
        arc(x, y, 7, 5, 0, 2 * math.pi, 4, (170, 240, 190))
    # floating spoon
    stroke(smooth([(612, 640), (648, 606), (676, 580)], False, 8), 11,
           (206, 218, 220))
    ellipse(690, 568, 30, 19, (222, 232, 234))
    ellipse(690, 566, 21, 12, (255, 172, 84))
    ellipse(682, 562, 8, 4, (255, 226, 170))
    # broth droplets with highlights
    for x, y, r in [(560, 768, 13), (958, 780, 11), (700, 500, 9),
                    (884, 556, 8)]:
        circle(x, y, r, (255, 176, 84))
        circle(x - r * 0.35, y - r * 0.35, r * 0.32, (255, 255, 255), 230)
    # heart-shaped steam
    heart(916, 540, 30, (255, 170, 185), 215)
    heart(952, 474, 21, (255, 190, 200), 190)
    heart(884, 478, 16, (255, 210, 218), 170)
    heart(648, 596, 15, (255, 200, 208), 165)


def render(path):
    rng = random.Random(20261223)
    background(rng)
    porthole(rng)
    backpack_and_tether()
    noodle_ring(front=False)
    tail()
    body()
    arms()
    head()
    noodle_ring(front=True)
    slurp_strand()
    helmet()
    stroke(smooth([(206, 648), (158, 612), (128, 576)], False, 10), 54, SUIT)
    line((140, 588), (172, 622), 16, RED)
    paw(116, 528, 1.08)
    cup_and_toppings()
    # gentle vignette
    for i in range(26):
        arc(512, 512, 760 - i * 7, 760 - i * 7, 0, 2 * math.pi, 9,
            (4, 26, 34), 7)
    # downsample 2x -> 1024x1024
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (BUF[i0] + BUF[i0 + 3] + BUF[i1] + BUF[i1 + 3]) >> 2
            out[j + 1] = (BUF[i0 + 1] + BUF[i0 + 4] + BUF[i1 + 1] + BUF[i1 + 4]) >> 2
            out[j + 2] = (BUF[i0 + 2] + BUF[i0 + 5] + BUF[i1 + 2] + BUF[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    render(sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png")
