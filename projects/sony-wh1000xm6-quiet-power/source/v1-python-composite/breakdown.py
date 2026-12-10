"""Behind-the-scenes carousel (3:4, 1080x1440) for Xiaohongshu / demo."""
import os, glob, numpy as np, cv2
from PIL import Image, ImageDraw
import fx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "07_成片", "幕后拆解")
os.makedirs(OUT, exist_ok=True)
BW, BH = 1080, 1440
BG = (16, 16, 18)
Y = (255, 214, 10)


def F(path, size):
    return fx.font(path, size)


def header(d, title, sub):
    d.rectangle([0, 0, BW, 150], fill=Y)
    d.text((48, 28), title, font=F(fx.FONT_SANS_B, 56), fill=(12, 12, 12))
    d.text((50, 102), sub, font=F(fx.FONT_SANS_M, 28), fill=(40, 40, 40))


def thumb(path, w, h):
    im = Image.open(path).convert("RGB")
    return im.resize((w, h), Image.LANCZOS)


# ---- 1. keyframes overview
kf = [("K01_微距异常", "钩子"), ("K02_噪音之城", "反派"), ("K03a_折叠待命", "待命"), ("K03b_展开战斗形态", "展开"),
      ("K04_十二麦克风扫描", "侦测"), ("K05a_芯片微距", "芯片"), ("K05b_数据维度", "计算"), ("K06a_爆炸分解", "分解"),
      ("K06b_装配完成", "装配"), ("K07a_反相冲击波", "突破"), ("K07b_世界安静", "安静"), ("K08_振膜绽放", "音乐"), ("K09_主视觉", "主视觉")]
img = Image.new("RGB", (BW, BH), BG)
d = ImageDraw.Draw(img)
header(d, "13 张关键帧 同一个对话出完", "第一张当产品身份证 后面每张都引用它 外形不跑")
cols, tw, th, gap = 5, 196, 348, 12
x0 = (BW - cols * tw - (cols - 1) * gap) // 2
for n, (name, lab) in enumerate(kf):
    r, c = divmod(n, cols)
    x, y = x0 + c * (tw + gap), 178 + r * (th + 48)
    img.paste(thumb(os.path.join(ROOT, "03_关键帧", name + ".png"), tw, th), (x, y))
    d.text((x, y + th + 8), f"{n + 1:02d} {lab}", font=F(fx.FONT_SANS_B, 26), fill=(235, 235, 235))
img.save(os.path.join(OUT, "01_关键帧总览.jpg"), quality=92)

# ---- 2. assembly strip from the renderer (stills cached by render.py)
frames = [404, 446, 470, 490, 510, 530, 548, 580]
names = ["时间冻结", "外壳就位", "电池入舱", "主板 QN3", "驱动单元", "耳垫落位", "转轴锁定", "整机蓄能"]
img = Image.new("RGB", (BW, BH), BG)
d = ImageDraw.Draw(img)
header(d, "装配高潮 每一下卡扣踩在鼓点上", "AI 出一张爆炸图 零件抠成 8 个图层 飞入和锁定全部代码控制")
cols, tw, th = 4, 246, 437
x0 = (BW - cols * tw - (cols - 1) * 12) // 2
for n, fr in enumerate(frames):
    p = os.path.join(os.path.dirname(__file__), "cache", f"still_{fr:04d}.jpg")
    r, c = divmod(n, cols)
    x, y = x0 + c * (tw + 12), 180 + r * (th + 70)
    img.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
    d.text((x, y + th + 10), f"{n + 1}  {names[n]}", font=F(fx.FONT_SANS_B, 28), fill=Y if n in (0, 7) else (235, 235, 235))
img.save(os.path.join(OUT, "02_装配分镜.jpg"), quality=92)

# ---- 3. pipeline
img = Image.new("RGB", (BW, BH), BG)
d = ImageDraw.Draw(img)
header(d, "三层分工 每个工具只干它最强的事", "静帧锁产品 视频拍运动 代码管节奏")
rows = [
    ("1", "Gemini 出关键帧", "Nano Banana 3 · 9:16 · 同一对话连续出图", "锁住产品外形和每个世界的画风", "K09_主视觉"),
    ("2", "Veo 拍动态", "只拍最需要真实运动的镜头 · 每段 12 帧验片", "截最稳的 2 到 5 秒 变形的后半段直接丢", "K01_微距异常"),
    ("3", "代码合片", "网点 套色错位 速度线 冲击帧 拟声字 标注线", "零件装配 字幕 节拍全部精确到帧", "K06a_爆炸分解"),
    ("4", "代码作曲", "144 BPM 原创配乐 + 机械音效", "降噪那一刻 噪音层和它的反相副本相加 声音归零", "K07b_世界安静"),
]
y = 190
for num, t1, t2, t3, kfn in rows:
    d.rounded_rectangle([40, y, BW - 40, y + 270], 18, fill=(28, 28, 32), outline=(60, 60, 66), width=2)
    img.paste(thumb(os.path.join(ROOT, "03_关键帧", kfn + ".png"), 135, 240), (60, y + 15))
    d.text((222, y + 26), num, font=F(fx.FONT_IMPACT, 64), fill=Y)
    d.text((282, y + 34), t1, font=F(fx.FONT_SANS_B, 46), fill=(255, 255, 255))
    d.text((222, y + 120), t2, font=F(fx.FONT_SANS_M, 30), fill=(200, 200, 200))
    d.text((222, y + 172), t3, font=F(fx.FONT_SANS_M, 30), fill=Y)
    y += 300
d.text((BW // 2, BH - 50), "非官方概念广告 · 画面为艺术化演绎", font=F(fx.FONT_SANS_M, 26), fill=(150, 150, 150), anchor="mm")
img.save(os.path.join(OUT, "03_三层工作流.jpg"), quality=92)
print("breakdown ok")
