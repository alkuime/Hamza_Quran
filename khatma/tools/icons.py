import math, sys
from PIL import Image, ImageDraw
def star(d, cx, cy, r, fill):
    for rot in (0, 45):
        pts = []
        for i in range(4):
            a = math.radians(rot + 90 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        # مربع مدوّر بزاوية
        sq = [(cx + r*math.cos(math.radians(rot+45+90*i)), cy + r*math.sin(math.radians(rot+45+90*i))) for i in range(4)]
        d.polygon(sq, fill=fill)
def make(size, pad, path):
    im = Image.new('RGB', (size, size), '#0F3D3E'); d = ImageDraw.Draw(im)
    c = size / 2; r = (size / 2 - pad) * 0.62
    star(d, c, c, r, '#C9A24A')
    star(d, c, c, r * 0.72, '#0F3D3E')
    d.ellipse([c - r*0.34, c - r*0.34, c + r*0.34, c + r*0.34], fill='#FBF7EE')
    im.save(path)
out = sys.argv[1]
make(192, 18, f'{out}/icon-192.png'); make(512, 48, f'{out}/icon-512.png'); make(512, 110, f'{out}/icon-maskable-512.png')
