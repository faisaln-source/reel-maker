"""Trailer thumbnail: python thumbnail.py frame.png out.jpg "TITLE WORDS" "FAN TRAILER" serif.ttf bold.ttf"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
src, out, title, label, fnt, fntb = sys.argv[1:7]
im = Image.open(src).convert("RGB").resize((1920, 1080), Image.LANCZOS); W, H = im.size
im = ImageEnhance.Sharpness(ImageEnhance.Contrast(im).enhance(1.25)).enhance(1.4)
m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([W*.45, H*.35, W*1.35, H*1.4], fill=170)
im = Image.composite(ImageChops.screen(im, Image.new("RGB", im.size, (120, 10, 14))), im, m.filter(ImageFilter.GaussianBlur(160)))
g = Image.new("L", (1, H)); [g.putpixel((0, y), int(200*max(0, (y-H*.5)/(H*.5))**1.3)) for y in range(H)]
im.paste((0, 0, 0), (0, 0), g.resize(im.size))
sl = Image.new("RGBA", im.size); ImageDraw.Draw(sl).line([(W*.3, H*.98), (W*.98, H*.06)], fill=(255, 70, 50, 255), width=7)
core = Image.new("RGBA", im.size); ImageDraw.Draw(core).line([(W*.3, H*.98), (W*.98, H*.06)], fill=(255, 235, 220, 255), width=3)
for L in (sl.filter(ImageFilter.GaussianBlur(18)),)*2 + (core,): im.paste(L, (0, 0), L)
txt = Image.new("RGBA", im.size); d = ImageDraw.Draw(txt); col = (245, 240, 230, 255)
big, sm, tr, gap = ImageFont.truetype(fnt, 150), ImageFont.truetype(fnt, 106), 22, 80
words = [(w[0], w[1:]) for w in title.upper().split()]
wl = lambda f, s: sum(f.getlength(c) for c in s) + tr*max(0, len(s)-1)
x = (W - sum(big.getlength(a)+tr+wl(sm, b) for a, b in words) - gap*(len(words)-1)) / 2
for a, b in words:
    d.text((x, 800), a, font=big, fill=col, anchor="ls"); x += big.getlength(a)+tr
    for c in b: d.text((x, 800), c, font=sm, fill=col, anchor="ls"); x += sm.getlength(c)+tr
    x += gap-tr
lf = ImageFont.truetype(fntb, 64); bw = lf.getlength(label)+90; bx = (W-bw)/2
d.rectangle([bx, 850, bx+bw, 958], fill=(150, 14, 18, 235), outline=col, width=4)
d.text((W/2, 906), label, font=lf, fill=col, anchor="mm")
im.paste((0, 0, 0), (0, 0), txt.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v*.8)))
im.paste(txt, (0, 0), txt); im.save(out, quality=95, subsampling=0)
