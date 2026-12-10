from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import math, random
random.seed(3)
F = lambda n, z: ImageFont.truetype("C:/Windows/Fonts/" + n, z)
S = 2  # supersample
FW, FH = 540, 960
def vgrad(w, h, stops):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        for i in range(len(stops) - 1):
            (p0, c0), (p1, c1) = stops[i], stops[i + 1]
            if p0 <= t <= p1:
                k = (t - p0) / (p1 - p0 or 1); col = tuple(int(a + (b - a) * k) for a, b in zip(c0, c1)); break
        d.line([(0, y), (w, y)], fill=col)
    return im
def glow(im, box, col, r, a=180):
    o = Image.new("RGBA", im.size); ImageDraw.Draw(o).ellipse(box, fill=col + (a,))
    o = o.filter(ImageFilter.GaussianBlur(r)); im.paste(o, (0, 0), o)
def ridge(d, base, amp, freq, phase, col, w=FW, h=FH):
    pts = [(x, base + amp * math.sin(x / freq + phase) + amp * 0.4 * math.sin(x / (freq * 0.37) + phase * 2)) for x in range(0, w + 6, 6)]
    d.polygon([(0, h)] + pts + [(w, h)], fill=col)
def caption(im, words, hi, y, size=46):
    d = ImageDraw.Draw(im); f = F("segoeuib.ttf", size); sp = 14
    ws = [f.getlength(w) for w in words]; x = (FW - sum(ws) - sp * (len(words) - 1)) / 2
    for i, w in enumerate(words):
        if i == hi:
            d.rounded_rectangle([x - 10, y - size * 0.72, x + ws[i] + 10, y + size * 0.5], 10, fill=(255, 196, 60))
            d.text((x, y), w, font=f, fill=(24, 18, 12), anchor="ls")
        else:
            d.text((x, y), w, font=f, fill=(255, 250, 242), anchor="ls", stroke_width=4, stroke_fill=(0, 0, 0))
        x += ws[i] + sp
# 1 golden hour coast + karaoke caption
a = vgrad(FW, FH, [(0, (32, 40, 78)), (0.45, (238, 128, 84)), (0.62, (255, 196, 120)), (1, (40, 34, 52))])
glow(a, [170, 470, 370, 670], (255, 220, 160), 40, 200); ImageDraw.Draw(a).ellipse([215, 515, 325, 625], fill=(255, 236, 196))
d = ImageDraw.Draw(a); d.rectangle([0, 600, FW, FH], fill=(34, 40, 70))
for i in range(40):
    y = 610 + i * 9; w = 120 - i * 2.2 + random.randint(-10, 10)
    d.line([(270 - w / 2, y), (270 + w / 2, y)], fill=(255, 214, 160), width=3)
ridge(d, 590, 18, 70, 1.0, (52, 38, 60), FW, 610)
caption(a, ["golden", "hour", "hits"], 1, 840)
# 2 misty mountain layers, cinematic bars + title
b = vgrad(FW, FH, [(0, (196, 214, 210)), (0.5, (150, 176, 178)), (1, (40, 58, 64))]); d = ImageDraw.Draw(b)
glow(b, [300, 150, 460, 310], (255, 246, 220), 30, 230)
for i, (base, col) in enumerate([(420, (128, 152, 156)), (520, (98, 122, 128)), (620, (70, 92, 100)), (730, (44, 62, 70)), (840, (24, 36, 42))]):
    ridge(d, base, 40 - i * 4, 90 - i * 8, i * 1.7, col)
    if i < 4:
        m = Image.new("RGBA", b.size); ImageDraw.Draw(m).rectangle([0, base + 30, FW, base + 80], fill=(230, 236, 232, 90)); b.paste(m, (0, 0), m.filter(ImageFilter.GaussianBlur(20)))
d = ImageDraw.Draw(b); d.rectangle([0, 0, FW, 110], fill=(8, 8, 10)); d.rectangle([0, FH - 110, FW, FH], fill=(8, 8, 10))
d.text((FW / 2, 200), "N O R T H B O U N D", font=F("georgia.ttf", 34), fill=(30, 40, 44), anchor="mm")
# 3 epic trailer: original wanderer silhouette, crimson moon, slash
c = vgrad(FW, FH, [(0, (30, 8, 12)), (0.55, (70, 14, 18)), (1, (10, 6, 8))])
glow(c, [100, 180, 440, 520], (200, 40, 34), 60, 200); d = ImageDraw.Draw(c); d.ellipse([150, 230, 390, 470], fill=(196, 42, 36))
ridge(d, 760, 14, 80, 0.3, (12, 8, 10))
sx, sy = 270, 770
d.polygon([(sx - 70, sy), (sx - 40, sy - 210), (sx + 36, sy - 210), (sx + 90, sy - 20), (sx + 60, sy)], fill=(12, 8, 10))
d.polygon([(sx - 75, sy - 252), (sx + 75, sy - 252), (sx, sy - 300)], fill=(12, 8, 10))
d.ellipse([sx - 24, sy - 262, sx + 24, sy - 214], fill=(12, 8, 10))
d.polygon([(sx + 80, sy - 40), (sx + 160, sy - 10), (sx + 90, sy - 20)], fill=(12, 8, 10))
d.line([(sx - 50, sy - 160), (sx - 170, sy - 330)], fill=(12, 8, 10), width=8)
sl = Image.new("RGBA", c.size); ImageDraw.Draw(sl).line([(0, 900), (FW, 560)], fill=(255, 110, 80, 255), width=10)
c.paste(sl, (0, 0), sl.filter(ImageFilter.GaussianBlur(10))); ImageDraw.Draw(c).line([(0, 900), (FW, 560)], fill=(255, 236, 226), width=3)
ImageDraw.Draw(c).text((FW / 2, 110), "T H E   L A S T   O A T H", font=F("georgia.ttf", 28), fill=(240, 226, 214), anchor="mm")
# 4 product: amber perfume bottle on black with gold rim light
e = vgrad(FW, FH, [(0, (22, 18, 16)), (1, (6, 6, 6))]); glow(e, [120, 300, 420, 760], (190, 120, 40), 80, 150)
d = ImageDraw.Draw(e)
d.rounded_rectangle([180, 420, 360, 720], 26, fill=(150, 78, 20)); d.rounded_rectangle([196, 436, 344, 704], 20, fill=(196, 112, 32))
d.rectangle([236, 360, 304, 420], fill=(210, 172, 100)); d.rounded_rectangle([220, 320, 320, 366], 8, fill=(26, 22, 18), outline=(222, 186, 112), width=2)
d.line([(206, 450), (206, 690)], fill=(255, 220, 160), width=5)
d.ellipse([130, 712, 410, 744], fill=(40, 30, 22))
d.text((FW / 2, 820), "AMBER  NO. 7", font=F("georgia.ttf", 40), fill=(226, 192, 124), anchor="mm")
d.text((FW / 2, 866), "N E W   C O L L E C T I O N", font=F("georgia.ttf", 18), fill=(180, 170, 150), anchor="mm")
# 5 city night, rain glints, retro date
g = vgrad(FW, FH, [(0, (18, 22, 40)), (0.6, (44, 40, 70)), (1, (16, 14, 22))]); d = ImageDraw.Draw(g)
x = 0
while x < FW:
    w = random.randint(50, 110); h = random.randint(260, 600); col = (22 + random.randint(0, 10), 22, 36)
    d.rectangle([x, FH - 140 - h, x + w, FH - 140], fill=col)
    for wy in range(FH - 120 - h, FH - 160, 26):
        for wx in range(x + 10, x + w - 12, 20):
            if random.random() < 0.4: d.rectangle([wx, wy, wx + 8, wy + 12], fill=(255, 196, 110))
    x += w + 4
d.rectangle([0, FH - 140, FW, FH], fill=(14, 12, 20))
for _ in range(120):
    rx, ry = random.randint(0, FW), random.randint(0, FH); d.line([(rx, ry), (rx - 6, ry + 26)], fill=(170, 180, 210), width=1)
px = g.load()
for _ in range(60000):
    xx, yy = random.randrange(FW), random.randrange(FH); v = random.randint(-16, 16); r, gg, bb = px[xx, yy]
    px[xx, yy] = (max(0, min(255, r + v)), max(0, min(255, gg + v)), max(0, min(255, bb + v)))
d.text((FW - 30, FH - 60), "'98  07  14", font=F("consola.ttf", 30), fill=(255, 150, 60), anchor="rm")
frames = [(a, "Karaoke Talk"), (b, "Cinematic"), (c, "Epic Trailer"), (e, "Luxury Gold"), (g, "Retro Film")]

import os; G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frames") + "/"
def load(n):
    im = Image.open(G + n + ".jpg").convert("RGB"); return im.resize((FW, FH), Image.LANCZOS)
a = load("talk"); caption(a, ["this", "changed", "everything"], 1, 820, 42)
b = load("cinematic"); d = ImageDraw.Draw(b); d.rectangle([0, 0, FW, 100], fill=(6, 6, 8)); d.rectangle([0, FH-100, FW, FH], fill=(6, 6, 8))
d.text((FW/2, FH-52), "N O R T H B O U N D", font=F("georgia.ttf", 30), fill=(240, 232, 218), anchor="mm")
c = load("trailer"); d = ImageDraw.Draw(c); d.text((FW/2, 860), "T H E   L A S T   O A T H", font=F("georgia.ttf", 30), fill=(244, 234, 222), anchor="mm", stroke_width=2, stroke_fill=(20, 6, 6))
e = load("luxury"); d = ImageDraw.Draw(e); d.text((FW/2, 850), "AMBER  NO. 7", font=F("georgia.ttf", 42), fill=(228, 196, 128), anchor="mm", stroke_width=2, stroke_fill=(10, 8, 6))
g = load("retro"); d = ImageDraw.Draw(g); d.text((FW-30, FH-50), "'98  07  14", font=F("consola.ttf", 32), fill=(255, 150, 60), anchor="rm")
fo = load("food"); caption(fo, ["crispy.", "golden."], 1, 840, 44)
frames = [(fo, "Food Close-up"), (a, "Karaoke Talk"), (b, "Cinematic"), (c, "Epic Trailer"), (e, "Luxury Gold"), (g, "Retro Film")]

# ---- canvas
W, H = 2400, 1100
can = vgrad(W, H, [(0, (24, 20, 22)), (1, (12, 10, 12))]).convert("RGBA")
glow_l = Image.new("RGBA", (W, H)); ImageDraw.Draw(glow_l).ellipse([1100, 200, 2500, 1300], fill=(140, 40, 30, 70)); can.alpha_composite(glow_l.filter(ImageFilter.GaussianBlur(200)))
# phones fanned
fw, fh = 280, 498; cx, cy = 1745, 500
angles = [-15, -9, -3, 3, 9, 15]; offs = [-450, -275, -100, 85, 260, 430]; order = [0, 5, 1, 4, 2, 3]
for i in order:
    fr, _ = frames[i]
    ph = Image.new("RGBA", (fw + 24, fh + 24), (0, 0, 0, 0)); pd = ImageDraw.Draw(ph)
    pd.rounded_rectangle([0, 0, fw + 23, fh + 23], 44, fill=(16, 14, 16))
    scr = fr.resize((fw, fh), Image.LANCZOS); m = Image.new("L", (fw, fh)); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], 34, fill=255)
    ph.paste(scr, (12, 12), m); pd.rounded_rectangle([fw / 2 - 40, 22, fw / 2 + 40, 36], 7, fill=(16, 14, 16))
    pd.rounded_rectangle([0, 0, fw + 23, fh + 23], 44, outline=(70, 64, 66), width=2)
    rot = ph.rotate(-angles[i], resample=Image.BICUBIC, expand=True)
    dy = abs(offs[i]) * 0.16 + (-20 if i == 3 else 30)
    px_, py_ = int(cx + offs[i] - rot.width / 2), int(cy + dy - rot.height / 2)
    sh = Image.new("RGBA", (W, H)); shm = rot.split()[3].point(lambda v: int(v * 0.6))
    sh.paste((0, 0, 0, 255), (px_ + 18, py_ + 34), shm); can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    can.alpha_composite(rot, (px_, py_))
# timeline strip
d = ImageDraw.Draw(can); ty = 930
d.rounded_rectangle([1130, ty, 2290, ty + 120], 18, fill=(30, 26, 28), outline=(64, 58, 60), width=2)
cols = [(214, 120, 70), (120, 150, 150), (180, 44, 40), (200, 150, 70), (90, 84, 130), (214, 120, 70), (180, 44, 40)]
x = 1150
for i, wdt in enumerate([150, 110, 190, 120, 160, 130, 200]):
    d.rounded_rectangle([x, ty + 16, x + wdt - 6, ty + 52], 8, fill=cols[i]); x += wdt
for k in range(0, 1120, 6):
    amp = 6 + 22 * abs(math.sin(k / 37) * math.sin(k / 11.3)) + (14 if k % 125 < 6 else 0)
    d.line([(1150 + k, ty + 86 - amp / 2), (1150 + k, ty + 86 + amp / 2)], fill=(150, 142, 136), width=3)
for k in range(0, 1120, 125): d.ellipse([1150 + k - 4, ty + 104, 1150 + k + 4, ty + 112], fill=(255, 196, 60))
d.line([(1750, ty - 10), (1750, ty + 130)], fill=(255, 92, 70), width=4); d.polygon([(1740, ty - 18), (1760, ty - 18), (1750, ty - 4)], fill=(255, 92, 70))
# copy
d.text((130, 200), "REEL MAKER  ·  CLAUDE CODE SKILL", font=F("segoeuib.ttf", 28), fill=(255, 140, 100))
d.text((124, 250), "Raw clips in.", font=F("georgiab.ttf", 104), fill=(244, 238, 228))
d.text((124, 380), "Finished reel out.", font=F("georgiab.ttf", 104), fill=(244, 238, 228))
d.text((130, 550), "21 one-tap templates for 9:16 reels and 16:9 trailers.", font=F("segoeui.ttf", 36), fill=(190, 182, 174))
d.text((130, 600), "Beat-synced cuts, word-timed captions, voiceover, grading.", font=F("segoeui.ttf", 36), fill=(190, 182, 174))
x = 130
for t in ["21 templates", "60 fps", "Beat sync", "Karaoke captions"]:
    f = F("segoeuib.ttf", 28); w = f.getlength(t)
    d.rounded_rectangle([x, 700, x + w + 44, 756], 28, outline=(110, 100, 98), width=2); d.text((x + 22, 728), t, font=f, fill=(226, 218, 208), anchor="lm"); x += w + 64
# grain
gr = Image.effect_noise((W, H), 18).convert("L").point(lambda v: v)
can = Image.composite(can, Image.new("RGBA", (W, H), (0, 0, 0, 255)), gr.point(lambda v: 245 + (v - 128) // 12))
can.convert("RGB").save("assets/banner.png", optimize=True)
print("ok")
