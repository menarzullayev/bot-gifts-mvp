"""
Matn -> 512x512 animatsion .tgs (Lottie) custom emoji generatori.

MUHIM: Telegram .tgs da "Text" qatlami TAQIQLANGAN, shuning uchun matn
fonttools orqali VEKTOR shaklga (bezier path) aylantiriladi (FontShape).

Ishlatish:
    ./venv/bin/python emoji_gen.py            # demo + preview PNG
    from emoji_gen import make_text_tgs
"""

import os
from typing import Any

from lottie import NVector, objects
from lottie.exporters.core import export_tgs
from lottie.utils.color import Color
from lottie.utils.font import FontShape, TextJustify

OUT_DIR = os.path.join(os.getenv("GIFTS_WORKDIR", os.getcwd()), "out_emoji")
MAX_TGS = 64 * 1024  # Telegram limiti: 64 KB
TARGET = 430  # matn 512 kanvasga shu o'lchamda sig'sin (margin bilan)
DEFAULT_FONT = "DejaVu Sans"


def _fit_fontshape(text: Any, font: Any, base: Any = 300) -> Any:
    """Matnni 512 kanvasga sig'adigan o'lchamga moslab FontShape qaytaradi."""

    def build(sz: Any) -> Any:
        fs = FontShape(text, font, sz)
        fs.justify = TextJustify.Center
        fs.refresh()
        return fs

    fs = build(base)
    bb = fs.bounding_box()
    w = max(bb.x2 - bb.x1, 1.0)
    h = max(bb.y2 - bb.y1, 1.0)
    size = max(48.0, min(base * (TARGET / max(w, h)), 480.0))
    return build(size)


def make_text_tgs(
    text: Any,
    out_path: Any,
    color: Any = (1.0, 0.82, 0.12),
    font: Any = DEFAULT_FONT,
    n_frames: Any = 60,
    fps: Any = 60,
) -> Any:
    """Bitta matnли animatsion .tgs yasaydi. Fayl baytlarini qaytaradi."""
    an = objects.Animation(n_frames, fps)
    an.width = 512
    an.height = 512

    layer = objects.ShapeLayer()
    an.add_layer(layer)

    fs = _fit_fontshape(text, font)
    bb = fs.bounding_box()
    cx = (bb.x1 + bb.x2) / 2
    cy = (bb.y1 + bb.y2) / 2

    grp = objects.Group()
    grp.add_shape(fs)
    grp.add_shape(objects.Fill(Color(*color)))
    layer.add_shape(grp)

    # anchor = matn markazi; position = kanvas markazi => aniq markazda
    layer.transform.anchor_point.value = NVector(cx, cy)
    layer.transform.position.value = NVector(256, 256)

    # animatsiya: fade-in + scale puls (looped)
    op = layer.transform.opacity
    op.add_keyframe(0, 0)
    op.add_keyframe(8, 100)
    sc = layer.transform.scale
    sc.add_keyframe(0, NVector(55, 55, 100))
    sc.add_keyframe(14, NVector(112, 112, 100))
    sc.add_keyframe(26, NVector(100, 100, 100))
    sc.add_keyframe(n_frames, NVector(100, 100, 100))

    export_tgs(an, out_path)
    return os.path.getsize(out_path)


def preview_png(tgs_path: Any, png_path: Any, frame: Any = 30) -> Any:
    """.tgs -> SVG -> PNG (ImageMagick) — vizual tekshirish uchun."""
    import subprocess

    from lottie.exporters import export_svg
    from lottie.parsers.tgs import parse_tgs

    an = parse_tgs(tgs_path)
    svg = png_path + ".svg"
    export_svg(an, svg, frame=frame)
    subprocess.run(  # noqa: S603 - fixed command with a test-owned argument list, not user input
        ["convert", "-background", "none", "-resize", "256x256", svg, png_path],  # noqa: S607 - system tool on PATH by design
        check=True,
        capture_output=True,
    )
    return png_path


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    demo = ["ALI", "NODIRA", "BTC", "7", "SHOX"]
    print(f"{'MATN':<10} {'BAYT':>8} {'HOLAT':>10}")
    print("-" * 32)
    for t in demo:
        path = os.path.join(OUT_DIR, f"{t}.tgs")
        try:
            n = make_text_tgs(t, path)
            print(f"{t:<10} {n:>8} {('✅' if n <= MAX_TGS else '❌ KATTA'):>10}")
        except Exception as e:
            print(f"{t:<10}  XATO: {type(e).__name__}: {e}")
    # preview
    try:
        preview_png(os.path.join(OUT_DIR, "NODIRA.tgs"), os.path.join(OUT_DIR, "preview.png"))
        print(f"\nPreview: {OUT_DIR}/preview.png")
    except Exception as e:
        print("preview xato:", e)
