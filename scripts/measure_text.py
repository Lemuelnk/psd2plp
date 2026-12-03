#!/usr/bin/env python3
"""Ecart de placement des textes entre un PSD et l'export PNG PixelLab du PLP texte seul (-T).

Usage : measure_text.py CODE EXPORT.png
Erreurs en px du PSD : gauche/droite/haut/bas = position mesuree - position du PSD ; larg/haut_enc = ecart de taille.
Les boites des autres textes sont masquees pour ne pas mesurer un voisin.
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from psd_tools import PSDImage

ROOT = Path(__file__).resolve().parent.parent
TESTSET = json.loads(Path(__file__).with_name("testset.json").read_text(encoding="utf-8"))
if len(sys.argv) < 3:
    sys.exit(__doc__)
code, png = sys.argv[1], sys.argv[2]
f = next(p for p in sorted((ROOT / "examples" / "psd").glob("*.psd")) if TESTSET[code]["match"] in p.name)
psd = PSDImage.open(str(f))
im = Image.open(png).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
bg.alpha_composite(im)
ink = np.array(bg.convert("L")).astype(int) < 110
if im.size != (psd.width, psd.height):
    print("ATTENTION : export", im.size, "different du PSD", (psd.width, psd.height))


def justification(layer):
    try:
        j = int(layer.engine_dict["ParagraphRun"]["RunArray"][0]["ParagraphSheet"]["Properties"].get("Justification", 0))
        return {1: "D", 2: "C"}.get(j, "G")
    except Exception:
        return "G"


items = []
for layer in psd.descendants():
    if type(layer).__name__ != "TypeLayer" or not layer.visible:
        continue
    txt = (layer.text or "").strip()
    if txt:
        items.append((txt[:14].replace("\n", "/"), justification(layer), [int(v) for v in layer.bbox]))

rows = []
for i, (name, just, (x0, y0, x1, y1)) in enumerate(items):
    others = np.zeros_like(ink)
    for k, (_n, _j, (bx0, by0, bx1, by1)) in enumerate(items):
        if k != i:
            others[by0:by1, bx0:bx1] = True
    own = np.zeros_like(ink)
    own[y0:y1, x0:x1] = True
    usable = ink & ~(others & ~own)
    mx, my = max(10, int(0.06 * (x1 - x0))), max(8, int(0.22 * (y1 - y0)))
    wx0, wy0 = max(0, x0 - mx), max(0, y0 - my)
    wx1, wy1 = min(psd.width, x1 + mx), min(psd.height, y1 + my)
    ys, xs = np.nonzero(usable[wy0:wy1, wx0:wx1])
    area = (x1 - x0) * (y1 - y0)
    if len(xs) < 5:
        rows.append((name, just, None, area))
        continue
    m = (int(xs.min()) + wx0, int(ys.min()) + wy0, int(xs.max()) + wx0 + 1, int(ys.max()) + wy0 + 1)
    err = (m[0] - x0, m[2] - x1, m[1] - y0, m[3] - y1, (m[2] - m[0]) - (x1 - x0), (m[3] - m[1]) - (y1 - y0))
    rows.append((name, just, err, area))

print("%-16s %s %6s %6s %6s %6s | %6s %7s" % ("texte", "j", "gauche", "droite", "haut", "bas", "larg", "haut_enc"))
for name, j, e, _a in sorted(rows, key=lambda r: -r[3])[:30]:
    if e is None:
        print("%-16s %s   (encre introuvable dans l'export)" % (name, j))
    else:
        print("%-16s %s %6d %6d %6d %6d | %6d %7d" % ((name, j) + e))
ok = [(r[1], r[2]) for r in rows if r[2]]


def med(vals):
    return statistics.median(vals) if vals else float("nan")


print("--- medianes (px du PSD) ---")
print("ancrage horizontal : gauche %.1f | centre %.1f | droite %.1f" % (
    med([e[0] for j, e in ok if j == "G"]), med([(e[0] + e[1]) / 2 for j, e in ok if j == "C"]),
    med([e[1] for j, e in ok if j == "D"])))
print("haut %.1f | bas %.1f | largeur %.1f | hauteur encre %.1f" % (
    med([e[2] for _, e in ok]), med([e[3] for _, e in ok]), med([e[4] for _, e in ok]), med([e[5] for _, e in ok])))
