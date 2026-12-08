"""What a camera adds to a picture: a glow round bright spots, darker corners, a little grain. Pillow only.

    finish.py IN.png OUT.png [glow vignette grain]
"""
import sys

from PIL import Image, ImageChops, ImageFilter

LOOKS = {"clean": (0.0, 0.0, 0.0), "soft": (0.12, 0.2, 0.01), "film": (0.4, 0.38, 0.025)}


def finish(img, glow=0.25, vignette=0.22, grain=0.012, seed_frame=0):
    img = img.convert("RGB")
    W, H = img.size
    if glow > 0:
        small = img.resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR)
        bright = small.point(lambda v: 0 if v < 225 else int((v - 225) * 8.5))
        halo = Image.new("RGB", small.size)
        for rad, k in ((W / 400.0, 0.5), (W / 110.0, 0.3), (W / 40.0, 0.2)):      # a tight core and a wide veil
            halo = ImageChops.add(halo, bright.filter(ImageFilter.GaussianBlur(rad / 4)).point(lambda v, k=k: int(v * k)))
        halo = halo.resize((W, H), Image.BICUBIC).point(lambda v: int(v * min(1.0, glow * 2.2)))
        img = ImageChops.screen(img, halo)
    if vignette > 0:
        g = Image.radial_gradient("L").resize((int(W * 1.5), int(H * 1.5)), Image.BICUBIC)
        g = g.crop(((g.width - W) // 2, (g.height - H) // 2, (g.width - W) // 2 + W, (g.height - H) // 2 + H))
        mask = g.point(lambda v: int(255 - vignette * 255 * min(1.0, (v / 255.0) ** 2.2 * 1.6)))
        img = ImageChops.multiply(img, Image.merge("RGB", (mask, mask, mask)))
    if grain > 0:
        n = Image.effect_noise((W, H), 255 * grain * 2.0).filter(ImageFilter.GaussianBlur(0.6 * W / 1600.0))
        n = Image.merge("RGB", (n, n, n))
        img = ImageChops.overlay(img, Image.blend(Image.new("RGB", (W, H), (128, 128, 128)), n, 1.0))
    return img


if __name__ == "__main__":
    a = [float(v) for v in sys.argv[3:6]]
    finish(Image.open(sys.argv[1]), *a).save(sys.argv[2])
