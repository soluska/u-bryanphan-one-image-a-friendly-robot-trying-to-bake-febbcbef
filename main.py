#!/usr/bin/env python3
"""A tiny, flour-dusted kitchen robot proudly presents a lopsided sourdough.

Pure standard library. Draws the whole scene procedurally at 2x and
downsamples, then writes a 1024x1024 PNG to /output/entry.png
(or ./entry.png when /output is not writable, for local runs).
Deterministic: fixed geometry, seeded flour specks, no network.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
FW, FH = W * S, H * S
buf = bytearray(FW * FH * 3)
OX = OY = 0  # group offset, used to stage the robot left of the loaf


def put(x, y, c):
    if 0 <= x < FW and 0 <= y < FH:
        i = (y * FW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < FW and 0 <= y < FH:
        i = (y * FW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0 = x0 + OX, y0 + OY
    x1, y1 = x1 + OX, y1 + OY
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(FH, y1)):
        i = (y * FW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = (cx + OX) * S, (cy + OY) * S, rx * S, ry * S
    r = max(rx, ry)
    cosr, sinr = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, c)


def ellipse_soft(cx, cy, rx, ry, c, alpha):
    cx, cy, rx, ry = (cx + OX) * S, (cy + OY) * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            u, v = (x - cx) / rx, (y - cy) / ry
            d = u * u + v * v
            if d <= 1.0:
                blend(x, y, c, alpha * (1 - d) ** 0.7)


def rrect(x0, y0, x1, y1, rad, c):
    rect(x0 + rad, y0, x1 - rad, y1, c)
    rect(x0, y0 + rad, x1, y1 - rad, c)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        ellipse(cx, cy, rad, rad, c)


def poly(pts, c):
    pts = [((x + OX) * S, (y + OY) * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x in range(int(a), int(b) + 1):
                put(x, y, c)


def blob(cx, cy, rx, ry, c, wobble, phase=0.0, rot=0.0):
    """Organic closed blob: radius modulated by a few sine harmonics."""
    pts = []
    for i in range(140):
        t = i / 140 * 2 * math.pi
        m = 1.0
        for k, amp in enumerate(wobble, start=2):
            m += amp * math.sin(k * t + phase + k * 1.7)
        x, y = math.cos(t) * rx * m, math.sin(t) * ry * m
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    poly(pts, c)
    return pts


def line(x0, y0, x1, y1, width, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, width / 2, c)


def curve(pts, width, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    pts = []
    for i in range(41):
        t = a0 + (a1 - a0) * i / 40
        pts.append((cx + math.cos(t) * rx, cy + math.sin(t) * ry))
    curve(pts, width, c)


# palette
CREAM = (253, 238, 205)
WALL = (250, 224, 178)
WALL2 = (244, 205, 150)
WOOD = (176, 116, 72)
WOOD_D = (140, 86, 50)
TEAL = (64, 178, 172)
TEAL_D = (38, 128, 128)
TEAL_L = (150, 226, 216)
FACE = (38, 52, 66)
EYE = (255, 244, 214)
PINK = (250, 150, 150)
WHITE = (255, 252, 246)
FLOUR = (255, 255, 250)
CRUST = (214, 138, 58)
CRUST_D = (170, 96, 36)
CRUST_L = (242, 186, 104)
CRUMB = (250, 222, 168)
RED = (224, 84, 76)
INK = (70, 48, 38)


def scene():
    # ---- kitchen backdrop: warm wall, arch window, shelf, counter ----
    for y in range(H):
        t = y / H
        c = tuple(int(WALL[i] * (1 - t) + WALL2[i] * t) for i in range(3))
        rect(0, y, W, y + 1, c)
    # soft sun glow upper right
    ellipse_soft(830, 180, 420, 420, (255, 246, 205), 0.55)
    # arch window left
    rrect(66, 96, 300, 470, 110, (255, 250, 232))
    rrect(84, 114, 282, 452, 96, (178, 222, 226))
    ellipse(150, 210, 46, 30, WHITE)
    ellipse(196, 196, 56, 36, WHITE)
    ellipse(238, 300, 40, 24, (235, 248, 248))
    rect(176, 120, 190, 452, (255, 250, 232))
    rect(84, 276, 282, 290, (255, 250, 232))
    # bunting across the top
    cols = [RED, (246, 178, 84), TEAL, PINK, (246, 178, 84), RED, TEAL]
    pts = [(x, 58 + 46 * math.sin(x / W * math.pi)) for x in range(0, W + 1, 32)]
    curve(pts, 5, INK)
    for i, x in enumerate(range(90, W - 60, 128)):
        y = 58 + 46 * math.sin(x / W * math.pi)
        poly([(x - 34, y), (x + 34, y + 4), (x, y + 66)], cols[i % len(cols)])
    # counter
    rect(0, 806, W, 1024, WOOD)
    rect(0, 806, W, 836, (198, 140, 92))
    for x in range(40, W, 170):
        rect(x, 850, x + 6, 1024, WOOD_D)
    ellipse_soft(512, 880, 430, 60, (90, 52, 30), 0.35)   # ground shadow
    # scattered flour on the counter
    rng = random.Random(7)
    for _ in range(110):
        x, y = rng.uniform(30, 994), rng.uniform(820, 990)
        ellipse(x, y, rng.uniform(2, 9), rng.uniform(1, 4), FLOUR)

    # ---- the loaf: HUGE, lopsided, held high right of the robot ----
    # drooping saggy side first (right), then the proud big dome (left)
    blob(742, 430, 150, 128, CRUST_D, [0.10, 0.06, 0.04], phase=1.2, rot=0.35)
    blob(596, 356, 232, 196, CRUST, [0.07, 0.05, 0.03], phase=0.4, rot=-0.16)
    blob(566, 322, 196, 158, CRUST_L, [0.06, 0.04, 0.03], phase=0.9, rot=-0.16)
    # pale floury patch + scoring slashes on the dome
    ellipse_soft(520, 268, 130, 74, CRUMB, 0.8)
    for sx, sy, ln in ((452, 300, 92), (540, 262, 108), (632, 268, 84)):
        arc(sx, sy, ln / 2, 26, math.pi * 1.08, math.pi * 1.92, 13, CRUMB)
        arc(sx, sy + 8, ln / 2, 26, math.pi * 1.08, math.pi * 1.92, 6, CRUST_D)
    # a crack where the saggy side gave up
    curve([(700, 372), (736, 404), (724, 440), (758, 472)], 9, CRUST_D)
    # steam curls rising off the loaf
    for sx, ph in ((500, 0.0), (620, 1.6), (726, 3.1)):
        pts = [(sx + 22 * math.sin(ph + t * 2.6), 176 - t * 96)
               for t in [i / 24 for i in range(25)]]
        curve(pts, 11, (255, 255, 255))
    # tray under the loaf, tilted with it
    poly([(392, 540), (880, 470), (896, 500), (408, 574)], (120, 132, 142))
    poly([(392, 540), (880, 470), (884, 484), (398, 556)], (168, 180, 190))

    # ---- robot staged left, loaf towering right of it ----
    global OX
    OX = -128
    # arms reaching up to the tray (behind body)
    line(398, 668, 556, 552, 44, TEAL_D)          # left arm up to tray edge
    ellipse(562, 546, 34, 30, TEAL)               # left mitt
    line(560, 660, 856, 500, 44, TEAL_D)          # right arm stretched far
    ellipse(862, 494, 34, 30, TEAL)               # right mitt under tray
    for fx, fy in ((544, 526), (568, 520), (592, 528),
                   (842, 474), (866, 468), (890, 476)):
        ellipse(fx, fy, 11, 15, TEAL_L)           # fingers gripping

    # ---- the tiny robot: proud chest, chin up ----
    # feet
    ellipse(428, 856, 58, 26, TEAL_D)
    ellipse(548, 856, 58, 26, TEAL_D)
    rect(408, 812, 452, 848, TEAL_D)
    rect(524, 812, 568, 848, TEAL_D)
    # body
    rrect(372, 596, 604, 830, 84, TEAL)
    rrect(372, 596, 604, 700, 84, TEAL_L)         # light on shoulders
    rrect(396, 640, 580, 826, 70, TEAL)
    # apron
    poly([(432, 668), (544, 668), (566, 824), (410, 824)], WHITE)
    rect(432, 668, 544, 690, (240, 226, 205))
    line(448, 668, 470, 622, 12, WHITE)           # apron straps
    line(528, 668, 506, 622, 12, WHITE)
    ellipse(488, 748, 34, 26, (250, 232, 200))    # apron pocket
    # heart badge on the chest: proud baker
    ellipse(466, 716, 17, 17, RED)
    ellipse(496, 716, 17, 17, RED)
    poly([(451, 724), (511, 724), (481, 762)], RED)
    # head
    ellipse(316, 512, 26, 40, TEAL_D)             # ear pods
    ellipse(660, 512, 26, 40, TEAL_D)
    ellipse(316, 512, 12, 20, (246, 196, 92))
    ellipse(660, 512, 12, 20, (246, 196, 92))
    rrect(330, 392, 646, 626, 108, TEAL)
    rrect(330, 392, 646, 500, 108, TEAL_L)
    rrect(352, 414, 624, 606, 92, TEAL)
    # face screen
    rrect(378, 448, 598, 592, 72, FACE)
    # eyes: big, sparkling, gazing up at the loaf
    for ex in (448, 534):
        ellipse(ex, 512, 34, 44, EYE)
        ellipse(ex + 10, 496, 17, 24, (30, 36, 48))
        ellipse(ex + 16, 486, 7, 9, WHITE)
        ellipse(ex + 2, 508, 4, 5, WHITE)
    # raised proud brows
    arc(448, 478, 34, 20, math.pi * 1.15, math.pi * 1.85, 9, EYE)
    arc(534, 478, 34, 20, math.pi * 1.15, math.pi * 1.85, 9, EYE)
    # open delighted smile
    arc(491, 540, 40, 34, math.pi * 0.12, math.pi * 0.88, 11, EYE)
    ellipse(491, 566, 22, 12, (250, 170, 160))
    # rosy cheeks
    ellipse_soft(408, 552, 30, 18, PINK, 0.85)
    ellipse_soft(576, 552, 30, 18, PINK, 0.85)
    # chef hat, tilted with effort
    blob(452, 356, 108, 72, WHITE, [0.10, 0.07, 0.05], phase=2.0, rot=-0.22)
    blob(560, 330, 92, 66, WHITE, [0.10, 0.07, 0.05], phase=0.6, rot=-0.22)
    blob(506, 300, 96, 70, WHITE, [0.09, 0.06, 0.04], phase=1.1, rot=-0.22)
    poly([(404, 420), (614, 372), (626, 424), (416, 474)], (242, 236, 224))
    line(404, 420, 614, 372, 7, (214, 204, 186))
    # antenna with a star, bent from the effort
    curve([(488, 300), (470, 248), (438, 222)], 10, TEAL_D)
    sx, sy = 430, 214
    star = []
    for i in range(10):
        t = -math.pi / 2 + i * math.pi / 5
        r = 30 if i % 2 == 0 else 13
        star.append((sx + math.cos(t) * r, sy + math.sin(t) * r))
    poly(star, (250, 196, 72))

    # ---- flour dusting over robot, hat and loaf ----
    rng = random.Random(42)
    for _ in range(170):
        # clustered on head/body/hat ellipse-ish region
        cx, cy = rng.choice([(488, 500), (488, 700), (500, 350), (488, 760)])
        x = cx + rng.gauss(0, 105)
        y = cy + rng.gauss(0, 78)
        if 330 < x < 650 and 250 < y < 840:
            ellipse(x, y, rng.uniform(2, 8), rng.uniform(1.5, 5), FLOUR)
    # one big flour handprint-smear on the cheek and belly
    ellipse_soft(392, 520, 34, 26, FLOUR, 0.75)
    ellipse_soft(556, 788, 44, 28, FLOUR, 0.8)
    ellipse_soft(470, 330, 52, 30, FLOUR, 0.55)
    # flour puff cloud at the feet
    for px, py, pr in ((360, 852, 42), (420, 866, 52), (560, 866, 50),
                       (622, 850, 40)):
        ellipse_soft(px, py, pr, pr * 0.55, FLOUR, 0.8)

    OX = 0
    # ---- props: flour sack + mixing bowl, kept small ----
    poly([(96, 806), (116, 676), (212, 676), (232, 806)], (238, 222, 192))
    rect(116, 676, 212, 706, (222, 200, 164))
    ellipse(164, 742, 34, 26, CRUST_L)
    arc(164, 742, 22, 12, math.pi * 1.1, math.pi * 1.9, 6, CRUST_D)
    ellipse_soft(164, 676, 52, 16, FLOUR, 0.95)
    # bowl right with dough ball
    poly([(806, 806), (830, 736), (962, 736), (938, 806)], RED)
    rect(824, 728, 968, 746, (196, 64, 58))
    ellipse(896, 726, 52, 30, CRUMB)
    line(928, 716, 978, 648, 13, WOOD)            # spoon
    ellipse(982, 640, 17, 24, WOOD, rot=0.5)
    # rolling pin on the counter, right of the robot
    line(600, 862, 724, 846, 30, (222, 178, 128))
    line(576, 866, 602, 862, 14, WOOD_D)
    line(722, 846, 748, 842, 14, WOOD_D)

    # sparkles of pride around the loaf
    for sx, sy, sr in ((356, 250, 20), (896, 300, 24), (850, 150, 16),
                       (300, 420, 15)):
        poly([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
              (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
              (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
              (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)],
             (250, 200, 80))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * FW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        out = "entry.png"
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
