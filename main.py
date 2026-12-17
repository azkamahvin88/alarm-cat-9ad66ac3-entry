#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Pure-stdlib raster illustration. Draws one 1024x1024 PNG to
$OUTPUT_PATH (default /output/entry.png). No text anywhere in the image:
the clock face has tick marks only and sleep is shown with closed eyes,
a crescent moon and a dream bubble instead of letters.

The scene is rendered at 2x and box-downsampled for smooth edges.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# Palette
INK = (26, 20, 48)
BG_TOP = (24, 34, 84)
BG_BOT = (46, 64, 140)
RUG = (108, 63, 160)
RUG_IN = (128, 84, 182)
ORANGE = (245, 138, 31)
ORANGE_DARK = (205, 102, 10)
BELLY = (255, 223, 174)
CREAM = (255, 241, 214)
PINK = (247, 168, 184)
NOSE = (232, 93, 117)
RED = (230, 59, 46)
RED_DARK = (185, 36, 24)
FACE = (255, 246, 227)
MAROON = (110, 24, 32)
YELLOW = (255, 210, 63)
MOON = (255, 233, 168)
SWEAT = (110, 198, 255)
BUBBLE = (216, 238, 255)
FISH = (255, 123, 84)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB raster canvas; all drawing coords are in logical pixels."""

    def __init__(self, size, ss):
        self.size = size
        self.ss = ss
        self.w = size * ss
        self.h = size * ss
        self.data = bytearray(self.w * self.h * 3)

    def _s(self, v):
        return int(round(v * self.ss))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.data[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def fill_rect(self, x0, y0, x1, y1, color):
        for y in range(self._s(y0), self._s(y1) + 1):
            self._span(y, self._s(x0), self._s(x1), color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        cx, cy, rx, ry = self._s(cx), self._s(cy), self._s(rx), self._s(ry)
        if rot == 0.0:
            for dy in range(-ry, ry + 1):
                t = 1.0 - (dy / ry) ** 2
                if t < 0:
                    continue
                dx = int(rx * math.sqrt(t))
                self._span(cy + dy, cx - dx, cx + dx, color)
            return
        a = math.radians(rot)
        cos_a, sin_a = math.cos(a), math.sin(a)
        r = max(rx, ry)
        for y in range(cy - r, cy + r + 1):
            if y < 0 or y >= self.h:
                continue
            for x in range(cx - r, cx + r + 1):
                if x < 0 or x >= self.w:
                    continue
                dx, dy = x - cx, y - cy
                u = dx * cos_a + dy * sin_a
                v = -dx * sin_a + dy * cos_a
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    i = (y * self.w + x) * 3
                    self.data[i:i + 3] = bytes(color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, outline=9, rot=0.0):
        self.ellipse(cx, cy, rx + outline, ry + outline, INK, rot)
        self.ellipse(cx, cy, rx, ry, color, rot)

    def outlined_circle(self, cx, cy, r, color, outline=9):
        self.outlined_ellipse(cx, cy, r, r, color, outline)

    def polygon(self, points, color):
        pts = [(self._s(x), self._s(y)) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(min(ys), max(ys) + 1):
            if y < 0 or y >= self.h:
                continue
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(round(xs[i])), int(round(xs[i + 1])), color)

    def outlined_polygon(self, points, color, outline=9):
        self.polygon(points, color)
        n = len(points)
        for i in range(n):
            self.thick_line(points[i], points[(i + 1) % n], outline, INK)
        self.polygon(points, color)

    def thick_line(self, p0, p1, width, color):
        x0, y0 = self._s(p0[0]), self._s(p0[1])
        x1, y1 = self._s(p1[0]), self._s(p1[1])
        half = self._s(width) / 2.0
        pad = int(half) + 1
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy or 1
        for y in range(min(y0, y1) - pad, max(y0, y1) + pad + 1):
            if y < 0 or y >= self.h:
                continue
            for x in range(min(x0, x1) - pad, max(x0, x1) + pad + 1):
                if x < 0 or x >= self.w:
                    continue
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
                px, py = x0 + t * dx, y0 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= half * half:
                    i = (y * self.w + x) * 3
                    self.data[i:i + 3] = bytes(color)

    def polyline(self, points, width, color):
        for i in range(len(points) - 1):
            self.thick_line(points[i], points[i + 1], width, color)
        for x, y in points:
            self.circle(x, y, width / 2.0, color)

    def arc(self, cx, cy, r, start_deg, end_deg, width, color):
        """Thick arc; angles in degrees, 0 = east, growing clockwise (y down)."""
        cxd, cyd, rd = self._s(cx), self._s(cy), self._s(r)
        half = self._s(width) / 2.0
        pad = int(rd + half) + 1
        for y in range(cyd - pad, cyd + pad + 1):
            if y < 0 or y >= self.h:
                continue
            for x in range(cxd - pad, cxd + pad + 1):
                if x < 0 or x >= self.w:
                    continue
                dx, dy = x - cxd, y - cyd
                dist = math.hypot(dx, dy)
                if abs(dist - rd) > half:
                    continue
                ang = math.degrees(math.atan2(dy, dx)) % 360.0
                if start_deg <= ang <= end_deg:
                    i = (y * self.w + x) * 3
                    self.data[i:i + 3] = bytes(color)

    def star(self, cx, cy, r_out, r_in, color, points=8, rot=-90.0):
        pts = []
        for i in range(points * 2):
            r = r_out if i % 2 == 0 else r_in
            a = math.radians(rot + i * 180.0 / points)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color)

    def downsample(self):
        """Box-average SSxSS blocks down to SIZE x SIZE RGB bytes."""
        ss, w = self.ss, self.w
        out = bytearray(self.size * self.size * 3)
        src = self.data
        for y in range(self.size):
            for x in range(self.size):
                r = g = b = 0
                for dy in range(ss):
                    base = ((y * ss + dy) * w + x * ss) * 3
                    for dx in range(ss):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * self.size + x) * 3
                n = ss * ss
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return bytes(out)


def write_png(path, size, rgb):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def draw_background(c):
    for y in range(SIZE):
        t = y / (SIZE - 1)
        color = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))
        c.fill_rect(0, y, SIZE - 1, y, color)
    rng = random.Random(7)
    for _ in range(70):
        x, y = rng.uniform(20, 1004), rng.uniform(20, 620)
        r = rng.uniform(2.5, 5.5)
        c.circle(x, y, r, CREAM if rng.random() < 0.7 else YELLOW)
    # Crescent moon, top-left: a thick arc opening to the right.
    c.arc(132, 118, 48, 108, 252, 30, MOON)
    c.star(215, 82, 16, 6, YELLOW, points=4)
    c.star(88, 235, 13, 5, CREAM, points=4)
    # Rug the cat is sprawled on.
    c.outlined_ellipse(512, 862, 472, 132, RUG, outline=8)
    c.ellipse(512, 862, 408, 102, RUG_IN)
    c.ellipse(512, 862, 330, 76, RUG)


def draw_cat(c):
    # Ears behind the head.
    c.outlined_polygon([(702, 545), (656, 408), (792, 482)], ORANGE, outline=10)
    c.outlined_polygon([(842, 488), (928, 398), (938, 548)], ORANGE, outline=10)
    c.polygon([(700, 512), (682, 448), (752, 488)], PINK)
    c.polygon([(868, 490), (912, 442), (916, 518)], PINK)
    # Huge body sprawled on its back, belly up.
    c.outlined_ellipse(455, 735, 365, 185, ORANGE, outline=10)
    c.ellipse(425, 738, 212, 118, BELLY)
    # Flank stripes.
    for x, y0, y1 in [(138, 672, 736), (192, 640, 700), (648, 648, 712)]:
        c.thick_line((x, y0), (x + 18, y1), 17, ORANGE_DARK)
    # Tail wrapped smoothly along the front of the rug.
    tail = [(132, 800), (190, 856), (290, 894), (420, 912), (550, 900),
            (648, 864), (700, 812)]
    c.polyline(tail, 66, INK)
    c.polyline(tail, 48, ORANGE)
    for x, y in [(290, 892), (420, 910), (545, 898)]:
        c.thick_line((x, y - 20), (x + 8, y + 20), 15, ORANGE_DARK)
    # Hind paw with pink pads, resting over the tail, bottom-left.
    c.outlined_ellipse(205, 862, 92, 47, ORANGE, outline=9, rot=8)
    c.ellipse(172, 858, 28, 19, PINK, rot=8)
    for dx in (-42, -10, 24):
        c.circle(205 + dx, 834, 12, PINK)
    c.outlined_ellipse(228, 632, 56, 33, ORANGE, outline=9, rot=18)
    for dx in (-24, 2, 28):
        c.thick_line((228 + dx, 614), (222 + dx, 638), 8, ORANGE_DARK)
    # Head, blissfully asleep.
    c.outlined_circle(795, 645, 158, ORANGE, outline=10)
    for dx in (-42, 0, 42):  # forehead stripes
        c.thick_line((795 + dx, 508), (795 + dx, 548), 15, ORANGE_DARK)
    c.ellipse(800, 708, 80, 54, CREAM)  # muzzle
    # Closed happy eyes (upward arcs), no letters needed.
    c.arc(728, 638, 36, 195, 345, 12, INK)
    c.arc(862, 638, 36, 195, 345, 12, INK)
    c.polygon([(781, 672), (819, 672), (800, 694)], NOSE)
    c.arc(781, 700, 19, 15, 165, 8, INK)   # contented mouth, two lobes
    c.arc(819, 700, 19, 15, 165, 8, INK)
    for side in (-1, 1):  # whiskers
        for dy, tilt in [(-16, -14), (2, 0), (20, 14)]:
            x0 = 800 + side * 62
            c.thick_line((x0, 700 + dy), (x0 + side * 96, 700 + dy + tilt), 6, INK)
    c.ellipse(688, 692, 30, 17, PINK)  # blush
    c.ellipse(908, 692, 30, 17, PINK)
    # Front paw curled against the chest.
    c.outlined_ellipse(648, 792, 66, 38, ORANGE, outline=9, rot=-24)
    for dx in (-28, 0, 28):
        c.thick_line((648 + dx, 770), (642 + dx, 796), 8, ORANGE_DARK)


def draw_dream_bubble(c):
    c.outlined_circle(802, 464, 13, BUBBLE, outline=6)
    c.outlined_circle(820, 418, 19, BUBBLE, outline=6)
    c.outlined_ellipse(838, 298, 130, 94, BUBBLE, outline=8)
    # The cat is dreaming about lunch, not about waking up.
    c.polygon([(768, 298), (712, 258), (718, 338)], FISH)  # tail
    c.ellipse(832, 298, 66, 38, FISH)
    c.polygon([(818, 268), (850, 238), (862, 272)], RED)   # fin
    c.circle(872, 288, 8, INK)
    c.circle(875, 285, 3, WHITE)
    for x, y, r in [(752, 252, 9), (780, 232, 7), (905, 340, 8)]:
        c.circle(x, y, r, WHITE)


def sweat_drop(c, x, y, s=1.0):
    c.polygon([(x, y - 30 * s), (x - 16 * s, y + 8 * s), (x + 16 * s, y + 8 * s)], SWEAT)
    c.circle(x, y + 8 * s, 16 * s, SWEAT)
    c.circle(x - 5 * s, y + 4 * s, 5 * s, WHITE)


def draw_clock(c):
    cx, cy, r = 415, 375, 148
    # Flailing arms (behind the body) with cream mitten hands.
    c.polyline([(292, 398), (196, 330), (146, 262)], 27, INK)
    c.polyline([(538, 398), (636, 332), (688, 268)], 27, INK)
    c.outlined_circle(142, 252, 31, CREAM, outline=8)
    c.outlined_circle(692, 258, 31, CREAM, outline=8)
    # Kicking legs down onto the belly.
    c.polyline([(362, 498), (332, 548), (356, 584)], 25, INK)
    c.polyline([(468, 498), (504, 544), (492, 584)], 25, INK)
    # Bell supports, then the two big bells.
    c.thick_line((330, 280), (298, 238), 20, INK)
    c.thick_line((500, 280), (532, 238), 20, INK)
    c.outlined_ellipse(292, 224, 90, 57, RED, outline=9, rot=-32)
    c.outlined_ellipse(538, 224, 90, 57, RED, outline=9, rot=32)
    c.ellipse(262, 200, 34, 16, CREAM, rot=-32)
    c.ellipse(568, 200, 34, 16, CREAM, rot=32)
    # Hammer between the bells, mid-rattle.
    c.thick_line((415, 268), (415, 208), 16, INK)
    c.outlined_circle(415, 196, 25, RED_DARK, outline=8)
    # Body and face.
    c.outlined_circle(cx, cy, r, RED, outline=10)
    c.circle(cx, cy, 122, FACE)
    for i in range(12):  # tick marks only — numerals would be text
        a = math.radians(i * 30)
        p0 = (cx + 100 * math.cos(a), cy + 100 * math.sin(a))
        p1 = (cx + 115 * math.cos(a), cy + 115 * math.sin(a))
        c.thick_line(p0, p1, 9, INK)
    # Hands: minute straight up, hour toward the cat.
    c.thick_line((cx, cy + 16), (cx, cy - 88), 13, INK)
    c.thick_line((cx, cy + 16), (cx + 58, cy + 52), 15, INK)
    # Bulging eyes staring down at the cat, frantic brows.
    for ex in (366, 464):
        c.outlined_ellipse(ex, 332, 31, 37, WHITE, outline=7)
        c.circle(ex, 348, 13, INK)
        c.circle(ex + 5, 343, 4, WHITE)
    c.thick_line((332, 282), (398, 300), 12, INK)
    c.thick_line((498, 282), (432, 300), 12, INK)
    c.circle(cx, cy + 16, 14, RED_DARK)
    # Wide-open shouting mouth.
    c.outlined_ellipse(cx, 458, 44, 36, MAROON, outline=8)
    c.ellipse(cx, 476, 27, 15, PINK)
    c.ellipse(322, 428, 24, 15, PINK)
    c.ellipse(508, 428, 24, 15, PINK)
    # Shoes planted on the belly.
    c.outlined_ellipse(358, 592, 44, 21, RED, outline=8, rot=-8)
    c.outlined_ellipse(494, 592, 44, 21, RED, outline=8, rot=8)
    # Rattle arcs around the bells and hammer.
    c.arc(292, 224, 122, 150, 250, 13, YELLOW)
    c.arc(292, 224, 150, 165, 235, 13, YELLOW)
    c.arc(538, 224, 122, 290, 360, 13, YELLOW)
    c.arc(538, 224, 122, 0, 30, 13, YELLOW)
    c.arc(538, 224, 150, 305, 360, 13, YELLOW)
    c.arc(538, 224, 150, 0, 15, 13, YELLOW)
    # Bounce motion lines beside the body.
    for x in (228, 602):
        c.thick_line((x, 430), (x, 512), 13, YELLOW)
        c.thick_line((x + (26 if x < cx else -26), 452),
                     (x + (26 if x < cx else -26), 512), 13, YELLOW)
    # Flying sweat.
    sweat_drop(c, 208, 150, 1.0)
    sweat_drop(c, 632, 140, 1.15)
    sweat_drop(c, 676, 330, 0.85)
    sweat_drop(c, 150, 350, 0.85)


def draw_impact(c):
    # Belly dent under the shoes plus impact starbursts.
    c.arc(358, 596, 52, 25, 155, 9, ORANGE_DARK)
    c.arc(494, 596, 52, 25, 155, 9, ORANGE_DARK)
    c.star(306, 606, 40, 17, YELLOW, points=8)
    c.star(548, 606, 40, 17, YELLOW, points=8)
    c.star(426, 636, 30, 13, YELLOW, points=8)


def main():
    c = Canvas(SIZE, SS)
    draw_background(c)
    draw_cat(c)
    draw_dream_bubble(c)
    draw_clock(c)
    draw_impact(c)
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    write_png(out, SIZE, c.downsample())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
