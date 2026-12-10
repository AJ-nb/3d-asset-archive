"""S6: exploded view -> Mark-42 style assembly, 2.5D from segmented parts of K06a.
Order (real assembly logic): shell -> battery -> main board (QN3) -> mid-plate -> 30mm driver -> baffle -> ear cushion -> hinge yoke.
"""
import json, math, os
import numpy as np
import cv2
from PIL import Image
import fx
from fx import W, H, ease_out, ease_in, ease_io, back_out, lerp
from timeline import CUE

HERE = os.path.dirname(__file__)
PD = os.path.join(HERE, "parts")
W0, H0 = 1530, 2720
BASE = max(W / W0, H / H0)

_parts = None
_plate = None
_front = None


def load_parts():
    global _parts, _plate, _front
    if _parts is not None:
        return
    info = json.load(open(os.path.join(PD, "parts.json")))
    _parts = {}
    for name, b in info.items():
        im = np.array(Image.open(os.path.join(PD, name + ".png"))).astype(np.float32) / 255
        _parts[name] = dict(img=im, x=b["x"], y=b["y"], w=b["w"], h=b["h"], cx=b["x"] + b["w"] / 2, cy=b["y"] + b["h"] / 2)
    pp = os.path.join(PD, "plate_gemini.png")
    if not os.path.exists(pp):
        pp = os.path.join(PD, "plate.png")
    _plate = np.array(Image.open(pp).convert("RGB").resize((W0, H0))).astype(np.float32) / 255
    # shell front wall: shell pixels below its rim ellipse (lower 58% of the sprite)
    sh = _parts["7_shell"]["img"]
    hh = sh.shape[0]
    yy = np.arange(hh)[:, None]
    ramp = np.clip((yy - hh * 0.36) / (hh * 0.08), 0, 1)
    front = sh.copy()
    front[:, :, 3] *= ramp[:, :, 0] if ramp.ndim == 3 else ramp
    _front = front


# assembled targets (source px, sprite centres). The shell is the core: it rises first.
SHELL_T = (W0 * 0.5, H0 * 0.665)
TARGET = {
    "7_shell": SHELL_T,
    "6_battery": (W0 * 0.5, SHELL_T[1] - 0.012 * H0),
    "5_pcb": (W0 * 0.5, SHELL_T[1] - 0.022 * H0),
    "4_midplate": (W0 * 0.5, SHELL_T[1] - 0.040 * H0),
    "3_driver": (W0 * 0.5, SHELL_T[1] - 0.050 * H0),
    "2_baffle": (W0 * 0.5, SHELL_T[1] - 0.058 * H0),
    "1_cushion": (W0 * 0.5, SHELL_T[1] - 0.078 * H0),
    "8_hinge": (W0 * 0.69, SHELL_T[1] - 0.070 * H0),
}
ORDER = ["7_shell", "6_battery", "5_pcb", "4_midplate", "3_driver", "2_baffle", "1_cushion", "8_hinge"]
LOCK = dict(zip(ORDER, CUE["locks"]))
TRAVEL = 12  # frames of flight before each lock
LABELS = {
    "3_driver": ("30mm 驱动单元", "碳纤维复合振膜"),
    "5_pcb": ("主板 · QN3", "HD 降噪处理器"),
    "6_battery": ("电池", "降噪开启续航 30 小时"),
    "7_shell": ("外壳 · 麦克风阵列", "单侧 4 前馈 + 2 反馈"),
    "8_hinge": ("MIM 金属转轴", "可折叠收纳"),
}
LABEL_T = {"8_hinge": 404, "7_shell": 410, "6_battery": 416, "5_pcb": 422, "3_driver": 428}


def part_state(name, i):
    """Return (cx, cy, rot_deg, flash, alive_motion)."""
    p = _parts[name]
    sx, sy = p["cx"], p["cy"]
    tx, ty = TARGET[name]
    lk = LOCK[name]
    t0 = lk - TRAVEL
    k = ORDER.index(name)
    if i < t0:
        # frozen hang with tiny float
        return sx, sy + 6 * math.sin(i * 0.12 + k), 1.2 * math.sin(i * 0.07 + k * 1.3), 0.0, 0.0
    if i >= lk:
        a = i - lk
        bounce = math.exp(-a / 2.5) * math.cos(a * 1.6) * 10
        return tx, ty + bounce, 0.0, max(0.0, 1 - a / 5), 0.0
    u = (i - t0) / TRAVEL
    # anticipation then ease in
    if u < 0.2:
        w = -0.06 * math.sin(u / 0.2 * math.pi)
    else:
        w = ease_in((u - 0.2) / 0.8) ** 0.8
    side = (-1) ** k
    arc = side * 140 * math.sin(math.pi * min(1, max(0, w)))
    cx = lerp(sx, tx, w) + arc
    cy = lerp(sy, ty, w)
    rot = side * 14 * math.sin(math.pi * w)
    return cx, cy, rot, 0.0, w


def draw_sprite(canvas, sprite, cx, cy, rot, scale, cam, alpha=1.0, bright=0.0):
    """Draw RGBA sprite (source px) centred at (cx, cy) in source coords onto screen canvas through cam."""
    zoom, ccx, ccy = cam
    s = BASE * zoom * scale
    sh, sw = sprite.shape[:2]
    X = (cx - ccx * W0) * BASE * zoom + W / 2
    Y = (cy - ccy * H0) * BASE * zoom + H / 2
    M = cv2.getRotationMatrix2D((sw / 2, sh / 2), rot, s)
    M[0, 2] += X - sw / 2
    M[1, 2] += Y - sh / 2
    warped = cv2.warpAffine(sprite, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = warped[:, :, 3:4] * alpha
    rgb = warped[:, :, :3]
    if bright:
        rgb = np.clip(rgb * (1 + bright * 0.5) + bright * 0.12, 0, 1)
    return canvas * (1 - a) + rgb * a


def src2scr(x, y, cam):
    zoom, ccx, ccy = cam
    return ((x - ccx * W0) * BASE * zoom + W / 2, (y - ccy * H0) * BASE * zoom + H / 2)


def frame(i, img, finish):
    load_parts()
    ex = CUE["explode"]
    a0 = CUE["assemble_start"]
    if i >= 560:  # the whole headphone is assembled and charges up for the final lock
        k = i - 560
        t = k / 40
        f = fx.camera(img("K06b_装配完成"), lerp(1.02, 1.3, ease_in(t)), 0.5, 0.53)
        dx, dy, r = fx.shake(i, 2 + 16 * t, 5)
        f = fx.camera(f, 1.0, 0.5, 0.5, r, dx, dy)
        rads = [(40 + 900 * (1 - ((k + j * 8) % 24) / 24), 0.9) for j in range(3)]
        f = fx.rings(f, (W / 2, H * 0.55), rads, color=(1.0, 0.88, 0.35), thick=6, alpha=0.35 + 0.5 * t)
        f = fx.speedlines(f, (W / 2, H * 0.55), n=60, inner=lerp(950, 320, t), alpha=0.2 + 0.4 * t, seed=i)
        f = fx.bloom(f, 0.72 - 0.3 * t, 20, 0.3 + 0.9 * t)
        f = fx.caption(f, "全系统 上线", "ALL SYSTEMS ONLINE", pos=("center", 1580), size=72, rot=1.5)
        if k < 3:
            f = fx.flash(f, 0.7 - k * 0.25)
        if k >= 33:
            f = fx.flash(f, (k - 33) / 7)
        return finish(f, i, 2 + 10 * t)
    # --- 400-401: explode impact
    if i in (ex, ex + 1):
        f = fx.camera(img("K06a_爆炸分解"), 1.05, 0.5, 0.5)
        return fx.impact_frame(f, "ink", (0.95, 0.85, 0.1)) if i == ex + 1 else np.ones((H, W, 3), np.float32)
    # --- camera path
    if i < a0:
        t = (i - ex) / (a0 - ex)
        cam = (lerp(1.12, 1.0, ease_out(t)), 0.5, lerp(0.47, 0.52, ease_io(t)))
    elif i < 548:
        t = (i - a0) / (548 - a0)
        cam = (lerp(1.0, 1.42, ease_io(t)), 0.5, lerp(0.52, 0.62, ease_io(t)))
    else:
        t = (i - 548) / 12
        cam = (1.42 + 0.12 * ease_out(t) + 0.03 * ((i % 2) * 2 - 1) * (1 - t), 0.5, 0.62)
    zoom, ccx, ccy = cam
    # --- background plate, darkened, slowly rotating ring feel
    bg = fx.camera(_plate, zoom * 1.02, ccx, ccy, rot=(i - ex) * 0.05)
    bg = fx.grade(bg, contrast=1.05) * 0.8
    canvas = bg
    if i < a0 and os.path.exists(os.path.join(os.path.dirname(HERE), "04_视频素材", "V06_爆炸悬停.mp4")) and False:
        pass
    # --- draw order: hinge (behind), shell back, battery, pcb, shell front, midplate, driver, baffle, cushion
    st = {n: part_state(n, i) for n in ORDER}
    draw_list = ["8_hinge", "7_shell", "6_battery", "5_pcb", "FRONT", "4_midplate", "3_driver", "2_baffle", "1_cushion"]
    shell_locked = i >= LOCK["7_shell"]
    for n in draw_list:
        if n == "FRONT":
            if shell_locked:
                cx, cy, rot, fl, w = st["7_shell"]
                canvas = draw_sprite(canvas, _front, cx, cy, rot, 1.0, cam)
            continue
        cx, cy, rot, fl, w = st[n]
        sp = _parts[n]["img"]
        # motion smear while flying fast
        if 0.25 < w < 0.98:
            for k, al in ((3, 0.18), (2, 0.28), (1, 0.4)):
                px, py, pr, _, _ = part_state(n, i - k * 0.33)
                canvas = draw_sprite(canvas, sp, px, py, pr, 1.0, cam, alpha=al)
        canvas = draw_sprite(canvas, sp, cx, cy, rot, 1.0, cam, bright=fl)
    f = canvas
    # --- lock bursts
    for n in ORDER:
        lk = LOCK[n]
        if lk <= i < lk + 8:
            tx, ty = TARGET[n]
            x, y = src2scr(tx, ty, cam)
            age = i - lk
            f = fx.rings(f, (x, y), [(60 + age * 45, 1.0)], color=(1.0, 0.85, 0.2), thick=6, alpha=1 - age / 8, squash=0.45)
            if age < 3:
                f = fx.speedlines(f, (x, y), n=40, inner=220 + age * 40, color=(1, 1, 1), alpha=0.35 * (1 - age / 3), seed=lk)
    # --- labels during the frozen hang
    if i < a0 + 6:
        for n, t0 in LABEL_T.items():
            if i >= t0:
                cx, cy, rot, fl, w = st[n]
                x, y = src2scr(cx, cy, cam)
                right = n in ("3_driver", "6_battery", "8_hinge")
                ax = x + (_parts[n]["w"] * BASE * zoom * 0.42) * (1 if right else -1)
                lx = W - 40 if right else 40
                ly = y - 70
                al = 1 - ease_in((i - a0) / 6) if i >= a0 else 1.0
                f = fx.label(f, LABELS[n][0], LABELS[n][1], (ax, y), (lx, ly), reveal=min(1, (i - t0) / 5), alpha=al, size=34)
    # --- lock counter + caption
    n_locked = sum(1 for n in ORDER if i >= LOCK[n])
    if i >= a0 - 4:
        f = fx.text_plain(f, f"LOCK {n_locked:02d}/08", (W - 60, 130), size=46, fill=(255, 214, 10), anchor="rm", fontpath=fx.FONT_IMPACT)
    if i >= ex + 4 and i < a0:
        f = fx.caption(f, "时间冻结 拆解全部系统", "SYSTEM BREAKDOWN", pos=(50, 120), scale=fx.back_out(min(1, (i - ex - 4) / 5)), rot=-1.5, size=56)
    if i >= 548:
        f = fx.caption(f, "全系统 上线", "ALL SYSTEMS ONLINE", pos=("center", 1580), scale=fx.back_out(min(1, (i - 548) / 5)), rot=1.5, size=72)
    # ratchet flashes
    if 548 <= i < 560 and i % 2 == 0:
        f = fx.flash(f, 0.12)
    mis = 2 + 6 * max([math.exp(-(i - LOCK[n]) / 3) for n in ORDER if i >= LOCK[n]] + [0])
    return finish(f, i, mis)
