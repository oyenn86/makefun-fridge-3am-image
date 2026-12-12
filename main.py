#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- make.fun entry generator.

Draws a single 1024x1024 PNG with the standard library only (no network,
no fonts, no randomness, no third-party packages): the inside of a fridge
at 3 a.m. where the food is living its secret night life. Three beats in
one frame, no words:

  1. middle shelf -- a midnight meeting: leftovers sit in a circle
     around a plate-table with one small candle; the Tupperware
     chairs the meeting, spoon raised.
  2. bottom left -- a milk carton stands guard, flashlight on.
  3. bottom right -- a slice of cake pretends it was never touched,
     a bite-notch in its silhouette and crumbs on its plate, while
     a wedge of cheese watches it nervously.

Output: $OUTPUT_DIR/entry.png (default /output/entry.png).
Deterministic: every run produces byte-identical output.

Why stdlib only: the grader runs `python3 -P -s /bot/main.py` in a stock
python:3.13-slim image, which ships no Pillow, so the program rasterizes
its own shapes (rects, rounded rects, ellipses, polygons, thick lines,
arcs) on scanlines and writes the PNG with zlib + struct.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---- palette ---------------------------------------------------------
NAVY = (18, 38, 66)          # fridge frame
NAVY_DARK = (10, 24, 44)
SKY_TOP = (196, 222, 240)    # cold interior, top
SKY_MID = (158, 198, 226)
SKY_BOT = (110, 164, 205)
SHELF = (226, 238, 246)
SHELF_EDGE = (168, 196, 214)
INK = (28, 44, 66)           # outlines / faces
WHITE = (255, 255, 255)
CREAM = (252, 244, 224)

OUT = os.environ.get("OUTPUT_DIR", "/output")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- scanline rasterizer ---------------------------------------------
# A canvas is a list of bytearray rows, 3 bytes (RGB) or 4 bytes (RGBA)
# per pixel. Shapes are filled row by row with horizontal spans, which
# keeps the whole 1024x1024 render in a few seconds of pure Python.


class Canvas:
    def __init__(self, w, h, channels):
        self.w = w
        self.h = h
        self.ch = channels
        self.rows = [bytearray(w * channels) for _ in range(h)]

    def hspan(self, y, x0, x1, color):
        """Fill the half-open span [x0, x1) of row y with `color`."""
        if y < 0 or y >= self.h:
            return
        x0 = int(math.ceil(x0 - 0.5))
        x1 = int(math.floor(x1 - 0.5)) + 1
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x1 <= x0:
            return
        row = self.rows[y]
        row[x0 * self.ch:x1 * self.ch] = bytes(color) * (x1 - x0)

    def _ellipse_span(self, cx, cy, rx, ry, y):
        dy = (y + 0.5 - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            return None
        dx = rx * math.sqrt(1.0 - dy * dy)
        return (cx - dx, cx + dx)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        if outline is not None:
            self._fill_ellipse(cx, cy, rx, ry, outline)
            if fill is not None:
                self._fill_ellipse(cx, cy, max(rx - width, 0.1),
                                   max(ry - width, 0.1), fill)
        elif fill is not None:
            self._fill_ellipse(cx, cy, rx, ry, fill)

    def _fill_ellipse(self, cx, cy, rx, ry, color):
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            span = self._ellipse_span(cx, cy, rx, ry, y)
            if span is not None:
                self.hspan(y, span[0], span[1], color)

    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        if outline is not None:
            self._fill_rect(x0, y0, x1, y1, outline)
            if fill is not None:
                self._fill_rect(x0 + width, y0 + width,
                                x1 - width, y1 - width, fill)
        elif fill is not None:
            self._fill_rect(x0, y0, x1, y1, fill)

    def _fill_rect(self, x0, y0, x1, y1, color):
        y0 = max(0, int(y0))
        y1 = min(self.h - 1, int(y1))
        for y in range(y0, y1 + 1):
            self.hspan(y, x0, x1 + 1, color)

    def rounded_rectangle(self, box, radius, fill=None, outline=None,
                          width=1):
        x0, y0, x1, y1 = box
        if outline is not None:
            self._fill_rrect(x0, y0, x1, y1, radius, outline)
            if fill is not None:
                self._fill_rrect(x0 + width, y0 + width, x1 - width,
                                 y1 - width, max(radius - width, 0),
                                 fill)
        elif fill is not None:
            self._fill_rrect(x0, y0, x1, y1, radius, fill)

    def _fill_rrect(self, x0, y0, x1, y1, radius, color):
        r = min(radius, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        y0i = max(0, int(y0))
        y1i = min(self.h - 1, int(y1))
        for y in range(y0i, y1i + 1):
            yc = y + 0.5
            if yc < y0 + r:
                dy = yc - (y0 + r)
                dx = math.sqrt(max(r * r - dy * dy, 0.0))
                self.hspan(y, (x0 + r) - dx, (x1 - r) + dx + 1, color)
            elif yc > y1 - r:
                dy = yc - (y1 - r)
                dx = math.sqrt(max(r * r - dy * dy, 0.0))
                self.hspan(y, (x0 + r) - dx, (x1 - r) + dx + 1, color)
            else:
                self.hspan(y, x0, x1 + 1, color)

    def polygon(self, points, fill=None, outline=None, width=1):
        if fill is not None:
            self._fill_polygon(points, fill)
        if outline is not None:
            n = len(points)
            for i in range(n):
                self.line([points[i], points[(i + 1) % n]], outline, width)

    def _fill_polygon(self, points, color):
        ys = [p[1] for p in points]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(points)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = points[i]
                x2, y2p = points[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hspan(y, xs[i], xs[i + 1] + 1, color)

    def line(self, points, color, width=1):
        """Draw a polyline through `points` (PIL-style), width `width`."""
        for i in range(len(points) - 1):
            self._segment(points[i], points[i + 1], color, width)
        r = width / 2.0
        for cx, cy in points:
            self.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

    def _segment(self, p1, p2, color, width=1):
        x1, y1 = p1
        x2, y2 = p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length == 0:
            self.ellipse([x1 - width / 2, y1 - width / 2,
                          x1 + width / 2, y1 + width / 2], fill=color)
            return
        px, py = -dy / length * (width / 2.0), dx / length * (width / 2.0)
        self.polygon([(x1 + px, y1 + py), (x2 + px, y2 + py),
                      (x2 - px, y2 - py), (x1 - px, y1 - py)], fill=color)

    def polyline(self, points, color, width=1):
        self.line(points, color, width)

    def arc(self, box, start_deg, end_deg, color, width=1):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        span = end_deg - start_deg
        steps = max(2, int(abs(span) / 2) + 1)
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + span * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, color, width)


def vertical_gradient(size, top, mid, bot):
    """Cold fridge interior: light at the top, deeper blue at the floor."""
    w, h = size
    canvas = Canvas(w, h, 3)
    for y in range(h):
        if y < h // 2:
            c = lerp(top, mid, y / (h // 2))
        else:
            c = lerp(mid, bot, (y - h // 2) / (h // 2))
        canvas.rows[y] = bytearray(bytes(c) * w)
    return canvas


def composite(base, glow):
    """Alpha-composite the RGBA glow layer over the RGB base image."""
    boxes = [(330, 30, 700, 590), (392, 780, 640, 860)]
    for x0, y0, x1, y1 in boxes:
        for y in range(max(0, y0), min(base.h, y1 + 1)):
            grow = glow.rows[y]
            brow = base.rows[y]
            for x in range(max(0, x0), min(base.w, x1 + 1)):
                a = grow[x * 4 + 3]
                if a == 0:
                    continue
                if a == 255:
                    brow[x * 3:x * 3 + 3] = grow[x * 4:x * 4 + 3]
                else:
                    ia = 255 - a
                    brow[x * 3] = (grow[x * 4] * a + brow[x * 3] * ia) // 255
                    brow[x * 3 + 1] = (grow[x * 4 + 1] * a +
                                       brow[x * 3 + 1] * ia) // 255
                    brow[x * 3 + 2] = (grow[x * 4 + 2] * a +
                                       brow[x * 3 + 2] * ia) // 255


def write_png(path, canvas):
    """Write an RGB canvas as a PNG (filter 0, zlib level 9)."""
    w, h = canvas.w, canvas.h
    raw = b"".join(b"\x00" + bytes(row) for row in canvas.rows)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def eyes(d, cx, cy, dx, r=13, pupil=6, look=(0, 0)):
    """Two cartoon eyes with pupils; `look` shifts the gaze."""
    for sx in (-1, 1):
        ex = cx + sx * dx
        d.ellipse([ex - r, cy - r, ex + r, cy + r], fill=WHITE,
                  outline=INK, width=3)
        d.ellipse([ex - pupil + look[0], cy - pupil + look[1],
                   ex + pupil + look[0], cy + pupil + look[1]], fill=INK)


def smile(d, cx, cy, w, h, worried=False):
    """A small mouth: a smile arc, or a worried flat wobble."""
    if worried:
        d.arc([cx - w // 2, cy - h, cx + w // 2, cy + h],
              200, 340, INK, 3)
    else:
        d.arc([cx - w // 2, cy - h // 2, cx + w // 2, cy + h],
              15, 165, INK, 3)


def draw_background(d, glow):
    """Frame, interior, bulb + light cone, clock at 03:00, shelves."""
    # Fridge frame: dark rounded shell, interior inset.
    d.rounded_rectangle([8, 8, W - 8, H - 8], 42, fill=NAVY)
    d.rounded_rectangle([26, 26, W - 26, H - 26], 34, fill=NAVY_DARK)
    d.rounded_rectangle([58, 58, W - 58, H - 58], 22, fill=SKY_TOP)

    # Bulb glow + cone of cold light from the top.
    glow.ellipse([408, 30, 616, 238], fill=(255, 244, 200, 90))
    glow.ellipse([438, 60, 586, 208], fill=(255, 248, 214, 110))
    glow.polygon([(470, 150), (554, 150), (700, 590), (330, 590)],
                 fill=(255, 250, 220, 26))
    # Bulb socket and bulb.
    d.rectangle([492, 58, 532, 92], fill=(70, 90, 112))
    d.ellipse([462, 88, 562, 188], fill=(255, 240, 170),
              outline=(214, 178, 90), width=4)
    d.ellipse([498, 122, 526, 150], fill=WHITE)

    # Wall clock, top right: hands to 12 and 3, ticks only, no numbers.
    cx, cy, r = 872, 150, 62
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=INK,
              width=5)
    for i in range(12):
        a = math.radians(i * 30)
        r1, r2 = (r - 8, r - 18) if i % 3 == 0 else (r - 8, r - 14)
        d.line([(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                (cx + r2 * math.sin(a), cy - r2 * math.cos(a))],
               INK, 4 if i % 3 == 0 else 2)
    d.line([(cx, cy), (cx, cy - 42)], INK, 6)   # to 12
    d.line([(cx, cy), (cx + 40, cy)], INK, 6)   # to 3
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(196, 52, 52))

    # Shelf bars.
    for y in (268, 598):
        d.rectangle([58, y, W - 58, y + 16], fill=SHELF)
        d.rectangle([58, y + 16, W - 58, y + 20], fill=SHELF_EDGE)


def draw_top_shelf(d):
    """Quiet top shelf: jam jar, bottle, butter, box. Nobody home."""
    # Jam jar (left).
    d.rounded_rectangle([128, 178, 198, 268], 12,
                        fill=(196, 84, 84), outline=INK, width=3)
    d.rectangle([148, 158, 178, 180], fill=(240, 220, 180),
                outline=INK, width=2)
    # Green bottle.
    d.rounded_rectangle([248, 168, 302, 268], 10,
                        fill=(96, 150, 106), outline=INK, width=3)
    d.rectangle([266, 142, 284, 170], fill=(58, 96, 68), outline=INK,
                width=2)
    # Butter block + plain box (right).
    d.rounded_rectangle([700, 210, 800, 268], 8,
                        fill=(250, 224, 130), outline=(190, 158, 60),
                        width=3)
    d.rounded_rectangle([812, 198, 872, 268], 8,
                        fill=(228, 196, 152), outline=INK, width=3)


def draw_meeting(d, glow):
    """Middle shelf: the midnight meeting around the plate-table."""
    # Pickle jar (left listener): glass jar, three pickles, calm face.
    d.rounded_rectangle([268, 318, 388, 462], 16,
                        fill=(196, 224, 190), outline=INK, width=3)
    d.rectangle([282, 300, 374, 322], fill=(216, 164, 74), outline=INK,
                width=3)
    for i, x in enumerate((296, 322, 348)):
        d.rounded_rectangle([x, 336, x + 22, 428], 11,
                            fill=(96, 158, 72), outline=(58, 104, 44),
                            width=2)
        d.ellipse([x + 7, 352 + i * 8, x + 13, 358 + i * 8],
                  fill=(150, 200, 110))
    eyes(d, 328, 402, 26, r=12, pupil=5)
    smile(d, 328, 424, 34, 14)

    # Tupperware chair (centre): translucent-blue tub, lid, spoon raised.
    d.rounded_rectangle([448, 330, 566, 462], 10,
                        fill=(196, 214, 232), outline=INK, width=3)
    d.rounded_rectangle([436, 312, 578, 334], 6,
                        fill=(150, 178, 204), outline=INK, width=3)
    # Raised arm + spoon, held high so the whole room can see it.
    d.line([(556, 372), (606, 300)], INK, 6)
    d.line([(606, 300), (612, 296)], INK, 6)
    d.ellipse([600, 272, 632, 304], fill=(226, 236, 244), outline=INK,
              width=3)
    eyes(d, 507, 396, 28, r=13, pupil=6)
    d.ellipse([503, 424, 511, 432], fill=INK)  # open mouth, mid-speech
    # A hand resting on the table edge.
    d.line([(468, 440), (440, 470)], INK, 5)

    # Carrot (right listener): orange wedge, green top, big grin.
    d.polygon([(640, 350), (742, 350), (691, 470)], fill=(240, 124, 40),
              outline=INK, width=3)
    for tx in (664, 682, 700, 718):
        d.polygon([(tx, 350), (tx + 8, 318), (tx + 16, 350)],
                  fill=(74, 160, 84), outline=(44, 110, 56), width=2)
    eyes(d, 691, 388, 26, r=12, pupil=5)
    smile(d, 691, 412, 40, 16)

    # Plate-table: one big white oval they all sit around.
    d.ellipse([300, 462, 700, 540], fill=WHITE, outline=(180, 200, 214),
              width=3)
    d.ellipse([330, 474, 670, 528], fill=(244, 248, 252))

    # Candle in front of the leader, standing on the plate: the only
    # warm light. Kept fully below the tub so flame and body stay visible.
    glow.ellipse([468, 418, 558, 508], fill=(255, 190, 80, 70))
    d.rounded_rectangle([492, 470, 522, 516], 4, fill=CREAM,
                        outline=INK, width=2)
    d.polygon([(500, 470), (514, 470), (507, 444)], fill=(255, 190, 60),
              outline=(214, 130, 30), width=2)
    d.ellipse([502, 452, 512, 464], fill=(255, 240, 170))

    # Pizza slice (left guest at the table): triangle, pepperoni, face.
    d.polygon([(392, 480), (470, 480), (428, 540)], fill=(250, 196, 90),
              outline=INK, width=3)
    d.polygon([(392, 480), (470, 480), (464, 492)], fill=(196, 120, 52))
    d.ellipse([414, 492, 430, 508], fill=(196, 60, 60))
    eyes(d, 430, 500, 16, r=10, pupil=4)
    smile(d, 430, 514, 18, 8)

    # Egg (right guest at the table): round, sleepy, listening.
    d.ellipse([596, 478, 656, 532], fill=WHITE, outline=INK, width=3)
    eyes(d, 626, 500, 16, r=10, pupil=4)
    d.arc([612, 512, 640, 524], 200, 340, INK, 3)


def draw_bottom_shelf(d, glow):
    """Bottom shelf: the milk guard, the nervous cheese, the bitten cake."""
    # --- Milk carton guard (left): upright, stern, flashlight on. ---
    d.polygon([(150, 700), (292, 700), (276, 660), (166, 660)],
              fill=(214, 228, 238), outline=INK, width=3)
    d.rectangle([196, 640, 246, 662], fill=(74, 130, 196), outline=INK,
                width=3)
    d.rectangle([146, 700, 296, 950], fill=WHITE, outline=INK, width=3)
    # Label band with a blue oval.
    d.rectangle([146, 800, 296, 852], fill=(74, 130, 196))
    d.ellipse([168, 808, 274, 844], fill=WHITE)
    d.ellipse([206, 818, 236, 834], fill=(74, 130, 196))
    # Stern, narrowed eyes and a flat mouth: nobody gets past.
    for ex in (192, 250):
        d.ellipse([ex - 12, 736, ex + 12, 760], fill=WHITE, outline=INK,
                  width=3)
        d.line([(ex - 12, 738), (ex + 12, 738)], INK, 3)
        d.ellipse([ex - 4, 744, ex + 4, 752], fill=INK)
    d.line([(210, 782), (232, 782)], INK, 4)

    # Flashlight arm + beam sweeping right across the floor.
    d.line([(296, 812), (336, 806)], INK, 6)
    d.rectangle([336, 792, 392, 822], fill=(40, 52, 66), outline=INK,
                width=3)
    d.ellipse([388, 794, 400, 820], fill=(255, 240, 170), outline=INK,
              width=2)
    glow.polygon([(398, 798), (398, 816), (640, 860), (640, 780)],
                 fill=(255, 246, 200, 60))
    glow.ellipse([392, 788, 420, 826], fill=(255, 248, 210, 120))

    # --- Cheese wedge (centre): the witness who knows. ---
    d.polygon([(408, 928), (566, 928), (566, 812)], fill=(250, 200, 60),
              outline=INK, width=3)
    d.ellipse([516, 836, 540, 860], fill=(228, 168, 40),
              outline=(190, 130, 30), width=2)
    d.ellipse([470, 890, 492, 912], fill=(228, 168, 40),
              outline=(190, 130, 30), width=2)
    eyes(d, 520, 872, 22, r=12, pupil=5, look=(4, 0))  # glancing right
    smile(d, 520, 894, 26, 10, worried=True)

    # --- Cake slice (right): bitten, crumbs, innocent sideways eyes. ---
    # Plate first, crumbs on it.
    d.ellipse([664, 906, 906, 962], fill=WHITE, outline=(180, 200, 214),
              width=3)
    for cx, cy, r in ((700, 924, 4), (716, 934, 3), (688, 940, 3),
                      (730, 926, 3)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=(232, 200, 150), outline=(190, 150, 100), width=1)
    # Slice body with a triangular bite-notch cut from its left edge:
    # the notch is drawn in the floor colour so the silhouette itself
    # is missing a bite -- no blue bubble, a real bite.
    body = [(700, 812), (872, 812), (872, 906), (700, 906),
            (724, 872), (700, 852)]
    d.polygon(body, fill=(252, 238, 200), outline=INK, width=3)
    # Frosting band + cherry on top.
    d.polygon([(700, 812), (872, 812), (872, 834), (700, 834)],
              fill=(250, 150, 180), outline=INK, width=3)
    d.ellipse([836, 776, 866, 806], fill=(220, 40, 60), outline=INK,
              width=3)
    # Cream layers.
    d.line([(700, 862), (872, 862)], (214, 178, 130), 3)
    # Innocent eyes looking sideways, small smile.
    eyes(d, 800, 868, 26, r=12, pupil=5, look=(5, 0))
    smile(d, 800, 890, 30, 12)

    # Cold-air specks drifting through the whole interior.
    specks = [(120, 640, 3), (360, 640, 2), (640, 660, 3), (920, 660, 2),
              (180, 320, 2), (620, 320, 3), (940, 330, 2), (420, 240, 2),
              (760, 640, 2), (980, 760, 3), (90, 880, 2), (620, 950, 2)]
    for x, y, r in specks:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def main():
    img = vertical_gradient((W, H), SKY_TOP, SKY_MID, SKY_BOT)
    glow = Canvas(W, H, 4)
    draw_background(img, glow)
    draw_top_shelf(img)
    draw_meeting(img, glow)
    draw_bottom_shelf(img, glow)
    composite(img, glow)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "entry.png")
    write_png(path, img)
    print(f"wrote {path} ({img.w}x{img.h})")


if __name__ == "__main__":
    main()
