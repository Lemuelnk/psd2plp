"""Resolution des polices d'un PSD vers des fichiers locaux, et metriques sfnt (tables head / hhea)."""
from __future__ import annotations

import os
import re
import struct
from functools import lru_cache
from pathlib import Path

from psd2plp.config import FONTS_DIR


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def font_dirs() -> list[Path]:
    env = os.environ.get("PSD2PLP_FONT_DIRS")
    if env:
        return [Path(p).expanduser() for p in env.split(os.pathsep) if p]
    repo = Path(__file__).resolve().parents[3]
    return [
        Path("/storage/emulated/0/pixelLab/fonts"),
        Path("/storage/emulated/0/pixelLab/fonts_old_backup"),
        repo / "data" / "fonts" / "downloaded",
        repo / "data" / "fonts" / "custom",
        FONTS_DIR,
    ]


@lru_cache(maxsize=1)
def font_index() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for base in font_dirs():
        if not base.is_dir():
            continue
        for root, _dirs, files in os.walk(base):
            for fn in files:
                if fn.lower().endswith((".ttf", ".otf")):
                    idx.setdefault(_norm(Path(fn).stem), Path(root) / fn)
    return idx


def resolve_font_file(ps_name: str | None) -> Path | None:
    """Nom PostScript du PSD (ex. 'PlusJakartaSans-Bold') -> fichier TTF/OTF local, ou None."""
    if not ps_name:
        return None
    idx = font_index()
    key = _norm(ps_name)
    if key in idx:
        return idx[key]
    if key.endswith("regular") and key[:-7] in idx:
        return idx[key[:-7]]
    if key + "regular" in idx:
        return idx[key + "regular"]
    return None


@lru_cache(maxsize=64)
def font_metrics(path: str) -> dict:
    """yMax / yMin (boite globale de la police, table head), ascendante, descendante, ecart de ligne (hhea), en em."""
    b = Path(path).read_bytes()
    n = struct.unpack_from(">H", b, 4)[0]
    tables = {}
    for i in range(n):
        tag, _cs, off, _ln = struct.unpack_from(">4sIII", b, 12 + 16 * i)
        tables[tag.decode("latin1")] = off
    upm = struct.unpack_from(">H", b, tables["head"] + 18)[0]
    ymin = struct.unpack_from(">h", b, tables["head"] + 38)[0] / upm
    ymax = struct.unpack_from(">h", b, tables["head"] + 42)[0] / upm
    asc, desc, gap = (v / upm for v in struct.unpack_from(">hhh", b, tables["hhea"] + 4))
    return {"yMax": ymax, "yMin": ymin, "ascent": asc, "descent": -desc, "gap": gap}
