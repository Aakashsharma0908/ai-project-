#!/usr/bin/env python3
"""YouTube thumbnails for the Samatva v4 film (1280x720 JPG), from clean 4K frames.

  python3 -I scripts/thumbnail_v4.py      -> thumbnails/Samatva_thumb_A.jpg, _B.jpg
A: the man with his phone | Krishna, "हिसाब रखना छोड़ दो"
B: Krishna close-up, "दिल किसने तोड़ा?"
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = "thumbnails"
os.makedirs(OUT, exist_ok=True)
W, H = 1280, 720
FD = "/usr/share/fonts/truetype/noto/"
GOLD, CREAM = (236, 190, 98), (242, 232, 213)


def frame(n, t=2.5):
    p = f"build/shorts/thumb_src_{n:02d}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"build/v4/shot{n:02d}_2160.mp4",
                    "-frames:v", "1", p], check=True)
    return Image.open(p).convert("RGB")


def crop_to(img, cx, w, h, cy=0.5, zoom=1.0):
    """crop around (cx, cy) fractions to aspect w:h, then resize to w x h"""
    ih = img.height / zoom
    iw = ih * w / h
    x0 = min(max(cx * img.width - iw / 2, 0), img.width - iw)
    y0 = min(max(cy * img.height - ih / 2, 0), img.height - ih)
    return img.crop((int(x0), int(y0), int(x0 + iw), int(y0 + ih))).resize((w, h), Image.LANCZOS)


def grad(w, h, stops, horizontal=False):
    """alpha mask from a list of (pos 0..1, alpha 0..255)"""
    m = Image.new("L", (w, h))
    n = w if horizontal else h
    px = []
    for i in range(n):
        u = i / (n - 1)
        for (p0, a0), (p1, a1) in zip(stops, stops[1:]):
            if p0 <= u <= p1:
                px.append(int(a0 + (a1 - a0) * (u - p0) / max(p1 - p0, 1e-6)))
                break
    line = Image.new("L", (n, 1))
    line.putdata(px)
    return line.resize((w, h)) if horizontal else line.resize((h, 1)).rotate(-90, expand=True).resize((w, h))


def text(d, xy, s, size, fill, font="NotoSerifDevanagari-Bold.ttf", anchor="ms", stroke=0, glow=None, base=None):
    f = ImageFont.truetype(FD + font, size)
    if glow is not None and base is not None:
        g = Image.new("L", base.size)
        ImageDraw.Draw(g).text(xy, s, font=f, fill=255, anchor=anchor, stroke_width=size // 10)
        g = g.filter(ImageFilter.GaussianBlur(size / 5))
        base.paste(Image.new("RGB", base.size, glow), (0, 0), g.point(lambda v: int(v * 0.85)))
        d = ImageDraw.Draw(base)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(10, 8, 20))
    return d


def finish(img, path):
    img = ImageEnhance.Contrast(img).enhance(1.06)
    img.save(path, quality=92, optimize=True)
    print("wrote", path, os.path.getsize(path) // 1024, "KB")


def thumb_a():
    man = crop_to(frame(2, 3.5), 0.52, 700, H, cy=0.45, zoom=1.12)
    man = ImageEnhance.Brightness(man).enhance(1.15)
    kr = crop_to(frame(11, 3.0), 0.60, 700, H, cy=0.42, zoom=1.10)
    kr = ImageEnhance.Brightness(kr).enhance(1.12)
    img = Image.new("RGB", (W, H))
    img.paste(man, (0, 0))
    img.paste(kr, (W - 700, 0), grad(700, H, [(0, 0), (0.17, 255), (1, 255)], horizontal=True))
    # soft gold light where the two worlds meet
    glow = Image.new("L", (W, H))
    ImageDraw.Draw(glow).ellipse((560, 40, 760, 560), fill=110)
    img.paste(Image.new("RGB", (W, H), (255, 196, 110)), (0, 0), glow.filter(ImageFilter.GaussianBlur(70)))
    # dark band for the words
    img.paste(Image.new("RGB", (W, H), (6, 6, 22)), (0, 0),
              grad(W, H, [(0, 0), (0.55, 0), (0.78, 200), (1, 235)]))
    d = ImageDraw.Draw(img)
    d = text(d, (W // 2, 555), "जब अपने ही साथ न दें…", 46, CREAM, "NotoSansDevanagari-Bold.ttf", stroke=2)
    text(d, (W // 2, 668), "हिसाब रखना छोड़ दो", 104, GOLD, stroke=3, glow=(120, 60, 0), base=img)
    finish(img, f"{OUT}/Samatva_thumb_A.jpg")


def thumb_b():
    kr = crop_to(frame(12, 3.0), 0.40, W, H, cy=0.45, zoom=1.0)
    kr = ImageEnhance.Brightness(kr).enhance(1.12)
    img = kr.copy()
    img.paste(Image.new("RGB", (W, H), (6, 6, 22)), (0, 0),
              grad(W, H, [(0, 0), (0.50, 0), (0.80, 215), (1, 235)], horizontal=True))
    d = ImageDraw.Draw(img)
    d = text(d, (1050, 250), "दिल किसने", 92, CREAM, stroke=3, anchor="ms")
    d = text(d, (1050, 370), "तोड़ा?", 120, GOLD, stroke=3, anchor="ms", glow=(120, 60, 0), base=img)
    text(d, (1050, 470), "श्री कृष्ण का उत्तर", 46, CREAM, "NotoSansDevanagari-Bold.ttf", stroke=2)
    finish(img, f"{OUT}/Samatva_thumb_B.jpg")


if __name__ == "__main__":
    thumb_a()
    thumb_b()
