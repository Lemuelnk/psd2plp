"""Placement d'un texte PSD dans une boite de texte PixelLab, avec la vraie police.

Constantes mesurees dans PixelLab (planches CALIB1 a CALIB6) :
  - la ligne de base est a  haut_de_boite + yMax * em  (yMax = boite globale de la police, table head) ;
  - la boite a une marge gauche fixe d'environ 5,7 px du conteneur (8,7 px a l'echelle 1080) ;
  - la boite s'ajuste a la ligne la plus large : textMaxWidth ne l'elargit pas, l'alignement agit donc
    seulement entre les lignes d'un meme texte ;
  - un cran de textLetterSpacing vaut 0,0097 em ; un cran de textLineSpacing vaut 1 px du conteneur ;
    l'interligne par defaut est (ascendante + descendante + ecart hhea) * em ;
  - un texte tourne pivote autour du centre de sa boite (largeur = chasse de la ligne la plus large + 2 marges,
    hauteur = (yMax - yMin) * em + interlignes), a affiner avec CALIB6.
"""
from __future__ import annotations

import math

PAD_CONTAINER = 5.7
LETTER_UNIT_EM = 0.0097
ALIGN = {"left": 8388659, "center": 17, "right": 53}
ROTATION_EPS = 0.5
AUTO_LEADING = 1.2  # interligne automatique de Photoshop (120 % du corps)
BOX_W_EXTRA_EM = 0.0  # ajustements de la boite des textes tournes, en em (a caler avec CALIB6)
BOX_H_EXTRA_EM = 0.0


def tracking_units(tracking) -> int:
    """Tracking Photoshop (1/1000 em) -> crans de textLetterSpacing de PixelLab."""
    return int(round(float(tracking or 0) / (LETTER_UNIT_EM * 1000.0)))


def _pil_ink(font_path, em):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(str(font_path), max(1.0, em))
    base_y = int(em * 1.6) + 4

    def ink(line):
        pad = int(em * 2) + 8
        im = Image.new("L", (int(font.getlength(line)) + 2 * pad, int(em * 3) + 16), 0)
        ImageDraw.Draw(im).text((pad, base_y), line, font=font, fill=255, anchor="ls")
        bb = im.getbbox()
        if bb is None:
            return None
        return (bb[0] - pad, bb[1] - base_y, bb[2] - pad, bb[3] - base_y)

    return ink


def _pil_adv(font_path, em):
    from PIL import ImageFont

    font = ImageFont.truetype(str(font_path), max(1.0, em))
    return lambda line: font.getlength(line)


def place_text_with_font(*, text, font_path, em, scale, bbox, justification, rotation_deg=0.0,
                         tracking=0, leading=None, auto_leading=True, metrics=None, ink=None, adv=None):
    """Retourne {x, y, max_width, alignment, rotation, letter_spacing, line_spacing} (px du conteneur) ou None.

    bbox : boite de l'encre dans le PSD (px du PSD) ; em : taille em en px du PSD ; scale : conteneur / PSD.
    """
    try:
        if metrics is None:
            from psd2plp.psd.fontfiles import font_metrics

            metrics = font_metrics(str(font_path))
        if ink is None:
            ink = _pil_ink(font_path, em)
            if adv is None:
                adv = _pil_adv(font_path, em)
        lines = text.split("\n")
        units = tracking_units(tracking)
        ls_px = units * LETTER_UNIT_EM * em
        boxes, advs = [], []
        for ln in lines:
            bb = ink(ln) if ln.strip() else None
            if bb is None:
                boxes.append(None)
                advs.append(0.0)
                continue
            bb = (bb[0], bb[1], bb[2] + ls_px * (len(ln) - 1), bb[3])
            a = adv(ln) if adv else bb[2] + bb[0]
            boxes.append(bb)
            advs.append(a + ls_px * len(ln))
    except Exception:
        return None
    real = [b for b in boxes if b is not None]
    if not real:
        return None
    widest = max(real, key=lambda b: b[2] - b[0])
    first_i = next(i for i, b in enumerate(boxes) if b is not None)
    last_i = max(i for i, b in enumerate(boxes) if b is not None)
    x0, y0, x1, y1 = bbox
    pad = PAD_CONTAINER / scale
    ymax = metrics["yMax"]
    ymin = metrics.get("yMin", -metrics["descent"])
    line_units, pitch_px = 0, 0.0
    if len(lines) > 1:
        default_pitch = (metrics["ascent"] + metrics["descent"] + metrics["gap"]) * em
        pitch = AUTO_LEADING * em if (auto_leading or not leading) else float(leading)
        line_units = int(round((pitch - default_pitch) * scale))
        pitch_px = default_pitch + line_units / scale

    if abs(rotation_deg) >= ROTATION_EPS:
        wb = max(advs) + 2 * pad + BOX_W_EXTRA_EM * em
        hb = (ymax - ymin) * em + (len(lines) - 1) * pitch_px + BOX_H_EXTRA_EM * em
        top = ymax * em + first_i * pitch_px + boxes[first_i][1]
        bottom = ymax * em + last_i * pitch_px + boxes[last_i][3]
        dx = pad + (widest[0] + widest[2]) / 2.0 - wb / 2.0
        dy = (top + bottom) / 2.0 - hb / 2.0
        t = math.radians(rotation_deg)
        rx = dx * math.cos(t) - dy * math.sin(t)
        ry = dx * math.sin(t) + dy * math.cos(t)
        cx = (x0 + x1) / 2.0 - rx
        cy = (y0 + y1) / 2.0 - ry
        box_x, box_y, rot = cx - wb / 2.0, cy - hb / 2.0, float(rotation_deg)
    else:
        box_y = y0 - (ymax * em + boxes[first_i][1])
        if justification == "left":
            box_x = x0 - pad - widest[0]
        elif justification == "right":
            box_x = x1 - pad - widest[2]
        else:
            box_x = (x0 + x1) / 2.0 - pad - (widest[0] + widest[2]) / 2.0
        rot = 0.0
    return {
        "x": box_x * scale,
        "y": box_y * scale,
        "max_width": -1,
        "alignment": ALIGN.get(justification, ALIGN["left"]),
        "rotation": rot,
        "letter_spacing": units,
        "line_spacing": line_units,
    }
