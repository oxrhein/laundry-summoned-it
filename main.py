#!/usr/bin/env python3
"""Laundry Summoned It - one image, standard library only.

Renders a 1024x1024 PNG of the exact second rain starts on laundry that
was hung out moments ago: a smug dark cloud hovers precisely over the
clothesline and lets the first fat drops fall on the fresh washing,
while the sun still shines on the dry half of the yard. The owner, one
hand still on the last clothespin and the empty basket in the other,
stares up in betrayal as a drop lands on their forehead.

No third-party imports: the picture is drawn into a supersampled RGB
buffer with plain geometry and encoded as PNG with zlib/struct.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


SKY_SUN = C("aee3f5")
SKY_SUN2 = C("d8f3fd")
SKY_RAIN = C("8fa8bd")
SKY_RAIN2 = C("b7c9d6")
SUN = C("ffd23e")
SUN_D = C("f5a623")
CLOUD_D = C("46586b")
CLOUD_M = C("5d7288")
CLOUD_L = C("7d94ab")
WHITE = C("ffffff")
INK = C("26303a")
RAIN = C("cfeaff")
RAIN_D = C("7fc4ee")
GRASS = C("69b85c")
GRASS_D = C("4c9440")
GRASS_WET = C("3f7d4a")
PUDDLE = C("9fd3ef")
WOOD = C("8a5a33")
WOOD_D = C("6e4525")
SKIN = C("f2b98a")
SKIN_D = C("d99a68")
HAIR = C("3a2a20")
SHIRT_TEAL = C("1f8a8c")
SHIRT_TEAL_D = C("16696b")
PANTS = C("33527a")
RED = C("e5484d")
RED_D = C("c23338")
YELLOW = C("ffc93e")
PINK = C("f78fb3")
BLUE = C("3e7cb1")
BLUE_D = C("2d5f8a")
WET = C("a9c6d8")
WET_D = C("7ea6bf")
CREAM = C("fff6e0")


def put(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(col)


def span(y, x0, x1, col):
    """Fill one supersampled row segment quickly."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, int(x0 * SS), int(x1 * SS), col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(points, col):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, int(nodes[i] * SS), int(nodes[i + 1] * SS), col)


def thick_line(x0, y0, x1, y1, width, col):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for s in range(steps + 1):
        t = s / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col)


def arc(cx, cy, r, a0, a1, width, col):
    steps = max(8, int(abs(a1 - a0) * r))
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, col)
        prev = p


def outline_ellipse(cx, cy, rx, ry, width, col):
    steps = 90
    prev = None
    for s in range(steps + 1):
        a = 2 * math.pi * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, col)
        prev = p


def drop(cx, cy, size, col=RAIN_D):
    """One fat teardrop: pointed top, round bottom, white glint."""
    poly([(cx, cy - size * 1.7), (cx - size * 0.75, cy + size * 0.3),
          (cx + size * 0.75, cy + size * 0.3)], col)
    ellipse(cx, cy + size * 0.35, size * 0.78, size * 0.72, col)
    ellipse(cx - size * 0.28, cy + size * 0.25, size * 0.2, size * 0.3, WHITE)


def splash(cx, cy, size, col=RAIN):
    for ang in (-2.6, -1.9, -1.2, -0.5):
        thick_line(cx, cy, cx + size * math.cos(ang),
                   cy + size * math.sin(ang), 5, col)
    circle(cx, cy, 5, col)


def clothespin(x, y, col=YELLOW):
    rect(x - 7, y - 26, x + 7, y + 16, col)
    rect(x - 7, y - 4, x + 7, y + 2, INK)


def draw_sky():
    # Sunny half on the left, rain-grey half under the cloud. The hard
    # diagonal edge is the joke: the weather chose the laundry.
    for y in range(0, 840):
        t = y / 840
        left = tuple(int(SKY_SUN2[i] + (SKY_SUN[i] - SKY_SUN2[i]) * t)
                     for i in range(3))
        right = tuple(int(SKY_RAIN2[i] + (SKY_RAIN[i] - SKY_RAIN2[i]) * t)
                      for i in range(3))
        edge = 470 - int(y * 0.16)
        rect(0, y, edge, y + 1, left)
        rect(edge, y, W, y + 1, right)
    # sun, still shining on the dry side, blissfully unaware
    for k in range(12):
        a = k * math.pi / 6 + 0.2
        thick_line(150 + 96 * math.cos(a), 150 + 96 * math.sin(a),
                   150 + 132 * math.cos(a), 150 + 132 * math.sin(a),
                   13, SUN_D)
    circle(150, 150, 88, SUN)
    circle(150, 150, 88, SUN)
    outline_ellipse(150, 150, 88, 88, 6, SUN_D)
    # contented closed eyes and a smile
    arc(118, 142, 17, math.pi * 1.08, math.pi * 1.92, 7, INK)
    arc(184, 142, 17, math.pi * 1.08, math.pi * 1.92, 7, INK)
    arc(151, 162, 30, math.pi * 0.18, math.pi * 0.82, 7, INK)
    ellipse(102, 172, 15, 9, PINK)
    ellipse(200, 172, 15, 9, PINK)
    # two little white clouds minding their own business
    for cx, cy, s in ((330, 120, 1.0), (120, 330, 0.8)):
        ellipse(cx, cy, 62 * s, 30 * s, WHITE)
        circle(cx - 34 * s, cy - 14 * s, 30 * s, WHITE)
        circle(cx + 8 * s, cy - 26 * s, 38 * s, WHITE)
        circle(cx + 42 * s, cy - 10 * s, 27 * s, WHITE)


def draw_cloud():
    # The antagonist: one fat dark cloud parked exactly over the line.
    ellipse(690, 252, 300, 92, CLOUD_D)
    circle(470, 222, 105, CLOUD_D)
    circle(600, 168, 132, CLOUD_D)
    circle(760, 150, 145, CLOUD_D)
    circle(905, 215, 108, CLOUD_D)
    # lighter top puffs for volume
    circle(585, 140, 96, CLOUD_M)
    circle(745, 122, 108, CLOUD_M)
    circle(880, 190, 74, CLOUD_M)
    ellipse(690, 292, 285, 58, CLOUD_D)
    circle(560, 112, 44, CLOUD_L)
    circle(660, 96, 52, CLOUD_L)
    circle(770, 104, 46, CLOUD_L)
    # smug face looking down at the washing: half-lidded eyes, smirk
    for ex in (625, 745):
        ellipse(ex, 238, 34, 26, WHITE)
        circle(ex - 4, 250, 13, INK)
        circle(ex - 8, 245, 4, WHITE)
        # heavy eyelid
        poly([(ex - 36, 238), (ex + 36, 238), (ex + 36, 210),
              (ex - 36, 210)], CLOUD_D)
        thick_line(ex - 36, 238, ex + 36, 238, 7, INK)
    # one raised eyebrow, one flat: it waited for this
    thick_line(585, 196, 662, 182, 10, INK)
    thick_line(708, 206, 782, 206, 10, INK)
    arc(700, 268, 52, math.pi * 0.12, math.pi * 0.62, 9, INK)
    ellipse(560, 282, 24, 13, C("7d94ab"))
    ellipse(822, 282, 24, 13, C("7d94ab"))


def draw_ground():
    rect(0, 838, W, H, GRASS)
    poly([(360, 838), (W, 838), (W, H), (300, H)], GRASS_WET)
    rect(0, 838, W, 852, GRASS_D)
    rng = random.Random(7)
    for _ in range(260):
        x = rng.uniform(8, 1016)
        y = rng.uniform(856, 1014)
        col = GRASS_D if x < 360 else C("356b3e")
        thick_line(x, y, x + rng.uniform(-4, 4), y - rng.uniform(9, 18),
                   3.4, col)
    # dry flowers on the sunny side only
    for fx, fy, col in ((70, 920, PINK), (150, 966, YELLOW),
                        (238, 908, RED), (310, 972, PINK), (96, 1000, WHITE)):
        thick_line(fx, fy + 26, fx, fy, 5, GRASS_D)
        for k in range(5):
            a = k * 2 * math.pi / 5
            circle(fx + 11 * math.cos(a), fy + 11 * math.sin(a), 9, col)
        circle(fx, fy, 7, YELLOW)
    # puddles forming under the line, splash rings where drops land
    for px, py, rx in ((520, 946, 120), (760, 982, 150), (930, 922, 86)):
        ellipse(px, py, rx, rx * 0.24, PUDDLE)
        outline_ellipse(px, py, rx * 0.55, rx * 0.13, 4, WHITE)
        outline_ellipse(px - rx * 0.3, py + 4, rx * 0.3, rx * 0.07, 3, WHITE)


def clothesline_y(x):
    # gentle sag between the two poles
    t = (x - 70) / (962 - 70)
    return 452 + 34 * math.sin(math.pi * t)


def draw_line_and_poles():
    for px in (70, 962):
        rect(px - 11, 420, px + 11, 880, WOOD)
        rect(px - 11, 420, px - 2, 880, WOOD_D)
        rect(px - 34, 442, px + 34, 460, WOOD)
        circle(px, 414, 15, WOOD_D)
    prev = None
    for x in range(70, 963, 8):
        p = (x, clothesline_y(x))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], 5, INK)
        prev = p


def wet_spots(cx, cy, spread_x, spread_y, count, seed):
    rng = random.Random(seed)
    for _ in range(count):
        x = cx + rng.uniform(-spread_x, spread_x)
        y = cy + rng.uniform(-spread_y, spread_y)
        r = rng.uniform(7, 16)
        ellipse(x, y, r, r * 0.72, WET)
        ellipse(x - r * 0.3, y - r * 0.25, r * 0.45, r * 0.3, WET_D)


def draw_laundry():
    # 1. striped towel on the sunny end - still dry, still smug
    y = clothesline_y(170)
    rect(104, y + 6, 240, y + 196, WHITE)
    for i, col in enumerate((RED, YELLOW, SHIRT_TEAL, BLUE)):
        rect(104, y + 34 + i * 42, 240, y + 58 + i * 42, col)
    thick_line(104, y + 196, 240, y + 196, 5, C("d8d8d8"))
    thick_line(104, y + 6, 104, y + 196, 5, C("d8d8d8"))
    thick_line(240, y + 6, 240, y + 196, 5, C("d8d8d8"))
    for fx in range(112, 236, 14):
        thick_line(fx, y + 196, fx, y + 216, 4, C("d8d8d8"))
    clothespin(126, y)
    clothespin(218, y)

    # 2. the white shirt, just pinned, already spotted with rain
    y = clothesline_y(385)
    poly([(322, y + 14), (368, y - 2), (402, y - 2), (448, y + 14),
          (486, y + 78), (434, y + 104), (434, y + 238), (336, y + 238),
          (336, y + 104), (284, y + 78)], WHITE)
    poly([(322, y + 14), (368, y - 2), (402, y - 2), (448, y + 14),
          (486, y + 78), (434, y + 104), (434, y + 238), (336, y + 238),
          (336, y + 104), (284, y + 78)], WHITE)
    arc(385, y + 2, 26, 0, math.pi, 6, C("cfd8dc"))
    thick_line(336, y + 238, 434, y + 238, 6, C("cfd8dc"))
    wet_spots(385, y + 120, 62, 86, 13, 11)
    splash(360, y + 66, 20)
    splash(424, y + 150, 16)
    drop(352, y + 262, 11)
    drop(420, y + 258, 9)
    clothespin(338, y)
    clothespin(432, y)

    # 3. red dress, hem already dripping
    y = clothesline_y(575)
    poly([(540, y + 8), (566, y + 8), (580, y + 66), (590, y + 66),
          (604, y + 8), (630, y + 8), (612, y + 84), (668, y + 252),
          (502, y + 252), (558, y + 84)], RED)
    poly([(558, y + 84), (612, y + 84), (668, y + 252), (502, y + 252)],
         RED)
    thick_line(502, y + 252, 668, y + 252, 8, RED_D)
    for dx in (-52, 0, 52):
        thick_line(585 + dx * 0.4, y + 92, 585 + dx, y + 244, 5, RED_D)
    ellipse(585, y + 78, 30, 13, RED_D)
    wet_spots(585, y + 170, 58, 58, 7, 23)
    drop(530, y + 276, 10)
    drop(640, y + 272, 12)
    clothespin(548, y, PINK)
    clothespin(622, y, PINK)

    # 4. blue jeans
    y = clothesline_y(762)
    poly([(700, y + 8), (824, y + 8), (816, y + 246), (776, y + 246),
          (762, y + 96), (748, y + 246), (708, y + 246)], BLUE)
    rect(700, y + 8, 824, y + 40, BLUE_D)
    rect(708, y + 220, 748, y + 246, BLUE_D)
    rect(776, y + 220, 816, y + 246, BLUE_D)
    thick_line(762, y + 40, 762, y + 96, 5, BLUE_D)
    arc(724, y + 52, 20, 0, math.pi * 0.9, 5, YELLOW)
    arc(800, y + 52, 20, math.pi * 0.1, math.pi, 5, YELLOW)
    wet_spots(762, y + 140, 44, 76, 8, 37)
    drop(726, y + 270, 10)
    drop(798, y + 266, 9)
    clothespin(714, y, SHIRT_TEAL)
    clothespin(810, y, SHIRT_TEAL)

    # 5. one yellow sock pair at the far end, soaked first
    y = clothesline_y(902)
    for sx, col in ((876, YELLOW), (916, PINK)):
        poly([(sx, y + 8), (sx + 34, y + 8), (sx + 34, y + 92),
              (sx + 52, y + 116), (sx + 48, y + 146), (sx + 8, y + 146),
              (sx, y + 118)], col)
        rect(sx, y + 8, sx + 34, y + 30, WHITE)
        wet_spots(sx + 20, y + 92, 14, 34, 4, sx)
        clothespin(sx + 17, y)


def draw_rain():
    rng = random.Random(99)
    # streaks fall ONLY from the cloud, onto the laundry side
    for _ in range(150):
        x = rng.uniform(415, 985)
        y = rng.uniform(330, 830)
        ln = rng.uniform(34, 64)
        thick_line(x, y, x - ln * 0.22, y + ln, rng.uniform(4, 7), RAIN)
    # the first fat drops, big enough to read at thumbnail size
    for x, y, s in ((470, 380, 17), (585, 352, 20), (700, 392, 16),
                    (815, 360, 19), (925, 400, 15), (520, 700, 14),
                    (660, 740, 16), (880, 700, 14), (430, 610, 13)):
        drop(x, y, s)
    # splashes where drops hit clothes and ground
    for x, y in ((500, 905), (690, 918), (860, 900), (610, 780),
                 (790, 800)):
        splash(x, y, 22)


def draw_owner():
    # Owner foreground right-of-centre, frozen mid-realisation: one hand
    # still up at the last clothespin, empty basket in the other hand.
    # legs, one stepping back
    poly([(640, 820), (690, 820), (686, 972), (640, 972)], PANTS)
    poly([(694, 820), (744, 820), (776, 958), (726, 972)], PANTS)
    ellipse(652, 982, 42, 16, RED_D)
    ellipse(768, 972, 44, 16, RED_D)
    rect(612, 964, 694, 990, WHITE)
    rect(724, 954, 812, 980, WHITE)
    # torso
    poly([(618, 668), (762, 668), (752, 838), (628, 838)], SHIRT_TEAL)
    poly([(618, 668), (762, 668), (756, 730), (624, 730)], SHIRT_TEAL_D)
    ellipse(690, 772, 34, 34, YELLOW)
    circle(690, 772, 20, SUN)
    # raised arm reaching up beside the head to the jeans clothespin,
    # drawn clear of the face so the just-pinned moment reads
    thick_line(636, 700, 596, 580, 44, SHIRT_TEAL)
    thick_line(596, 580, 606, 492, 34, SKIN)
    circle(608, 484, 24, SKIN)
    thick_line(596, 470, 600, 442, 13, SKIN)
    thick_line(620, 472, 630, 446, 13, SKIN)
    # other arm down, holding the now-useless empty basket
    thick_line(744, 692, 806, 790, 44, SHIRT_TEAL)
    thick_line(806, 790, 830, 846, 34, SKIN)
    circle(834, 852, 23, SKIN)
    # basket: trapezoid with weave, clearly empty
    poly([(762, 856), (930, 856), (902, 968), (790, 968)], C("c98f4e"))
    poly([(762, 856), (930, 856), (920, 892), (772, 892)], C("a8743a"))
    ellipse(846, 856, 84, 20, C("8a5a2b"))
    ellipse(846, 854, 70, 14, C("6e4525"))
    for i in range(5):
        bx = 792 + i * 28
        thick_line(bx, 892, bx + 8, 964, 6, C("a8743a"))
    thick_line(778, 926, 914, 926, 6, C("a8743a"))
    arc(846, 856, 62, math.pi, 2 * math.pi, 9, C("8a5a2b"))
    # head, big and readable: staring up at the cloud
    circle(690, 584, 86, SKIN)
    ellipse(690, 584, 86, 86, SKIN)
    # hair cap with a bun
    circle(772, 516, 34, HAIR)
    poly([(604, 584), (606, 512), (650, 486), (736, 486), (776, 524),
          (776, 584), (744, 540), (700, 522), (648, 526), (620, 552)],
         HAIR)
    ellipse(606, 592, 16, 22, SKIN)
    ellipse(774, 592, 16, 22, SKIN)
    # eyes rolled up toward the cloud, wide with betrayal
    for ex in (652, 724):
        ellipse(ex, 586, 27, 31, WHITE)
        outline_ellipse(ex, 586, 27, 31, 4, INK)
        circle(ex + 6, 568, 12, INK)
        circle(ex + 10, 563, 4, WHITE)
    # angled brows: you waited for this?!
    thick_line(622, 540, 678, 556, 11, HAIR)
    thick_line(754, 540, 698, 556, 11, HAIR)
    # nose and open, speechless mouth
    thick_line(690, 592, 682, 616, 7, SKIN_D)
    ellipse(690, 644, 25, 30, C("7a2e2e"))
    ellipse(690, 660, 16, 13, PINK)
    outline_ellipse(690, 644, 25, 30, 5, INK)
    ellipse(626, 630, 19, 12, PINK)
    ellipse(754, 630, 19, 12, PINK)
    # the first fat drop lands squarely on the forehead, with a splash
    drop(690, 486, 15)
    splash(690, 512, 26, RAIN_D)
    drop(640, 520, 9)
    # wet spots appearing on the owner's own shirt too
    wet_spots(690, 760, 46, 52, 5, 53)


def draw():
    draw_sky()
    draw_ground()
    draw_line_and_poles()
    draw_laundry()
    draw_cloud()
    draw_rain()
    draw_owner()
    # a few foreground drops over everything for depth
    drop(240, 700, 12)
    drop(960, 620, 14)
    drop(120, 520, 10)


def encode_png(pixels, w, h):
    raw = b"".join(b"\x00" + pixels[y * w * 3:(y + 1) * w * 3]
                   for y in range(h))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += canvas[i]
                    acc[1] += canvas[i + 1]
                    acc[2] += canvas[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j], out[j + 1], out[j + 2] = (acc[0] // n, acc[1] // n,
                                              acc[2] // n)
    png = encode_png(bytes(out), W, H)
    assert len(png) <= 1024 * 1024, "entry.png over the 1 MiB gate"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print(f"entry ready: wrote {path} ({len(png)} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
