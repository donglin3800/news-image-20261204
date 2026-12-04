#!/usr/bin/env python3
"""Draw Friday 4 December 2026's world news as one magazine digest page.

A single self-contained program (Python 3.13, standard library only) that
paints a 1024x1024 poster and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png).

Five stories, each carried in the 4 December news cycle (AP, Reuters, the
United Nations and the day's briefings), and none of them from the previous
day's entry:
  1. The UN appeals for $2.8bn as famine looms in the Horn of Africa.
  2. Trump calls the Nobel Peace Prize "politically controlled" after
     Norway's Labour Party ousts the prize committee's chair.
  3. Nepal's August flood death toll jumps to 5,366.
  4. Gukesh draws game seven of the World Chess Championship in Geneva.
  5. A magnitude 5.4 earthquake shakes central Turkiye, near Corum.
In brief: the UAE quits the Sudan mediation Quad, a US general says 500
troops could deploy to Gaza within 60 days, and a Houthi strike kills four
Syrian officers in Saudi Arabia.

The picture is drawn at run time by this file alone: a small raster with a
scanline polygon filler, a hand-set 5x7 bitmap font stored as bit rows, flat
pictograms for each story, and a hand-rolled PNG encoder. No network, no
clock, no randomness, no files read: two runs write the same bytes.

Usage:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import binascii
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

NAVY = (16, 35, 63)
NAVY2 = (24, 52, 88)
PAPER = (247, 243, 233)
CARD = (255, 253, 247)
INK = (24, 24, 22)
RED = (178, 34, 28)
GOLD = (198, 138, 28)
TEAL = (18, 110, 108)
BLUE = (32, 84, 134)
GREEN = (52, 110, 58)
GREY = (118, 112, 100)
LIGHT = (233, 226, 208)
WHITE = (255, 255, 255)


# ------------------------------------------------------------------ font
# A hand-set 5x7 bitmap font. Each glyph is seven rows; each row is five
# bits, most significant bit on the left. Only capitals are drawn: every
# string in the poster is written in upper case.

GLYPHS = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "+": (0x00, 0x04, 0x04, 0x0E, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00),
}

CHAR_W = 5
CHAR_H = 7


def text_width(text, scale):
    """Width in pixels of a string at the given scale."""
    return len(text) * (CHAR_W + 1) * scale - scale


def wrap_text(text, max_width, scale):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    unit = (CHAR_W + 1) * scale
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if len(trial) * unit - scale <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ----------------------------------------------------------------- raster

class Raster:
    """A plain RGB raster with filled shapes and a scanline polygon fill."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def set_px(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(colour)

    def box(self, x, y, w, h, colour):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + w), min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def frame(self, x, y, w, h, colour, thickness=2):
        self.box(x, y, w, thickness, colour)
        self.box(x, y + h - thickness, w, thickness, colour)
        self.box(x, y, thickness, h, colour)
        self.box(x + w - thickness, y, thickness, h, colour)

    def hline(self, x, y, w, colour, thickness=1):
        self.box(x, y, w, thickness, colour)

    def vline(self, x, y, h, colour, thickness=1):
        self.box(x, y, thickness, h, colour)

    def segment(self, x0, y0, x1, y1, colour, thickness=1):
        """A straight line drawn with Bresenham's algorithm."""
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.box(x0 - thickness // 2, y0 - thickness // 2,
                     thickness, thickness, colour)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def poly(self, points, colour):
        """Fill a polygon by scanning each row between its edges."""
        top = min(y for _, y in points)
        bottom = max(y for _, y in points)
        edges = list(zip(points, points[1:] + points[:1]))
        for yy in range(top, bottom + 1):
            xs = []
            for (ax, ay), (bx, by) in edges:
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                xs.sort()
                self.box(int(xs[0]), yy, int(xs[-1]) - int(xs[0]) + 1, 1, colour)

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            if abs(dy) > r:
                continue
            dx = int((r * r - dy * dy) ** 0.5)
            self.box(cx - dx, yy, 2 * dx + 1, 1, colour)

    def ring(self, cx, cy, r, colour, thickness=3):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if abs(d - r) <= thickness / 2.0:
                    self.set_px(xx, yy, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((yy - cy) / ry) ** 2
            if t <= 0:
                continue
            dx = int(rx * (t ** 0.5))
            self.box(cx - dx, yy, 2 * dx + 1, 1, colour)

    def ellipse_ring(self, cx, cy, rx, ry, colour, thickness=2):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                v = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
                if 0.82 <= v <= 1.0:
                    self.set_px(xx, yy, colour)

    def glyph(self, x, y, ch, scale, colour):
        rows = GLYPHS.get(ch.upper(), GLYPHS["?"])
        for r, bits in enumerate(rows):
            for c in range(CHAR_W):
                if bits & (1 << (CHAR_W - 1 - c)):
                    self.box(x + c * scale, y + r * scale,
                             scale, scale, colour)

    def text(self, x, y, string, scale, colour):
        for ch in string:
            self.glyph(x, y, ch, scale, colour)
            x += (CHAR_W + 1) * scale

    def text_centred(self, cx, y, string, scale, colour):
        self.text(cx - text_width(string, scale) // 2, y, string, scale, colour)

    def paragraph(self, x, y, string, max_width, scale, colour, leading=None):
        """Draw a wrapped paragraph; returns the y just below the last line."""
        step = leading if leading is not None else CHAR_H * scale + 6
        for line in wrap_text(string, max_width, scale):
            self.text(x, y, line, scale, colour)
            y += step
        return y


# -------------------------------------------------------------- PNG output

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, raster):
    """Encode a WIDTH x HEIGHT RGB raster as a PNG file."""
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter: none
        raw += raster.pixels[y * WIDTH * 3:(y + 1) * WIDTH * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ------------------------------------------------------------- pictograms

def draw_globe(r, cx, cy, radius):
    """A blue globe with meridians and a gold landmass dot."""
    r.disc(cx, cy, radius, BLUE)
    r.ring(cx, cy, radius, INK, 3)
    r.ellipse_ring(cx, cy, radius // 3, radius, LIGHT, 2)
    r.ellipse_ring(cx, cy, radius, radius // 3, LIGHT, 2)
    r.hline(cx - radius, cy, 2 * radius, LIGHT, 2)
    r.disc(cx + radius // 4, cy + radius // 5, radius // 5, GOLD)
    r.disc(cx - radius // 5, cy - radius // 4, radius // 7, GOLD)


def draw_medal(r, cx, cy, size):
    """A prize medal on a ribbon; size is the box the medal fits in."""
    radius = size // 2
    r.poly([(cx - 26, cy - radius - 20), (cx - 4, cy - radius - 20),
            (cx - 14, cy - radius + 6)], RED)
    r.poly([(cx + 4, cy - radius - 20), (cx + 26, cy - radius - 20),
            (cx + 14, cy - radius + 6)], NAVY2)
    r.ring(cx, cy, radius, GOLD, 6)
    r.disc(cx, cy, radius - 8, GOLD)
    r.disc(cx, cy, radius - 20, PAPER)
    r.poly([(cx, cy - 14), (cx + 5, cy - 2), (cx + 15, cy - 2),
            (cx + 7, cy + 5), (cx + 10, cy + 15), (cx, cy + 9),
            (cx - 10, cy + 15), (cx - 7, cy + 5), (cx - 15, cy - 2),
            (cx - 5, cy - 2)], GOLD)


def draw_flood(r, cx, cy, size):
    """Two rooftops above rising flood waves; size is the box width."""
    size = size // 2
    r.poly([(cx - size, cy - 6), (cx - size // 2, cy - size + 8),
            (cx, cy - 6)], RED)
    r.box(cx - size + 8, cy - 6, size - 16, size // 2, INK)
    r.poly([(cx + 4, cy + 2), (cx + size // 2 + 4, cy - size + 16),
            (cx + size, cy + 2)], GREY)
    r.box(cx + 12, cy + 2, size - 24, size // 2, INK)
    for k, yy in enumerate((cy + size // 2 + 2, cy + size // 2 + 14,
                            cy + size // 2 + 26)):
        pts = []
        step = 12
        for i in range(9):
            xx = cx - size + i * step
            pts.append((xx, yy + (6 if i % 2 else -6)))
        for a, b in zip(pts, pts[1:]):
            r.segment(a[0], a[1], b[0], b[1], BLUE, 4)


def draw_chess(r, cx, cy, size):
    """A 4x4 board with two standing pieces."""
    cell = size // 4
    x0, y0 = cx - size // 2, cy - size // 2
    for row in range(4):
        for col in range(4):
            colour = INK if (row + col) % 2 == 0 else PAPER
            r.box(x0 + col * cell, y0 + row * cell, cell, cell, colour)
    r.frame(x0, y0, size, size, INK, 3)
    r.disc(x0 + cell // 2, y0 + cell // 2, cell // 3, RED)
    r.ring(x0 + 3 * cell + cell // 2, y0 + 3 * cell + cell // 2,
           cell // 3, GOLD, 4)
    r.disc(x0 + 3 * cell + cell // 2, y0 + 3 * cell + cell // 2,
           cell // 6, GOLD)


def draw_quake(r, cx, cy, size):
    """A seismograph trace jumping across its frame."""
    x0, y0 = cx - size // 2, cy - size // 3
    r.frame(x0, y0, size, 2 * size // 3, INK, 3)
    pts = [(x0 + 6, y0 + size // 3), (x0 + 26, y0 + size // 3),
           (x0 + 34, y0 + 8), (x0 + 44, y0 + 2 * size // 3 - 8),
           (x0 + 54, y0 + size // 3), (x0 + 66, y0 + 14),
           (x0 + 76, y0 + 2 * size // 3 - 12), (x0 + 86, y0 + size // 3),
           (x0 + size - 6, y0 + size // 3)]
    for a, b in zip(pts, pts[1:]):
        r.segment(a[0], a[1], b[0], b[1], RED, 4)


# ---------------------------------------------------------------- layout

def draw_card(r, x, y, w, h, accent, tag, headline, deck, source, pictogram):
    r.box(x, y, w, h, CARD)
    r.frame(x, y, w, h, GREY, 2)
    r.box(x, y, w, 6, accent)
    r.text(x + 20, y + 22, tag, 1, accent)
    pictogram(r, x + w - 64, y + 72, 92)
    lines = wrap_text(headline, 300, 2)
    yy = y + 48
    for line in lines:
        r.text(x + 20, yy, line, 2, INK)
        yy += 20
    r.paragraph(x + 20, y + 132, deck, w - 40, 2, INK, leading=20)
    r.text(x + 20, y + h - 24, source, 1, GREY)


def build_poster():
    r = Raster(WIDTH, HEIGHT, PAPER)

    # Masthead.
    r.box(0, 0, WIDTH, 132, NAVY)
    r.text_centred(WIDTH // 2, 26, "THE WORLD IN ONE DAY", 4, WHITE)
    r.text_centred(WIDTH // 2, 86, "FRIDAY - 4 DECEMBER 2026", 2, GOLD)
    r.hline(28, 122, WIDTH - 56, GOLD, 2)

    # Hero story: the UN famine appeal.
    hx, hy, hw, hh = 28, 150, 968, 272
    r.box(hx, hy, hw, hh, CARD)
    r.frame(hx, hy, hw, hh, GREY, 2)
    r.box(hx, hy, 10, hh, RED)
    r.text(hx + 30, hy + 22, "UNITED NATIONS - AFRICA", 1, RED)
    r.text(hx + 30, hy + 48, "UN SEEKS $2.8BN", 3, INK)
    r.text(hx + 30, hy + 78, "AS FAMINE LOOMS", 3, INK)
    r.text(hx + 30, hy + 108, "IN HORN OF AFRICA", 3, INK)
    r.paragraph(hx + 30, hy + 152,
                "GUTERRES WARNS MILLIONS FACE HUNGER IN SUDAN, SOUTH "
                "SUDAN AND SOMALIA AS EL NINO WORSENS DROUGHT AND FLOODS.",
                560, 2, INK, leading=20)
    r.text(hx + 30, hy + hh - 26, "AP - UNITED NATIONS", 1, GREY)
    draw_globe(r, 848, 286, 88)

    # Four more stories in a two-by-two grid.
    draw_card(r, 28, 440, 472, 216, GOLD,
              "NORWAY - NOBEL",
              "TRUMP: NOBEL PRIZE IS 'POLITICALLY CONTROLLED'",
              "LABOUR OUSTS PRIZE CHAIR FRYDNES DAYS BEFORE THE DEC 10 "
              "CEREMONY.",
              "REUTERS", draw_medal)
    draw_card(r, 524, 440, 472, 216, TEAL,
              "NEPAL - DISASTER",
              "NEPAL FLOOD TOLL JUMPS TO 5,366",
              "3,915 MISSING FROM THE AUGUST FLOODS ARE DECLARED DEAD, "
              "DISASTER CHIEFS SAY.",
              "DISASTER AUTHORITY", draw_flood)
    draw_card(r, 28, 672, 472, 216, BLUE,
              "SPORT - CHESS",
              "GUKESH DRAWS GAME 7 IN GENEVA",
              "DEFENDING CHAMPION HOLDS SINDAROV AT THE WORLD CHESS "
              "CHAMPIONSHIP.",
              "WORLD CHESS", draw_chess)
    draw_card(r, 524, 672, 472, 216, RED,
              "TURKIYE - QUAKE",
              "M5.4 QUAKE SHAKES CENTRAL TURKIYE",
              "TREMOR NEAR CORUM FELT ACROSS THE REGION. NO CASUALTIES "
              "REPORTED.",
              "USGS", draw_quake)

    # In-brief ticker.
    r.box(0, 906, WIDTH, 70, NAVY)
    r.text(28, 916, "IN BRIEF: UAE QUITS SUDAN QUAD - US GENERAL: 500 "
           "TROOPS FOR GAZA IN 60 DAYS", 2, WHITE)
    r.text(28, 944, "HOUTHI STRIKE KILLS 4 SYRIAN OFFICERS IN SAUDI "
           "ARABIA", 2, GOLD)

    # Footer.
    r.text_centred(WIDTH // 2, 990,
                   "SOURCES: AP - REUTERS - UNITED NATIONS - 4 DECEMBER "
                   "2026 BRIEFINGS", 1, GREY)
    return r


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), build_poster())


if __name__ == "__main__":
    main()
