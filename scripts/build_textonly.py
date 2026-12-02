#!/usr/bin/env python3
"""PLP ne contenant que les textes d'un PSD, en noir sur fond blanc (mesure du placement dans PixelLab).

Usage : build_textonly.py DOSSIER CODE [CODE ...] [--suffix -T]
"""
import json
import sys
from pathlib import Path

from psd2plp.mapping.psd_to_plp import convert_psd
from psd2plp.pixellab.writer import write_plp

ROOT = Path(__file__).resolve().parent.parent
TESTSET = json.loads(Path(__file__).with_name("testset.json").read_text(encoding="utf-8"))

args = sys.argv[1:]
suffix = "-T"
if "--suffix" in args:
    i = args.index("--suffix")
    suffix = args[i + 1]
    del args[i:i + 2]
if len(args) < 2:
    sys.exit(__doc__)
out = Path(args[0])
out.mkdir(parents=True, exist_ok=True)
psds = sorted((ROOT / "examples" / "psd").glob("*.psd"))
for code in args[1:]:
    f = next(p for p in psds if TESTSET[code]["match"] in p.name)
    proj = convert_psd(str(f))
    texts = [o for o in proj.objects if o.kind == "text"]
    for o in texts:
        o.text_color = -16777216
        o.text_runs = None
    proj.objects = texts
    keep = {o.font_resource for o in texts if o.font_resource}
    proj.resources = [r for r in proj.resources if r.name in keep]
    proj.bg_color = -1
    proj.raw_template.pop("_thumb_bytes", None)
    dest = out / f"{code}{suffix}.plp"
    write_plp(proj, dest, plp_name=f"{code}{suffix}")
    print(code + suffix, "<-", f.name, "|", len(texts), "textes |", len(proj.resources), "polices |",
          round(dest.stat().st_size / 1e3), "Ko")
