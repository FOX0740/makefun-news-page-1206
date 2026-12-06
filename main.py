#!/usr/bin/env python3
"""Today's News in One Image -- Sunday 6 December 2026 (UTC).

Draws a single newspaper-style front page (1024x1024 PNG) summing up the
world news of Sunday 6 December 2026: one lead story plus five smaller
stories, every story naming its source and the date 6 December 2026.

Pure Python standard library at runtime. Text is drawn from a glyph atlas
(fontdata.py, DejaVu glyphs rendered at 64 px em) scaled with a box filter;
the PNG is encoded by hand with zlib. No network, no randomness, no clock:
two runs write byte-identical output.

Stories were verified against news reported on 6 December 2026
(The Straits Times, Agence France-Presse, Associated Press, The Manila Times).
"""

import base64
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontdata  # noqa: E402  (glyph atlas, generated from system DejaVu fonts)

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 232)
CARD = (255, 253, 247)
INK = (26, 26, 24)
RED = (140, 29, 24)
NAVY = (31, 58, 95)
TEAL = (16, 88, 84)
OCHRE = (166, 116, 34)
MAROON = (112, 32, 40)
SKY = (74, 130, 178)
GRAY = (112, 108, 98)
RULE = (198, 190, 172)
WHITE = (255, 255, 255)
CREAM = (240, 228, 200)

# ---------------------------------------------------------------- stories
# (kicker, headline, body, source, scene, accent)
STORIES = [
    ("UNITED STATES  |  LEAD STORY",
     "Fort Hood gunman executed by firing squad",
     "Former US Army Major Nidal Hasan was executed on Saturday at Fort "
     "Hood, Texas, for the 2009 shooting rampage that killed 13 people — "
     "the first US soldier put to death in 65 years.",
     "Source: The Straits Times  |  6 December 2026",
     "courthouse", RED),
    ("CHINA",
     "26 killed in expressway tunnel fire",
     "A blaze in an expressway tunnel in eastern China killed 26 people "
     "— reported as the world's deadliest road tunnel fire.",
     "Source: Agence France-Presse  |  6 December 2026",
     "tunnel", OCHRE),
    ("PAKISTAN",
     "Eight killed in attack on copper-gold mine",
     "Militants attacked Barrick's Reko Diq mine, killing an Australian, "
     "two South Africans and five Pakistanis.",
     "Source: The Straits Times  |  6 December 2026",
     "mine", NAVY),
    ("MIDDLE EAST",
     "Missile aimed at Riyadh shot down",
     "The Saudi-led coalition intercepted a missile bound for Riyadh "
     "after Houthi threats, and launched a response.",
     "Source: The Manila Times  |  6 December 2026",
     "missile", TEAL),
    ("UNITED STATES",
     "Trump defends foreign policy at Reagan Library",
     "President Donald Trump used a speech at the Reagan Library to "
     "defend his foreign policy after electoral setbacks.",
     "Source: Associated Press  |  6 December 2026",
     "podium", MAROON),
    ("THE GULF",
     "F-16 goes down over Strait of Hormuz",
     "An F-16 fighter jet went down over the Strait of Hormuz; the pilot "
     "was rescued with the help of a drone boat.",
     "Source: The Manila Times  |  6 December 2026",
     "jet", SKY),
]

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.rect(0, 0, w, h, bg)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        row = bytes((r, g, b)) * (x1 - x0)
        for yy in range(y0, y1):
            o = (yy * self.w + x0) * 3
            self.px[o:o + len(row)] = row

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def disc(self, cx, cy, r, c):
        self.circle(cx, cy, r, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for k in range(t):
            rr = r - k
            for dy in range(-rr, rr + 1):
                dx = int((rr * rr - dy * dy) ** 0.5)
                self.rect(cx - dx, cy + dy, 1, 1, c)
                self.rect(cx + dx, cy + dy, 1, 1, c)

    def border(self, x, y, w, h, c, t=2):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)


# ---------------------------------------------------------------- fonts
_ATLAS = None


def _atlas():
    global _ATLAS
    if _ATLAS is None:
        raw = zlib.decompress(base64.b85decode(fontdata.ATLAS_B85))
        _ATLAS = json.loads(raw.decode("utf-8"))
    return _ATLAS


class Font:
    def __init__(self, name):
        a = _atlas()[name]
        self.name = name
        self.asc, self.desc = a["asc"], a["desc"]
        self.glyphs = a["glyphs"]
        self._scaled = {}

    def width(self, text, size):
        f = size / 64.0
        return sum(self.glyphs.get(ch, {"a": 30})["a"] * f
                   for ch in text)

    def _glyph(self, ch, size):
        key = (ch, size)
        hit = self._scaled.get(key)
        if hit is not None:
            return hit
        g = self.glyphs.get(ch)
        if g is None or g["w"] == 0:
            out = (0, 0, b"", 0, 0)
            self._scaled[key] = out
            return out
        f = size / 64.0
        sw, sh = g["w"], g["h"]
        dw = max(1, int(round(sw * f)))
        dh = max(1, int(round(sh * f)))
        src = zlib.decompress(base64.b85decode(g["d"]))
        # box-filter downscale (nearest neighbour when scaling up)
        out = bytearray(dw * dh)
        if f >= 1.0:
            for dy in range(dh):
                sy = min(sh - 1, int(dy / f))
                for dx in range(dw):
                    sx = min(sw - 1, int(dx / f))
                    out[dy * dw + dx] = src[sy * sw + sx]
        else:
            for dy in range(dh):
                y0 = int(dy / f)
                y1 = max(y0 + 1, int((dy + 1) / f))
                for dx in range(dw):
                    x0 = int(dx / f)
                    x1 = max(x0 + 1, int((dx + 1) / f))
                    tot = 0
                    for sy in range(y0, min(sh, y1)):
                        base = sy * sw
                        for sx in range(x0, min(sw, x1)):
                            tot += src[base + sx]
                    out[dy * dw + dx] = tot // ((min(sh, y1) - y0) *
                                               (min(sw, x1) - x0))
        res = (dw, dh, bytes(out), int(round(g["l"] * f)),
               int(round(g["t"] * f)))
        self._scaled[key] = res
        return res

    def draw(self, cv, x, baseline, text, size, color):
        cx = x
        f = size / 64.0
        r, g, b = color
        for ch in text:
            gl = self.glyphs.get(ch)
            if gl is None:
                cx += int(30 * f)
                continue
            dw, dh, data, loff, toff = self._glyph(ch, size)
            if dw and dh:
                gx, gy = int(cx) + loff, int(baseline) + toff
                for dy in range(dh):
                    yy = gy + dy
                    if yy < 0 or yy >= cv.h:
                        continue
                    row = dy * dw
                    for dx in range(dw):
                        a = data[row + dx]
                        if a == 0:
                            continue
                        xx = gx + dx
                        if xx < 0 or xx >= cv.w:
                            continue
                        o = (yy * cv.w + xx) * 3
                        if a == 255:
                            cv.px[o], cv.px[o + 1], cv.px[o + 2] = r, g, b
                        else:
                            cv.px[o] = (cv.px[o] * (255 - a) + r * a) // 255
                            cv.px[o + 1] = (cv.px[o + 1] * (255 - a) + g * a) // 255
                            cv.px[o + 2] = (cv.px[o + 2] * (255 - a) + b * a) // 255
            cx += gl["a"] * f
        return cx

    def wrap(self, text, size, max_w):
        lines, cur = [], ""
        for word in text.split(" "):
            trial = (cur + " " + word).strip()
            if self.width(trial, size) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


SERIF_B = Font("serif_b")
SANS = Font("sans")
SANS_B = Font("sans_b")


def text(cv, x, baseline, s, font, size, color):
    return font.draw(cv, x, baseline, s, size, color)


def para(cv, x, y, s, font, size, color, max_w, leading):
    """Draw a wrapped paragraph; y is the first baseline. Returns next y."""
    for line in font.wrap(s, size, max_w):
        font.draw(cv, x, y, line, size, color)
        y += leading
    return y


def centered(cv, cx, baseline, s, font, size, color):
    w = font.width(s, size)
    return font.draw(cv, int(cx - w / 2), baseline, s, size, color)


# ---------------------------------------------------------------- scenes
def scene(cv, x, y, w, h, kind):
    """Small flat illustration inside a card's picture strip."""
    if kind == "courthouse":
        cv.rect(x, y, w, h, NAVY)
        # sky glow + flag
        cv.rect(x + w - 52, y + 12, 3, 46, CREAM)
        cv.rect(x + w - 49, y + 12, 30, 9, RED)
        cv.rect(x + w - 49, y + 21, 30, 9, WHITE)
        cv.rect(x + w - 49, y + 12, 12, 9, (40, 70, 130))
        # pediment
        cv.poly([(x + 20, y + h - 78), (x + w // 2, y + h - 118),
                 (x + w - 20, y + h - 78)], CREAM)
        cv.circle(x + w // 2, y + h - 92, 7, NAVY)
        # columns
        for i in range(4):
            cx0 = x + 34 + i * ((w - 68) // 3)
            cv.rect(cx0, y + h - 76, 16, 62, CREAM)
            cv.rect(cx0 - 3, y + h - 80, 22, 5, CREAM)
            cv.rect(cx0 - 3, y + h - 15, 22, 5, CREAM)
        cv.rect(x + 14, y + h - 12, w - 28, 5, CREAM)
        cv.rect(x + 8, y + h - 6, w - 16, 5, (210, 198, 170))
    elif kind == "tunnel":
        cv.rect(x, y, w, h, (44, 44, 48))
        # tunnel mouth
        cv.rect(x + w // 2 - 52, y + 26, 104, 74, (10, 10, 12))
        cv.circle(x + w // 2, y + 30, 52, (10, 10, 12))
        # flames
        for (fx, fy, fs, fc) in [(0, 0, 26, (240, 120, 20)),
                                 (-16, 8, 18, (250, 190, 40)),
                                 (16, 10, 16, (250, 190, 40))]:
            cx0, cy0 = x + w // 2 + fx, y + 78 + fy
            cv.poly([(cx0, cy0 - fs), (cx0 + fs // 2, cy0 + 4),
                     (cx0 + fs // 4, cy0 + fs // 2),
                     (cx0 - fs // 4, cy0 + fs // 2),
                     (cx0 - fs // 2, cy0 + 4)], fc)
        # road
        cv.rect(x, y + h - 18, w, 18, (70, 70, 74))
        for i in range(6):
            cv.rect(x + 12 + i * (w // 6), y + h - 10, 22, 4, (240, 230, 200))
    elif kind == "mine":
        cv.rect(x, y, w, h, (214, 186, 130))
        cv.poly([(x, y + h), (x + w // 3, y + 8), (x + 2 * w // 3, y + h)],
                (150, 108, 62))
        cv.poly([(x + w // 2, y + h), (x + 5 * w // 6, y + 22),
                 (x + w, y + h)], (120, 84, 48))
        # shaft entrance
        cv.rect(x + w // 2 - 26, y + h - 52, 52, 52, (24, 20, 16))
        cv.circle(x + w // 2, y + h - 52, 26, (24, 20, 16))
        cv.rect(x + w // 2 - 34, y + h - 56, 68, 6, (90, 62, 34))
        # warning triangle
        tx, ty = x + w - 52, y + 14
        cv.poly([(tx, ty), (tx + 34, ty), (tx + 17, ty + 30)], (250, 200, 30))
        cv.rect(tx + 15, ty + 8, 4, 12, INK)
        cv.rect(tx + 15, ty + 22, 4, 4, INK)
    elif kind == "missile":
        cv.rect(x, y, w, h, TEAL)
        for i in range(14):
            cv.circle(x + 20 + i * 22, y + 16 + (i % 3) * 5, 2, (200, 220, 215))
        # skyline
        base = y + h
        for (bx, bw, bh) in [(0, 34, 34), (40, 26, 52), (72, 30, 40),
                             (108, 24, 62), (138, 30, 44), (174, 26, 56),
                             (206, 30, 38), (242, 34, 48)]:
            cv.rect(x + bx, base - bh, bw, bh, (10, 40, 38))
        # shield arc + interceptor trail
        cv.poly([(x + 30, y + 46), (x + 60, y + 18), (x + 90, y + 10),
                 (x + 120, y + 18), (x + 150, y + 46)], (250, 210, 90))
        cv.rect(x + 150, y + 12, 4, 34, (250, 210, 90))
        cv.poly([(x + 148, y + 8), (x + 156, y + 8), (x + 152, y - 2)],
                (250, 210, 90))
    elif kind == "podium":
        cv.rect(x, y, w, h, MAROON)
        cv.rect(x + 16, y + 14, 3, 40, CREAM)
        cv.rect(x + 19, y + 14, 26, 8, RED)
        cv.rect(x + 19, y + 22, 26, 8, WHITE)
        cv.rect(x + 19, y + 14, 11, 8, (40, 70, 130))
        cv.rect(x + w - 46, y + 14, 3, 40, CREAM)
        cv.rect(x + w - 43, y + 14, 26, 16, NAVY)
        # columns + podium
        for i in range(3):
            cx0 = x + 60 + i * 62
            cv.rect(cx0, y + 22, 12, 46, (226, 208, 176))
        cv.poly([(x + w // 2 - 46, y + h - 34), (x + w // 2 + 46, y + h - 34),
                 (x + w // 2 + 38, y + h - 4), (x + w // 2 - 38, y + h - 4)],
                (60, 22, 28))
        cv.circle(x + w // 2, y + h - 44, 12, (226, 208, 176))
        cv.rect(x + w // 2 - 2, y + h - 56, 4, 14, (226, 208, 176))
    elif kind == "jet":
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 34, w, 34, (24, 84, 130))
        for i in range(5):
            cv.circle(x + 18 + i * 56, y + h - 30, 10, (44, 110, 160))
        # jet silhouette
        cv.poly([(x + w - 30, y + 34), (x + w - 96, y + 44),
                 (x + w - 96, y + 52), (x + w - 30, y + 48)], (30, 34, 40))
        cv.poly([(x + w - 78, y + 44), (x + w - 118, y + 22),
                 (x + w - 96, y + 46)], (30, 34, 40))
        cv.poly([(x + w - 78, y + 50), (x + w - 118, y + 74),
                 (x + w - 96, y + 50)], (30, 34, 40))
        cv.poly([(x + w - 96, y + 42), (x + w - 128, y + 34),
                 (x + w - 128, y + 54), (x + w - 96, y + 52)], (30, 34, 40))
        # parachute
        px, py = x + 52, y + 30
        cv.poly([(px - 26, py + 10), (px, py - 16), (px + 26, py + 10)],
                (240, 120, 30))
        cv.rect(px - 26, py + 10, 52, 3, (240, 120, 30))
        cv.poly([(px - 24, py + 12), (px, py + 34), (px - 2, py + 12)],
                (90, 60, 40))
        cv.poly([(px + 24, py + 12), (px, py + 34), (px + 2, py + 12)],
                (90, 60, 40))
        cv.circle(px, py + 38, 5, (40, 40, 44))


# ---------------------------------------------------------------- page
def draw_page():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.hline(0, 0, W, RED, 6)
    centered(cv, W // 2, 78, "THE WORLD TODAY", SERIF_B, 62, INK)
    cv.hline(24, 96, W - 48, INK, 2)
    cv.hline(24, 101, W - 48, INK, 1)
    text(cv, 24, 126, "WORLD NEWS", SANS_B, 14, RED)
    centered(cv, W // 2, 126, "SUNDAY, 6 DECEMBER 2026", SANS_B, 16, INK)
    w = SANS.width("ONE PAGE  |  SIX STORIES", 14)
    text(cv, W - 24 - w, 126, "ONE PAGE  |  SIX STORIES", SANS, 14, GRAY)

    # ---- lead story card
    lx, ly, lw, lh = 24, 142, W - 48, 306
    cv.rect(lx, ly, lw, lh, CARD)
    cv.border(lx, ly, lw, lh, INK, 2)
    k, headline, body, source, kind, accent = STORIES[0]
    text(cv, lx + 24, ly + 32, k, SANS_B, 14, accent)
    # illustration on the right; text column gets the rest
    ix, iy, iw, ih = lx + lw - 320, ly + 20, 296, lh - 40
    text_w = lw - 320 - 48  # card width minus illustration minus margins
    y = ly + 76
    for line in SERIF_B.wrap(headline, 40, text_w):
        SERIF_B.draw(cv, lx + 24, y, line, 40, INK)
        y += 48
    y = para(cv, lx + 24, y + 24, body, SANS, 16, INK, text_w, 22)
    assert y <= ly + lh - 30, "lead body overflows card"
    text(cv, lx + 24, ly + lh - 20, source, SANS, 13, GRAY)
    scene(cv, ix, iy, iw, ih, kind)
    cv.border(ix, iy, iw, ih, INK, 2)
    text(cv, ix + 10, iy + 20, "Fort Hood, Texas", SANS_B, 12, WHITE)

    # ---- five smaller cards: row of 3, then row of 2.
    # Each card lays its text out from measured line counts, so no text
    # ever runs past the card or over its source line.
    rows = [(458, 3, 312, 270, 76, 12, 15), (742, 2, 476, 244, 76, 13, 16)]
    idx = 1
    for (ry, n, cw, ch, sh, bsize, blead) in rows:
        gap = 16
        total = n * cw + (n - 1) * gap
        x0 = (W - total) // 2
        for i in range(n):
            cx = x0 + i * (cw + gap)
            k, headline, body, source, kind, accent = STORIES[idx]
            idx += 1
            cv.rect(cx, ry, cw, ch, CARD)
            cv.border(cx, ry, cw, ch, INK, 2)
            scene(cv, cx + 2, ry + 2, cw - 4, sh, kind)
            text(cv, cx + 16, ry + sh + 24, k, SANS_B, 13, accent)
            y = ry + sh + 50
            for line in SERIF_B.wrap(headline, 20, cw - 32):
                SERIF_B.draw(cv, cx + 16, y, line, 20, INK)
                y += 25
            y = para(cv, cx + 16, y + 2, body, SANS, bsize, INK, cw - 32,
                     blead)
            assert y <= ry + ch - 22, "card body overflows: %s" % k
            text(cv, cx + 16, ry + ch - 14, source, SANS, 11, GRAY)

    # ---- footer
    centered(cv, W // 2, 1012,
             "All six stories were reported on 6 December 2026  |  Sources: "
             "The Straits Times  •  AFP  •  Associated Press  •  The Manila Times",
             SANS, 12, GRAY)
    return cv


# ---------------------------------------------------------------- png
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = draw_page()
    size = write_png(cv, path)
    # Self-check the file the gate will see: PNG signature, IHDR
    # dimensions, whole-file size cap. Fail loudly instead of shipping
    # an image the gate would refuse.
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (W, H), "bad dimensions %dx%d" % (w, h)
    assert len(data) == size and size <= 1048576, \
        "entry.png exceeds 1 MiB: %d bytes" % size
    print("wrote %s (%dx%d, %d bytes) -- gate checks pass" % (path, W, H, size))


if __name__ == "__main__":
    main()
