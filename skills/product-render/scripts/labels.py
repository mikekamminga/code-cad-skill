#!/usr/bin/env python3
"""Draw the labels on a still: labels.py out/render/anatomy.labels.json -> anatomy_labelled.png

The .labels.json comes from the render: where each label's point landed in the picture.
Needs Pillow (pip install pillow).
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = ["/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/segoeui.ttf"]
SS = 2                                             # draw at twice the size, then shrink: smooth lines


def font(size, bold=False):
    for f in FONTS:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size, index=(1 if bold and f.endswith(".ttc") else 0))
            except OSError:
                continue
    return ImageFont.load_default()


def main(path):
    spec = json.load(open(path))
    stem = path[:-len(".labels.json")]
    img = Image.open(stem + ".png").convert("RGBA")
    W, H = img.size
    over = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    ink = (245, 245, 245, 255) if spec.get("dark") else (28, 28, 30, 255)
    soft = (200, 200, 200, 255) if spec.get("dark") else (95, 95, 100, 255)
    f1, f2, f0 = font(int(H * 0.024 * SS), True), font(int(H * 0.0165 * SS)), font(int(H * 0.042 * SS), True)
    pad, gap = W * 0.035 * SS, H * 0.085 * SS
    if spec.get("title"):
        d.text((pad, pad * 0.8), spec["title"], font=f0, fill=ink)
    rows = [dict(r, x=r["x"] * SS, y=r["y"] * SS) for r in spec["labels"]]
    for r in rows:
        r["side"] = r.get("side") or ("left" if r["x"] < W * SS / 2 else "right")
    for side in ("left", "right"):
        col = sorted([r for r in rows if r["side"] == side], key=lambda r: r["y"])
        top = H * SS * (0.2 if spec.get("title") and side == "left" else 0.1)
        ys = [max(top, r["y"] - gap * 0.6) for r in col]
        for i in range(1, len(ys)):                # push down what overlaps
            ys[i] = max(ys[i], ys[i - 1] + gap)
        over_end = (ys[-1] + gap * 0.6 - H * SS * 0.95) if ys else 0
        if over_end > 0:
            ys = [y - over_end for y in ys]
        for r, ty in zip(col, ys):
            tw = max(d.textlength(r["text"], font=f1), d.textlength(r.get("note", ""), font=f2))
            tx = pad if side == "left" else W * SS - pad - tw
            d.text((tx, ty), r["text"], font=f1, fill=ink)
            if r.get("note"):
                d.text((tx, ty + H * 0.03 * SS), r["note"], font=f2, fill=soft)
            ly = ty + H * 0.015 * SS
            ex = tx + tw + pad * 0.3 if side == "left" else tx - pad * 0.3
            run = abs(r["y"] - ly)
            kx = r["x"] - run if side == "left" else r["x"] + run
            kx = max(ex, kx) if side == "left" else min(ex, kx)
            d.line([(ex, ly), (kx, ly), (r["x"], r["y"])], fill=ink, width=int(1.6 * SS), joint="curve")
            rad = H * 0.006 * SS
            d.ellipse([r["x"] - rad, r["y"] - rad, r["x"] + rad, r["y"] + rad], fill=ink,
                      outline=(255, 255, 255, 255) if not spec.get("dark") else (20, 20, 20, 255), width=int(1.2 * SS))
    out = Image.alpha_composite(img, over.resize((W, H), Image.LANCZOS))
    out.convert("RGB").save(stem + "_labelled.png")
    print("LABELS:", stem + "_labelled.png")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
