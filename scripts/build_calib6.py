#!/usr/bin/env python3
"""CALIB6 : placement des textes tournes (la boite pivote autour de son centre).

Genere CALIB6.plp (texte noir sur fond blanc, polices embarquees) avec le modele de textplace, et
~/.cache/psd2plp_calib/CALIB6.json (centres d'encre attendus).   Usage : build_calib6.py DOSSIER_PLP
"""
import json
import sys
from pathlib import Path

from psd2plp.psd import textplace as tp
from psd2plp.psd.fontfiles import resolve_font_file
from psd2plp.pixellab.model import PlpObject, PlpProject, PlpResource
from psd2plp.pixellab.writer import write_plp

W, H = 1080, 1350
SCALE = 708 / W
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
out.mkdir(parents=True, exist_ok=True)
FONTS = ["Montserrat-Bold", "Poppins-Bold"]
ANGLES = [0, 20, 45, 90, -45, -90]
TEXT, EM = "ROTAT", 64.0
COLS, ROWS = (200, 540, 880), (170, 450, 730, 1010)

proj = PlpProject(width=W, height=H, bg_color=-1)
proj.raw_template["_container_w"] = 708
proj.raw_template["_container_h"] = round(H * SCALE)
cases, res_names = [], {}
for font in FONTS:
    path = resolve_font_file(font)
    if path is None:
        print("police introuvable :", font)
        continue
    res_names[font] = f"r{len(res_names):04d}"
    proj.resources.append(PlpResource(name=res_names[font], kind=Path(path).suffix.lower().lstrip("."),
                                      data=Path(path).read_bytes()))
    bb = tp._pil_ink(path, EM)(TEXT)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    for ang in ANGLES:
        i = len(cases)
        cx, cy = COLS[i % 3], ROWS[i // 3]
        g = tp.place_text_with_font(text=TEXT, font_path=path, em=EM, scale=SCALE,
                                    bbox=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2),
                                    justification="left", rotation_deg=float(ang))
        proj.objects.append(PlpObject(kind="text", x=g["x"], y=g["y"], text=TEXT, text_size=EM * SCALE,
                                      text_color=-16777216, opacity=100, max_width=-1, alignment=g["alignment"],
                                      rotation=g["rotation"], font_resource=res_names[font],
                                      letter_spacing=0, line_spacing=0))
        cases.append({"font": font, "angle": ang, "cx": cx, "cy": cy, "w": w, "h": h})
write_plp(proj, out / "CALIB6.plp", plp_name="CALIB6")
jdir = Path.home() / ".cache" / "psd2plp_calib"
jdir.mkdir(parents=True, exist_ok=True)
(jdir / "CALIB6.json").write_text(json.dumps(cases), encoding="utf-8")
print("CALIB6 OK :", out / "CALIB6.plp", "|", len(cases), "textes")
