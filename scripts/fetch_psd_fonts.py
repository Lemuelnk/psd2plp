#!/usr/bin/env python3
"""Telecharge les polices manquantes d'un PSD et les range sous leur nom PostScript
(data/fonts/downloaded/psd/<Nom>.ttf), pour que le moteur les embarque.

Ordre : depot Google Fonts (fichier statique exact), puis Font Engine (download_font).
Usage : fetch_psd_fonts.py [CODE ...]   (par defaut : ALPHA BRAVO CHARLIE DELTA)
"""
import collections
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

from psd_tools import PSDImage

from psd2plp.psd.fontfiles import resolve_font_file

ROOT = Path(__file__).resolve().parent.parent
TESTSET = json.loads(Path(__file__).with_name("testset.json").read_text(encoding="utf-8"))
DEST = ROOT / "data" / "fonts" / "downloaded" / "psd"
GOOGLE = "https://raw.githubusercontent.com/google/fonts/main"
MAGIC = (b"\x00\x01\x00\x00", b"OTTO", b"true")
WEIGHTS = {"thin": 100, "extralight": 200, "ultralight": 200, "light": 300, "regular": 400, "book": 400,
           "medium": 500, "semibold": 600, "demibold": 600, "bold": 700, "extrabold": 800, "ultrabold": 800,
           "black": 900, "heavy": 900}


def used_fonts(psd):
    c = collections.Counter()
    for layer in psd.descendants():
        if type(layer).__name__ != "TypeLayer":
            continue
        try:
            names = [str(x.get("Name")).strip("'\" \ufeff") for x in (layer.resource_dict or {}).get("FontSet", [])]
            for r in layer.engine_dict["StyleRun"]["RunArray"]:
                i = int(r["StyleSheet"]["StyleSheetData"].get("Font", 0))
                if i < len(names):
                    c[names[i]] += 1
        except Exception:
            continue
    return c


def from_google(fam, name):
    key = re.sub(r"[^a-z0-9]", "", fam.lower())
    for folder in ("ofl", "apache", "ufl"):
        for rel in (f"{folder}/{key}/static/{name}.ttf", f"{folder}/{key}/{name}.ttf"):
            try:
                data = urllib.request.urlopen(f"{GOOGLE}/{rel}", timeout=30).read()
            except Exception:
                continue
            if data[:4] in MAGIC:
                return data, rel
    return None, None


def from_font_engine(slug, weight, italic):
    try:
        from psd2plp_mcp import font_engine

        res = font_engine.download_font(slug, weight, "italic" if italic else "normal")
        rel = res.get("file") or res.get("path")
        p = Path(rel)
        if not p.is_absolute():
            p = font_engine.HERE / rel
        return p if p.is_file() else None
    except Exception as e:
        print("      Font Engine :", type(e).__name__, str(e)[:140])
        return None


codes = sys.argv[1:] or ["ALPHA", "BRAVO", "CHARLIE", "DELTA"]
total = collections.Counter()
for code in codes:
    f = next(p for p in sorted((ROOT / "examples" / "psd").glob("*.psd")) if TESTSET[code]["match"] in p.name)
    total.update(used_fonts(PSDImage.open(str(f))))
missing = sorted(n for n in total if resolve_font_file(n) is None)
print("polices manquantes :", missing or "aucune")
DEST.mkdir(parents=True, exist_ok=True)
for name in missing:
    fam, _, style = name.partition("-")
    s = style.lower()
    italic = "italic" in s
    s = s.replace("italic", "") or "regular"
    weight = WEIGHTS.get(s, 400)
    slug = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", fam).lower()
    print("-", name, "| poids", weight, "| famille", slug)
    data, rel = from_google(fam, name)
    if data:
        (DEST / f"{name}.ttf").write_bytes(data)
        print("   OK (Google Fonts :", rel, ")")
        continue
    p = from_font_engine(slug, weight, italic)
    if p:
        shutil.copyfile(p, DEST / f"{name}{p.suffix.lower()}")
        print("   OK (Font Engine :", p.name, ")")
    else:
        print("   ECHEC : introuvable (famille variable seulement, ou reseau coupe)")
