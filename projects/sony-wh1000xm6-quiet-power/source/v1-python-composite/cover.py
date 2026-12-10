"""Covers: Douyin 9:16 (1080x1920) and Xiaohongshu 3:4 (1080x1440)."""
import os, numpy as np, cv2
from PIL import Image
import fx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = fx.load(os.path.join(ROOT, "03_关键帧", "K09_主视觉.png"))
city = fx.load(os.path.join(ROOT, "03_关键帧", "K02_噪音之城.png"))


def save(f, name):
    Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).save(os.path.join(ROOT, "07_成片", name), quality=95)


# ---- 9:16
f = fx.camera(src, 1.06, 0.52, 0.55)
f = fx.grade(f, contrast=1.06, sat=1.06)
f = fx.onomatopoeia(f, "BEEP!", (230, 1560), size=150, fill=(60, 230, 255), extrude=(20, 90, 200), rot=-12)
f = fx.onomatopoeia(f, "HONK!", (850, 1650), size=130, fill=(255, 214, 10), extrude=(225, 35, 35), rot=9)
f = fx.text_plain(f, "噪音是反派", (fx.W / 2, 250), size=150, fill=(255, 255, 255), fontpath=fx.FONT_HEAVY, stroke=6, stroke_fill=(0, 0, 0))
f = fx.text_plain(f, "降噪是超能力", (fx.W / 2, 440), size=150, fill=(255, 214, 10), fontpath=fx.FONT_HEAVY, stroke=6, stroke_fill=(0, 0, 0))
f = fx.text_plain(f, "SONY WH-1000XM6 · 美漫风 AI 概念广告", (fx.W / 2, 590), size=40, fill=(235, 235, 235), fontpath=fx.FONT_SANS_B)
f = fx.misregister(f, 2)
f = fx.vignette(f, 0.25)
save(f, "封面_9x16.jpg")

# ---- 3:4
W34, H34 = 1080, 1440
g = fx.camera(src, 1.0, 0.52, 0.505, out=(W34, H34))
g = fx.grade(g, contrast=1.06, sat=1.06)
# draw onto a 1080x1920 canvas helper is fixed-size, so compose on a padded canvas then crop
canvas = np.zeros((fx.H, fx.W, 3), np.float32)
canvas[: H34] = g
canvas = fx.text_plain(canvas, "让耳机当超级英雄", (fx.W / 2, 175), size=112, fill=(255, 214, 10), fontpath=fx.FONT_HEAVY, stroke=6, stroke_fill=(0, 0, 0))
canvas = fx.text_plain(canvas, "AI 做的索尼耳机广告 全程没开 AE", (fx.W / 2, 315), size=48, fill=(255, 255, 255), fontpath=fx.FONT_SANS_B, stroke=3, stroke_fill=(0, 0, 0))
canvas = fx.onomatopoeia(canvas, "KA-CHUNK!", (760, 1300), size=110, fill=(255, 214, 10), extrude=(225, 35, 35), rot=-8)
g = fx.vignette(canvas, 0.2)[:H34]
save(g, "封面_3x4.jpg")
print("covers ok")
