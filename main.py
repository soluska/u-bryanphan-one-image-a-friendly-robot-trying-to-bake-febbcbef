#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

Procedural, deterministic, stdlib-only PNG renderer.
Writes a 1024x1024 PNG to /output/entry.png (fallback ./entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


def C(hexstr):
    h = hexstr.lstrip("#")
    return bytes((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))


def span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(SW - 1, int(round(x1)))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, x0 * SS, x1 * SS, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS - cy) / ry) ** 2
        if t > 1:
            continue
        dx = rx * math.sqrt(1 - t)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def rrect(x0, y0, x1, y1, r, col):
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        y = yy / SS
        if y < y0 + r:
            dy = (y0 + r) - y
        elif y > y1 - r:
            dy = y - (y1 - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        span(yy, (x0 + inset) * SS, (x1 - inset) * SS, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def line(x1, y1, x2, y2, w, col):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length * w / 2, dx / length * w / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, w / 2, col)
    circle(x2, y2, w / 2, col)


def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)


def arc(cx, cy, r, a0, a1, w, col, steps=24):
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, w, col)


def draw():
    cream = C("#f6dfba")
    wall = C("#f9e8c9")
    wood = C("#a9744f")
    wood_d = C("#8a5a3b")
    wood_l = C("#c08a5e")
    brown = C("#5b3a29")
    teal = C("#7fb5ad")
    teal_d = C("#4e7f78")
    metal = C("#cfd8dc")
    metal_d = C("#90a4ae")
    white = C("#fffdf5")
    pink = C("#f6a8a0")
    red = C("#d9534f")
    crust = C("#d98e3b")
    crust_d = C("#b06a24")
    crust_l = C("#eda94f")
    crumb = C("#f7dcab")

    rect(0, 0, W, H, cream)
    rect(0, 0, W, 800, wall)
    for x in range(0, W, 128):
        rect(x, 0, x + 34, 800, C("#f3dcae"))

    # arched window, left
    rrect(56, 84, 316, 452, 120, brown)
    rrect(76, 104, 296, 432, 100, C("#bfe3ea"))
    circle(238, 176, 34, C("#ffe08a"))
    ellipse(140, 210, 58, 24, white)
    ellipse(180, 196, 44, 22, white)
    rect(178, 104, 194, 432, brown)
    rect(76, 262, 296, 278, brown)
    rrect(44, 440, 328, 466, 10, wood)
    polygon([(252, 440), (292, 440), (284, 408), (260, 408)], red)
    ellipse(272, 392, 12, 24, C("#6aa84f"))
    ellipse(252, 400, 20, 11, C("#7fbf5f"))
    ellipse(292, 400, 20, 11, C("#5d9c46"))

    # bunting across the top
    bunt = [red, C("#f2b04e"), teal, C("#e88ca0"), C("#8fbf6f")]
    pts = [(330 + i * 34, 58 + 46 * math.sin(i / 20 * math.pi)) for i in range(21)]
    polyline(pts, 5, brown)
    for i in range(10):
        x = 352 + i * 66
        y = 62 + 44 * math.sin((x - 330) / 680 * math.pi)
        polygon([(x, y), (x + 46, y + 4), (x + 22, y + 58)], bunt[i % len(bunt)])

    # hanging utensils, right wall
    line(952, 470, 952, 540, 9, wood_d)
    ellipse(952, 566, 24, 34, wood_l)
    line(896, 470, 896, 532, 8, metal_d)
    circle(896, 556, 24, metal)

    # counter
    rect(0, 796, W, H, wood)
    rect(0, 772, W, 812, wood_l)
    rect(0, 812, W, 826, wood_d)
    for x in range(60, W, 170):
        rect(x, 840, x + 8, 1000, wood_d)
    ellipse(512, 1010, 560, 60, C("#96633f"))

    # flour sack, bottom right
    polygon([(806, 918), (818, 812), (872, 788), (930, 812), (944, 918)], C("#e8d9b8"))
    polygon([(818, 812), (872, 788), (930, 812), (916, 838), (832, 838)], C("#d9c69c"))
    ellipse(874, 866, 30, 20, white)
    line(848, 900, 900, 900, 6, C("#b39b6d"))

    # small red mixing bowl on counter
    polygon([(588, 742), (716, 742), (692, 792), (612, 792)], red)
    ellipse(652, 742, 64, 15, C("#b93f3b"))
    ellipse(652, 740, 52, 11, white)
    line(700, 742, 752, 690, 13, wood_l)

    # --- robot (left, earnest, flour-dusted) ---
    rrect(258, 826, 306, 886, 16, teal_d)
    rrect(368, 826, 416, 886, 16, teal_d)
    ellipse(272, 894, 52, 20, brown)
    ellipse(404, 894, 52, 20, brown)

    line(232, 668, 146, 772, 44, teal)
    circle(140, 782, 34, metal)
    circle(140, 782, 20, metal_d)

    polygon([(228, 612), (452, 612), (478, 842), (202, 842)], teal)
    rrect(258, 646, 422, 812, 42, C("#9cc8c0"))
    polygon([(272, 640), (408, 640), (432, 828), (248, 828)], white)
    line(272, 640, 252, 560, 12, white)
    line(408, 640, 428, 560, 12, white)
    rrect(306, 740, 376, 800, 12, C("#f3e2c2"))
    line(306, 758, 376, 758, 6, C("#dcc39a"))
    circle(341, 700, 13, red)
    circle(330, 692, 10, red)
    circle(352, 692, 10, red)

    # right arm raised holding the tray
    line(446, 660, 548, 520, 46, teal)
    circle(556, 512, 36, metal)
    circle(556, 512, 21, metal_d)

    rect(312, 586, 368, 630, metal_d)
    circle(168, 478, 30, metal_d)
    circle(168, 478, 17, C("#f2b04e"))
    circle(512, 478, 30, metal_d)
    circle(512, 478, 17, C("#f2b04e"))
    rrect(182, 330, 498, 610, 92, metal)
    rrect(204, 352, 476, 588, 76, C("#e8f0f2"))

    # chef hat, tilted jauntily
    polygon([(232, 356), (470, 322), (486, 268), (214, 300)], white)
    ellipse(268, 272, 84, 62, white)
    ellipse(372, 238, 96, 72, white)
    ellipse(452, 268, 70, 54, white)
    line(232, 344, 476, 310, 10, C("#e3d5ba"))

    # eyes gazing up proudly at the loaf
    ellipse(282, 466, 46, 58, white)
    ellipse(404, 460, 46, 58, white)
    circle(300, 438, 23, C("#263238"))
    circle(422, 432, 23, C("#263238"))
    circle(308, 430, 8, white)
    circle(430, 424, 8, white)
    arc(282, 424, 44, 205, 320, 9, brown)
    arc(404, 418, 44, 220, 335, 9, brown)
    ellipse(238, 536, 34, 20, pink)
    ellipse(448, 530, 34, 20, pink)
    arc(343, 512, 40, 25, 155, 10, brown)
    ellipse(343, 548, 20, 13, C("#8a4b3a"))
    ellipse(343, 554, 13, 7, pink)
    circle(343, 492, 7, metal_d)

    # flour dusting on robot: patches + speckles (not snow)
    flour = [(250, 398, 26, 12), (452, 392, 20, 10), (214, 540, 18, 10),
             (300, 584, 24, 10), (430, 574, 18, 9), (330, 262, 30, 13),
             (432, 250, 20, 10), (286, 700, 22, 11), (398, 782, 20, 10),
             (250, 800, 16, 8)]
    for (x, y, rx, ry) in flour:
        ellipse(x, y, rx, ry, white)
    speck = [(268, 430), (310, 404), (418, 414), (238, 492), (462, 478),
             (356, 300), (292, 240), (470, 300), (322, 660), (372, 726),
             (282, 756), (420, 700), (206, 580), (486, 560), (150, 760)]
    for (x, y) in speck:
        circle(x, y, 5, white)

    # --- the loaf: huge, lopsided, dominating right-upper ---
    polygon([(430, 512), (958, 428), (966, 458), (438, 544)], metal_d)
    polygon([(430, 512), (958, 428), (960, 440), (434, 526)], metal)

    ellipse(706, 360, 262, 152, crust_d)
    ellipse(898, 452, 104, 138, crust_d)
    ellipse(706, 350, 248, 140, crust)
    ellipse(640, 292, 172, 102, crust_l)
    ellipse(894, 446, 90, 126, crust)
    ellipse(906, 524, 62, 58, crust)
    ellipse(574, 382, 116, 72, crust)
    ellipse(700, 462, 190, 30, crust_d)
    ellipse(894, 548, 52, 24, crust_d)
    for (x, y) in [(540, 300), (630, 262), (724, 248)]:
        line(x - 44, y + 26, x + 44, y - 26, 26, crumb)
        line(x - 44, y + 26, x + 44, y - 26, 12, C("#fff3d6"))
    line(838, 392, 916, 356, 20, crumb)
    polyline([(596, 356), (636, 380), (624, 412), (664, 434)], 7, crust_d)
    polyline([(782, 330), (812, 362), (798, 392)], 7, crust_d)
    polyline([(866, 452), (896, 478), (884, 508)], 6, crust_d)
    for (x, y, rx, ry) in [(580, 252, 34, 13), (700, 222, 40, 14),
                           (812, 300, 28, 11), (500, 340, 24, 10)]:
        ellipse(x, y, rx, ry, C("#fbeed2"))
    for (x, y, r) in [(452, 452, 10), (486, 488, 8), (946, 540, 9), (912, 576, 7)]:
        circle(x, y, r, crust)

    # steam curls
    steam = C("#a8c8d0")
    for cx, top in [(560, 128), (700, 104), (836, 140)]:
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((cx + 26 * math.sin(t * math.pi * 2.2), top + 92 * (1 - t)))
        polyline(pts, 13, steam)

    # sparkles of pride
    for (x, y, s) in [(540, 300, 20), (512, 372, 14)]:
        polygon([(x, y - s), (x + s * 0.28, y - s * 0.28), (x + s, y),
                 (x + s * 0.28, y + s * 0.28), (x, y + s),
                 (x - s * 0.28, y + s * 0.28), (x - s, y),
                 (x - s * 0.28, y - s * 0.28)], C("#f2b04e"))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) // 4
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png", rgb)
        print(f"wrote /output/entry.png ({size} bytes)")
    except OSError:
        size = write_png("entry.png", rgb)
        print(f"wrote ./entry.png ({size} bytes)")


if __name__ == "__main__":
    main()
