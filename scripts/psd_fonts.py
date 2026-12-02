#!/usr/bin/env python3
"""Polices utilisees par les PSD du jeu de test et leur disponibilite locale.

Usage : psd_fonts.py [CODE ...]   (par defaut : ALPHA BRAVO CHARLIE DELTA)
"""
import collections
import json
import re
import sys
from pathlib import Path

from psd_tools import PSDImage

from psd2plp.psd.fontfiles import font_dirs, font_index, resolve_font_file

ROOT = Path(__file__).resolve().parent.parent
TESTSET = json.loads(Path(__file__).with_name("testset.json").read_text(encoding="utf-8"))


def used_fonts(psd):
    c = collections.Counter()
    for layer in psd.descendants():
        if type(layer).__name__ != "TypeLayer":
            continue
        try:
            names = [str(x.get("Name")).strip("'\" \ufeff") for x in (layer.resource_dict or {}).get("FontSet", [])]
            runs = (layer.engine_dict or {})["StyleRun"]["RunArray"]
            for i in {int(r["StyleSheet"]["StyleSheetData"].get("Font", 0)) for r in runs}:
                if i < len(names):
                    c[names[i]] += 1
        except Exception:
            continue
    return c


codes = sys.argv[1:] or ["ALPHA", "BRAVO", "CHARLIE", "DELTA"]
print("dossiers de polices :", [str(d) for d in font_dirs() if d.is_dir()], "| fichiers indexes :", len(font_index()))
total = collections.Counter()
for code in codes:
    f = next(p for p in sorted((ROOT / "examples" / "psd").glob("*.psd")) if TESTSET[code]["match"] in p.name)
    c = used_fonts(PSDImage.open(str(f)))
    total.update(c)
    print("==", code, f.name)
    for name, n in c.most_common():
        p = resolve_font_file(name)
        print("   %-34s %2d texte(s)  %s" % (name, n, p if p else "MANQUANTE"))
missing = sorted(n for n in total if resolve_font_file(n) is None)
print("--- polices manquantes (%d) ---" % len(missing))
for n in missing:
    fam, _, style = n.partition("-")
    print("  ", n, "| famille probable :", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", fam), "| style :", style or "Regular")
