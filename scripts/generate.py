#!/usr/bin/env python3
"""Generate the 1024x1024 front-page image for news-image-20261128.

Deterministic: no timestamps, no randomness, no network.
Reads the Natural Earth 110m land GeoJSON (public domain) from data/.
Writes images/entry.png (PNG, 1024x1024, <= 1 MiB).

Run:  python3 scripts/generate.py
"""
import hashlib
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEOJSON = os.path.join(ROOT, "data", "ne_110m_land.geojson")
OUT = os.path.join(ROOT, "images", "entry.png")
CROP = "/tmp/news-map-crop.png"

W = H = 1024

# ---- palette ------------------------------------------------------------
PAPER = (246, 241, 229)
INK = (26, 26, 26)
RED = (179, 38, 30)
BLUE = (46, 95, 163)      # Netanyahu bloc, 53 seats
ORANGE = (217, 123, 41)   # Eisenkot bloc, 48 seats
GREEN = (61, 139, 79)     # Arab parties, 19 seats
LAND = (221, 213, 191)
LAND_LINE = (154, 143, 116)
RULE = (26, 26, 26)
FAINT = (120, 112, 92)
MUTED = (90, 84, 70)

# ---- fonts (system fonts only) ------------------------------------------
def _font(names, size):
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size)
    raise RuntimeError("no font found in %r" % (names,))

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
NOTO_SERIF_I = "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def serif(size, bold=False, italic=False):
    if bold:
        return _font([SERIF_B], size)
    if italic:
        return _font([SERIF_I, NOTO_SERIF_I, SERIF], size)
    return _font([SERIF], size)

def sans(size, bold=False):
    return _font([SANS_B if bold else SANS], size)

# ---- text helpers with overflow assertions -------------------------------
def tw(draw, text, font):
    return draw.textlength(text, font=font)

def assert_fits(draw, text, font, max_w, where):
    w = tw(draw, text, font)
    assert w <= max_w, "OVERFLOW %s: %r width %.1f > %.1f" % (where, text, w, max_w)

def draw_centred(draw, cx, y, text, font, fill=INK, max_w=None):
    if max_w is not None:
        assert_fits(draw, text, font, max_w, "centred@%d" % y)
    w = tw(draw, text, font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return y + font.size

def wrap(draw, text, font, max_w):
    """Greedy wrap; never leave a one-word last line (widow control)."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if tw(draw, trial, font) <= max_w:
            cur = trial
        else:
            assert cur, "single word too wide: %r" % word
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    # widow control: last line must not be a single word
    if len(lines) > 1 and len(lines[-1].split()) == 1:
        prev = lines[-2].split()
        lines[-2] = " ".join(prev[:-1])
        lines[-1] = prev[-1] + " " + lines[-1]
        assert lines[-2], "widow fix emptied a line"
    for ln in lines:
        assert_fits(draw, ln, font, max_w, "wrapped")
    return lines

def draw_block(draw, x, y, text, font, max_w, leading, fill=INK, max_lines=None):
    lines = wrap(draw, text, font, max_w)
    if max_lines is not None:
        assert len(lines) <= max_lines, (
            "too many lines (%d > %d): %r" % (len(lines), max_lines, text))
    for ln in lines:
        draw.text((x, y), ln, font=font, fill=fill)
        y += leading
    return y

def text_with_halo(draw, xy, text, font, fill=INK, halo=PAPER):
    x, y = xy
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        draw.text((x + dx, y + dy), text, font=font, fill=halo)
    draw.text((x, y), text, font=font, fill=fill)

# ---- map -----------------------------------------------------------------
MAP_X0, MAP_Y0, MAP_X1, MAP_Y1 = 512, 340, 992, 602
LON0, LON1 = -180.0, 180.0
LAT0, LAT1 = 84.0, -58.0  # top, bottom

def project(lon, lat):
    x = MAP_X0 + (lon - LON0) / (LON1 - LON0) * (MAP_X1 - MAP_X0)
    y = MAP_Y0 + (LAT0 - lat) / (LAT0 - LAT1) * (MAP_Y1 - MAP_Y0)
    return x, y

def load_land():
    with open(GEOJSON, encoding="utf-8") as fh:
        data = json.load(fh)
    polys = []
    for feat in data["features"]:
        geom = feat["geometry"]
        if geom["type"] == "Polygon":
            polys.append(geom["coordinates"])
        elif geom["type"] == "MultiPolygon":
            polys.extend(geom["coordinates"])
    return polys

def draw_map(img, draw):
    # draw land on its own layer clipped to the map frame, so Antarctica
    # (which extends past lat -58) cannot spill below the frame
    mw, mh = MAP_X1 - MAP_X0, MAP_Y1 - MAP_Y0
    layer = Image.new("RGB", (mw, mh), PAPER)
    ld = ImageDraw.Draw(layer)
    for poly in load_land():
        for ring in poly:
            pts = [(x - MAP_X0, y - MAP_Y0) for x, y in
                   (project(lon, lat) for lon, lat in ring)]
            ld.polygon(pts, fill=LAND, outline=LAND_LINE)
    img.paste(layer, (MAP_X0, MAP_Y0))
    # frame
    draw.rectangle([MAP_X0, MAP_Y0, MAP_X1, MAP_Y1], outline=RULE, width=1)

# (number, lon, lat, label, label dx, dy, anchor)
MARKERS = [
    (1, 34.9, 31.5, "ISRAEL", 16, 12, "l"),        # headline
    (2, 97.0, 19.6, "MOE BYE", 14, 10, "l"),       # Myanmar
    (3, 71.2, 34.9, "KUNAR", 16, -26, "l"),       # Afghanistan
    (4, 121.0, 23.6, "TAIWAN", 18, -6, "l"),
    (5, 19.8, 41.3, "ALBANIA", -26, -30, "r"),
    (6, -59.0, -51.7, "FALKLANDS", 0, -30, "c"),
    (7, 32.0, 49.5, "UKRAINE", 0, -28, "c"),
    (8, -118.4, 34.0, "LOS ANGELES", 0, 18, "c"),
    (9, -80.6, -5.2, "PIURA", -16, 12, "r"),
    (10, -3.7, 40.4, "MADRID", -16, 14, "r"),
]

def draw_markers(draw):
    num_font = sans(11, bold=True)
    lab_font = sans(11, bold=True)
    for num, lon, lat, label, dx, dy, anchor in MARKERS:
        cx, cy = project(lon, lat)
        r = 9
        # label first (under the dot), with a leader line
        lx, ly = cx + dx, cy + dy
        w = tw(draw, label, lab_font)
        if anchor == "r":
            lx -= w
        elif anchor == "c":
            lx -= w / 2
        # leader line from label edge to marker edge
        ex = lx + (w if anchor == "r" else (w / 2 if anchor == "c" else 0))
        ey = ly + 5
        draw.line([(ex, ey), (cx, cy)], fill=RED, width=1)
        text_with_halo(draw, (lx, ly), label, lab_font)
        # marker dot on top
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED,
                     outline=(255, 255, 255), width=1)
        s = str(num)
        sw = tw(draw, s, num_font)
        draw.text((cx - sw / 2, cy - 8), s, font=num_font, fill=(255, 255, 255))

# ---- seat chart -----------------------------------------------------------
def draw_seats(draw):
    cx, cy = 268, 598
    radii = [60, 85, 110, 135, 160]
    counts = [8, 16, 24, 32, 40]  # inner -> outer, sums to 120
    assert sum(counts) == 120
    order = [BLUE] * 53 + [ORANGE] * 48 + [GREEN] * 19
    assert len(order) == 120
    seat_no = 0
    ring61 = None
    # fill outer arc first, left to right
    for radius, count in zip(reversed(radii), reversed(counts)):
        for i in range(count):
            seat_no += 1
            ang = 180.0 - (i + 0.5) / count * 180.0
            import math
            rad = math.radians(ang)
            x = cx + radius * math.cos(rad)
            y = cy - radius * math.sin(rad)
            col = order[seat_no - 1]
            draw.ellipse([x - 6, y - 6, x + 6, y + 6], fill=col)
            if seat_no == 61:
                ring61 = (x, y)
    assert ring61 is not None
    draw.ellipse([ring61[0] - 9, ring61[1] - 9, ring61[0] + 9, ring61[1] + 9],
                 outline=RED, width=2)
    # baseline
    draw.line([(cx - 168, cy), (cx + 168, cy)], fill=RULE, width=1)
    return cy

# ---- page ------------------------------------------------------------------
def main():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    MX = 36                      # side margin
    CW = W - 2 * MX              # 952 content width

    # masthead
    y = 26
    y = draw_centred(draw, W // 2, y, "THE WORLD IN ONE PAGE",
                     serif(46, bold=True), max_w=CW) + 8
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=2)
    y += 8
    f_date = sans(14, bold=True)
    draw.text((MX, y), "SATURDAY, 28 NOVEMBER 2026", font=f_date, fill=INK)
    rt = "THE WORLD IN BRIEF"
    draw.text((W - MX - tw(draw, rt, f_date), y), rt, font=f_date, fill=INK)
    y += 26
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=1)
    y += 14

    # headline, two lines, 54px serif bold
    y = draw_centred(draw, W // 2, y, "NETANYAHU OFFERS RIVAL",
                     serif(54, bold=True), max_w=CW)
    y = draw_centred(draw, W // 2, y + 2, "FIRST TURN AS PREMIER",
                     serif(54, bold=True), max_w=CW) + 10
    deck = ("With no bloc near 61 of 120 seats, the prime minister proposes a rotation "
            "government \u2014 rival Eisenkot to lead first, Netanyahu as alternate. "
            "Talks open Sunday; deadline 6 December.")
    y = draw_block(draw, MX, y, deck, serif(16, italic=True), CW, 22,
                   fill=MUTED, max_lines=2) + 4
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=2)
    y += 10

    # section titles
    f_sec = sans(13, bold=True)
    draw.text((MX, y), "THE 120-SEAT KNESSET", font=f_sec, fill=INK)
    draw.text((MX, y + 17), "WHO HOLDS WHAT AFTER THE OCTOBER VOTE",
              font=sans(11), fill=MUTED)
    mt = "WHERE THE NEWS HAPPENED"
    draw.text((MAP_X0, y), mt, font=f_sec, fill=INK)
    draw.text((MAP_X0, y + 17), "RED NUMBERS MATCH THE STORIES BELOW",
              font=sans(11), fill=MUTED)
    y += 40

    # main visual: seats (left) + map (right)
    base_y = draw_seats(draw)
    draw_map(img, draw)
    draw_markers(draw)

    # seat legend under the chart
    ly = base_y + 14
    f_leg = sans(12, bold=True)
    items = [(BLUE, "Netanyahu bloc  53"), (ORANGE, "Eisenkot bloc  48"),
             (GREEN, "Arab parties  19")]
    lx = MX
    for col, label in items:
        draw.rectangle([lx, ly, lx + 12, ly + 12], fill=col)
        draw.text((lx + 17, ly - 1), label, font=f_leg, fill=INK)
        lx += 17 + tw(draw, label, f_leg) + 18
    draw.text((MX, ly + 22),
              "Red ring marks seat 61 \u2014 the majority line. No bloc reaches it.",
              font=sans(12), fill=RED)
    draw.text((MAP_X0, ly),
              "1 Israel  2 Myanmar  3 Afghanistan  4 Taiwan",
              font=sans(12), fill=MUTED)
    draw.text((MAP_X0, ly + 22),
              "5 Albania  6 Falklands  7 Ukraine  8 Los Angeles  9 Peru  10 Spain",
              font=sans(12), fill=MUTED)

    y = 660
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=2)
    y += 12

    # three sub-stories
    col_w = 300
    gap = 26
    cols = [
        ("21", "MYANMAR: AIRSTRIKE HITS A WEDDING",
         "At least 21 people were killed and more than 35 wounded when the military "
         "bombed a wedding venue in Moe Bye, in southern Shan State. The same day, "
         "Myawaddy in Kayin State was also bombed."),
        ("10", "AFGHANISTAN: BLAST KILLS 10 PUPILS",
         "Ten students were killed and 110 people wounded in an explosion beside a "
         "school in Asadabad, in Kunar province. Taliban officials blamed negligence "
         "at a nearby store of mining explosives."),
        ("9", "TAIWAN: DPP WINS 9 OF 22 RACES",
         "The DPP won 9 of the island's 22 counties and cities, up from 5 in 2022; "
         "the KMT held 12 and the TPP took 1. In Taipei, the KMT's Chiang Wan-an "
         "beat the DPP's Shen Pao-yang and kept the mayor's office."),
    ]
    x = MX
    for big, head, body in cols:
        if big == "9":
            draw.text((x, y), "9", font=sans(56, bold=True), fill=RED)
            draw.text((x + 34, y + 30), "of 22", font=sans(20, bold=True), fill=RED)
        else:
            draw.text((x, y), big, font=sans(56, bold=True), fill=RED)
        hy = y + 66
        hy = draw_block(draw, x, hy, head, sans(14, bold=True), col_w, 18,
                        max_lines=2) + 4
        end = draw_block(draw, x, hy, body, serif(13), col_w, 17, max_lines=7)
        assert end <= 872, "sub-story overflows: ends at %d" % end
        if x > MX:
            draw.line([(x - gap // 2, y), (x - gap // 2, 868)], fill=FAINT, width=1)
        x += col_w + gap

    # footer briefs
    y = 880
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=1)
    y += 8
    draw.text((MX, y), "ALSO TODAY", font=sans(13, bold=True), fill=RED)
    y += 20
    briefs = [
        (5, "ALBANIA", "Thousands march in Tirana demanding PM Rama resign; "
         "police use tear gas and water cannon."),
        (6, "FALKLANDS", "Sea tribunal rejects Argentina's bid to halt the "
         "Sea Lion oilfield, 18\u20133."),
        (7, "UKRAINE", "Russian drones kill 10 civilians; Ukraine strikes "
         "refineries and oil hubs inside Russia."),
        (8, "LOS ANGELES", "Magnitude 5.0 quake off Manhattan Beach; a flight "
         "aborts its landing at LAX."),
        (9, "PERU", "El Ni\u00f1o floods: Piura sees 143 mm of rain in 24 hours; "
         "400 people rescued."),
        (10, "SPAIN", "General election on Sunday; polls point to S\u00e1nchez "
         "losing power."),
    ]
    f_b = serif(12)
    f_bh = sans(12, bold=True)
    bw = 464
    for i, (num, place, text) in enumerate(briefs):
        bx = MX + (i % 2) * (bw + 24)
        by = y + (i // 2) * 28
        assert by + 28 <= 992, "brief row overflows"
        draw.ellipse([bx, by, bx + 17, by + 17], fill=RED)
        s = str(num)
        draw.text((bx + 8.5 - tw(draw, s, sans(10, bold=True)) / 2, by + 3),
                  s, font=sans(10, bold=True), fill=(255, 255, 255))
        tx = bx + 24
        draw.text((tx, by + 1), place, font=f_bh, fill=INK)
        rest = " \u2014 " + text
        # first line: place + rest wrapped to column width
        full = place + " \u2014 " + text
        lines = wrap(draw, full, f_b, bw - 24)
        assert len(lines) <= 2, "brief too long: %r" % full
        # redraw: bold place on first line, rest in regular
        draw.text((tx, by + 1), place, font=f_bh, fill=INK)
        first_rest = lines[0][len(place):]
        draw.text((tx + tw(draw, place, f_bh), by + 1), first_rest,
                  font=f_b, fill=INK)
        if len(lines) > 1:
            draw.text((tx, by + 16), lines[1], font=f_b, fill=INK)
    y = y + 3 * 28 + 4

    # sources
    draw.line([(MX, y), (W - MX, y)], fill=RULE, width=1)
    y += 6
    src = ("Sources: BBC \u00b7 The New York Times \u00b7 Deutsche Welle \u00b7 "
           "Al Jazeera \u00b7 Sky News \u00b7 CBC \u00b7 NPR \u00b7 USGS. "
           "Map: Natural Earth (public domain).")
    draw_block(draw, MX, y, src, sans(10), CW, 14, fill=MUTED, max_lines=1)
    assert y + 14 <= H - 8, "sources line overflows bottom margin"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    size = os.path.getsize(OUT)
    assert img.size == (1024, 1024)
    assert size <= 1024 * 1024, "PNG too big: %d bytes" % size
    sha = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    print("wrote %s  %d bytes  sha256=%s" % (OUT, size, sha))
    # debug crop: map region enlarged for visual inspection
    crop = img.crop((MAP_X0 - 10, 300, MAP_X1 + 10, 660)).resize((980, 720))
    crop.save(CROP)
    print("map crop -> %s" % CROP)

if __name__ == "__main__":
    main()
