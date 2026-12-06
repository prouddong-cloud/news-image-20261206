#!/usr/bin/env python3
"""Deterministic news-image entry for make.fun news-image-20261206 (dry run).

Renders a full illustrated newspaper front page in the winning Dec 3 style:
masthead, numbers strip, 3 hero stories with large drawn scenes, 10 more
stories each with a small drawn scene, world map with numbered pins, an
"also on" section of one-line briefs, per-story source + status tag, and an
excluded-not-today footer. PIL only, no network, no time, no randomness.
Stories come from stories.json next to this file so Dec 6 stories can be
swapped in tomorrow. Output: 1024x1024 PNG, at most 1 MiB.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
BASE = Path(__file__).resolve().parent

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

NAVY = (16, 32, 63)
RED = (178, 34, 34)
GOLD = (212, 160, 60)
PAPER = (248, 247, 242)
INK = (20, 20, 20)
GREY = (90, 90, 90)
LINE = (180, 175, 165)
GREEN = (34, 120, 60)
BLUE = (30, 80, 160)
AMBER = (176, 120, 20)

STATUS_FILL = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": AMBER,
               "CLAIM": (120, 120, 120)}


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(d, text, fnt, max_w):
    """Greedy word wrap by pixel width. Returns list of lines."""
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, lines, x, y, fnt, fill, lh, max_lines=None):
    """Draw wrapped lines; warn (stderr) if they exceed max_lines."""
    if max_lines is not None and len(lines) > max_lines:
        print("WARN overflow: %r needs %d lines, max %d"
              % (" ".join(lines)[:40], len(lines), max_lines), file=sys.stderr)
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        d.text((x, y + i * lh), ln, font=fnt, fill=fill)
    return y + len(lines) * lh


def status_chip(d, x, y, status):
    """Small filled status tag; returns width used."""
    fnt = font(SANS_B, 9)
    tw = d.textlength(status, font=fnt)
    w = int(tw) + 10
    h = 14
    d.rounded_rectangle([x, y, x + w, y + h], radius=3,
                        fill=STATUS_FILL.get(status, GREY))
    d.text((x + 5, y + 2), status, font=fnt, fill=(255, 255, 255))
    return w


# ---------------------------------------------------------------- scenes
def _sky(d, x, y, w, h, color):
    d.rectangle([x, y, x + w, y + h], fill=color)


def scene_chart(d, x, y, w, h):
    _sky(d, x, y, w, h, (223, 232, 238))
    base = y + h - 12
    bw = w / 9.0
    heights = [0.82, 0.72, 0.78, 0.58, 0.62, 0.44, 0.30, 0.16]
    for i, f in enumerate(heights):
        bx = x + 8 + i * bw
        bh = f * (h - 30)
        col = (91, 122, 153) if i < 5 else RED
        d.rectangle([bx, base - bh, bx + bw - 4, base], fill=col)
    d.line([(x + 8, y + 14), (x + w - 8, base - 6)], fill=RED, width=2)
    ax, ay = x + w - 30, y + h - 34
    d.polygon([(ax, ay), (ax + 22, ay), (ax + 11, ay + 16)], fill=RED)


def scene_protest(d, x, y, w, h):
    _sky(d, x, y, w, h, (232, 224, 205))
    d.rectangle([x, y + h - 22, x + w, y + h], fill=(138, 122, 90))
    for cx, cy, r in [(x + w - 26, y + 16, 9), (x + w - 44, y + 10, 7),
                      (x + w - 12, y + 26, 6)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(190, 185, 175))
    for i, fx in enumerate([0.14, 0.48, 0.80]):
        px = x + int(w * fx)
        d.line([(px, y + 12), (px, y + h - 30)], fill=(70, 60, 40), width=2)
        d.rectangle([px, y + 12, px + 26, y + 26], fill=(245, 208, 32))
    for row, (ry, r, n) in enumerate([(0.52, 7, 7), (0.72, 9, 6)]):
        cy = y + int(h * ry)
        for i in range(n):
            cx = x + 8 + i * (w - 16) // max(n - 1, 1)
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      fill=(196, 148, 110) if i % 2 else (150, 105, 75))
            d.rounded_rectangle([cx - r - 2, cy + r - 2, cx + r + 2,
                                 max(y + h - 8, cy + r + 2)], radius=4,
                                fill=(90, 90, 110) if i % 2 else (60, 70, 90))


def scene_mine(d, x, y, w, h):
    _sky(d, x, y, w, h, (229, 211, 168))
    d.polygon([(x, y + h), (x + w * 0.35, y + h * 0.35),
               (x + w * 0.7, y + h)], fill=(176, 138, 90))
    d.polygon([(x + w * 0.55, y + h), (x + w * 0.85, y + h * 0.45),
               (x + w, y + h)], fill=(150, 112, 70))
    d.rectangle([x + w * 0.62, y + h * 0.62, x + w * 0.86, y + h - 14],
                fill=(70, 55, 40))
    d.rectangle([x + w * 0.68, y + h * 0.70, x + w * 0.80, y + h - 14],
                fill=(20, 16, 12))
    d.rectangle([x + 10, y + h - 34, x + 66, y + h - 18], fill=(214, 164, 40))
    d.rectangle([x + 66, y + h - 30, x + 86, y + h - 18], fill=(180, 130, 30))
    for wx in (22, 72):
        d.ellipse([x + wx, y + h - 18, x + wx + 12, y + h - 6], fill=(30, 30, 30))
    for cx, cy, r in [(x + 100, y + h - 24, 7), (x + 116, y + h - 30, 5)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(210, 190, 150))


def scene_flames(d, x, y, w, h):
    _sky(d, x, y, w, h, (242, 216, 176))
    for i, (bx, bw, bh) in enumerate([(0.04, 0.28, 0.34), (0.36, 0.26, 0.40),
                                     (0.66, 0.30, 0.28)]):
        bx0 = x + int(w * bx)
        bw0 = int(w * bw)
        bh0 = int(h * bh)
        bt = y + h - bh0 - 14
        d.rectangle([bx0, bt, bx0 + bw0, y + h - 14], fill=(70, 66, 60))
        for wx in range(2):
            d.rectangle([bx0 + 5 + wx * (bw0 // 2), bt + 5,
                         bx0 + 12 + wx * (bw0 // 2), bt + 11],
                        fill=(245, 200, 60))
        fx = bx0 + bw0 // 2
        fy = bt
        d.polygon([(fx - 11, fy), (fx, fy - 13), (fx + 11, fy)],
                  fill=(230, 90, 20))
        d.polygon([(fx - 6, fy), (fx, fy - 7), (fx + 6, fy)],
                  fill=(245, 200, 60))
    for cx, cy, r in [(x + w - 18, y + 12, 8), (x + w - 34, y + 8, 6)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(90, 85, 80))
    d.rectangle([x, y + h - 14, x + w, y + h], fill=(120, 110, 95))



def scene_tunnel(d, x, y, w, h):
    _sky(d, x, y, w, h, (32, 36, 44))
    # outer arch (grey rim): top half of a tall ellipse, ends at the road
    d.pieslice([x + 4, y + 2, x + w - 4, y + 2 + 2 * (h - 16)], 180, 360,
               fill=(96, 96, 106))
    # inner dark arch
    d.pieslice([x + 12, y + 8, x + w - 12, y + 8 + 2 * (h - 24)], 180, 360,
               fill=(16, 16, 20))
    d.ellipse([x + w * 0.28, y + h * 0.40, x + w * 0.72, y + h * 0.80],
              fill=(235, 125, 35))
    d.rectangle([x, y + h - 16, x + w, y + h], fill=(90, 90, 96))
    d.polygon([(x + w * 0.72, y + h - 26), (x + w, y + h - 32),
               (x + w, y + h - 18), (x + w * 0.72, y + h - 20)],
              fill=(255, 240, 180))
    d.rectangle([x + w * 0.28, y + h - 36, x + w * 0.60, y + h - 16],
                fill=(235, 135, 45))
    d.rectangle([x + w * 0.60, y + h - 32, x + w * 0.72, y + h - 16],
                fill=(200, 105, 30))
    for wx in (0.34, 0.54, 0.66):
        cx = x + int(w * wx)
        d.ellipse([cx, y + h - 16, cx + 10, y + h - 7], fill=(15, 15, 15))
    d.ellipse([x + w * 0.72, y + h - 28, x + w * 0.72 + 6, y + h - 22],
              fill=(255, 235, 140))
    for cx, cy, r in [(x + 14, y + 14, 7), (x + 30, y + 8, 5)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 120, 126))


def scene_jet(d, x, y, w, h):
    _sky(d, x, y, w, h, (188, 216, 232))
    d.rectangle([x, y + int(h * 0.62), x + w, y + h], fill=(47, 111, 143))
    d.ellipse([x + 10, y + 8, x + 30, y + 28], fill=(245, 210, 90))
    d.polygon([(x + w * 0.30, y + h * 0.30), (x + w * 0.62, y + h * 0.38),
               (x + w * 0.52, y + h * 0.44), (x + w * 0.34, y + h * 0.42)],
              fill=(60, 64, 70))
    d.polygon([(x + w * 0.52, y + h * 0.38), (x + w * 0.60, y + h * 0.30),
               (x + w * 0.62, y + h * 0.38)], fill=(60, 64, 70))
    d.line([(x + w * 0.28, y + h * 0.30), (x + 8, y + h * 0.22)],
           fill=(255, 255, 255), width=2)
    d.polygon([(x + w * 0.55, y + h * 0.78), (x + w * 0.92, y + h * 0.78),
               (x + w * 0.86, y + h * 0.92), (x + w * 0.60, y + h * 0.92)],
              fill=(40, 44, 50))
    d.rectangle([x + w * 0.66, y + h * 0.66, x + w * 0.80, y + h * 0.78],
                fill=(220, 220, 220))
    d.line([(x + w * 0.72, y + h * 0.66), (x + w * 0.72, y + h * 0.56)],
           fill=(40, 44, 50), width=2)


def scene_tents(d, x, y, w, h):
    _sky(d, x, y, w, h, (232, 228, 216))
    d.rectangle([x, y + h - 18, x + w, y + h], fill=(201, 191, 165))
    for i, tx in enumerate([0.06, 0.38, 0.68]):
        tx0 = x + int(w * tx)
        tw = int(w * 0.26)
        d.polygon([(tx0, y + h - 18), (tx0 + tw // 2, y + h * 0.42),
                   (tx0 + tw, y + h - 18)], fill=(245, 245, 240))
        d.polygon([(tx0, y + h - 18), (tx0 + tw // 2, y + h * 0.42),
                   (tx0 + tw, y + h - 18)], outline=(120, 140, 170), width=2)
        d.polygon([(tx0 + tw // 2 - 5, y + h - 18), (tx0 + tw // 2 + 5, y + h - 18),
                   (tx0 + tw // 2, y + h - 32)], fill=(60, 70, 90))
    for i in range(6):
        rx = x + 12 + i * (w // 6)
        d.line([(rx, y + 6), (rx - 8, y + 26)], fill=(150, 170, 190), width=1)
    d.rectangle([x + w - 30, y + 6, x + w - 6, y + 30], fill=(255, 255, 255))
    d.rectangle([x + w - 22, y + 10, x + w - 14, y + 26], fill=RED)
    d.rectangle([x + w - 26, y + 14, x + w - 10, y + 18], fill=RED)


def scene_court(d, x, y, w, h):
    _sky(d, x, y, w, h, (232, 230, 223))
    d.rectangle([x, y + h - 16, x + w, y + h - 10], fill=(150, 145, 135))
    d.rectangle([x, y + h - 10, x + w, y + h - 4], fill=(130, 125, 115))
    d.rectangle([x, y + h - 4, x + w, y + h], fill=(110, 105, 95))
    for i in range(4):
        cx = x + 12 + i * ((w - 24) // 3)
        d.rectangle([cx - 5, y + 22, cx + 5, y + h - 16], fill=(245, 245, 240))
        d.rectangle([cx - 7, y + 18, cx + 7, y + 22], fill=(220, 220, 210))
    d.polygon([(x + 8, y + 18), (x + w - 8, y + 18), (x + w // 2, y + 4)],
              fill=(210, 205, 195))
    px = x + w - 12
    d.line([(px, y + 4), (px, y + 22)], fill=(70, 70, 70), width=2)
    d.rectangle([px, y + 4, px + 16, y + 14], fill=(178, 34, 34))
    d.rectangle([px, y + 4, px + 16, y + 6], fill=(255, 255, 255))
    d.rectangle([px, y + 8, px + 16, y + 10], fill=(255, 255, 255))


def scene_chip(d, x, y, w, h):
    _sky(d, x, y, w, h, (22, 36, 61))
    cx, cy = x + w // 2, y + int(h * 0.30)
    d.pieslice([cx - 14, cy - 14, cx + 14, cy + 14], 180, 360,
               fill=(220, 220, 215))
    d.rectangle([cx - 18, cy, cx + 18, cy + 6], fill=(220, 220, 215))
    ch = int(h * 0.36)
    cw = int(w * 0.52)
    x0, y0 = x + (w - cw) // 2, y + h - ch - 6
    d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=(31, 122, 77))
    for i in range(4):
        d.rectangle([x0 + 6 + i * (cw // 4), y0 - 5, x0 + 12 + i * (cw // 4), y0],
                    fill=(212, 175, 55))
        d.rectangle([x0 + 6 + i * (cw // 4), y0 + ch, x0 + 12 + i * (cw // 4),
                     y0 + ch + 5], fill=(212, 175, 55))
    d.text((x0 + cw // 2 - 9, y0 + ch // 2 - 9), "AI",
           font=font(SANS_B, 16), fill=(255, 255, 255))


def scene_podium(d, x, y, w, h):
    _sky(d, x, y, w, h, (200, 214, 224))
    d.polygon([(x, y + h), (x + w * 0.30, y + h * 0.30),
               (x + w * 0.60, y + h)], fill=(120, 135, 150))
    d.polygon([(x + w * 0.22, y + h * 0.42), (x + w * 0.30, y + h * 0.30),
               (x + w * 0.38, y + h * 0.42)], fill=(255, 255, 255))
    d.polygon([(x + w * 0.55, y + h), (x + w * 0.82, y + h * 0.22),
               (x + w, y + h)], fill=(100, 115, 130))
    d.polygon([(x + w * 0.76, y + h * 0.34), (x + w * 0.82, y + h * 0.22),
               (x + w * 0.88, y + h * 0.34)], fill=(255, 255, 255))
    for i, (fx, col) in enumerate([(0.12, (0, 51, 153)), (0.78, (200, 30, 30))]):
        px = x + int(w * fx)
        d.line([(px, y + 8), (px, y + 30)], fill=(70, 70, 70), width=2)
        if i == 0:
            d.rectangle([px, y + 8, px + 22, y + 22], fill=col)
            for k in range(8):
                import math
                a = k * math.pi / 4
                d.ellipse([px + 11 + 6 * math.cos(a) - 1, y + 15 + 5 * math.sin(a) - 1,
                           px + 11 + 6 * math.cos(a) + 1, y + 15 + 5 * math.sin(a) + 1],
                          fill=(255, 210, 0))
        else:
            d.rectangle([px, y + 8, px + 18, y + 22], fill=col)
            d.rectangle([px + 7, y + 10, px + 11, y + 20], fill=(255, 255, 255))
            d.rectangle([px + 3, y + 13, px + 15, y + 17], fill=(255, 255, 255))
    d.rectangle([x + w // 2 - 22, y + h - 30, x + w // 2 + 22, y + h - 6],
                fill=(16, 32, 63))
    d.line([(x + w // 2, y + h - 30), (x + w // 2 + 8, y + h - 40)],
           fill=(60, 60, 60), width=2)


def scene_chess(d, x, y, w, h):
    _sky(d, x, y, w, h, (217, 179, 128))
    s = min(w, h - 8) // 8
    ox, oy = x + (w - s * 8) // 2, y + 4
    for r in range(8):
        for c in range(8):
            col = (240, 217, 181) if (r + c) % 2 == 0 else (181, 136, 99)
            d.rectangle([ox + c * s, oy + r * s, ox + (c + 1) * s,
                         oy + (r + 1) * s], fill=col)
    for (r, c, letter, white) in [(0, 4, "K", False), (0, 3, "Q", False),
                                  (7, 4, "K", True), (7, 3, "Q", True),
                                  (2, 5, "N", False), (5, 2, "N", True)]:
        cx, cy = ox + c * s + s // 2, oy + r * s + s // 2
        rr = s // 2 - 1
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=(250, 250, 250) if white else (30, 30, 30),
                  outline=(120, 90, 60))
        d.text((cx - 4, cy - 6), letter,
               font=font(SANS_B, 10),
               fill=(30, 30, 30) if white else (250, 250, 250))


def scene_medal(d, x, y, w, h):
    _sky(d, x, y, w, h, (31, 42, 68))
    for i in range(2):
        cx = x + 10 + i * (w - 20)
        d.rectangle([cx - 4, y + 8, cx + 4, y + h - 6], fill=(230, 230, 220))
        d.rectangle([cx - 6, y + 6, cx + 6, y + 10], fill=(210, 210, 200))
    cx, cy = x + w // 2, y + int(h * 0.58)
    d.polygon([(cx - 12, y + 6), (cx - 4, y + 6), (cx - 2, cy - 12),
               (cx - 10, cy - 12)], fill=(178, 34, 34))
    d.polygon([(cx + 12, y + 6), (cx + 4, y + 6), (cx + 2, cy - 12),
               (cx + 10, cy - 12)], fill=(240, 240, 235))
    r = int(h * 0.26)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(212, 175, 55))
    d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4],
              outline=(160, 125, 30), width=2)


def scene_train(d, x, y, w, h):
    _sky(d, x, y, w, h, (216, 228, 236))
    d.rectangle([x, y + h - 12, x + w, y + h], fill=(154, 165, 160))
    d.line([(x, y + h - 12), (x + w, y + h - 12)], fill=(60, 60, 60), width=2)
    for tx in range(0, w, 14):
        d.line([(x + tx, y + h - 12), (x + tx, y + h - 6)], fill=(90, 90, 90),
               width=2)
    d.rectangle([x + 8, y + h * 0.30, x + w - 8, y + h - 14], fill=(140, 30, 30))
    d.rectangle([x + 8, y + h * 0.30, x + w - 8, y + h * 0.42], fill=(110, 20, 20))
    for i in range(4):
        wx = x + 18 + i * ((w - 40) // 3)
        d.rectangle([wx, y + h * 0.46, wx + 16, y + h * 0.66],
                    fill=(220, 230, 235))
    for wx in (0.22, 0.50, 0.78):
        cx = x + int(w * wx)
        d.ellipse([cx - 6, y + h - 16, cx + 6, y + h - 4], fill=(25, 25, 25))
    d.ellipse([x + w - 8, y + h * 0.55, x + w - 2, y + h * 0.62],
              fill=(255, 230, 120))
    for i, (fx, col) in enumerate([(0.06, (200, 30, 30)), (0.16, (30, 90, 160))]):
        px = x + int(w * fx)
        d.line([(px, y + 4), (px, y + h * 0.30)], fill=(70, 70, 70), width=2)
        d.rectangle([px, y + 4, px + 16, y + 14], fill=col)


SCENES = {"chart": scene_chart, "protest": scene_protest, "mine": scene_mine,
          "flames": scene_flames, "tunnel": scene_tunnel, "jet": scene_jet,
          "tents": scene_tents, "court": scene_court, "chip": scene_chip,
          "podium": scene_podium, "chess": scene_chess, "medal": scene_medal,
          "train": scene_train}

# ------------------------------------------------------- world map (lon/lat)
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
     (-80, 73), (-75, 62), (-65, 60), (-55, 52), (-60, 46), (-70, 42),
     (-75, 35), (-80, 32), (-85, 30), (-90, 21), (-95, 19), (-100, 16),
     (-105, 20), (-110, 23), (-115, 30), (-120, 34), (-125, 40), (-125, 49),
     (-130, 55), (-140, 60), (-155, 58), (-165, 60)],
    [(-80, 10), (-75, 5), (-80, -3), (-80, -8), (-75, -15), (-70, -20),
     (-70, -30), (-70, -40), (-72, -50), (-68, -55), (-65, -50), (-60, -40),
     (-55, -35), (-50, -30), (-40, -20), (-35, -10), (-40, -5), (-45, 0),
     (-50, 5), (-55, 8), (-60, 10), (-70, 12)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31), (35, 28),
     (40, 15), (48, 11), (51, 10), (45, 0), (40, -10), (35, -20), (30, -30),
     (20, -35), (15, -30), (12, -18), (12, -5), (9, 4), (-8, 5), (-13, 8)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (5, 60), (5, 62), (12, 65), (18, 69), (25, 71), (30, 70), (35, 68),
     (40, 65), (45, 60), (40, 55), (35, 50), (30, 45), (28, 40), (25, 38),
     (22, 36), (18, 38), (12, 42), (8, 44), (3, 43), (-2, 37)],
    [(30, 36), (35, 36), (40, 38), (45, 40), (50, 42), (55, 45), (60, 45),
     (65, 50), (70, 55), (75, 60), (80, 65), (90, 70), (100, 72), (110, 73),
     (120, 72), (130, 72), (140, 72), (150, 70), (160, 68), (170, 66),
     (178, 65), (170, 60), (160, 55), (155, 50), (150, 45), (142, 42),
     (135, 35), (130, 30), (125, 25), (120, 20), (110, 15), (105, 10),
     (100, 8), (95, 12), (90, 15), (85, 18), (80, 15), (75, 10), (72, 20),
     (68, 25), (62, 25), (58, 26), (55, 27), (50, 28), (48, 30), (45, 30),
     (40, 32), (35, 36)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -32), (150, -25),
     (146, -19), (142, -11), (137, -12), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20)],
]

# pins that would collide get a small offset (dx, dy in px)
# tuned for the 6 Dec 2026 pin set: US cluster (1,6,7,10,13) and
# Middle East / S. Asia cluster (2,3,4,5,9,11) are fanned apart
PIN_OFFSET = {1: (0, 18), 2: (-6, 16), 3: (12, -14), 4: (-12, -12),
              5: (14, 14), 6: (-10, -14), 7: (16, -12), 8: (-14, 10),
              9: (-16, -12), 10: (18, 10), 11: (16, 8), 12: (0, 0),
              13: (-16, 14)}


def project(lon, lat, x, y, w, h):
    px = x + (lon + 180.0) / 360.0 * w
    py = y + (90.0 - lat) / 180.0 * h
    return px, py


def draw_map(d, x, y, w, h, pins):
    d.rectangle([x, y, x + w, y + h], fill=(232, 238, 242))
    for poly in CONTINENTS:
        pts = [project(lon, lat, x, y, w, h) for lon, lat in poly]
        d.polygon(pts, fill=(216, 203, 176), outline=(170, 155, 125))
    for p in pins:
        tx, ty = project(p["lon"], p["lat"], x, y, w, h)
        dx, dy = PIN_OFFSET.get(p["pin"], (0, 0))
        cx, cy = tx + dx, ty + dy
        if (dx, dy) != (0, 0):
            d.line([(tx, ty), (cx, cy)], fill=RED, width=1)
            d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=RED)
        r = 7
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED,
                  outline=(255, 255, 255), width=1)
        num = str(p["pin"])
        tw = d.textlength(num, font=font(SANS_B, 8))
        d.text((cx - tw / 2, cy - 5), num, font=font(SANS_B, 8),
               fill=(255, 255, 255))


# ------------------------------------------------------------------- build
def main():
    data = json.loads((BASE / "stories.json").read_text(encoding="utf-8"))
    heroes = data["heroes"]
    stories = data["stories"]
    briefs = data["briefs"]
    numbers = data["numbers"]

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    MX = 16  # side margin

    # ---- masthead
    d.rectangle([0, 0, W, 74], fill=NAVY)
    d.text((MX, 6), data["masthead_kicker"], font=font(SANS_B, 13), fill=GOLD)
    d.text((MX, 24), data["date"], font=font(SERIF_B, 42), fill=(255, 255, 255))
    meta = data["masthead_meta"]
    mw = d.textlength(meta, font=font(SANS_B, 11))
    d.text((W - MX - mw, 30), meta, font=font(SANS_B, 11),
           fill=(200, 210, 225))
    d.rectangle([0, 74, W, 77], fill=RED)

    # ---- numbers strip
    y = 77
    cw = (W - 2 * MX) / len(numbers)
    for i, n in enumerate(numbers):
        cx = MX + i * cw
        if i:
            d.line([(cx, y + 8), (cx, y + 40)], fill=LINE, width=1)
        d.text((cx + 10, y + 5), n["value"], font=font(SERIF_B, 21), fill=NAVY)
        d.text((cx + 10, y + 30), n["label"], font=font(SANS, 10), fill=GREY)
    d.line([(MX, 124), (W - MX, 124)], fill=NAVY, width=1)

    # ---- hero row (3 cards)
    y = 132
    hw, hg, hgap = 320, 264, 16
    for i, s in enumerate(heroes):
        x = MX + i * (hw + hgap)
        d.rectangle([x, y, x + hw, y + hg], fill=(255, 255, 255),
                    outline=NAVY, width=1)
        SCENES[s["scene"]](d, x + 1, y + 1, hw - 2, 100)
        tx = x + 10
        ty = y + 106
        d.text((tx, ty), s["category"], font=font(SANS_B, 11), fill=RED)
        ty += 16
        lines = wrap(d, s["headline"], font(SERIF_B, 19), hw - 20)
        ty = draw_lines(d, lines, tx, ty, font(SERIF_B, 19), INK, 22,
                        max_lines=2)
        ty += 3
        lines = wrap(d, s["summary"], font(SANS, 12), hw - 20)
        ty = draw_lines(d, lines, tx, ty, font(SANS, 12), INK, 15,
                        max_lines=3)
        ty += 2
        lines = wrap(d, "WHY IT MATTERS: " + s["why"], font(SANS, 11),
                     hw - 20)
        ty = draw_lines(d, lines, tx, ty, font(SANS, 11), GREY, 13,
                        max_lines=2)
        # source + status pinned to card bottom
        sy = y + hg - 18
        d.text((tx, sy), s["source"], font=font(SANS, 11), fill=GREY)
        sw = d.textlength(s["source"], font=font(SANS, 11))
        status_chip(d, tx + sw + 8, sy - 1, s["status"])

    # ---- grid rows (10 stories, 5 x 2)
    y = 404
    gw, gh, ggap = 190, 148, 10
    for i, s in enumerate(stories):
        col, row = i % 5, i // 5
        x = MX + col * (gw + ggap)
        yy = y + row * (gh + 8)
        d.rectangle([x, yy, x + gw, yy + gh], fill=(255, 255, 255),
                    outline=NAVY, width=1)
        SCENES[s["scene"]](d, x + 1, yy + 1, gw - 2, 48)
        tx = x + 8
        ty = yy + 52
        d.text((tx, ty), s["category"], font=font(SANS_B, 9), fill=RED)
        ty += 11
        lines = wrap(d, s["headline"], font(SERIF_B, 14), gw - 16)
        ty = draw_lines(d, lines, tx, ty, font(SERIF_B, 14), INK, 16,
                        max_lines=2)
        ty += 1
        lines = wrap(d, s["summary"], font(SANS, 10), gw - 16)
        ty = draw_lines(d, lines, tx, ty, font(SANS, 10), INK, 11.5,
                        max_lines=3)
        sy = yy + gh - 14
        d.text((tx, sy), s["source"], font=font(SANS, 9), fill=GREY)
        sw = d.textlength(s["source"], font=font(SANS, 9))
        status_chip(d, tx + sw + 6, sy - 2, s["status"])

    # ---- bottom band: map + briefs
    y = 716
    d.line([(MX, y), (W - MX, y)], fill=NAVY, width=1)
    y += 8
    # map panel
    map_x, map_w = MX, 320
    d.text((map_x, y), "THE DAY ON THE MAP", font=font(SANS_B, 13), fill=NAVY)
    d.text((map_x + 190, y + 2), "PINS 1–13", font=font(SANS, 10), fill=GREY)
    map_y = y + 20
    map_h = 222
    pins = heroes + stories
    draw_map(d, map_x, map_y, map_w, map_h, pins)
    d.text((map_x, map_y + map_h + 4), "Pins match stories 1–13.",
           font=font(SANS, 10), fill=GREY)
    # briefs panel: tag + text, source appended inline in grey
    bx = map_x + map_w + 16
    bw = W - MX - bx
    d.text((bx, y), "ALSO ON " + data["date"].upper(),
           font=font(SANS_B, 13), fill=NAVY)
    d.text((bx + 330, y + 2), "16 MORE STORIES  ·  ALL SOURCED",
           font=font(SANS, 10), fill=GREY)
    by = y + 20
    col_w = (bw - 16) // 2
    bfnt = font(SANS, 11)
    btag = font(SANS_B, 11)
    for i, b in enumerate(briefs):
        col, row = i % 2, i // 2
        x = bx + col * (col_w + 16)
        yy = by + row * 29
        d.text((x, yy), b["tag"], font=btag, fill=RED)
        tw = d.textlength(b["tag"], font=btag)
        full = b["text"] + "  —  " + b["source"]
        lines = wrap(d, full, bfnt, col_w - tw - 6)
        draw_lines(d, lines, x + tw + 6, yy, bfnt, INK, 13, max_lines=2)
        last = lines[-1]
        idx = last.rfind(b["source"])
        if idx >= 0:
            sx = x + tw + 6 + d.textlength(last[:idx], font=bfnt)
            sy = yy + (len(lines) - 1) * 13
            d.text((sx, sy), b["source"], font=bfnt, fill=GREY)

    # ---- footer
    d.line([(MX, 986), (W - MX, 986)], fill=NAVY, width=1)
    d.text((MX, 992), data["excluded"], font=font(SANS, 10), fill=GREY)
    d.text((MX, 1008), data["footer"], font=font(SANS, 10), fill=GREY)

    # ---- save deterministically
    try:
        out = Path("/output/entry.png")
        out.parent.mkdir(parents=True, exist_ok=True)
        out_path = out
    except OSError:
        out_path = BASE / "entry.png"
    img.save(out_path, format="PNG", optimize=True)
    raw = out_path.read_bytes()
    print(str(out_path))
    print("sha256", hashlib.sha256(raw).hexdigest())
    print("bytes", len(raw))
    print("size", img.size)


if __name__ == "__main__":
    main()
