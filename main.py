#!/usr/bin/env python3
"""One Image: Santa's Reindeer Caught Napping on the Job.

Pure-stdlib program: draws a wordless 1024x1024 PNG of Santa's reindeer
fast asleep on Christmas Eve -- harness half on (collar buckled, belly
strap dangling loose in the snow), Santa hat slipped over its eyes, head
pillowed on a gift box, while the loaded sleigh waits beside it.

Rendered at 2x and box-downsampled for anti-aliasing. No Pillow, no fonts.
Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2            # supersample factor
W = H = 1024      # final size
CW = W * SS       # canvas size


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, col, alpha=1.0):
        if y < 0 or y >= CW:
            return
        x0 = max(0, int(x0))
        x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        base = y * CW * 3
        if alpha >= 1.0:
            row = bytes(col) * (x1 - x0 + 1)
            self.px[base + x0 * 3: base + (x1 + 1) * 3] = row
        else:
            ia = 1.0 - alpha
            r, g, b = col
            for x in range(x0, x1 + 1):
                i = base + x * 3
                self.px[i] = int(self.px[i] * ia + r * alpha)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * alpha)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * alpha)

    # -- shapes (all coords in final 1024 space) -----------------------
    def rect(self, x, y, w, h, col, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, col, alpha)

    def circle(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def polygon(self, pts, col, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], col, alpha)

    def line(self, x1, y1, x2, y2, width, col, alpha=1.0):
        """Thick round-capped segment."""
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, col, alpha)

    def polyline(self, pts, width, col, alpha=1.0):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, col, alpha)

    def curve(self, p0, p1, p2, width, col, alpha=1.0):
        """Quadratic bezier, thick."""
        pts = []
        for i in range(41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
            pts.append((x, y))
        self.polyline(pts, width, col, alpha)

    def arc(self, cx, cy, r, a0, a1, width, col, alpha=1.0):
        pts = []
        steps = max(8, int(abs(a1 - a0) * r / 6))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polyline(pts, width, col, alpha)

    def glow(self, cx, cy, r, col, strength=0.35):
        for i in range(10, 0, -1):
            self.circle(cx, cy, r * i / 10, col, strength / 10)


# ----------------------------------------------------------------------
def gradient_sky(cv):
    top, mid, low = C('#0d1a3e'), C('#1d3468'), C('#46679c')
    for y in range(700):
        t = y / 700
        if t < 0.55:
            k = t / 0.55
            col = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            col = tuple(int(mid[i] + (low[i] - mid[i]) * k) for i in range(3))
        cv.rect(0, y, W, 1, col)
    cv.rect(0, 700, W, H - 700, low)


def pine(cv, x, base, h, col, snow=True):
    w = h * 0.42
    cv.rect(x - h * 0.03, base - h * 0.12, h * 0.06, h * 0.12, C('#4a3220'))
    for i, (fy, fw) in enumerate([(0.0, 1.0), (0.30, 0.78), (0.58, 0.54)]):
        yb = base - h * 0.08 - h * fy
        yt = yb - h * 0.52
        cv.polygon([(x - w * fw / 2, yb), (x + w * fw / 2, yb), (x, yt)], col)
        if snow:
            cv.polygon([(x - w * fw * 0.20, yb - h * 0.34),
                        (x + w * fw * 0.20, yb - h * 0.34), (x, yt)],
                       C('#dfeaf8'), 0.85)


def gift(cv, x, y, w, h, body, ribbon):
    cv.rect(x, y, w, h, body)
    cv.rect(x - 4, y - 12, w + 8, 16, body)
    cv.rect(x - 4, y - 12, w + 8, 5, C('#ffffff'), 0.25)
    cv.rect(x + w / 2 - 7, y - 12, 14, h + 12, ribbon)
    cv.ellipse(x + w / 2 - 16, y - 20, 17, 10, ribbon)
    cv.ellipse(x + w / 2 + 16, y - 20, 17, 10, ribbon)
    cv.circle(x + w / 2, y - 18, 8, ribbon)


def draw(cv):
    gradient_sky(cv)

    # stars (deterministic scatter)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 560
        r = 1.6 + (seed % 3)
        cv.circle(x, y, r, C('#ffffff'), 0.55 + (seed % 40) / 100)
    for x, y in [(120, 110), (430, 80), (640, 190), (250, 250), (560, 320)]:
        cv.line(x - 11, y, x + 11, y, 3, C('#fff6d8'), 0.9)
        cv.line(x, y - 11, x, y + 11, 3, C('#fff6d8'), 0.9)
        cv.circle(x, y, 4, C('#ffffff'))

    # moon, high -- it is very late
    cv.glow(858, 148, 150, C('#f7e8b0'), 0.30)
    cv.circle(858, 148, 76, C('#f9ecc0'))
    cv.circle(830, 122, 14, C('#ecd9a0'))
    cv.circle(882, 172, 10, C('#ecd9a0'))
    cv.circle(866, 108, 8, C('#ecd9a0'))
    # sleepy moon face: closed eye + small smile
    cv.arc(838, 150, 13, math.radians(15), math.radians(165), 5, C('#b99b57'))
    cv.arc(884, 158, 10, math.radians(20), math.radians(140), 5, C('#b99b57'))

    # distant hills + treeline
    hill = [(0, 700)] + [(x, 648 + 26 * math.sin(x / 210.0)) for x in range(0, 1025, 64)] + [(1024, 700)]
    cv.polygon(hill, C('#7e9cc4'))
    for x, h in [(60, 120), (150, 90), (300, 105), (470, 80), (590, 100),
                 (700, 78), (985, 130)]:
        pine(cv, x, 672, h, C('#274b63'), snow=False)

    # snow ground
    ground = [(0, 1024)] + [(x, 700 + 30 * math.sin(x / 300.0 + 1.2))
                            for x in range(0, 1025, 64)] + [(1024, 1024)]
    cv.polygon(ground, C('#eef4fc'))
    cv.ellipse(300, 905, 330, 60, C('#d7e5f6'), 0.7)
    cv.ellipse(820, 940, 280, 55, C('#d7e5f6'), 0.6)

    # framing pines
    pine(cv, 52, 760, 330, C('#17402f'))
    pine(cv, 985, 745, 300, C('#17402f'))
    # string lights on the left pine
    bulb_cols = [C('#ffd166'), C('#ef476f'), C('#06d6a0'), C('#4cc9f0')]
    for i in range(9):
        t = i / 8
        x = 52 + (44 * math.sin(t * 9.0)) * (1 - t * 0.6)
        y = 500 + t * 225
        cv.glow(x, y, 16, bulb_cols[i % 4], 0.5)
        cv.circle(x, y, 6, bulb_cols[i % 4])

    # soft shadows
    cv.ellipse(360, 830, 300, 46, C('#a9c2e2'), 0.55)
    cv.ellipse(805, 745, 215, 34, C('#a9c2e2'), 0.55)

    # ---------------- sleigh (right, waiting) ----------------
    # gift sack bulging behind the seat
    cv.ellipse(812, 452, 138, 118, C('#2e7d4f'))
    cv.ellipse(768, 420, 80, 78, C('#35935e'))
    cv.ellipse(826, 532, 118, 44, C('#256b43'), 0.75)   # sack shading
    cv.rect(856, 470, 44, 38, C('#c98d5a'))              # stitched patch
    for px_ in range(860, 898, 9):
        cv.line(px_, 474, px_ + 5, 474, 3, C('#7a4a26'))
        cv.line(px_, 504, px_ + 5, 504, 3, C('#7a4a26'))
    cv.polygon([(742, 372), (800, 330), (838, 376), (790, 396)], C('#256b43'))
    gift(cv, 700, 330, 74, 62, C('#c1272d'), C('#ffd166'))
    gift(cv, 826, 306, 66, 58, C('#2a6fbb'), C('#ffffff'))
    gift(cv, 762, 272, 58, 50, C('#7b4fa6'), C('#ffd166'))
    # candy cane poking out of the sack
    cv.curve((884, 400), (884, 322), (918, 318), 17, C('#ffffff'))
    for t in (0.15, 0.38, 0.62, 0.86):
        x = (1 - t) ** 2 * 884 + 2 * (1 - t) * t * 884 + t ** 2 * 918
        y = (1 - t) ** 2 * 400 + 2 * (1 - t) * t * 322 + t ** 2 * 318
        cv.circle(x, y, 9, C('#d62828'), 0.9)
    # teddy head peeking from the sack
    cv.circle(716, 402, 13, C('#a06a3b'))
    cv.circle(756, 402, 13, C('#a06a3b'))
    cv.circle(736, 424, 27, C('#b57e47'))
    cv.ellipse(736, 434, 13, 10, C('#e3c298'))
    cv.circle(726, 418, 4, C('#2b1c10'))
    cv.circle(746, 418, 4, C('#2b1c10'))
    cv.circle(736, 430, 5, C('#2b1c10'))

    # sleigh body: front (left) curls up toward the reindeer
    body = [(648, 520), (676, 600), (720, 648), (880, 652), (946, 618),
            (962, 520), (952, 452), (905, 438), (898, 540), (760, 556),
            (690, 548), (660, 492)]
    cv.polygon(body, C('#b3242c'))
    cv.polygon([(676, 600), (720, 648), (880, 652), (946, 618), (930, 588),
                (740, 600), (694, 578)], C('#8f1d22'))
    # gold trim along the top edge + side swirl
    cv.polyline([(660, 492), (690, 548), (760, 556), (898, 540)], 10, C('#f2b63c'))
    cv.arc(806, 600, 30, math.radians(-30), math.radians(300), 8, C('#f2b63c'))
    cv.circle(806, 600, 8, C('#f2b63c'))
    # seat cushion + backrest
    cv.polygon([(884, 452), (952, 452), (958, 548), (892, 552)], C('#7a1f24'))
    cv.ellipse(918, 500, 34, 52, C('#a52a31'))
    # runners with a front curl
    cv.curve((640, 640), (700, 716), (900, 712), 13, C('#8a5a24'))
    cv.line(900, 712, 968, 700, 13, C('#8a5a24'))
    cv.arc(648, 628, 30, math.radians(60), math.radians(400), 12, C('#8a5a24'))
    cv.line(716, 648, 726, 706, 11, C('#6e471c'))
    cv.line(888, 650, 892, 708, 11, C('#6e471c'))
    # coloured bulbs along the sleigh side
    for i, x in enumerate(range(700, 941, 40)):
        y = 572 + 10 * math.sin(x / 60.0)
        cv.glow(x, y, 15, bulb_cols[i % 4], 0.45)
        cv.circle(x, y, 6, bulb_cols[i % 4])
    # lantern hanging at the sleigh front, still lit and waiting
    cv.line(656, 500, 630, 452, 8, C('#5c3d17'))
    cv.glow(628, 492, 78, C('#ffb84d'), 0.55)
    cv.rect(610, 462, 36, 58, C('#3a2c18'))
    cv.rect(616, 470, 24, 42, C('#ffd98a'))
    cv.circle(628, 491, 10, C('#fff3c4'))
    cv.polygon([(604, 464), (652, 464), (628, 440)], C('#3a2c18'))
    cv.arc(628, 442, 10, math.radians(180), math.radians(360), 5, C('#3a2c18'))

    # ---------------- reins trailing slack in the snow ----------------
    # thick, pale-edged and sagging right down to the snow: nobody is
    # holding them, and the sleigh is going nowhere tonight
    cv.curve((268, 612), (462, 806), (650, 548), 15, C('#5e2018'))
    cv.curve((268, 612), (462, 806), (650, 548), 9, C('#a34a34'))
    cv.curve((274, 646), (486, 852), (654, 588), 15, C('#5e2018'))
    cv.curve((274, 646), (486, 852), (654, 588), 9, C('#b3563e'))

    # ---------------- reindeer, sprawled asleep ----------------
    brown, dark, light = C('#9a5f36'), C('#7a4526'), C('#d9a877')
    # hind leg kicked up in the air (the comedy leg)
    cv.polyline([(505, 625), (588, 512), (552, 428)], 52, brown)
    cv.polyline([(552, 428), (540, 402)], 40, dark)          # hoof
    cv.ellipse(538, 396, 24, 17, C('#3d2817'))
    # far hind leg stretched out toward the sleigh
    cv.polyline([(515, 725), (612, 782)], 48, dark)
    cv.ellipse(632, 788, 26, 17, C('#3d2817'))
    # tail puff
    cv.circle(562, 592, 30, C('#e8d9c4'))
    cv.circle(548, 612, 22, C('#d9a877'))
    # body
    cv.ellipse(355, 672, 218, 108, brown)
    cv.ellipse(365, 712, 168, 72, light)                     # belly
    cv.ellipse(300, 622, 150, 62, C('#a96c40'), 0.8)         # back sheen
    # front leg stretched along the snow, splayed
    cv.polyline([(238, 742), (150, 812)], 46, dark)
    cv.ellipse(134, 820, 26, 17, C('#3d2817'))
    # neck + head resting low
    cv.polygon([(190, 575), (300, 600), (290, 730), (185, 715)], brown)
    # gift-box pillow under the cheek
    gift(cv, 52, 712, 150, 92, C('#1f7a8c'), C('#ffd166'))
    cv.ellipse(158, 632, 98, 76, brown)                      # head
    cv.ellipse(92, 668, 58, 44, C('#c98d5a'))                # muzzle
    # front leg draped over the gift pillow
    cv.polyline([(252, 700), (196, 768), (150, 776)], 44, brown)
    cv.ellipse(138, 780, 25, 16, C('#3d2817'))

    # antlers sprawling up behind the hat
    antler = C('#8a5f36')
    cv.polyline([(196, 572), (232, 478), (222, 402)], 17, antler)
    cv.polyline([(226, 500), (282, 462)], 13, antler)
    cv.polyline([(222, 440), (268, 408)], 12, antler)
    cv.polyline([(282, 462), (292, 424)], 11, antler)
    cv.polyline([(150, 566), (140, 470), (104, 408)], 17, antler)
    cv.polyline([(142, 496), (92, 462)], 13, antler)
    cv.polyline([(126, 438), (82, 414)], 12, antler)
    # flopped ear
    cv.ellipse(238, 606, 34, 17, dark)
    cv.ellipse(240, 606, 20, 9, C('#e0a3a3'))

    # Santa hat slipped down over the eyes
    cv.polygon([(86, 596), (128, 492), (196, 520), (232, 600), (170, 622),
                (104, 620)], C('#c1272d'))
    cv.curve((128, 500), (66, 500), (52, 566), 44, C('#c1272d'))  # flop
    cv.circle(50, 582, 24, C('#ffffff'))                          # pompom
    cv.ellipse(158, 604, 92, 27, C('#ffffff'))                    # brim over eyes
    cv.ellipse(158, 596, 92, 20, C('#f2f6fb'))

    # face: glowing red nose, contented mouth, blush (eyes hidden by hat)
    cv.glow(48, 660, 52, C('#ff4d4d'), 0.5)
    cv.circle(50, 662, 21, C('#e01e26'))
    cv.circle(43, 654, 7, C('#ffb3b3'))
    cv.arc(96, 688, 17, math.radians(15), math.radians(150), 6, C('#5c3418'))
    cv.ellipse(150, 678, 20, 12, C('#e89a8a'), 0.75)

    # ---------------- harness: half on ----------------
    red, gold = C('#c1272d'), C('#f2b63c')
    # collar buckled round the neck, bells and all
    cv.line(238, 566, 272, 716, 34, red)
    cv.line(238, 566, 272, 716, 10, C('#8f1d22'))
    for bx, by in [(246, 606), (256, 650), (266, 694)]:
        cv.circle(bx, by, 15, gold)
        cv.circle(bx - 4, by - 5, 5, C('#ffe3a1'))
        cv.line(bx - 9, by + 7, bx + 9, by + 7, 4, C('#8a5a10'))
    # one belly strap done up, with its buckle
    cv.curve((438, 578), (462, 672), (446, 766), 30, red)
    cv.rect(428, 656, 42, 36, gold)
    cv.rect(437, 664, 24, 20, red)
    # ...and the other strap never got buckled: it hangs from the belly,
    # flops onto the snow and ends in a loose buckle nobody fastened
    cv.rect(348, 728, 40, 34, gold)                 # empty keeper on the belly
    cv.rect(357, 736, 22, 18, light)
    cv.curve((368, 756), (352, 824), (398, 862), 27, red)
    cv.curve((398, 862), (456, 884), (512, 862), 27, red)
    cv.curve((368, 756), (352, 824), (398, 862), 9, C('#8f1d22'))
    cv.rect(504, 842, 46, 40, gold)                 # loose buckle in the snow
    cv.rect(515, 851, 24, 22, C('#eef4fc'))
    cv.line(527, 851, 527, 873, 5, gold)            # buckle tongue, idle
    for hx, hy in [(428, 872), (458, 876), (486, 870)]:   # strap holes
        cv.circle(hx, hy, 5, C('#7a1f24'))

    # alarm clock in the snow, hands at midnight -- long past bedtime
    cv.circle(262, 838, 15, gold)                   # bells
    cv.circle(318, 838, 15, gold)
    cv.line(272, 848, 262, 838, 7, C('#8a5a10'))
    cv.line(308, 848, 318, 838, 7, C('#8a5a10'))
    cv.circle(290, 892, 46, C('#c1272d'))
    cv.circle(290, 892, 37, C('#fffaf0'))
    for a in range(0, 360, 30):
        r1 = 30
        cv.circle(290 + r1 * math.cos(math.radians(a)),
                  892 + r1 * math.sin(math.radians(a)), 3.5, C('#5c4a32'))
    cv.line(290, 892, 290, 864, 7, C('#2b2b2b'))    # both hands at twelve
    cv.line(290, 892, 298, 868, 6, C('#2b2b2b'))
    cv.circle(290, 892, 6, C('#c1272d'))
    cv.line(264, 930, 252, 952, 8, C('#8a5a10'))
    cv.line(316, 930, 328, 952, 8, C('#8a5a10'))

    # a spilled gift and a candy cane stuck in the snow
    gift(cv, 586, 856, 72, 56, C('#7b4fa6'), C('#ffffff'))
    cv.curve((694, 922), (694, 856), (726, 854), 19, C('#b9cdea'))  # snow shadow
    cv.curve((690, 918), (690, 852), (722, 850), 17, C('#ffffff'))
    for t in (0.12, 0.30, 0.48, 0.66, 0.84, 0.97):
        x = (1 - t) ** 2 * 690 + 2 * (1 - t) * t * 690 + t ** 2 * 722
        y = (1 - t) ** 2 * 918 + 2 * (1 - t) * t * 852 + t ** 2 * 850
        cv.circle(x, y, 8, C('#d62828'), 0.9)

    # a sleep bubble swelling on the red nose, plus little snore puffs
    cv.circle(26, 634, 17, C('#bfe0ff'), 0.45)
    cv.arc(26, 634, 17, math.radians(120), math.radians(300), 4,
           C('#e6f3ff'), 0.9)
    cv.circle(20, 627, 5, C('#ffffff'), 0.9)
    for bx, by, br in [(30, 706, 10), (16, 730, 14), (34, 758, 18)]:
        cv.circle(bx, by, br, C('#ffffff'), 0.35)

    # big snoring Zzz drifting up from the nose
    def zed(x, y, s, col):
        cv.polyline([(x, y), (x + s, y), (x, y + s), (x + s, y + s)],
                    s * 0.20, col)
    zed(96, 452, 40, C('#cfe4ff'))
    zed(168, 368, 56, C('#dceeff'))
    zed(262, 262, 78, C('#eef6ff'))

    # falling snow
    seed = 987654
    for _ in range(170):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 1024
        cv.circle(x, y, 2 + seed % 4, C('#ffffff'), 0.5 + (seed % 45) / 100)


def downsample(cv):
    out = bytearray(W * H * 3)
    px = cv.px
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


def main():
    cv = Canvas()
    draw(cv)
    rgb = downsample(cv)
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, 'entry.png'), rgb)


if __name__ == '__main__':
    main()
