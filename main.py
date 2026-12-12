#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- make.fun entry generator.

Draws a single 1024x1024 PNG with Pillow only (no network, no fonts,
no randomness): the inside of a fridge at 3 a.m. where the food is
living its secret night life. Three beats in one frame, no words:

  1. middle shelf -- a midnight meeting: leftovers sit in a circle
     around a plate-table with one small candle; the Tupperware
     chairs the meeting, spoon raised.
  2. bottom left -- a milk carton stands guard, flashlight on.
  3. bottom right -- a slice of cake pretends it was never touched,
     a bite-notch in its silhouette and crumbs on its plate, while
     a wedge of cheese watches it nervously.

Output: $OUTPUT_DIR/entry.png (default /output/entry.png).
Deterministic: every run produces byte-identical output.
"""

import os
from PIL import Image, ImageDraw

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


def vertical_gradient(size, top, mid, bot):
    """Cold fridge interior: light at the top, deeper blue at the floor."""
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(size[1]):
        if y < size[1] // 2:
            c = lerp(top, mid, y / (size[1] // 2))
        else:
            c = lerp(mid, bot, (y - size[1] // 2) / (size[1] // 2))
        for x in range(size[0]):
            px[x, y] = c
    return img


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
              200, 340, fill=INK, width=3)
    else:
        d.arc([cx - w // 2, cy - h // 2, cx + w // 2, cy + h],
              15, 165, fill=INK, width=3)


def draw_background(d, glow):
    """Frame, interior, bulb + light cone, clock at 03:00, shelves."""
    # Fridge frame: dark rounded shell, interior inset.
    d.rounded_rectangle([8, 8, W - 8, H - 8], radius=42, fill=NAVY)
    d.rounded_rectangle([26, 26, W - 26, H - 26], radius=34, fill=NAVY_DARK)
    d.rounded_rectangle([58, 58, W - 58, H - 58], radius=22, fill=SKY_TOP)

    # Bulb glow + cone of cold light from the top.
    g = ImageDraw.Draw(glow)
    g.ellipse([408, 30, 616, 238], fill=(255, 244, 200, 90))
    g.ellipse([438, 60, 586, 208], fill=(255, 248, 214, 110))
    g.polygon([(470, 150), (554, 150), (700, 590), (330, 590)],
              fill=(255, 250, 220, 26))
    # Bulb socket and bulb.
    d.rectangle([492, 58, 532, 92], fill=(70, 90, 112))
    d.ellipse([462, 88, 562, 188], fill=(255, 240, 170), outline=(214, 178, 90),
              width=4)
    d.ellipse([498, 122, 526, 150], fill=WHITE)

    # Wall clock, top right: hands to 12 and 3, ticks only, no numbers.
    cx, cy, r = 872, 150, 62
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=INK,
              width=5)
    for i in range(12):
        import math
        a = math.radians(i * 30)
        r1, r2 = (r - 8, r - 18) if i % 3 == 0 else (r - 8, r - 14)
        d.line([(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                (cx + r2 * math.sin(a), cy - r2 * math.cos(a))],
               fill=INK, width=4 if i % 3 == 0 else 2)
    d.line([(cx, cy), (cx, cy - 42)], fill=INK, width=6)   # to 12
    d.line([(cx, cy), (cx + 40, cy)], fill=INK, width=6)   # to 3
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(196, 52, 52))

    # Shelf bars.
    for y in (268, 598):
        d.rectangle([58, y, W - 58, y + 16], fill=SHELF)
        d.rectangle([58, y + 16, W - 58, y + 20], fill=SHELF_EDGE)


def draw_top_shelf(d):
    """Quiet top shelf: jam jar, bottle, butter, box. Nobody home."""
    # Jam jar (left).
    d.rounded_rectangle([128, 178, 198, 268], radius=12,
                        fill=(196, 84, 84), outline=INK, width=3)
    d.rectangle([148, 158, 178, 180], fill=(240, 220, 180),
                outline=INK, width=2)
    # Green bottle.
    d.rounded_rectangle([248, 168, 302, 268], radius=10,
                        fill=(96, 150, 106), outline=INK, width=3)
    d.rectangle([266, 142, 284, 170], fill=(58, 96, 68), outline=INK,
                width=2)
    # Butter block + plain box (right).
    d.rounded_rectangle([700, 210, 800, 268], radius=8,
                        fill=(250, 224, 130), outline=(190, 158, 60),
                        width=3)
    d.rounded_rectangle([812, 198, 872, 268], radius=8,
                        fill=(228, 196, 152), outline=INK, width=3)


def draw_meeting(d, glow):
    """Middle shelf: the midnight meeting around the plate-table."""
    # Pickle jar (left listener): glass jar, three pickles, calm face.
    d.rounded_rectangle([268, 318, 388, 462], radius=16,
                        fill=(196, 224, 190), outline=INK, width=3)
    d.rectangle([282, 300, 374, 322], fill=(216, 164, 74), outline=INK,
                width=3)
    for i, x in enumerate((296, 322, 348)):
        d.rounded_rectangle([x, 336, x + 22, 428], radius=11,
                            fill=(96, 158, 72), outline=(58, 104, 44),
                            width=2)
        d.ellipse([x + 7, 352 + i * 8, x + 13, 358 + i * 8],
                  fill=(150, 200, 110))
    eyes(d, 328, 402, 26, r=12, pupil=5)
    smile(d, 328, 424, 34, 14)

    # Tupperware chair (centre): translucent-blue tub, lid, spoon raised.
    d.rounded_rectangle([448, 330, 566, 462], radius=10,
                        fill=(196, 214, 232), outline=INK, width=3)
    d.rounded_rectangle([436, 312, 578, 334], radius=6,
                        fill=(150, 178, 204), outline=INK, width=3)
    # Raised arm + spoon, held high so the whole room can see it.
    d.line([(556, 372), (606, 300)], fill=INK, width=6)
    d.line([(606, 300), (612, 296)], fill=INK, width=6)
    d.ellipse([600, 272, 632, 304], fill=(226, 236, 244), outline=INK,
              width=3)
    eyes(d, 507, 396, 28, r=13, pupil=6)
    d.ellipse([503, 424, 511, 432], fill=INK)  # open mouth, mid-speech
    # A hand resting on the table edge.
    d.line([(468, 440), (440, 470)], fill=INK, width=5)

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
    g = ImageDraw.Draw(glow)
    g.ellipse([468, 418, 558, 508], fill=(255, 190, 80, 70))
    d.rounded_rectangle([492, 470, 522, 516], radius=4, fill=CREAM,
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
    d.arc([612, 512, 640, 524], 200, 340, fill=INK, width=3)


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
        d.line([(ex - 12, 738), (ex + 12, 738)], fill=INK, width=3)
        d.ellipse([ex - 4, 744, ex + 4, 752], fill=INK)
    d.line([(210, 782), (232, 782)], fill=INK, width=4)

    # Flashlight arm + beam sweeping right across the floor.
    d.line([(296, 812), (336, 806)], fill=INK, width=6)
    d.rectangle([336, 792, 392, 822], fill=(40, 52, 66), outline=INK,
                width=3)
    d.ellipse([388, 794, 400, 820], fill=(255, 240, 170), outline=INK,
              width=2)
    g = ImageDraw.Draw(glow)
    g.polygon([(398, 798), (398, 816), (640, 860), (640, 780)],
              fill=(255, 246, 200, 60))
    g.ellipse([392, 788, 420, 826], fill=(255, 248, 210, 120))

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
    d.line([(700, 862), (872, 862)], fill=(214, 178, 130), width=3)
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
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    draw_background(d, glow)
    draw_top_shelf(d)
    draw_meeting(d, glow)
    draw_bottom_shelf(d, glow)
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    img = img.convert("RGB")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "entry.png")
    img.save(path, format="PNG", optimize=True)
    print(f"wrote {path} ({img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    main()
