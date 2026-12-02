"""Placement d'un texte PSD dans une boite de texte PixelLab, avec la vraie police.

Constantes mesurees dans PixelLab (planches CALIB1 a CALIB5 et CALIB4B) :
  - la ligne de base est a  haut_de_boite + yMax * em  (yMax = boite globale de la police, table head) ;
  - la boite a une marge gauche fixe d'environ 5,7 px du conteneur (8,7 px a l'echelle 1080) ;
  - la boite s'ajuste a la ligne la plus large : textMaxWidth ne l'elargit pas, l'alignement agit donc
    seulement entre les lignes d'un meme texte ;
  - un cran de textLetterSpacing vaut 0,0097 em ; un cran de textLineSpacing vaut 1 px du conteneur ;
    l'interligne par defaut est (ascendante + descendante + ecart hhea) * em.
"""
from __future__ import annotations

PAD_CONTAINER = 5.7
LETTER_UNIT_EM = 0.0097
ALIGN = {"left": 8388659, "center": 17, "right": 53}
ROTATION_EPS = 0.5
AUTO_LEADING = 1.2  # interligne automatique de Photoshop (120 % du corps)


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


def place_text_with_font(*, text, font_path, em, scale, bbox, justification, rotation_deg=0.0,
                         tracking=0, leading=None, auto_leading=True, metrics=None, ink=None):
    """Retourne {x, y, max_width, alignment, rotation, letter_spacing, line_spacing} (px du conteneur) ou None.

    bbox : boite de l'encre dans le PSD (px du PSD) ; em : taille em en px du PSD ; scale : conteneur / PSD.
    Les textes tournes ne sont pas traites ici (None).
    """
    if abs(rotation_deg) >= ROTATION_EPS:
        return None
    try:
        if metrics is None:
            from psd2plp.psd.fontfiles import font_metrics

            metrics = font_metrics(str(font_path))
        if ink is None:
            ink = _pil_ink(font_path, em)
        lines = text.split("\n")
        units = tracking_units(tracking)
        ls_px = units * LETTER_UNIT_EM * em
        boxes = []
        for ln in lines:
            bb = ink(ln) if ln.strip() else None
            if bb is not None:
                bb = (bb[0], bb[1], bb[2] + ls_px * (len(ln) - 1), bb[3])
            boxes.append(bb)
    except Exception:
        return None
    real = [b for b in boxes if b is not None]
    if not real:
        return None
    widest = max(real, key=lambda b: b[2] - b[0])
    first = real[0]
    x0, y0, x1, _y1 = bbox
    pad = PAD_CONTAINER / scale
    box_y = y0 - (metrics["yMax"] * em + first[1])
    if justification == "left":
        box_x = x0 - pad - widest[0]
    elif justification == "right":
        box_x = x1 - pad - widest[2]
    else:
        box_x = (x0 + x1) / 2.0 - pad - (widest[0] + widest[2]) / 2.0
    line_units = 0
    if len(lines) > 1:
        default_pitch = (metrics["ascent"] + metrics["descent"] + metrics["gap"]) * em
        pitch = AUTO_LEADING * em if (auto_leading or not leading) else float(leading)
        line_units = int(round((pitch - default_pitch) * scale))
    return {
        "x": box_x * scale,
        "y": box_y * scale,
        "max_width": -1,
        "alignment": ALIGN.get(justification, ALIGN["left"]),
        "rotation": 0.0,
        "letter_spacing": units,
        "line_spacing": line_units,
    }
