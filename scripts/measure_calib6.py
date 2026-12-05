#!/usr/bin/env python3
"""Mesure CALIB6 : ecart du centre de l'encre et correction implicite de la boite (largeur, hauteur).
Usage : measure_calib6.py EXPORT.png [CALIB6.json]"""
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

if len(sys.argv) < 2:
    sys.exit(__doc__)
jp = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / ".cache" / "psd2plp_calib" / "CALIB6.json"
cases = json.loads(jp.read_text(encoding="utf-8"))
im = Image.open(sys.argv[1]).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
bg.alpha_composite(im)
ink = np.array(bg.convert("L")).astype(int) < 110
H, W = ink.shape
print("police            angle |  ecart centre (dx, dy) | correction boite (dW, dH)")
acc = {}
for c in cases:
    half = 165
    x0, y0 = max(0, int(c["cx"] - half)), max(0, int(c["cy"] - half))
    x1, y1 = min(W, int(c["cx"] + half)), min(H, int(c["cy"] + half))
    ys, xs = np.nonzero(ink[y0:y1, x0:x1])
    if len(xs) < 20:
        print("%-16s %5d | encre introuvable" % (c["font"], c["angle"]))
        continue
    ex = (xs.min() + xs.max()) / 2 + x0 - c["cx"]
    ey = (ys.min() + ys.max()) / 2 + y0 - c["cy"]
    t = math.radians(c["angle"])
    dW = -2 * (ex * math.cos(t) + ey * math.sin(t))
    dH = -2 * (-ex * math.sin(t) + ey * math.cos(t))
    if c["angle"] == 0:
        print("%-16s %5d | %6.1f %6.1f |   (reference sans rotation)" % (c["font"], c["angle"], ex, ey))
    else:
        print("%-16s %5d | %6.1f %6.1f | %7.1f %7.1f" % (c["font"], c["angle"], ex, ey, dW, dH))
        acc.setdefault(c["font"], []).append((dW, dH))
print("--- moyennes par police (px canevas, em = 64) ---")
for font, v in acc.items():
    print("%-16s dW %.1f | dH %.1f  (soit %.3f em | %.3f em)" % (
        font, statistics.mean(a for a, _ in v), statistics.mean(b for _, b in v),
        statistics.mean(a for a, _ in v) / 64, statistics.mean(b for _, b in v) / 64))
