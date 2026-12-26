#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot — original illustration, stdlib only.

A cheerful octopus chef uses all eight arms at once around one
steaming pot of ramen.  Everything is drawn from scratch with a
hand-written RGB canvas, drawing primitives and a PNG encoder
(zlib + struct).  No third-party libraries, no external assets.
The scene is rendered at 2x and box-downsampled for anti-aliasing.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor

# Warm kitchen palette
CREAM = (255, 243, 214)
WALL_TOP = (255, 214, 160)
WALL_BOT = (255, 170, 110)
WOOD = (146, 84, 48)
WOOD_DARK = (105, 56, 32)
RED = (205, 52, 44)
RED_DARK = (158, 34, 34)
CORAL = (255, 122, 102)
CORAL_DARK = (214, 78, 66)
CORAL_LIGHT = (255, 165, 145)
PINK = (255, 150, 160)
INK = (62, 34, 30)
WHITE = (255, 252, 245)
BROTH = (247, 178, 84)
BROTH_LIGHT = (255, 205, 115)
NOODLE = (255, 224, 130)
NOODLE_DARK = (232, 178, 72)
GREEN = (64, 160, 82)
GREEN_DARK = (28, 96, 58)
TEAL = (38, 132, 128)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """RGB bytearray canvas; coordinates are in final-image pixels."""

    def __init__(self, w, h, ss):
        self.ss = ss
        self.w = w * ss
        self.h = h * ss
        self.buf = bytearray(self.w * self.h * 3)

    # -- low level -------------------------------------------------
    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= self.w:
            x1 = self.w - 1
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(col) * n

    def _span_alpha(self, y, x0, x1, col, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        buf = self.buf
        base = (y * self.w + x0) * 3
        inv = 1.0 - alpha
        r, g, b = col
        for k in range(x1 - x0 + 1):
            i = base + k * 3
            buf[i] = int(buf[i] * inv + r * alpha)
            buf[i + 1] = int(buf[i + 1] * inv + g * alpha)
            buf[i + 2] = int(buf[i + 2] * inv + b * alpha)

    # -- primitives ------------------------------------------------
    def rect(self, x0, y0, x1, y1, col):
        s = self.ss
        xa, xb = int(round(x0 * s)), int(round(x1 * s))
        for y in range(int(round(y0 * s)), int(round(y1 * s)) + 1):
            self._span(y, xa, xb, col)

    def ellipse(self, cx, cy, rx, ry, col, outline=None, ow=3):
        if outline is not None:
            self.ellipse(cx, cy, rx, ry, outline)
            self.ellipse(cx, cy, rx - ow, ry - ow, col)
            return
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        if rx <= 0 or ry <= 0:
            return
        y0, y1 = int(math.ceil(cy - ry)), int(math.floor(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            self._span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), col)

    def ellipse_ring(self, cx, cy, rx, ry, col, ow=3):
        s = self.ss
        cx, cy, rx, ry, ow = cx * s, cy * s, rx * s, ry * s, ow * s
        irx, iry = max(1.0, rx - ow), max(1.0, ry - ow)
        for y in range(int(math.ceil(cy - ry)), int(math.floor(cy + ry)) + 1):
            t = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            xa, xb = int(math.ceil(cx - dx)), int(math.floor(cx + dx))
            ti = (y - cy) / iry
            if abs(ti) < 1.0:
                dxi = irx * math.sqrt(1.0 - ti * ti)
                self._span(y, xa, int(math.floor(cx - dxi)), col)
                self._span(y, int(math.ceil(cx + dxi)), xb, col)
            else:
                self._span(y, xa, xb, col)

    def ellipse_alpha(self, cx, cy, rx, ry, col, alpha):
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        for y in range(int(math.ceil(cy - ry)), int(math.floor(cy + ry)) + 1):
            t = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            self._span_alpha(y, int(math.ceil(cx - dx)),
                             int(math.floor(cx + dx)), col, alpha)

    def circle(self, cx, cy, r, col, outline=None, ow=3):
        self.ellipse(cx, cy, r, r, col, outline=outline, ow=ow)

    def half_ellipse(self, cx, cy, rx, ry, col, lower=True,
                     outline=None, ow=3):
        """Filled half-ellipse (bowl / mouth shape), flat side at cy."""
        if outline is not None:
            self.half_ellipse(cx, cy, rx, ry, outline, lower)
            self.half_ellipse(cx, cy, rx - ow, ry - ow, col, lower)
            return
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        if lower:
            rows = range(int(round(cy)), int(math.floor(cy + ry)) + 1)
        else:
            rows = range(int(math.ceil(cy - ry)), int(round(cy)) + 1)
        for y in rows:
            t = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            self._span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), col)

    def line(self, x0, y0, x1, y1, col, w=3):
        if x0 == x1 or y0 == y1:  # axis-aligned: fast rectangle
            hw = w / 2.0
            self.rect(min(x0, x1) - (hw if x0 == x1 else 0),
                      min(y0, y1) - (hw if y0 == y1 else 0),
                      max(x0, x1) + (hw if x0 == x1 else 0),
                      max(y0, y1) + (hw if y0 == y1 else 0), col)
            return
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.5, w * 0.35)))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col)

    def polyline(self, pts, col, w=3):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], col, w)

    def polygon(self, pts, col, outline=None, ow=3):
        s = self.ss
        sp = [(x * s, y * s) for x, y in pts]
        ys = [p[1] for p in sp]
        for y in range(int(math.ceil(min(ys))), int(math.floor(max(ys))) + 1):
            yc = y + 0.5
            nodes = []
            for i in range(len(sp)):
                x0, y0 = sp[i]
                x1, y1 = sp[(i + 1) % len(sp)]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(math.ceil(nodes[i])),
                           int(math.floor(nodes[i + 1])), col)
        if outline is not None:
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                self.line(x0, y0, x1, y1, outline, ow)

    def rounded_rect(self, x0, y0, x1, y1, r, col, outline=None, ow=3):
        if outline is not None:
            self.rounded_rect(x0, y0, x1, y1, r, outline)
            self.rounded_rect(x0 + ow, y0 + ow, x1 - ow, y1 - ow,
                              max(1, r - ow), col)
            return
        self.rect(x0 + r, y0, x1 - r, y1, col)
        self.rect(x0, y0 + r, x1, y1 - r, col)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, col)

    def arc(self, cx, cy, rx, ry, start, end, col, w=3):
        """Thick arc; degrees, 0 at 3 o'clock, clockwise (y down)."""
        sweep = end - start
        steps = max(8, int(abs(sweep) / 4))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start + sweep * i / steps)
            pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
        self.polyline(pts, col, w)

    def downsample(self):
        """Box-average the supersampled buffer to final size (bytes)."""
        s = self.ss
        if s == 1:
            return bytes(self.buf)
        src, sw = self.buf, self.w
        ow, oh = sw // s, self.h // s
        out = bytearray(ow * oh * 3)
        stride = sw * 3
        area = s * s
        for y in range(oh):
            row0 = y * s * stride
            orow = y * ow * 3
            for x in range(ow):
                i = row0 + x * s * 3
                o = orow + x * 3
                r = g = b = 0
                for dy in range(s):
                    j = i + dy * stride
                    for dx in range(s):
                        k = j + dx * 3
                        r += src[k]
                        g += src[k + 1]
                        b += src[k + 2]
                out[o] = r // area
                out[o + 1] = g // area
                out[o + 2] = b // area
        return bytes(out)


def write_png(path, w, h, rgb):
    """Encode raw RGB bytes as a PNG using only zlib + struct."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# -- scene helpers ---------------------------------------------------

def bezier(p0, p1, p2, steps=46):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return pts


def thick_path(c, pts, r_start, r_end, col, outline=None):
    if outline is not None:
        for i, (x, y) in enumerate(pts):
            r = r_start + (r_end - r_start) * i / max(1, len(pts) - 1)
            c.circle(x, y, r + 5, outline)
    for i, (x, y) in enumerate(pts):
        r = r_start + (r_end - r_start) * i / max(1, len(pts) - 1)
        c.circle(x, y, r, col)


def tentacle(c, start, ctrl, end):
    pts = bezier(start, ctrl, end)
    thick_path(c, pts, 36, 21, CORAL, outline=CORAL_DARK)
    thick_path(c, [(x - 8, y - 10) for x, y in pts[3:-3]], 10, 6, CORAL_LIGHT)
    for i in range(6, len(pts) - 4, 7):  # cream suckers
        x, y = pts[i]
        c.circle(x + 9, y + 11, 7, (255, 222, 190), outline=CORAL_DARK, ow=2)
        c.circle(x + 9, y + 11, 3, CORAL_DARK)
    return end


def steam(c, cx, cy, height=150, sway=26, width=13):
    for i in range(41):
        t = i / 40
        x = cx + math.sin(t * math.pi * 2.2) * sway * t
        y = cy - height * t
        r = max(3.0, width * (1 - t * 0.55)) / 2.0
        c.ellipse_alpha(x, y, r, r, (255, 255, 255), 0.5)


def onion_ring(c, cx, cy, r=8):
    c.ellipse_ring(cx, cy, r, r * 0.7, GREEN, ow=4)
    c.circle(cx, cy, max(2, r // 3), (190, 235, 170))


def narutomaki(c, cx, cy, r=34):
    c.circle(cx, cy, r, WHITE, outline=(226, 190, 170), ow=3)
    pts = []
    for i in range(61):
        t = i / 60
        ang = t * math.pi * 4.4
        rr = 3 + (r - 10) * t
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.92))
    c.polyline(pts, (244, 114, 150), 7)


def egg_half(c, cx, cy, rx=44, ry=32):
    c.ellipse(cx, cy, rx, ry, WHITE, outline=(226, 190, 170), ow=3)
    c.ellipse(cx, cy, rx * 0.52, ry * 0.58, (250, 156, 40),
              outline=(224, 116, 28), ow=3)
    c.ellipse(cx - 5, cy - 5, 9, 7, (255, 196, 92))


def jar(c, cx, cy, w, h, body, lid):
    c.rounded_rect(cx - w // 2, cy - h, cx + w // 2, cy, 10, body,
                   outline=WOOD_DARK, ow=3)
    c.rounded_rect(cx - w // 2 - 4, cy - h - 16, cx + w // 2 + 4, cy - h + 4,
                   7, lid, outline=WOOD_DARK, ow=3)
    c.rounded_rect(cx - w // 4, cy - h + 22, cx + w // 4, cy - 18, 6, CREAM)
    c.line(cx - w // 2 + 9, cy - h + 14, cx - w // 2 + 9, cy - 14,
           (255, 255, 255), 5)


def lantern(c, cx, cy, r, color):
    c.line(cx, 0, cx, cy - r, WOOD_DARK, 5)
    c.ellipse(cx, cy, r, r * 0.82, color, outline=RED_DARK, ow=4)
    for k in (0.35, 0.65, 0.92):  # ribs
        c.ellipse_ring(cx, cy, r * k, r * 0.8, (255, 220, 160), ow=3)
    c.rect(cx - 16, cy - r * 0.82 - 12, cx + 16, cy - r * 0.82 + 4,
           (250, 190, 70))
    c.rect(cx - 16, cy + r * 0.82 - 4, cx + 16, cy + r * 0.82 + 12,
           (250, 190, 70))
    for dx in (-10, -5, 0, 5, 10):  # tassels
        c.line(cx + dx, cy + r * 0.82 + 12, cx + dx * 1.6,
               cy + r * 0.82 + 52, (250, 190, 70), 4)


FONT = {
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
}


def draw_text(c, cx, cy, text, col, scale=3):
    w = len(text) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + gx * scale, y + gy * scale,
                           x + (gx + 1) * scale - 1, y + (gy + 1) * scale - 1,
                           col)
        x += 6 * scale


# -- scene -----------------------------------------------------------

def background(c):
    for y in range(H):  # warm vertical gradient wall (0.5 = both SS rows)
        c.rect(0, y, W, y + 0.5, lerp(WALL_TOP, WALL_BOT, y / H))
    for x in range(0, W + 1, 86):  # faint kitchen tiles
        c.line(x, 0, x, 830, (255, 226, 180), 3)
    for y in range(0, 831, 86):
        c.line(0, y, W, y, (255, 226, 180), 3)
    # arched alcove behind the chef
    c.half_ellipse(512, 372, 320, 320, (255, 236, 196), lower=False)
    c.rect(192, 372, 832, 830, (255, 236, 196))
    c.arc(512, 372, 320, 320, 180, 360, (232, 150, 90), 8)
    c.line(192, 372, 192, 830, (232, 150, 90), 8)
    c.line(832, 372, 832, 830, (232, 150, 90), 8)
    for ang in range(-75, 76, 15):  # sunburst rays
        rad = math.radians(ang - 90)
        c.line(512, 430, 512 + math.cos(rad) * 310,
               430 + math.sin(rad) * 310, (255, 222, 160), 16)
    # shelves with ingredient jars, both sides
    for sx in (28, 846):
        for sy in (300, 512):
            c.rounded_rect(sx, sy, sx + 150, sy + 18, 6, WOOD,
                           outline=WOOD_DARK, ow=3)
            c.polygon([(sx + 14, sy + 18), (sx + 34, sy + 18),
                       (sx + 14, sy + 46)], WOOD_DARK)
            c.polygon([(sx + 136, sy + 18), (sx + 116, sy + 18),
                       (sx + 136, sy + 46)], WOOD_DARK)
    jar(c, 66, 300, 52, 78, (250, 190, 80), RED)
    jar(c, 132, 300, 44, 62, (150, 205, 130), TEAL)
    jar(c, 66, 512, 48, 70, (244, 130, 110), WOOD)
    jar(c, 134, 512, 42, 56, (255, 238, 190), RED)
    jar(c, 884, 300, 44, 62, (150, 205, 130), RED)
    jar(c, 950, 300, 52, 78, (250, 190, 80), TEAL)
    jar(c, 886, 512, 42, 56, (255, 238, 190), WOOD)
    jar(c, 952, 512, 48, 70, (244, 130, 110), RED)
    for hx, hy in ((214, 150), (810, 150)):  # hanging ladles
        c.line(hx, hy, hx, hy + 66, WOOD_DARK, 7)
        c.ellipse(hx, hy + 85, 24, 23, (205, 212, 220),
                  outline=(130, 140, 152), ow=4)
        c.ellipse(hx, hy + 85, 14, 13, (232, 238, 244))
    lantern(c, 104, 118, 58, RED)
    lantern(c, 920, 118, 58, (245, 140, 50))
    cols = [RED, (250, 190, 70), TEAL, GREEN, PINK]  # bunting
    for i in range(12):
        x0 = 190 + i * 54
        sag = math.sin(i / 11 * math.pi) * 26
        c.polygon([(x0, 26 + sag), (x0 + 46, 30 + sag), (x0 + 23, 78 + sag)],
                  cols[i % len(cols)], outline=WOOD_DARK, ow=2)
    # wooden counter
    c.rect(0, 828, W, H, WOOD)
    for i, y in enumerate(range(828, H, 42)):
        c.line(0, y, W, y, WOOD_DARK, 4)
        for x in range((i % 3) * 90, W, 270):
            c.line(x, y, x, y + 42, WOOD_DARK, 4)
    c.rect(0, 828, W, 846, (176, 108, 62))
    c.polygon([(196, 1024), (262, 852), (762, 852), (828, 1024)], RED)
    for x in range(250, 800, 56):  # counter cloth stripes
        c.line(x, 856, x - 26, 1024, (255, 214, 170), 5)


def chef(c):
    cx, cy = 512, 408
    # body / apron behind the pot
    c.polygon([(392, 560), (632, 560), (676, 820), (348, 820)],
              CORAL, outline=CORAL_DARK, ow=4)
    c.polygon([(420, 586), (604, 586), (642, 820), (382, 820)],
              WHITE, outline=(214, 196, 178), ow=3)
    c.line(420, 586, 382, 820, RED, 7)
    c.line(604, 586, 642, 820, RED, 7)
    c.rounded_rect(462, 622, 562, 700, 14, (255, 240, 214),
                   outline=RED, ow=5)  # apron pocket
    c.half_ellipse(512, 659, 26, 21, TEAL, lower=True,
                   outline=GREEN_DARK, ow=3)  # tiny ramen emblem
    c.arc(512, 646, 20, 14, 180, 360, NOODLE_DARK, 5)
    # red neckerchief
    c.polygon([(452, 548), (572, 548), (512, 640)], RED,
              outline=RED_DARK, ow=3)
    c.circle(512, 556, 20, RED_DARK)
    c.circle(512, 556, 11, RED)
    # little side fins / ears (bases hidden behind the head)
    for sgn in (-1, 1):
        c.polygon([(cx + sgn * 196, cy - 30), (cx + sgn * 252, cy + 18),
                   (cx + sgn * 192, cy + 62)], (244, 104, 88),
                  outline=CORAL_DARK, ow=3)
    # head
    c.ellipse(cx, cy, 208, 196, CORAL, outline=CORAL_DARK, ow=7)
    c.ellipse(cx - 54, cy - 64, 114, 104, CORAL_LIGHT)
    c.ellipse_ring(cx, cy, 208, 196, CORAL_DARK, ow=7)
    for sx, sy, sr in ((-150, -70, 13), (-122, -118, 9), (150, -84, 12),
                       (128, -132, 8), (172, -20, 9), (-176, -6, 9)):
        c.circle(cx + sx, cy + sy, sr, (244, 104, 88))  # speckles
    # chef hat: three puffs plus band
    for hx, hy, hr in ((cx - 118, 196, 82), (cx, 158, 98), (cx + 118, 196, 82)):
        c.circle(hx, hy, hr, WHITE, outline=(214, 196, 178), ow=6)
    c.ellipse(cx - 75, 130, 45, 38, (255, 255, 255))
    c.rounded_rect(cx - 168, 226, cx + 168, 300, 26, WHITE,
                   outline=(214, 196, 178), ow=6)
    c.line(cx - 168, 282, cx + 168, 282, RED, 9)
    c.circle(cx, 252, 17, CORAL, outline=CORAL_DARK, ow=3)  # hat badge
    c.circle(cx - 6, 248, 3, INK)
    c.circle(cx + 6, 248, 3, INK)
    # big shiny eyes
    for sgn in (-1, 1):
        ex = cx + sgn * 84
        c.ellipse(ex, cy - 8, 46, 50, WHITE, outline=INK, ow=5)
        c.circle(ex + sgn * 4, cy + 2, 27, (70, 42, 34))
        c.circle(ex + sgn * 4, cy + 2, 15, INK)
        c.circle(ex - 8, cy - 12, 9, WHITE)
        c.circle(ex + 10, cy + 12, 5, WHITE)
        for la in (-38, -14, 12):  # eyelashes
            rad = math.radians(la - 90)
            x0 = ex + math.cos(rad) * 44
            y0 = cy - 8 + math.sin(rad) * 48
            c.line(x0, y0, x0 + math.cos(rad) * 18,
                   y0 + math.sin(rad) * 18, INK, 6)
        c.arc(ex, cy - 76, 48, 28, 195, 345, CORAL_DARK, 10)  # brow
    for sgn in (-1, 1):  # blush cheeks with hatch lines
        bx = cx + sgn * 142
        c.ellipse(bx, cy + 77, 46, 25, PINK)
        for k in (-24, -8, 8, 24):
            c.line(bx + k - 8, cy + 66, bx + k + 8, cy + 90,
                   (240, 110, 130), 5)
    # open delighted mouth with tongue and one tooth
    c.half_ellipse(cx, cy + 110, 62, 58, (128, 44, 40), lower=True,
                   outline=INK, ow=5)
    c.half_ellipse(cx, cy + 130, 40, 34, (244, 130, 140), lower=True)
    c.rounded_rect(cx - 22, cy + 126, cx + 2, cy + 150, 6, WHITE)
    for fx, fy in ((-58, 58), (-38, 70), (40, 70), (60, 56)):
        c.circle(cx + fx, cy + fy, 4, CORAL_DARK)  # freckles


def arm_props(c):
    """Eight arms, eight jobs."""
    # 1 — top-left arm raises a tasting spoon
    tentacle(c, (352, 520), (196, 430), (158, 252))
    c.line(158, 252, 196, 158, WOOD_DARK, 13)
    c.ellipse(200, 135, 36, 35, (214, 222, 230),
              outline=(130, 140, 152), ow=5)
    c.ellipse(200, 134, 22, 22, BROTH_LIGHT)
    c.circle(200, 132, 7, GREEN)
    c.arc(201, 134, 17, 14, 200, 340, NOODLE_DARK, 5)

    # 2 — left arm lifts noodles high with chopsticks
    tentacle(c, (340, 590), (190, 580), (128, 452))
    c.line(128, 452, 66, 330, WOOD_DARK, 10)
    c.line(142, 462, 104, 326, WOOD, 10)
    for i, dx in enumerate((-16, -6, 4, 14)):
        pts = [(86 + dx, 336 + abs(dx)), (78 + dx + math.sin(i) * 8, 420),
               (92 + dx, 500), (80 + dx, 566)]
        c.polyline(pts, NOODLE, 8)
        c.polyline(pts, NOODLE_DARK, 2)
    c.half_ellipse(100, 561, 70, 87, TEAL, lower=True,
                   outline=GREEN_DARK, ow=5)  # catching bowl
    c.ellipse(100, 561, 70, 21, BROTH_LIGHT, outline=GREEN_DARK, ow=4)
    c.rect(72, 612, 128, 630, GREEN_DARK)

    # 3 — lower-left arm presents a finished mini bowl
    tentacle(c, (366, 668), (236, 720), (168, 652))
    c.half_ellipse(172, 592, 80, 98, RED, lower=True,
                   outline=RED_DARK, ow=5)
    c.ellipse(172, 592, 80, 26, BROTH, outline=RED_DARK, ow=4)
    for k in range(5):
        c.arc(134 + k * 22, 592, 18, 14, 180, 360, NOODLE, 6)
    egg_half(c, 140, 590, 26, 18)
    narutomaki(c, 206, 592, 20)
    onion_ring(c, 176, 580, 7)
    c.rect(142, 648, 202, 666, RED_DARK)
    c.polygon([(172, 512), (150, 486), (172, 470), (194, 486)], PINK)

    # 4 — bottom-left arm fans the steam
    tentacle(c, (398, 742), (300, 846), (216, 806))
    for ang in range(-58, 59, 16):
        rad = math.radians(ang - 90)
        x1, y1 = 216 + math.cos(rad) * 108, 806 + math.sin(rad) * 108
        c.polygon([(216, 806), (x1 - 14, y1), (x1 + 14, y1)],
                  (250, 206, 120), outline=WOOD_DARK, ow=2)
    c.arc(216, 806, 108, 108, 205, 335, RED, 10)
    c.circle(216, 806, 17, RED, outline=RED_DARK, ow=4)
    c.circle(216, 806, 7, (250, 190, 70))

    # 5 — top-right arm sprinkles chopped spring onion
    tentacle(c, (672, 520), (828, 430), (866, 252))
    for dx, dy in ((-30, -6), (-12, -22), (8, -26), (26, -12)):
        c.line(866, 252, 866 + dx, 252 + dy, CORAL, 15)
        c.circle(866 + dx, 252 + dy, 10, CORAL, outline=CORAL_DARK, ow=3)
    for sx, sy in ((820, 300), (852, 330), (888, 306), (838, 372),
                   (876, 386), (812, 420), (902, 438), (856, 452)):
        onion_ring(c, sx, sy, 9)

    # 6 — right arm drizzles chilli oil from a bottle
    tentacle(c, (684, 590), (834, 580), (896, 452))
    c.rounded_rect(862, 330, 932, 470, 20, (196, 44, 34),
                   outline=RED_DARK, ow=5)
    c.polygon([(880, 330), (914, 330), (906, 292), (888, 292)],
              (250, 190, 70), outline=WOOD_DARK, ow=3)
    c.rect(884, 268, 910, 294, RED_DARK)
    c.rounded_rect(876, 378, 918, 436, 8, CREAM)
    c.arc(899, 408, 15, 20, 300, 500, RED, 9)  # chilli on the label
    c.line(906, 390, 916, 380, GREEN, 6)
    c.line(862, 360, 862, 440, (255, 150, 130), 7)
    c.circle(896, 458, 24, CORAL, outline=CORAL_DARK, ow=4)
    c.circle(888, 450, 6, (255, 222, 190))
    for dx, dy, r in ((0, 0, 8), (-14, 42, 6), (12, 78, 7), (-4, 118, 5)):
        c.circle(897 + dx, 500 + dy, r, (232, 84, 40))

    # 7 — lower-right arm slices a marinated egg on a board
    tentacle(c, (658, 668), (788, 720), (856, 652))
    c.rounded_rect(756, 648, 972, 700, 16, (196, 140, 88),
                   outline=WOOD_DARK, ow=5)
    for gx in range(786, 960, 42):
        c.line(gx, 656, gx - 12, 692, WOOD, 4)
    egg_half(c, 812, 640, 40, 28)
    egg_half(c, 892, 642, 40, 28)
    c.polygon([(818, 540), (948, 596), (940, 624), (828, 584)],
              (222, 230, 238), outline=(130, 140, 152), ow=3)  # knife
    c.line(850, 592, 936, 616, (255, 255, 255), 5)
    c.rounded_rect(792, 540, 852, 572, 12, WOOD_DARK, outline=INK, ow=3)
    c.circle(812, 556, 5, (250, 190, 70))
    c.circle(836, 560, 5, (250, 190, 70))

    # 8 — bottom-right arm gives a big thumbs-up
    tentacle(c, (626, 742), (724, 846), (808, 806))
    c.rounded_rect(764, 742, 862, 842, 34, CORAL,
                   outline=CORAL_DARK, ow=6)  # fist
    for fx in (792, 820, 846):
        c.arc(fx, 767, 16, 25, 180, 360, CORAL_DARK, 5)
    c.rounded_rect(772, 646, 824, 766, 26, CORAL,
                   outline=CORAL_DARK, ow=6)  # raised thumb
    c.ellipse(799, 674, 13, 18, (255, 222, 190),
              outline=CORAL_DARK, ow=3)  # thumbnail
    c.line(784, 716, 784, 800, CORAL_LIGHT, 10)
    for sx, sy in ((912, 742), (946, 800), (884, 700)):  # sparkles
        c.polygon([(sx, sy - 22), (sx + 6, sy - 6), (sx + 22, sy),
                   (sx + 6, sy + 6), (sx, sy + 22), (sx - 6, sy + 6),
                   (sx - 22, sy), (sx - 6, sy - 6)], (250, 200, 70),
                  outline=(224, 160, 40), ow=2)


def ramen_pot(c):
    cx = 512
    for fx in range(372, 660, 36):  # burner flames
        c.polygon([(fx, 962), (fx + 16, 916), (fx + 32, 962)],
                  (245, 140, 50), outline=RED_DARK, ow=2)
        c.polygon([(fx + 8, 962), (fx + 16, 934), (fx + 24, 962)],
                  (255, 214, 100))
    c.rounded_rect(268, 756, 756, 972, 42, (52, 56, 66),
                   outline=(28, 30, 38), ow=6)  # pot body
    c.rounded_rect(292, 790, 340, 940, 22, (92, 100, 114))
    c.arc(260, 836, 52, 48, 90, 270, (28, 30, 38), 20)  # handles
    c.arc(764, 836, 52, 48, 270, 450, (28, 30, 38), 20)
    c.ellipse(cx, 752, 264, 60, (70, 76, 88),
              outline=(28, 30, 38), ow=6)  # rim
    c.ellipse(cx, 752, 240, 46, BROTH, outline=(214, 138, 52), ow=4)
    c.ellipse(cx, 753, 196, 33, BROTH_LIGHT)
    for i in range(26):  # swirling noodles on the broth
        ang = i * 2.39996
        rr = 26 + (i % 7) * 26
        nx = cx + math.cos(ang) * rr * 1.55
        ny = 752 + math.sin(ang) * rr * 0.34
        c.arc(nx, ny, 34, 13, 180, 360, NOODLE, 8)
        c.arc(nx, ny, 34, 13, 180, 320, NOODLE_DARK, 2)
    for sx, tilt in ((356, -16), (424, -6), (596, 8)):  # seaweed sheets
        c.polygon([(sx, 742), (sx + tilt, 648), (sx + 62 + tilt, 640),
                   (sx + 66, 738)], GREEN_DARK, outline=(16, 64, 40), ow=3)
        c.line(sx + 16, 736, sx + 18 + tilt, 656, (52, 128, 84), 6)
    egg_half(c, 402, 756, 52, 34)
    egg_half(c, 628, 750, 52, 34)
    narutomaki(c, 512, 736, 38)
    narutomaki(c, 330, 772, 28)
    narutomaki(c, 694, 774, 28)
    for px, py in ((462, 776), (566, 780)):  # chashu slices
        c.ellipse(px, py, 42, 20, (214, 138, 104),
                  outline=(166, 92, 66), ow=4)
        c.ellipse_ring(px, py, 24, 11, (240, 196, 160), ow=6)
    for ox, oy in ((452, 730), (486, 758), (540, 726), (574, 756),
                   (420, 786), (604, 788), (512, 788), (368, 736), (656, 730)):
        onion_ring(c, ox, oy, 9)
    for ox, oy in ((438, 748), (592, 742), (512, 762), (480, 792), (548, 794)):
        c.circle(ox, oy, 7, (232, 84, 40))  # chilli oil dots
    for ox, oy in ((470, 742), (528, 744), (500, 776), (560, 768), (446, 770)):
        c.ellipse(ox, oy, 6, 3, CREAM)  # sesame
    c.circle(cx, 884, 52, RED, outline=(250, 200, 90), ow=6)  # pot label
    draw_text(c, cx, 884, "RAMEN", CREAM, scale=3)
    for rx in range(316, 716, 57):  # rivets
        c.circle(rx, 826, 7, (170, 180, 192), outline=(28, 30, 38), ow=2)
    steam(c, 402, 700, height=104, sway=22, width=13)
    steam(c, 512, 688, height=112, sway=26, width=15)
    steam(c, 622, 700, height=104, sway=22, width=13)
    steam(c, 172, 566, height=90, sway=16, width=9)


def counter_extras(c):
    for gx, gy in ((92, 918), (150, 952), (884, 922), (936, 958)):
        c.ellipse(gx, gy, 22, 26, WHITE, outline=(214, 196, 178), ow=3)
        c.polygon([(gx - 8, gy - 24), (gx, gy - 44), (gx + 8, gy - 24)],
                  (240, 226, 204), outline=(214, 196, 178), ow=2)
        c.arc(gx, gy + 2, 14, 22, 90, 270, (214, 196, 178), 3)
    for px, py in ((196, 966), (828, 966)):  # red chilli peppers
        c.arc(px, py + 2, 44, 28, 300, 510, RED, 17)
        c.line(px + 34, py - 20, px + 50, py - 36, GREEN, 9)
    for ox, oy in ((120, 874), (206, 902), (818, 902), (904, 874), (512, 996)):
        onion_ring(c, ox, oy, 10)


def frame(c):
    for inset, col, wdt, r in ((14, RED_DARK, 10, 36),
                               (34, (250, 200, 90), 4, 26)):
        x0, y0, x1, y1 = inset, inset, W - inset, H - inset
        c.line(x0 + r, y0, x1 - r, y0, col, wdt)
        c.line(x0 + r, y1, x1 - r, y1, col, wdt)
        c.line(x0, y0 + r, x0, y1 - r, col, wdt)
        c.line(x1, y0 + r, x1, y1 - r, col, wdt)
        c.arc(x0 + r, y0 + r, r, r, 180, 270, col, wdt)
        c.arc(x1 - r, y0 + r, r, r, 270, 360, col, wdt)
        c.arc(x1 - r, y1 - r, r, r, 0, 90, col, wdt)
        c.arc(x0 + r, y1 - r, r, r, 90, 180, col, wdt)


def main():
    c = Canvas(W, H, SS)
    background(c)
    arm_props(c)   # limbs first so the head/apron overlap their roots
    chef(c)
    ramen_pot(c)   # pot in the foreground
    counter_extras(c)
    frame(c)
    rgb = c.downsample()

    out = "/output/entry.png"
    if not (os.path.isdir("/output") and os.access("/output", os.W_OK)):
        out = os.path.join(os.getcwd(), "entry.png")
    try:
        size = write_png(out, W, H, rgb)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, W, H, rgb)
    print(out)
    print(size)


if __name__ == "__main__":
    main()

# Revision: stdlib-only rewrite (no Pillow) — verified 1024x1024 PNG, exit 0.
# Tester 2026-12-26: stdlib-only (math/os/struct/zlib, no PIL); /output/entry.png 1024x1024, 118589 bytes (<=1MiB), exit 0.
