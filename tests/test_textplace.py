import pytest

from psd2plp.psd import fontfiles
from psd2plp.psd import textplace as tp

SCALE = 0.5
METRICS = {"yMax": 1.0, "ascent": 0.9, "descent": 0.3, "gap": 0.0}


def fake_ink(line):
    return (2.0, -70.0, 2.0 + 20.0 * len(line), 0.0)


def place(just, bbox=(100, 200, 400, 270), text="ABCDEFGHIJ", **kw):
    return tp.place_text_with_font(text=text, font_path="x.ttf", em=100.0, scale=SCALE, bbox=bbox,
                                   justification=just, metrics=METRICS, ink=fake_ink, **kw)


def test_baseline_uses_ymax_and_left_margin():
    g = place("left")
    assert g["x"] == pytest.approx((100 - tp.PAD_CONTAINER / SCALE - 2.0) * SCALE)
    assert g["y"] == pytest.approx((200 - (1.0 * 100 - 70.0)) * SCALE)
    assert g["max_width"] == -1 and g["alignment"] == tp.ALIGN["left"]


def test_right_and_center_anchor_the_ink_edge():
    pad = tp.PAD_CONTAINER / SCALE
    assert place("right")["x"] == pytest.approx((400 - pad - 202.0) * SCALE)
    assert place("center")["x"] == pytest.approx((250 - pad - 102.0) * SCALE)
    assert place("center")["alignment"] == tp.ALIGN["center"]


def test_rotated_text_is_left_to_the_caller():
    assert place("left", rotation_deg=5.0) is None


def test_tracking_and_leading_units():
    assert tp.tracking_units(-30) == -3
    assert tp.tracking_units(None) == 0
    assert place("left", text="AB\nCD")["line_spacing"] == 0
    assert place("left", text="AB\nCD", leading=150.0, auto_leading=False)["line_spacing"] == 15


def test_resolve_font_file_matches_postscript_names(tmp_path, monkeypatch):
    (tmp_path / "PlusJakartaSans-Bold.ttf").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "Foo.otf").write_bytes(b"x")
    monkeypatch.setenv("PSD2PLP_FONT_DIRS", str(tmp_path))
    fontfiles.font_index.cache_clear()
    try:
        assert fontfiles.resolve_font_file("PlusJakartaSans-Bold").name == "PlusJakartaSans-Bold.ttf"
        assert fontfiles.resolve_font_file("Foo-Regular").name == "Foo.otf"
        assert fontfiles.resolve_font_file("Missing-Bold") is None
    finally:
        fontfiles.font_index.cache_clear()
