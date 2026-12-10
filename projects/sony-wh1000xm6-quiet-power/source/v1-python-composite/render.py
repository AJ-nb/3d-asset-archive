"""Frame-by-frame compositor for 《静，是超能力》. Writes 07_成片/*.mp4 via ffmpeg pipe.
Usage: python render.py [--from F] [--to F] [--stills a,b,c] [--out name]
"""
import argparse, os, subprocess, sys, math, json
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(__file__))
import fx
from fx import W, H, ease_out, ease_in, ease_io, back_out, lerp
from timeline import FPS, TOTAL, CUE, S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KF = os.path.join(ROOT, "03_关键帧")
VID = os.path.join(ROOT, "04_视频素材")
OUTDIR = os.path.join(ROOT, "07_成片")
CACHE = os.path.join(os.path.dirname(__file__), "cache")
os.makedirs(CACHE, exist_ok=True)

_img = {}


def img(name):
    if name not in _img:
        p = os.path.join(KF, name + ".png")
        _img[name] = fx.load(p)
    return _img[name]


# ---------------------------------------------------------------- video clips (Veo), optional
CLIPS = {}  # name -> dict(file, start, fps)
_clipcache = {}


def load_clip_cfg():
    p = os.path.join(VID, "clips.json")
    if os.path.exists(p):
        CLIPS.update(json.load(open(p, encoding="utf-8")))


def clip_frame(name, k):
    """k-th frame (0-based, 24fps timeline) of a selected clip window, cover-fit to 1080x1920."""
    if name not in _clipcache:
        cfg = CLIPS[name]
        src = os.path.join(VID, cfg["file"])
        cmd = ["ffmpeg", "-v", "error", "-ss", str(cfg.get("start", 0)), "-i", src, "-t", str(cfg.get("dur", 4)),
               "-vf", f"fps=24,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        n = len(raw) // (W * H * 3)
        arr = np.frombuffer(raw[: n * W * H * 3], np.uint8).reshape(n, H, W, 3)
        if cfg.get("speed", 1.0) != 1.0:
            idx = np.clip((np.arange(int(n / cfg["speed"])) * cfg["speed"]).astype(int), 0, n - 1)
            arr = arr[idx]
        _clipcache[name] = arr
    arr = _clipcache[name]
    k = int(np.clip(k, 0, len(arr) - 1))
    f = arr[k].astype(np.float32) / 255
    bl = cv2.GaussianBlur(f, (0, 0), 1.6)
    return np.clip(f + (f - bl) * 0.7, 0, 1)  # 720p source -> recover some crispness


def have_clip(name):
    return name in CLIPS and os.path.exists(os.path.join(VID, CLIPS[name]["file"]))


# ---------------------------------------------------------------- helpers
def twos(i):
    """Comic world animates on twos: hold each pose for 2 frames."""
    return i - (i % 2)


def env_hit(i, hits, decay=6.0):
    v = 0.0
    for h in hits:
        if i >= h:
            v = max(v, math.exp(-(i - h) / decay))
    return v


def scr(iw, ih, zoom, cx, cy, u, v, dx=0, dy=0):
    base = max(W / iw, H / ih)
    s = base * zoom
    return ((u - cx) * iw * s + W / 2 + dx, (v - cy) * ih * s + H / 2 + dy)


def pop(i, t0, dur=6):
    """0->1 with overshoot starting at t0, evaluated on twos."""
    if i < t0:
        return 0.0
    return float(back_out((twos(i - t0) + 1) / dur))


def fade(i, t0, dur=6):
    return float(ease_out((i - t0) / dur)) if i >= t0 else 0.0


def finish(f, i, mis=0.0, grain=0.03, vig=0.3):
    if mis:
        f = fx.misregister(f, mis)
    f = fx.vignette(f, vig)
    f = fx.grain(f, i, grain)
    return np.clip(f, 0, 1)


# ================================================================ SCENES
def s1(i):
    """Hook: macro of the earcup surface, comic infection, BEEP! breaks in."""
    src = img("K01_微距异常") if os.path.exists(os.path.join(KF, "K01_微距异常.png")) else None
    t = i / 60
    if have_clip("V01_微距异常"):
        f = fx.camera(clip_frame("V01_微距异常", i), 1.0 + 0.05 * t)
    elif src is None:
        src = img("K09_主视觉")
        f = fx.camera(src, 4.2 - 0.4 * t, 0.66, 0.68)
    else:
        f = fx.camera(src, 1.0 + 0.12 * ease_io(t), 0.5, 0.52)
    hit = CUE["noise_intrude"]
    sh = env_hit(i, [hit], 5) * 26
    if sh:
        dx, dy, r = fx.shake(i, sh, 1)
        f = fx.camera(f, 1.0 + 0.03 * env_hit(i, [hit], 4), 0.5, 0.5, r, dx, dy)
    f = fx.grade(f, sat=1.05, contrast=1.08)
    if i in (hit, hit + 1):
        f = fx.impact_frame(f, "ink", (0.95, 0.85, 0.1))
    if i >= hit:
        f = fx.onomatopoeia(f, "BEEP!", (690, 1260), size=230, fill=(60, 230, 255), extrude=(20, 90, 200), rot=-12, scale=pop(i, hit, 5))
    if i >= 44:
        f = fx.caption(f, "噪音 入侵现实", None, pos=(70, 190), scale=pop(i, 44, 5), size=70)
    mis = 2 + 10 * env_hit(i, [hit], 8) if i >= hit else 0
    return finish(f, i, mis)


LET = {"KRAKK": (0.30, 0.27), "HONK": (0.33, 0.78), "BEEP": (0.72, 0.53), "BZZZT": (0.72, 0.15)}


def s2(i):
    """Noise city: whip the camera from villain to villain on the beat (comic twos)."""
    a, b = S["S2_city"]
    k = twos(i) - a
    if have_clip("V02_噪音之城"):
        f = clip_frame("V02_噪音之城", k)
        zoom, cx, cy = 1.0, 0.5, 0.5
        f = fx.camera(f, 1.0 + 0.06 * env_hit(i, CUE["city_hits"], 5))
    else:
        src = img("K02_噪音之城")
        order = [("KRAKK", 60), ("HONK", 80), ("BEEP", 100), ("BZZZT", 120)]
        tgt = (0.5, 0.5)
        zoom = 1.55
        prev = None
        for name, h in order:
            if i >= h:
                prev, tgt = tgt, LET[name]
                hstart = h
        if i >= 140:  # big boom: pull back to the whole city
            zz = ease_out((twos(i) - 140) / 12)
            cx, cy = lerp(LET["BZZZT"][0], 0.5, zz), lerp(LET["BZZZT"][1], 0.5, zz)
            zoom = lerp(1.55, 1.08, zz)
        else:
            w = ease_out((twos(i) - hstart) / 4) if prev else 1
            p = prev or tgt
            cx = lerp(p[0], tgt[0], w)
            cy = lerp(p[1], tgt[1], w)
            zoom = 1.55 + 0.05 * ((twos(i) - hstart) / 20)
        cx = float(np.clip(cx, 0.5 / zoom + 0.03, 1 - 0.5 / zoom - 0.03))
        cy = float(np.clip(cy, 0.5 / zoom + 0.03, 1 - 0.5 / zoom - 0.03))
        hits = CUE["city_hits"]
        sh = env_hit(i, hits, 5) * 24
        dx, dy, r = fx.shake(twos(i), sh, 2)
        f = fx.camera(src, zoom * (1 + 0.05 * env_hit(i, hits, 4)), cx, cy, r, dx, dy)
    f = fx.grade(f, sat=1.12, contrast=1.06)
    if i in [h for h in CUE["city_hits"]] or i in [h + 1 for h in CUE["city_hits"][-1:]]:
        f = fx.speedlines(f, (W / 2, H / 2), n=70, inner=420, color=(1, 1, 1), alpha=0.55, seed=i)
    if i >= 66:
        f = fx.caption(f, "这座城市 被噪音占领了", None, pos=("center", 1700), scale=pop(i, 66, 5), rot=1.5, size=60)
    mis = 4 + 9 * env_hit(i, CUE["city_hits"], 6)
    return finish(f, i, mis, grain=0.04)


def s3(i):
    """Folded -> ka-chunk -> unfolded battle form."""
    u = CUE["unfold"]
    if i < u:
        t = (i - 160) / (u - 160)
        src = img("K03a_折叠待命")
        zoom = lerp(1.75, 1.18, ease_io(t))
        cx = lerp(0.70, 0.55, ease_io(t))
        cy = lerp(0.45, 0.55, ease_io(t))
        f = fx.camera(src, zoom, cx, cy, -2 + 2 * t)
        f = fx.grade(f, contrast=1.06)
        ax, ay = scr(1530, 2720, zoom, cx, cy, 0.765, 0.425)
        if i >= 168:
            rv = min(1, (i - 168) / 8)
            f = fx.label(f, "MIM 金属转轴", "金属粉末注射成型 · 可折叠", (ax, ay), (W - 70, ay - 260), reveal=rv)
        # anticipation: the last 4 frames push in hard
        if i >= u - 4:
            f = fx.camera(f, 1 + 0.06 * (i - (u - 4)), 0.5, 0.5)
        return finish(f, i, 0)
    if i in (u, u + 1):
        f = fx.camera(img("K03b_展开战斗形态"), 1.3, 0.52, 0.55)
        return fx.impact_frame(f, "ink", (0.9, 0.1, 0.12))
    t = (i - u) / (240 - u)
    zoom = lerp(1.32, 1.04, ease_out(t * 1.6))
    sh = env_hit(i, [u], 5) * 20
    dx, dy, r = fx.shake(i, sh, 3)
    f = fx.camera(img("K03b_展开战斗形态"), zoom, 0.52, 0.55, r, dx, dy)
    f = fx.grade(f, sat=1.08, contrast=1.05)
    sl = math.exp(-(i - u) / 10)
    if sl > 0.05:
        f = fx.speedlines(f, (W / 2, H * 0.55), n=80, inner=520, color=(1, 1, 1), alpha=0.6 * sl, seed=u)
    f = fx.onomatopoeia(f, "KA-CHUNK!", (W / 2 + 140, 1500), size=170, fill=(255, 214, 10), extrude=(225, 35, 35), rot=-9, scale=pop(i, u + 2, 5), alpha=1 - fade(i, 232, 8))
    if i >= 210:
        f = fx.caption(f, "展开 进入战斗形态", "STAGE 01 · UNFOLD", pos=(70, 170), scale=pop(i, 210, 5), size=66)
    return finish(f, i, 6 * env_hit(i, [u], 6))


EAR_L = (0.30, 0.33)
EAR_R = (0.66, 0.37)
LOCKS = {300: (0.63, 0.665, 0.25, 0.08), 305: (0.32, 0.79, 0.27, 0.09), 310: (0.75, 0.82, 0.25, 0.08)}


def s4(i):
    a = 240
    t = (i - a) / 80
    zoom = lerp(1.12, 1.0, ease_io(t))
    cy = lerp(0.42, 0.5, ease_io(t))
    src = img("K04_十二麦克风扫描")
    f = fx.camera(src, zoom, 0.5, cy)
    f = fx.grade(f, contrast=1.05)
    rr = []
    for k, p in enumerate(CUE["pings"]):
        if i >= p:
            age = i - p
            if age < 26:
                c = EAR_L if k % 2 == 0 else EAR_R
                rr.append((c, 40 + age * 34, (1 - age / 26)))
    for c, rad, al in rr:
        x, y = scr(1530, 2720, zoom, 0.5, cy, *c)
        f = fx.rings(f, (x, y), [(rad, 1.0)], thick=5, alpha=al * 0.9, squash=0.55)
    n = sum(1 for p in CUE["pings"] if i >= p)
    if n:
        f = fx.text_plain(f, f"MIC {n:02d}/12", (W - 80, 120), size=44, fill=(80, 240, 255), anchor="rm", fontpath=fx.FONT_IMPACT)
    for lt, (u, v, bw, bh) in LOCKS.items():
        if i >= lt:
            s = 1 + 0.6 * (1 - ease_out((i - lt) / 4))
            x, y = scr(1530, 2720, zoom, 0.5, cy, u, v)
            ww, hh = bw * 1530 * 0.706 * zoom * s / 2, bh * 2720 * 0.706 * zoom * s / 2
            col = (1.0, 0.25, 0.25) if (i - lt) % 4 < 2 and i - lt < 10 else (0.3, 0.95, 1.0)
            f = fx.brackets(f, (x - ww, y - hh, x + ww, y + hh), color=col, thick=7, arm=46)
            if i - lt >= 2:
                f = fx.text_plain(f, "LOCKED", (x, y - hh - 26), size=30, fill=(255, 80, 80), fontpath=fx.FONT_IMPACT)
    if i >= 250:
        f = fx.caption(f, "12 颗麦克风 锁定每一处噪音", "单侧 4 颗前馈 + 2 颗反馈", pos=(50, 150), scale=pop(i, 250, 5), rot=-1.5, size=58)
    return finish(f, i, 3)


def s5(i):
    dc = CUE["data_cut"]
    if i < dc:
        t = (i - 320) / (dc - 320)
        zoom = lerp(1.0, 2.6, ease_in(t))
        f = fx.camera(img("K05a_芯片微距"), zoom, 0.52, 0.53, -6 * ease_in(t))
        f = fx.grade(f, contrast=1.08)
        if i >= 324:
            ax, ay = scr(1530, 2720, zoom, 0.52, 0.53, 0.52, 0.53)
            f = fx.label(f, "QN3 HD 降噪处理器", "算力约为 QN1 的 7 倍", (ax, ay), (W - 60, 330), reveal=min(1, (i - 324) / 6), alpha=1 - ease_in((i - 336) / 8))
        if i >= dc - 5:  # glitch bands
            r = np.random.default_rng(i)
            for _ in range(10):
                y0 = int(r.uniform(0, H - 80)); hh = int(r.uniform(10, 80)); sx = int(r.uniform(-120, 120))
                f[y0:y0 + hh] = np.roll(f[y0:y0 + hh], sx, axis=1)
            f = fx.misregister(f, 18)
        return finish(f, i, 0)
    t = (i - dc) / (400 - dc)
    frozen = i >= CUE["tapestop"]
    ii = CUE["tapestop"] if frozen else i
    tt_ = (ii - dc) / (400 - dc)
    f = fx.camera(img("K05b_数据维度"), lerp(1.25, 1.08, ease_out(tt_)), 0.5, 0.5)
    f = cv2.GaussianBlur(fx.grade(f, contrast=1.05), (0, 0), 3) * 0.5
    ph = ii * 0.25
    inv = CUE["invert"]
    f = fx.wave_graph(f, ii, 520, 150, ph, (1.0, 0.25, 0.25), thick=7, seed=4)
    if ii >= inv:
        al = ease_out((ii - inv) / 6)
        f = fx.wave_graph(f, ii, 520, 150, ph, (0.3, 0.95, 1.0), thick=7, invert=True, seed=4, alpha=al)
        flat = ease_io((ii - inv - 4) / 18)
        f = fx.wave_graph(f, ii, 760, 150, ph, (1, 1, 1), thick=5, seed=4, flat=max(flat, 0) if ii > inv + 4 else 0.0, alpha=al)
        if ii >= inv + 4:
            f = fx.text_plain(f, "噪声 + 反相 = 0", (W / 2, 860), size=40, fill=(255, 255, 255), fontpath=fx.FONT_SANS_B, alpha=fade(ii, inv + 6, 6))
    if i >= dc + 4:
        f = fx.caption(f, "QN3 实时算出反相声波", "REAL-TIME ANTI-NOISE", pos=(60, 1580), scale=pop(i, dc + 4, 5), rot=1.2, size=60)
    if frozen:
        k = (i - CUE["tapestop"]) / (400 - CUE["tapestop"])
        f = fx.grade(f, sat=1 - 0.8 * k, contrast=1 + 0.2 * k) * (1 - 0.35 * k)
        f[::4] *= 0.85
    return finish(f, i, 2 if not frozen else 6)


# ---------------------------------------------------------------- S6 exploded view / assembly
PARTS = None  # filled by build_parts()


def s6(i):
    import assemble
    return assemble.frame(i, img, finish)


def s7(i):
    fl = CUE["final_lock"]
    s0 = CUE["silence"][0]
    if i < s0:
        if i in (fl, fl + 1):
            return np.ones((H, W, 3), np.float32) * np.array([1, 1, 0.97], np.float32)
        k = twos(i) - fl
        zA = lerp(1.22, 1.02, ease_out(k / 30))
        if have_clip("V07_冲击波"):
            A = clip_frame("V07_冲击波", k)
        else:
            A = fx.camera(img("K07a_反相冲击波"), zA, 0.5, 0.47)
        A = fx.grade(A, sat=1.1, contrast=1.06)
        B = fx.grade(fx.camera(img("K07b_世界安静"), 1.06, 0.5, 0.5), sat=0.95)
        hx, hy = scr(1530, 2720, zA, 0.5, 0.47, 0.495, 0.455)
        rad = 80 + (min(k, 30) / 24) ** 1.25 * 1900
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2)
        m = np.clip((d - rad + 50) / 100, 0, 1)[:, :, None]  # 1 outside the wave (still noisy)
        f = B * (1 - m) + A * m
        # the hero stays in the centre, then dissolves into the calm
        ex_ = ((xx - hx) / (246 * zA)) ** 2 + ((yy - hy) / (352 * zA)) ** 2
        hm = np.clip((1.0 - ex_) / 0.14, 0, 1)[:, :, None] * (1 - ease_in((i - (s0 - 10)) / 10))
        f = f * (1 - hm) + A * hm
        # letters burst into halftone dots when the wave reaches them
        r = np.random.default_rng(11)
        lay = np.zeros((H, W, 3), np.float32); la = np.zeros((H, W), np.float32)
        for (u, v), col in (((0.17, 0.41), (0.95, 0.75, 0.15)), ((0.82, 0.31), (0.95, 0.45, 0.15)), ((0.60, 0.69), (0.95, 0.6, 0.1)), ((0.33, 0.88), (0.95, 0.3, 0.2))):
            lx, ly = scr(1530, 2720, zA, 0.5, 0.47, u, v)
            dd = math.hypot(lx - hx, ly - hy)
            tr = None
            for kk in range(0, 40):
                if 80 + (kk / 24) ** 1.25 * 1900 >= dd:
                    tr = kk; break
            if tr is None or k < tr:
                continue
            age = (i - fl) - tr
            if age > 16:
                continue
            for q in range(70):
                ang = r.uniform(0, 2 * np.pi); sp = r.uniform(6, 28)
                px = lx + math.cos(ang) * sp * age + r.uniform(-60, 60)
                py = ly + math.sin(ang) * sp * age + 0.6 * age * age + r.uniform(-40, 40)
                rr_ = max(1, int(r.uniform(4, 13) * (1 - age / 18)))
                c = col if q % 3 else (0.1, 0.8, 0.95)
                cv2.circle(lay, (int(px), int(py)), rr_, c, -1, cv2.LINE_AA)
                cv2.circle(la, (int(px), int(py)), rr_, 1.0, -1, cv2.LINE_AA)
        f = f * (1 - la[:, :, None]) + lay * la[:, :, None]
        f = fx.rings(f, (hx, hy), [(rad, 1.0), (rad * 0.82, 0.6)], color=(0.85, 1.0, 1.0), thick=12, alpha=max(0, 1 - k / 34))
        if k < 10:
            f = fx.speedlines(f, (hx, hy), n=90, inner=300 + k * 60, alpha=0.6 * (1 - k / 10), seed=k)
        mis = max(0, 14 - 14 * (twos(k) / 22)) if k < 22 else 0.0  # registration snaps into place
        if i >= fl + 10:
            f = fx.caption(f, "噪音 归零", "ANTI-NOISE · 100%", pos=(70, 1560), scale=pop(i, fl + 10, 5), size=72)
        return finish(f, i, mis)
    # silence
    t = (i - s0) / (680 - s0)
    f = fx.camera(img("K07b_世界安静"), lerp(1.06, 1.12, t), 0.5, 0.5)
    f = fx.grade(f, sat=0.95)
    # falling halftone dots like snow
    r = np.random.default_rng(77)
    lay = np.zeros((H, W), np.uint8)
    for k in range(70):
        x = r.uniform(0, W)
        y = (r.uniform(-H, H) + (i - s0) * r.uniform(3, 7)) % (H + 40) - 20
        rad = int(r.uniform(3, 9))
        cv2.circle(lay, (int(x), int(y)), rad, 255, -1, cv2.LINE_AA)
    m = lay.astype(np.float32)[:, :, None] / 255 * 0.7
    f = f * (1 - m) + np.array([0.95, 0.93, 0.85], np.float32) * m
    f = fx.text_plain(f, "世界 安静了", (W / 2, 560), size=96, fill=(250, 248, 240), fontpath=fx.FONT_HEAVY, alpha=fade(i, s0 + 4, 14))
    return finish(f, i, 0, grain=0.025, vig=0.38)


def s8(i):
    d = CUE["drop"]
    k = i - d
    if have_clip("V08_振膜绽放"):
        f = clip_frame("V08_振膜绽放", k)
        zoom = 1.0
    else:
        zoom = lerp(1.22, 1.04, ease_out(k / 14)) + 0.015 * math.sin(k / 6)
        f = fx.camera(img("K08_振膜绽放"), zoom, 0.5, 0.5)
    pulse = env_hit(i, list(range(d, 760, 10)), 4)
    f = fx.grade(f, sat=1.15 + 0.15 * pulse, contrast=1.06, gain=1 + 0.06 * pulse)
    cols = [(1.0, 0.2, 0.7), (0.2, 0.9, 1.0), (1.0, 0.85, 0.1)]
    rr = []
    for n, b in enumerate(range(d, 760, 10)):
        if i >= b and i - b < 18:
            age = i - b
            rr.append((cols[n % 3], 120 + age * 60, 1 - age / 18))
    for col, rad, al in rr:
        f = fx.rings(f, (W / 2, H * 0.5), [(rad, 1.0)], color=col, thick=12, alpha=al * 0.8)
    if k < 3:
        f = fx.flash(f, 0.8 - k * 0.25)
    if i >= d + 8:
        f = fx.label(f, "30mm 驱动单元", "碳纤维复合振膜", (W / 2 + 40, H / 2 + 20), (W - 60, 380), reveal=min(1, (i - d - 8) / 6))
    if i >= d + 20:
        f = fx.caption(f, "安静之后 只剩音乐", None, pos=(60, 1600), scale=pop(i, d + 20, 5), rot=-1.5, size=68)
    return finish(f, i, 2 * pulse)


def s9(i):
    kv = CUE["kv_cut"]
    k = i - kv
    if have_clip("V09_主视觉"):
        f = clip_frame("V09_主视觉", k)
        f = fx.camera(f, 1.0 + 0.0012 * max(0, k - 130))
    else:
        f = fx.camera(img("K09_主视觉"), lerp(1.1, 1.0, ease_out(k / 40)) + 0.0004 * max(0, k - 40), 0.52, 0.56)
    f = fx.grade(f, contrast=1.04)
    ti, tg, eh = CUE["title"], CUE["tagline"], CUE["end_hit"]
    if i in (ti,):
        f = fx.flash(f, 0.6)
    if i >= ti:
        s = pop(i, ti, 5)
        f = fx.text_plain(f, "SONY", (W / 2, 165), size=int(40 * max(s, 0.01)), fill=(230, 230, 230), fontpath=fx.FONT_SANS_B, spacing=18, alpha=min(1, s))
        f = fx.text_plain(f, "WH-1000XM6", (W / 2, 262), size=max(1, int(122 * s)), fill=(255, 255, 255), fontpath=fx.FONT_IMPACT, stroke=0)
    if i >= tg:
        f = fx.text_plain(f, "静 是超能力", (W / 2, 410), size=88, fill=(255, 214, 10), fontpath=fx.FONT_HEAVY, alpha=fade(i, tg, 6))
    if i >= tg + 14:
        f = fx.text_plain(f, "QN3 处理器 · 12 麦克风 · 30 小时续航 · 约 254g", (W / 2, 1640), size=34, fill=(235, 235, 235), fontpath=fx.FONT_SANS_M, alpha=fade(i, tg + 14, 8))
    if i >= tg + 20:
        f = fx.text_plain(f, "非官方概念广告 · 画面为艺术化演绎", (W / 2, 1830), size=28, fill=(170, 170, 170), fontpath=fx.FONT_SANS_M, alpha=fade(i, tg + 20, 8))
    mis = 8 * env_hit(i, [ti, eh], 5)
    if i >= eh:
        sh = env_hit(i, [eh], 4) * 14
        dx, dy, r = fx.shake(i, sh, 9)
        f = fx.camera(f, 1.0, 0.5, 0.5, r, dx, dy)
    return finish(f, i, mis)


SCENES = [("S1_hook", s1), ("S2_city", s2), ("S3_unfold", s3), ("S4_scan", s4), ("S5_compute", s5), ("S6_assemble", s6), ("S7_blast", s7), ("S8_bloom", s8), ("S9_kv", s9)]


def frame(i):
    for name, fn in SCENES:
        a, b = S[name]
        if a <= i < b:
            return fn(i)
    return np.zeros((H, W, 3), np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="fr", type=int, default=0)
    ap.add_argument("--to", dest="to", type=int, default=TOTAL)
    ap.add_argument("--stills", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--audio", default=os.path.join(ROOT, "05_音频", "混音总轨_mix.wav"))
    args = ap.parse_args()
    load_clip_cfg()
    if args.stills:
        for s in args.stills.split(","):
            k = int(s)
            f = frame(k)
            cv2.imencode(".jpg", (f[:, :, ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(os.path.join(CACHE, f"still_{k:04d}.jpg"))
        print("stills ok")
        return
    out = args.out or os.path.join(OUTDIR, "render_tmp.mp4")
    full = bool(args.audio) and args.fr == 0 and args.to == TOTAL
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if full:
        cmd += ["-i", args.audio, "-map", "0:v", "-map", "1:a", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(args.fr, args.to):
        f = frame(i)
        p.stdin.write((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes())
        if i % 40 == 0:
            print("frame", i, flush=True)
    p.stdin.close()
    p.wait()
    print("done", out)


if __name__ == "__main__":
    main()
