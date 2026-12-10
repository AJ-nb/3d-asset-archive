# Contact sheet of rendered stills: python scripts/sheet.py out.jpg 0,30,200 [cols] [width]
import sys
from PIL import Image, ImageDraw
out = sys.argv[1]
frames = [int(x) for x in sys.argv[2].split(",")]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
w = int(sys.argv[4]) if len(sys.argv) > 4 else 360
h = int(w * 16 / 9)
rows = (len(frames) + cols - 1) // cols
m = Image.new("RGB", (cols * w, rows * h), "black")
d = ImageDraw.Draw(m)
for i, f in enumerate(frames):
    im = Image.open(f"out/stills/f{f:04d}.png").convert("RGB").resize((w, h))
    x, y = (i % cols) * w, (i // cols) * h
    m.paste(im, (x, y))
    d.rectangle([x, y, x + 62, y + 22], fill="black")
    d.text((x + 4, y + 4), str(f), fill="white")
m.save(out, quality=88)
