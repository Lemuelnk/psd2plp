#!/usr/bin/env python3
"""Telecharge les polices manquantes d'un PSD et les range sous leur nom PostScript
(data/fonts/downloaded/psd/<Nom>.ttf), pour que le moteur les embarque.

Ordre : Google Fonts (fichier statique), Google Fonts (fichier variable + instance avec fonttools), Font Engine.
Usage : fetch_psd_fonts.py [CODE ...]   (par defaut : ALPHA BRAVO CHARLIE DELTA)
"""
import collections
import io
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from psd_tools import PSDImage

from psd2plp.psd.fontfiles import resolve_font_file

ROOT = Path(__file__).resolve().parent.parent
TESTSET = json.loads(Path(__file__).with_name("testset.json").read_text(encoding="utf-8"))
DEST = ROOT / "data" / "fonts" / "downloaded" / "psd"
GOOGLE = "https://raw.githubusercontent.com/google/fonts/main"
MAGIC = (b"\x00\x01\x00\x00", b"OTTO", b"true")
FOLDERS = ("ofl", "apache", "ufl")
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


def fetch(rel):
    url = GOOGLE + "/" + urllib.parse.quote(rel, safe="/")
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            return r.read(), "ok"
    except urllib.error.HTTPError as e:
        return None, "HTTP %d" % e.code
    except Exception as e:
        return None, type(e).__name__


def from_static(fam, key, name):
    for folder in FOLDERS:
        for rel in (f"{folder}/{key}/static/{name}.ttf", f"{folder}/{key}/{name}.ttf"):
            data, status = fetch(rel)
            print("      ", rel, "->", status)
            if data and data[:4] in MAGIC:
                return data
    return None


def from_variable(fam, key, weight, italic):
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
    except Exception:
        print("       fonttools indisponible (pip install fonttools)")
        return None
    fn = f"{fam}{'-Italic' if italic else ''}[wght].ttf"
    for folder in FOLDERS:
        rel = f"{folder}/{key}/{fn}"
        data, status = fetch(rel)
        print("      ", rel, "->", status)
        if data and data[:4] in MAGIC:
            try:
                inst = instancer.instantiateVariableFont(TTFont(io.BytesIO(data)), {"wght": weight})
                buf = io.BytesIO()
                inst.save(buf)
                return buf.getvalue()
            except Exception as e:
                print("       instance impossible :", type(e).__name__, str(e)[:100])
                return None
    return None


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
        print("       Font Engine :", type(e).__name__, str(e)[:100])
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
    key = re.sub(r"[^a-z0-9]", "", fam.lower())
    slug = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", fam).lower()
    print("-", name, "| poids", weight)
    data = from_static(fam, key, name) or from_variable(fam, key, weight, italic)
    if data:
        (DEST / f"{name}.ttf").write_bytes(data)
        print("   OK ->", DEST / f"{name}.ttf", round(len(data) / 1e3), "Ko")
        continue
    p = from_font_engine(slug, weight, italic)
    if p:
        shutil.copyfile(p, DEST / f"{name}{p.suffix.lower()}")
        print("   OK (Font Engine)")
    else:
        print("   ECHEC : introuvable")
