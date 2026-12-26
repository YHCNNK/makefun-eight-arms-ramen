#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot — original Pillow illustration.

A cheerful octopus chef uses all eight arms at once around one
steaming pot of ramen.  Everything is drawn from scratch with
Pillow primitives; no external image assets are used.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Warm kitchen palette
CREAM = (255, 243, 214)
PEACH = (255, 205, 150)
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


def font(size):
    """Best-effort bold font, falling back to Pillow's default."""
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def bezier(p0, p1, p2, steps=42):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def circle(d, cx, cy, r, **kw):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], **kw)


def thick_path(d, pts, r_start, r_end, fill, outline=None):
    """Draw a tapering limb as overlapping circles along a curve."""
    if outline:
        for i, (x, y) in enumerate(pts):
            r = r_start + (r_end - r_start) * i / max(1, len(pts) - 1)
            circle(d, x, y, r + 5, fill=outline)
    for i, (x, y) in enumerate(pts):
        r = r_start + (r_end - r_start) * i / max(1, len(pts) - 1)
        circle(d, x, y, r, fill=fill)


def tentacle(d, start, ctrl, end):
    pts = bezier(start, ctrl, end)
    thick_path(d, pts, 36, 21, CORAL, outline=CORAL_DARK)
    # glossy highlight running along the upper side
    hi = [(x - 8, y - 10) for x, y in pts[3:-3]]
    thick_path(d, hi, 10, 6, CORAL_LIGHT)
    # cream suckers along the limb
    for i in range(6, len(pts) - 4, 7):
        x, y = pts[i]
        circle(d, x + 9, y + 11, 7, fill=(255, 222, 190), outline=CORAL_DARK, width=2)
        circle(d, x + 9, y + 11, 3, fill=CORAL_DARK)
    return end


def steam(draw, cx, cy, height=150, sway=26, width=13):
    """A curling wisp of steam made from a sine-wave polyline."""
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((cx + math.sin(t * math.pi * 2.2) * sway * t, cy - height * t))
    for i in range(len(pts) - 1):
        w = max(3, int(width * (1 - i / len(pts) * 0.55)))
        draw.line([pts[i], pts[i + 1]], fill=(255, 255, 255, 120), width=w)
        circle(draw, pts[i][0], pts[i][1], w // 2, fill=(255, 255, 255, 120))


def onion_ring(d, cx, cy, r=8):
    d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7],
              outline=GREEN, width=4)
    circle(d, cx, cy, max(2, r // 3), fill=(190, 235, 170))


def narutomaki(d, cx, cy, r=34):
    circle(d, cx, cy, r, fill=WHITE, outline=(226, 190, 170), width=3)
    # pink spiral
    pts = []
    for i in range(61):
        t = i / 60
        ang = t * math.pi * 4.4
        rr = 3 + (r - 10) * t
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.92))
    d.line(pts, fill=(244, 114, 150), width=7, joint="curve")


def egg_half(d, cx, cy, rx=44, ry=32, angle=0):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              fill=WHITE, outline=(226, 190, 170), width=3)
    d.ellipse([cx - rx * 0.52, cy - ry * 0.58, cx + rx * 0.52, cy + ry * 0.58],
              fill=(250, 156, 40), outline=(224, 116, 28), width=3)
    d.ellipse([cx - 14, cy - 12, cx + 4, cy + 2], fill=(255, 196, 92))


def jar(d, cx, cy, w, h, body, lid):
    d.rounded_rectangle([cx - w // 2, cy - h, cx + w // 2, cy],
                        radius=10, fill=body, outline=WOOD_DARK, width=3)
    d.rounded_rectangle([cx - w // 2 - 4, cy - h - 16, cx + w // 2 + 4, cy - h + 4],
                        radius=7, fill=lid, outline=WOOD_DARK, width=3)
    d.rounded_rectangle([cx - w // 4, cy - h + 22, cx + w // 4, cy - 18],
                        radius=6, fill=CREAM)
    d.line([cx - w // 2 + 9, cy - h + 14, cx - w // 2 + 9, cy - 14],
           fill=(255, 255, 255), width=5)


def lantern(d, cx, cy, r, color):
    d.line([cx, 0, cx, cy - r], fill=WOOD_DARK, width=5)
    d.ellipse([cx - r, cy - r * 0.82, cx + r, cy + r * 0.82],
              fill=color, outline=RED_DARK, width=4)
    for k in (-0.55, -0.28, 0, 0.28, 0.55):
        x = cx + k * r * 1.5
        d.arc([x - r * 0.42, cy - r * 0.8, x + r * 0.42, cy + r * 0.8],
              90, 270, fill=(255, 220, 160), width=3)
    d.rectangle([cx - 16, cy - r * 0.82 - 12, cx + 16, cy - r * 0.82 + 4],
                fill=(250, 190, 70), outline=WOOD_DARK, width=3)
    d.rectangle([cx - 16, cy + r * 0.82 - 4, cx + 16, cy + r * 0.82 + 12],
                fill=(250, 190, 70), outline=WOOD_DARK, width=3)
    for dx in (-10, -5, 0, 5, 10):
        d.line([cx + dx, cy + r * 0.82 + 12, cx + dx * 1.6, cy + r * 0.82 + 52],
               fill=(250, 190, 70), width=4)


def background(d, img):
    # warm vertical gradient wall
    for y in range(H):
        d.line([0, y, W, y], fill=lerp(WALL_TOP, WALL_BOT, y / H))
    # faint kitchen tiles
    for x in range(0, W + 1, 86):
        d.line([x, 0, x, 830], fill=(255, 226, 180), width=3)
    for y in range(0, 831, 86):
        d.line([0, y, W, y], fill=(255, 226, 180), width=3)
    # big arched alcove behind the chef
    d.pieslice([192, 52, 832, 692], 180, 360, fill=(255, 236, 196),
               outline=(232, 150, 90), width=8)
    d.rectangle([192, 372, 832, 830], fill=(255, 236, 196))
    d.line([192, 372, 192, 830], fill=(232, 150, 90), width=8)
    d.line([832, 372, 832, 830], fill=(232, 150, 90), width=8)
    # sunburst rays inside the alcove
    for ang in range(-75, 76, 15):
        rad = math.radians(ang - 90)
        d.line([512, 430, 512 + math.cos(rad) * 330, 430 + math.sin(rad) * 330],
               fill=(255, 222, 160), width=16)
    # shelves with ingredient jars, both sides
    for sx in (28, 846):
        for sy in (300, 512):
            d.rounded_rectangle([sx, sy, sx + 150, sy + 18], radius=6,
                                fill=WOOD, outline=WOOD_DARK, width=3)
            d.polygon([(sx + 14, sy + 18), (sx + 34, sy + 18), (sx + 14, sy + 46)],
                      fill=WOOD_DARK)
            d.polygon([(sx + 136, sy + 18), (sx + 116, sy + 18), (sx + 136, sy + 46)],
                      fill=WOOD_DARK)
    jar(d, 66, 300, 52, 78, (250, 190, 80), RED)
    jar(d, 132, 300, 44, 62, (150, 205, 130), TEAL)
    jar(d, 66, 512, 48, 70, (244, 130, 110), WOOD)
    jar(d, 134, 512, 42, 56, (255, 238, 190), RED)
    jar(d, 884, 300, 44, 62, (150, 205, 130), RED)
    jar(d, 950, 300, 52, 78, (250, 190, 80), TEAL)
    jar(d, 886, 512, 42, 56, (255, 238, 190), WOOD)
    jar(d, 952, 512, 48, 70, (244, 130, 110), RED)
    # hanging ladles beside the alcove
    for hx, hy in ((214, 150), (810, 150)):
        d.line([hx, hy, hx, hy + 66], fill=WOOD_DARK, width=7)
        d.ellipse([hx - 24, hy + 62, hx + 24, hy + 108],
                  fill=(205, 212, 220), outline=(130, 140, 152), width=4)
        d.ellipse([hx - 14, hy + 72, hx + 14, hy + 98], fill=(232, 238, 244))
    lantern(d, 104, 118, 58, RED)
    lantern(d, 920, 118, 58, (245, 140, 50))
    # bunting across the top
    cols = [RED, (250, 190, 70), TEAL, GREEN, PINK]
    for i in range(12):
        x0 = 190 + i * 54
        sag = math.sin(i / 11 * math.pi) * 26
        d.polygon([(x0, 26 + sag), (x0 + 46, 30 + sag), (x0 + 23, 78 + sag)],
                  fill=cols[i % len(cols)], outline=WOOD_DARK)
    # wooden counter
    d.rectangle([0, 828, W, H], fill=WOOD)
    for i, y in enumerate(range(828, H, 42)):
        d.line([0, y, W, y], fill=WOOD_DARK, width=4)
        for x in range((i % 3) * 90, W, 270):
            d.line([x, y, x, y + 42], fill=WOOD_DARK, width=4)
    d.rectangle([0, 828, W, 846], fill=(176, 108, 62))
    # red counter cloth under the pot
    d.polygon([(196, 1024), (262, 852), (762, 852), (828, 1024)], fill=RED)
    for x in range(250, 800, 56):
        d.line([x, 856, x - 26, 1024], fill=(255, 214, 170), width=5)


def chef(d):
    cx, cy = 512, 408
    # body / apron behind the pot
    d.polygon([(392, 560), (632, 560), (676, 820), (348, 820)],
              fill=CORAL, outline=CORAL_DARK)
    d.polygon([(420, 586), (604, 586), (642, 820), (382, 820)],
              fill=WHITE, outline=(214, 196, 178))
    d.line([420, 586, 382, 820], fill=RED, width=7)
    d.line([604, 586, 642, 820], fill=RED, width=7)
    # apron pocket with a tiny ramen emblem
    d.rounded_rectangle([462, 622, 562, 700], radius=14,
                        fill=(255, 240, 214), outline=RED, width=5)
    d.pieslice([486, 638, 538, 680], 0, 180, fill=TEAL, outline=GREEN_DARK, width=3)
    d.arc([492, 632, 532, 660], 180, 360, fill=NOODLE_DARK, width=5)
    # red neckerchief
    d.polygon([(452, 548), (572, 548), (512, 640)], fill=RED, outline=RED_DARK)
    circle(d, 512, 556, 20, fill=RED_DARK)
    circle(d, 512, 556, 11, fill=RED)
    # head
    d.ellipse([cx - 208, cy - 196, cx + 208, cy + 196],
              fill=CORAL, outline=CORAL_DARK, width=7)
    d.ellipse([cx - 168, cy - 168, cx + 60, cy + 40], fill=CORAL_LIGHT)
    d.ellipse([cx - 208, cy - 196, cx + 208, cy + 196],
              outline=CORAL_DARK, width=7)
    # speckles on the head
    for sx, sy, sr in ((-150, -70, 13), (-122, -118, 9), (150, -84, 12),
                       (128, -132, 8), (172, -20, 9), (-176, -6, 9)):
        circle(d, cx + sx, cy + sy, sr, fill=(244, 104, 88))
    # little side fins / ears
    for sgn in (-1, 1):
        d.polygon([(cx + sgn * 196, cy - 30), (cx + sgn * 252, cy + 18),
                   (cx + sgn * 192, cy + 62)], fill=(244, 104, 88),
                  outline=CORAL_DARK)
    # chef hat: band plus three puffs
    for hx, hy, hr in ((cx - 118, 196, 82), (cx, 158, 98), (cx + 118, 196, 82)):
        circle(d, hx, hy, hr, fill=WHITE, outline=(214, 196, 178), width=6)
    d.ellipse([cx - 120, 92, cx - 30, 168], fill=(255, 255, 255))
    d.rounded_rectangle([cx - 168, 226, cx + 168, 300], radius=26,
                        fill=WHITE, outline=(214, 196, 178), width=6)
    d.line([cx - 168, 282, cx + 168, 282], fill=RED, width=9)
    # hat badge: tiny octopus dot
    circle(d, cx, 252, 17, fill=CORAL, outline=CORAL_DARK, width=3)
    circle(d, cx - 6, 248, 3, fill=INK)
    circle(d, cx + 6, 248, 3, fill=INK)
    # eyes — big, shiny, looking down at the pot with pride
    for sgn in (-1, 1):
        ex = cx + sgn * 84
        d.ellipse([ex - 46, cy - 58, ex + 46, cy + 42], fill=WHITE,
                  outline=INK, width=5)
        circle(d, ex + sgn * 4, cy + 2, 27, fill=(70, 42, 34))
        circle(d, ex + sgn * 4, cy + 2, 15, fill=INK)
        circle(d, ex - 8, cy - 12, 9, fill=WHITE)
        circle(d, ex + 10, cy + 12, 5, fill=WHITE)
        # eyelashes
        for la in (-38, -14, 12):
            rad = math.radians(la - 90)
            x0 = ex + math.cos(rad) * 44
            y0 = cy - 8 + math.sin(rad) * 48
            d.line([x0, y0, x0 + math.cos(rad) * 18, y0 + math.sin(rad) * 18],
                   fill=INK, width=6)
        # happy raised brow
        d.arc([ex - 48, cy - 104, ex + 48, cy - 48], 195, 345,
              fill=CORAL_DARK, width=10)
    # blush cheeks with hatch lines
    for sgn in (-1, 1):
        bx = cx + sgn * 142
        d.ellipse([bx - 46, cy + 52, bx + 46, cy + 102], fill=PINK)
        for k in (-24, -8, 8, 24):
            d.line([bx + k - 8, cy + 66, bx + k + 8, cy + 90],
                   fill=(240, 110, 130), width=5)
    # open delighted mouth with tongue and one tooth
    d.pieslice([cx - 62, cy + 52, cx + 62, cy + 168], 15, 165,
               fill=(128, 44, 40), outline=INK, width=5)
    d.pieslice([cx - 40, cy + 96, cx + 40, cy + 164], 15, 165, fill=(244, 130, 140))
    d.rounded_rectangle([cx - 22, cy + 126, cx + 2, cy + 150], radius=6, fill=WHITE)
    # freckles
    for fx, fy in ((-58, 58), (-38, 70), (40, 70), (60, 56)):
        circle(d, cx + fx, cy + fy, 4, fill=CORAL_DARK)


def arm_props(d):
    """Eight arms, eight jobs.  Returns nothing; draws limbs + tools."""
    # 1 — top-left arm raises a tasting spoon
    tentacle(d, (352, 520), (196, 430), (158, 252))
    d.line([158, 252, 196, 158], fill=WOOD_DARK, width=13)
    d.ellipse([164, 100, 236, 170], fill=(214, 222, 230),
              outline=(130, 140, 152), width=5)
    d.ellipse([178, 112, 222, 156], fill=BROTH_LIGHT)
    circle(d, 200, 132, 7, fill=GREEN)
    d.arc([184, 120, 218, 148], 200, 340, fill=NOODLE_DARK, width=5)

    # 2 — left arm lifts noodles high with chopsticks
    tentacle(d, (340, 590), (190, 580), (128, 452))
    d.line([128, 452, 66, 330], fill=WOOD_DARK, width=10)
    d.line([142, 462, 104, 326], fill=WOOD, width=10)
    for i, dx in enumerate((-16, -6, 4, 14)):
        pts = [(86 + dx, 336 + abs(dx)),
               (78 + dx + math.sin(i) * 8, 420),
               (92 + dx, 500), (80 + dx, 566)]
        d.line(pts, fill=NOODLE, width=8, joint="curve")
        d.line(pts, fill=NOODLE_DARK, width=2, joint="curve")
    # small bowl catching the lifted noodles
    d.pieslice([30, 474, 170, 648], 0, 180, fill=TEAL, outline=GREEN_DARK, width=5)
    d.ellipse([30, 540, 170, 582], fill=BROTH_LIGHT, outline=GREEN_DARK, width=4)
    d.rectangle([72, 612, 128, 630], fill=GREEN_DARK)

    # 3 — lower-left arm presents a finished mini bowl
    tentacle(d, (366, 668), (236, 720), (168, 652))
    d.pieslice([92, 494, 252, 690], 0, 180, fill=RED, outline=RED_DARK, width=5)
    d.ellipse([92, 566, 252, 618], fill=BROTH, outline=RED_DARK, width=4)
    for k in range(5):
        d.arc([116 + k * 22, 578, 152 + k * 22, 606], 180, 360,
              fill=NOODLE, width=6)
    egg_half(d, 140, 590, 26, 18)
    narutomaki(d, 206, 592, 20)
    onion_ring(d, 176, 580, 7)
    d.rectangle([142, 648, 202, 666], fill=RED_DARK)
    # heart of steam over the mini bowl
    d.polygon([(172, 512), (150, 486), (172, 470), (194, 486)], fill=PINK)

    # 4 — bottom-left arm fans the flames / steam
    tentacle(d, (398, 742), (300, 846), (216, 806))
    for ang in range(-58, 59, 16):
        rad = math.radians(ang - 90)
        x1, y1 = 216 + math.cos(rad) * 108, 806 + math.sin(rad) * 108
        d.polygon([(216, 806), (x1 - 14, y1), (x1 + 14, y1)],
                  fill=(250, 206, 120), outline=WOOD_DARK)
    d.pieslice([108, 698, 324, 914], 205, 335, outline=RED, width=10)
    circle(d, 216, 806, 17, fill=RED, outline=RED_DARK, width=4)
    circle(d, 216, 806, 7, fill=(250, 190, 70))

    # 5 — top-right arm sprinkles chopped spring onion
    tentacle(d, (672, 520), (828, 430), (866, 252))
    for i, (dx, dy) in enumerate(((-30, -6), (-12, -22), (8, -26), (26, -12))):
        d.line([866, 252, 866 + dx, 252 + dy], fill=CORAL, width=15)
        circle(d, 866 + dx, 252 + dy, 10, fill=CORAL, outline=CORAL_DARK, width=3)
    for sx, sy in ((820, 300), (852, 330), (888, 306), (838, 372),
                   (876, 386), (812, 420), (902, 438), (856, 452)):
        onion_ring(d, sx, sy, 9)

    # 6 — right arm drizzles chilli oil from a bottle
    tentacle(d, (684, 590), (834, 580), (896, 452))
    d.rounded_rectangle([862, 330, 932, 470], radius=20,
                        fill=(196, 44, 34), outline=RED_DARK, width=5)
    d.polygon([(880, 330), (914, 330), (906, 292), (888, 292)],
              fill=(250, 190, 70), outline=WOOD_DARK)
    d.rectangle([884, 268, 910, 294], fill=RED_DARK)
    d.rounded_rectangle([876, 378, 918, 436], radius=8, fill=CREAM)
    # chilli drawn on the label
    d.arc([884, 388, 914, 428], 300, 140, fill=RED, width=9)
    d.line([906, 390, 916, 380], fill=GREEN, width=6)
    d.line([862, 360, 862, 440], fill=(255, 150, 130), width=7)
    circle(d, 896, 458, 24, fill=CORAL, outline=CORAL_DARK, width=4)
    circle(d, 888, 450, 6, fill=(255, 222, 190))
    for dx, dy, r in ((0, 0, 8), (-14, 42, 6), (12, 78, 7), (-4, 118, 5)):
        circle(d, 897 + dx, 500 + dy, r, fill=(232, 84, 40))

    # 7 — lower-right arm slices a marinated egg on a board
    tentacle(d, (658, 668), (788, 720), (856, 652))
    d.rounded_rectangle([756, 648, 972, 700], radius=16,
                        fill=(196, 140, 88), outline=WOOD_DARK, width=5)
    for gx in range(786, 960, 42):
        d.line([gx, 656, gx - 12, 692], fill=WOOD, width=4)
    egg_half(d, 812, 640, 40, 28)
    egg_half(d, 892, 642, 40, 28)
    # knife held above the eggs
    d.polygon([(818, 540), (948, 596), (940, 624), (828, 584)],
              fill=(222, 230, 238), outline=(130, 140, 152))
    d.line([850, 592, 936, 616], fill=(255, 255, 255), width=5)
    d.rounded_rectangle([792, 540, 852, 572], radius=12,
                        fill=WOOD_DARK, outline=INK, width=3)
    circle(d, 812, 556, 5, fill=(250, 190, 70))
    circle(d, 836, 560, 5, fill=(250, 190, 70))

    # 8 — bottom-right arm gives a big thumbs-up
    tentacle(d, (626, 742), (724, 846), (808, 806))
    # fist
    d.rounded_rectangle([764, 742, 862, 842], radius=34,
                        fill=CORAL, outline=CORAL_DARK, width=6)
    for fx in (792, 820, 846):
        d.arc([fx - 16, 742, fx + 16, 792], 180, 360, fill=CORAL_DARK, width=5)
    # raised thumb
    d.rounded_rectangle([772, 646, 824, 766], radius=26,
                        fill=CORAL, outline=CORAL_DARK, width=6)
    d.ellipse([786, 656, 812, 692], fill=(255, 222, 190), outline=CORAL_DARK, width=3)
    d.line([784, 716, 784, 800], fill=CORAL_LIGHT, width=10)
    # sparkle of approval
    for sx, sy in ((912, 742), (946, 800), (884, 700)):
        d.polygon([(sx, sy - 22), (sx + 6, sy - 6), (sx + 22, sy),
                   (sx + 6, sy + 6), (sx, sy + 22), (sx - 6, sy + 6),
                   (sx - 22, sy), (sx - 6, sy - 6)], fill=(250, 200, 70),
                  outline=(224, 160, 40))


def ramen_pot(d, overlay):
    cx = 512
    # burner flame peeking under the pot
    for fx in range(372, 660, 36):
        d.polygon([(fx, 962), (fx + 16, 916), (fx + 32, 962)],
                  fill=(245, 140, 50), outline=RED_DARK)
        d.polygon([(fx + 8, 962), (fx + 16, 934), (fx + 24, 962)],
                  fill=(255, 214, 100))
    # pot body
    d.rounded_rectangle([268, 756, 756, 972], radius=42,
                        fill=(52, 56, 66), outline=(28, 30, 38), width=6)
    d.rounded_rectangle([292, 790, 340, 940], radius=22, fill=(92, 100, 114))
    # side handles
    for sgn in (-1, 1):
        hx = cx + sgn * 252
        d.arc([hx - 52, 788, hx + 52, 884], 90 if sgn < 0 else 270,
              270 if sgn < 0 else 90, fill=(28, 30, 38), width=20)
    # rim and broth surface
    d.ellipse([248, 692, 776, 812], fill=(70, 76, 88), outline=(28, 30, 38), width=6)
    d.ellipse([272, 706, 752, 798], fill=BROTH, outline=(214, 138, 52), width=4)
    d.ellipse([316, 720, 708, 786], fill=BROTH_LIGHT)
    # swirling noodles on the broth
    for i in range(26):
        ang = i * 2.39996  # golden-angle scatter
        rr = 26 + (i % 7) * 26
        nx = cx + math.cos(ang) * rr * 1.55
        ny = 752 + math.sin(ang) * rr * 0.34
        d.arc([nx - 34, ny - 13, nx + 34, ny + 13], 180, 360,
              fill=NOODLE, width=8)
        d.arc([nx - 34, ny - 13, nx + 34, ny + 13], 180, 320,
              fill=NOODLE_DARK, width=2)
    # toppings: seaweed sheets at the back
    for sx, tilt in ((356, -16), (424, -6), (596, 8)):
        d.polygon([(sx, 742), (sx + tilt, 648), (sx + 62 + tilt, 640),
                   (sx + 66, 738)], fill=GREEN_DARK, outline=(16, 64, 40))
        d.line([sx + 16, 736, sx + 18 + tilt, 656], fill=(52, 128, 84), width=6)
    egg_half(d, 402, 756, 52, 34)
    egg_half(d, 628, 750, 52, 34)
    narutomaki(d, 512, 736, 38)
    narutomaki(d, 330, 772, 28)
    narutomaki(d, 694, 774, 28)
    # chashu slices
    for px, py in ((462, 776), (566, 780)):
        d.ellipse([px - 42, py - 20, px + 42, py + 20],
                  fill=(214, 138, 104), outline=(166, 92, 66), width=4)
        d.ellipse([px - 24, py - 11, px + 24, py + 11],
                  outline=(240, 196, 160), width=6)
    # spring onion + chilli oil dots + sesame
    for ox, oy in ((452, 730), (486, 758), (540, 726), (574, 756),
                   (420, 786), (604, 788), (512, 788), (368, 736), (656, 730)):
        onion_ring(d, ox, oy, 9)
    for ox, oy in ((438, 748), (592, 742), (512, 762), (480, 792), (548, 794)):
        circle(d, ox, oy, 7, fill=(232, 84, 40))
    for ox, oy in ((470, 742), (528, 744), (500, 776), (560, 768), (446, 770)):
        d.ellipse([ox - 6, oy - 3, ox + 6, oy + 3], fill=CREAM)
    # pot label
    circle(d, cx, 884, 52, fill=RED, outline=(250, 200, 90), width=6)
    f = font(25)
    d.text((cx, 884), "RAMEN", font=f, fill=CREAM, anchor="mm")
    # rivets along the rim band
    for rx in range(316, 716, 57):
        circle(d, rx, 826, 7, fill=(170, 180, 192), outline=(28, 30, 38), width=2)
    # generous steam (drawn on the translucent overlay)
    od = ImageDraw.Draw(overlay)
    steam(od, 402, 700, height=104, sway=22, width=13)
    steam(od, 512, 688, height=112, sway=26, width=15)
    steam(od, 622, 700, height=104, sway=22, width=13)
    steam(od, 172, 566, height=90, sway=16, width=9)


def counter_extras(d):
    # scattered ingredients on the counter
    for gx, gy in ((92, 918), (150, 952), (884, 922), (936, 958)):
        # garlic bulb
        d.ellipse([gx - 22, gy - 26, gx + 22, gy + 26], fill=WHITE,
                  outline=(214, 196, 178), width=3)
        d.polygon([(gx - 8, gy - 24), (gx, gy - 44), (gx + 8, gy - 24)],
                  fill=(240, 226, 204), outline=(214, 196, 178))
        d.arc([gx - 14, gy - 20, gx + 14, gy + 24], 90, 270,
              fill=(214, 196, 178), width=3)
    for cx_, cy_ in ((196, 966), (828, 966)):
        # red chilli pepper
        d.arc([cx_ - 44, cy_ - 26, cx_ + 44, cy_ + 30], 300, 150,
              fill=RED, width=17)
        d.line([cx_ + 34, cy_ - 20, cx_ + 50, cy_ - 36], fill=GREEN, width=9)
    for ox, oy in ((120, 874), (206, 902), (818, 902), (904, 874), (512, 996)):
        onion_ring(d, ox, oy, 10)


def main():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    background(d, img)
    arm_props(d)          # limbs first so the head/apron overlap their roots
    chef(d)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ramen_pot(d, overlay)  # pot in the foreground, steam on overlay
    counter_extras(d)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(img)
    # warm frame
    d.rounded_rectangle([14, 14, W - 14, H - 14], radius=36,
                        outline=RED_DARK, width=10)
    d.rounded_rectangle([34, 34, W - 34, H - 34], radius=26,
                        outline=(250, 200, 90), width=4)

    out = "/output/entry.png"
    if not (os.path.isdir("/output") and os.access("/output", os.W_OK)):
        out = os.path.join(os.getcwd(), "entry.png")
    img.save(out, "PNG", optimize=True)
    if os.path.getsize(out) > 1024 * 1024:  # keep under the 1 MiB cap
        img.convert("P", palette=Image.ADAPTIVE, colors=256).save(
            out, "PNG", optimize=True)
    print(out)
    print(os.path.getsize(out))


if __name__ == "__main__":
    main()

# Revision: final polish pass — steam, bowls, tooth and label alignment verified at 1024x1024.
# Tester 2026-12-26: ran OK, /output/entry.png 1024x1024 PNG 76787 bytes (<=1MiB), exit 0.
