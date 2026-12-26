"""Draw an AI shopfront: one teapot-shaped tea shop, 1024x1024 PNG.

Pure standard library. The gate requires 1024x1024, so the portrait
building is composed tall in the middle of the square frame.
"""

import math
import os
import struct
import zlib

W = H = 1024

GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    " ": ["....."] * 7,
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
}


class Canvas:
    def __init__(self, w, h, colour):
        self.w, self.h = w, h
        self.px = bytearray(bytes(colour) * (w * h))

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def blend(self, x, y, colour, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - alpha) + colour[k] * alpha)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(self.h, y1)):
            base = y * self.w * 3
            for x in range(max(0, x0), min(self.w, x1)):
                i = base + x * 3
                self.px[i:i + 3] = bytes(colour)

    def rounded(self, x0, y0, x1, y1, r, colour):
        self.rect(x0 + r, y0, x1 - r, y1, colour)
        self.rect(x0, y0 + r, x1, y1 - r, colour)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, colour)

    def ellipse(self, cx, cy, rx, ry, colour, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            t = (y - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            for x in range(cx - dx, cx + dx + 1):
                if alpha >= 1:
                    self.put(x, y, colour)
                else:
                    self.blend(x, y, colour, alpha)

    def ring(self, cx, cy, rx, ry, colour, thick=18, a0=0.0, a1=360.0):
        steps = 220
        for s in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * s / steps)
            x = round(cx + rx * math.cos(a))
            y = round(cy + ry * math.sin(a))
            self.ellipse(x, y, thick // 2, thick // 2, colour)

    def line(self, x0, y0, x1, y1, colour, thick=5):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            self.ellipse(x, y, thick // 2, thick // 2, colour)

    def poly(self, pts, colour):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    nodes.append(ax + (y - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.rect(int(a), y, int(b) + 1, y + 1, colour)

    def text(self, s, x, y, scale, colour, align="left", spacing=2):
        width = len(s) * (5 + spacing) * scale - spacing * scale
        if align == "center":
            x -= width // 2
        elif align == "right":
            x -= width
        for ch in s.upper():
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for gy, row in enumerate(glyph):
                for gx, cell in enumerate(row):
                    if cell == "#":
                        self.rect(x + gx * scale, y + gy * scale,
                                  x + (gx + 1) * scale, y + (gy + 1) * scale,
                                  colour)
            x += (5 + spacing) * scale
        return width

    def png_bytes(self):
        raw = b"".join(
            b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
            for y in range(self.h)
        )

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


SKY_TOP = (116, 184, 226)
SKY_LOW = (214, 240, 248)
CREAM = (255, 248, 228)
TEAL = (24, 112, 112)
TEAL_D = (16, 80, 86)
CORAL = (232, 96, 76)
GOLD = (240, 184, 72)
INK = (44, 52, 64)
PAVE = (196, 188, 176)
PAVE_D = (164, 154, 140)
LEAF = (72, 160, 96)
GLASS = (255, 224, 150)


def cloud(c, cx, cy, s):
    for dx, dy, r in ((-60, 10, 42), (0, -14, 56), (62, 8, 44), (0, 16, 50)):
        c.ellipse(cx + dx * s // 50, cy + dy * s // 50,
                   r * s // 50, r * 2 * s // 150, (255, 255, 255), alpha=0.92)


def cup(c, cx, cy, s, colour):
    """A little teacup silhouette, s = half-width."""
    c.poly([(cx - s, cy - s // 2), (cx + s, cy - s // 2),
            (cx + s * 2 // 3, cy + s // 2), (cx - s * 2 // 3, cy + s // 2)], colour)
    c.ring(cx + s + s // 4, cy, s // 3, s // 3, colour, thick=max(4, s // 5),
           a0=-80, a1=80)
    c.line(cx - s, cy + s * 3 // 4, cx + s, cy + s * 3 // 4, colour,
           thick=max(4, s // 5))


def draw():
    c = Canvas(W, H, SKY_LOW)
    # dawn sky, banded gradient
    for y in range(0, 856, 8):
        t = y / 856
        col = tuple(int(SKY_TOP[i] + (SKY_LOW[i] - SKY_TOP[i]) * t) for i in range(3))
        c.rect(0, y, W, y + 8, col)
    # sun and clouds
    c.ellipse(884, 128, 58, 58, GOLD)
    c.ellipse(884, 128, 44, 44, (252, 208, 104))
    cloud(c, 170, 120, 62)
    cloud(c, 720, 84, 44)
    cloud(c, 120, 300, 40)
    for bx, by in ((300, 150), (356, 126), (640, 170)):
        c.line(bx - 16, by, bx, by - 10, INK, thick=4)
        c.line(bx, by - 10, bx + 16, by, INK, thick=4)

    # pavement the shop stands on
    c.rect(0, 856, W, H, PAVE)
    c.rect(0, 856, W, 872, PAVE_D)
    for x in range(0, W + 128, 128):
        c.line(x, 872, x - 40, H, PAVE_D, thick=4)
    c.line(0, 936, W, 936, PAVE_D, thick=4)
    c.ellipse(512, 884, 360, 34, (150, 140, 126), alpha=0.55)

    # steam curls above the lid knob
    for sx, phase in ((452, 0.0), (512, 1.4), (572, 2.8)):
        for t in range(46):
            x = sx + int(20 * math.sin(phase + t / 9.0))
            y = 176 - t * 2
            c.ellipse(x, y, 9, 9, (255, 255, 255), alpha=0.55)

    # teapot handle (right) and spout (left), behind the body
    c.ring(806, 566, 104, 150, TEAL_D, thick=44, a0=-78, a1=78)
    c.ring(806, 566, 104, 150, TEAL, thick=30, a0=-78, a1=78)
    c.poly([(268, 540), (128, 428), (104, 392), (150, 372),
            (300, 452)], TEAL_D)
    c.poly([(268, 528), (146, 428), (128, 400), (162, 388),
            (296, 458)], TEAL)
    c.ellipse(128, 388, 34, 16, TEAL_D)

    # the teapot body is the building
    c.ellipse(512, 584, 304, 282, TEAL_D)
    c.ellipse(512, 576, 292, 270, TEAL)
    c.ellipse(392, 470, 120, 170, (64, 150, 148), alpha=0.5)
    # polka dots on the glaze
    for dx, dy in ((-220, 120), (-150, 190), (210, 130), (150, 200),
                   (-250, 20), (252, 30)):
        c.ellipse(512 + dx, 576 + dy, 15, 15, CREAM, alpha=0.75)
    # base plinth where body meets pavement
    c.rounded(300, 820, 724, 872, 16, TEAL_D)
    c.rect(300, 820, 724, 836, GOLD)

    # lid and knob
    c.ellipse(512, 322, 196, 62, TEAL_D)
    c.ellipse(512, 314, 184, 54, CORAL)
    c.ellipse(512, 252, 42, 42, TEAL_D)
    c.ellipse(512, 248, 36, 36, GOLD)
    c.ellipse(498, 234, 11, 11, CREAM)

    # sign board across the body, shop name on it
    c.rounded(226, 372, 798, 492, 26, TEAL_D)
    c.rounded(240, 386, 784, 478, 20, CREAM)
    c.text("THE TINY TEAPOT", 512, 400, 6, TEAL_D, align="center", spacing=1)
    c.text("TEA AND SCONES", 512, 452, 3, CORAL, align="center", spacing=3)

    # two round windows with cups and cakes inside
    for wx in (348, 676):
        c.ellipse(wx, 612, 82, 82, TEAL_D)
        c.ellipse(wx, 612, 70, 70, GLASS)
        c.line(wx - 70, 612, wx + 70, 612, TEAL_D, thick=7)
        c.line(wx, 542, wx, 682, TEAL_D, thick=7)
        cup(c, wx - 6, 648, 30, CORAL)
        c.ellipse(wx + 34, 578, 17, 13, (190, 110, 70))
        c.ellipse(wx + 34, 566, 7, 7, CORAL)
    # scalloped awning over the door
    for i in range(6):
        col = CORAL if i % 2 == 0 else CREAM
        x0 = 416 + i * 32
        c.poly([(x0, 540), (x0 + 32, 540), (x0 + 28, 584), (x0 + 4, 584)], col)
        c.ellipse(x0 + 16, 584, 16, 12, col)

    # arched door, number plaque beside it
    c.rounded(446, 596, 578, 856, 60, TEAL_D)
    c.rounded(460, 610, 564, 856, 48, CORAL)
    c.ellipse(512, 668, 34, 40, GLASS)
    c.ring(512, 668, 34, 40, TEAL_D, thick=7)
    c.ellipse(544, 742, 9, 9, GOLD)
    c.line(460, 790, 564, 790, TEAL_D, thick=6)
    c.ellipse(622, 776, 44, 44, TEAL_D)
    c.ellipse(622, 776, 37, 37, GOLD)
    c.text("7", 622, 752, 7, TEAL_D, align="center")
    # OPEN tag hanging on the door
    c.rounded(468, 706, 556, 744, 10, CREAM)
    c.text("OPEN", 512, 714, 3, TEAL_D, align="center", spacing=2)

    # planters with flowers flanking the door
    for px in (300, 724):
        c.poly([(px - 52, 812), (px + 52, 812), (px + 38, 868), (px - 38, 868)],
               (168, 92, 64))
        c.rect(px - 56, 800, px + 56, 818, (140, 72, 50))
        for dx, dy in ((-34, -16), (0, -30), (34, -16), (-16, -38), (18, -40)):
            c.ellipse(px + dx, 800 + dy, 20, 16, LEAF)
        for dx, dy, col in ((-30, -30, CORAL), (6, -48, GOLD), (34, -28, (240, 130, 170))):
            c.ellipse(px + dx, 800 + dy, 10, 10, col)
            c.ellipse(px + dx, 800 + dy, 4, 4, CREAM)

    # hanging cup sign on a bracket, left of the spout
    c.line(96, 560, 196, 560, INK, thick=8)
    c.line(96, 560, 96, 640, INK, thick=8)
    c.line(146, 560, 146, 584, INK, thick=5)
    c.rounded(104, 584, 188, 664, 14, CREAM)
    c.rounded(104, 584, 188, 664, 14, CREAM)
    cup(c, 140, 622, 24, TEAL)
    return c


def main():
    data = draw().png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) <= 1024 * 1024, len(data)
    out_dir = "/output" if os.path.isdir("/output") else os.path.dirname(
        os.path.abspath(__file__)
    )
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path}: {W}x{H}, {len(data)} bytes")


if __name__ == "__main__":
    main()
