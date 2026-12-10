"""Comic / print / motion-graphics effects for the compositor. Images are float32 RGB in [0,1], shape (H, W, 3)."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT_HEAVY = "C:/Windows/Fonts/Source Han Serif SC Heavy (TrueType).ttf"
FONT_SANS_B = "C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf"
FONT_SANS_M = "C:/Windows/Fonts/Noto Sans SC Medium (TrueType).otf"
FONT_IMPACT = "C:/Windows/Fonts/impact.ttf"
_font_cache = {}


def font(path, size):
    k = (path, int(size))
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(path, int(size))
    return _font_cache[k]


def load(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        im = np.array(Image.open(path).convert("RGBA"))[:, :, [2, 1, 0, 3]]
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4:
        im = im[:, :, :3]
    return im[:, :, ::-1].astype(np.float32) / 255.0


def _tw(d, text, f):
    """width of text where spaces are rendered as fixed gaps (some CJK fonts lack a space glyph)."""
    parts = text.split(" ")
    gap = f.size * 0.38
    return sum(d.textlength(p, font=f) for p in parts) + gap * (len(parts) - 1)


def _draw(d, xy, text, f, **kw):
    parts = text.split(" ")
    gap = f.size * 0.38
    x, y = xy
    for k, p in enumerate(parts):
        d.text((x, y), p, font=f, **kw)
        x += d.textlength(p, font=f) + gap


def ease_out(x):
    x = np.clip(x, 0, 1)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = np.clip(x, 0, 1)
    return x ** 3


def ease_io(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def back_out(x, s=1.9):
    x = np.clip(x, 0, 1) - 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ camera
def camera(img, zoom=1.0, cx=0.5, cy=0.5, rot=0.0, dx=0.0, dy=0.0, out=(W, H)):
    """Cover-fit img into out, then zoom around (cx, cy) in source-normalised coords, rotate (deg), shift px."""
    ih, iw = img.shape[:2]
    ow, oh = out
    base = max(ow / iw, oh / ih)
    s = base * zoom
    M = cv2.getRotationMatrix2D((cx * iw, cy * ih), rot, s)
    M[0, 2] += ow / 2 - cx * iw + dx
    M[1, 2] += oh / 2 - cy * ih + dy
    return cv2.warpAffine(img, M, (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def shake(frame_i, amp, seed=0):
    r = np.random.default_rng(seed * 1000 + frame_i)
    return r.uniform(-amp, amp), r.uniform(-amp, amp), r.uniform(-amp, amp) * 0.06


# ------------------------------------------------------------------ print looks
def _dot_screen(val, cell, angle, phase=0.0):
    """val: (H,W) ink amount 0..1 -> binary-ish AM dots (anti-aliased)."""
    h, w = val.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (xx * math.cos(a) + yy * math.sin(a)) / cell + phase
    v = (-xx * math.sin(a) + yy * math.cos(a)) / cell
    fu = u - np.floor(u) - 0.5
    fv = v - np.floor(v) - 0.5
    d = np.sqrt(fu * fu + fv * fv)  # 0..0.707
    r = np.sqrt(np.clip(val, 0, 1)) * 0.62
    aa = 1.2 / cell
    return np.clip((r - d) / aa + 0.5, 0, 1)


_GRID = {}


def halftone(img, cell=9.0, strength=1.0, angles=(15, 75, 0, 45), phase=0.0):
    """CMYK Ben-Day halftone of an RGB image."""
    c = 1 - img[:, :, 0]
    m = 1 - img[:, :, 1]
    y = 1 - img[:, :, 2]
    k = np.minimum(np.minimum(c, m), y)
    denom = np.maximum(1 - k, 1e-4)
    c, m, y = (c - k) / denom, (m - k) / denom, (y - k) / denom
    small = lambda ch: cv2.GaussianBlur(ch, (0, 0), cell * 0.35)
    C = _dot_screen(small(c), cell, angles[0], phase)
    M = _dot_screen(small(m), cell, angles[1], phase)
    Y = _dot_screen(small(y), cell, angles[2], phase)
    K = _dot_screen(small(k) ** 1.1, cell, angles[3], phase)
    paper = np.array([0.97, 0.94, 0.86], np.float32)
    out = np.ones_like(img) * paper
    out[:, :, 0] *= 1 - C * 0.95
    out[:, :, 1] *= 1 - M * 0.92
    out[:, :, 2] *= 1 - Y * 0.90
    out *= (1 - K * 0.92)[:, :, None]
    if strength >= 1:
        return out
    return img * (1 - strength) + out * strength


def misregister(img, dx, dy=None):
    """Shift the cyan (R) and magenta (G) plates in opposite directions."""
    if dy is None:
        dy = dx * 0.6
    if abs(dx) < 0.3 and abs(dy) < 0.3:
        return img
    out = img.copy()
    Mr = np.float32([[1, 0, dx], [0, 1, dy]])
    Mb = np.float32([[1, 0, -dx * 0.8], [0, 1, -dy * 0.8]])
    out[:, :, 0] = cv2.warpAffine(img[:, :, 0], Mr, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)
    out[:, :, 2] = cv2.warpAffine(img[:, :, 2], Mb, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)
    return out


def ink_lines(img, amount=1.0, thick=2, lo=60, hi=150):
    g = (cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY))
    g = cv2.bilateralFilter(g, 7, 50, 7)
    e = cv2.Canny(g, lo, hi)
    if thick > 1:
        e = cv2.dilate(e, np.ones((thick, thick), np.uint8))
    e = cv2.GaussianBlur(e.astype(np.float32) / 255, (0, 0), 0.7)
    return img * (1 - e[:, :, None] * amount * 0.9)


def posterize(img, levels=5):
    return np.round(img * (levels - 1)) / (levels - 1)


def grade(img, sat=1.0, contrast=1.0, lift=0.0, gain=1.0, tint=(1, 1, 1)):
    g = img.mean(2, keepdims=True)
    x = g + (img - g) * sat
    x = (x - 0.5) * contrast + 0.5
    x = x * gain + lift
    return np.clip(x * np.array(tint, np.float32), 0, 1)


def bloom(img, thresh=0.75, radius=18, amount=0.6):
    b = np.clip(img - thresh, 0, 1) / (1 - thresh)
    b = cv2.GaussianBlur(b, (0, 0), radius)
    return np.clip(img + b * amount, 0, 1)


def vignette(img, amount=0.35):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w * 0.75)) ** 2 + ((yy - h / 2) / (h * 0.7)) ** 2)
    return img * (1 - amount * np.clip(d, 0, 1.2) ** 2)[:, :, None]


_grain = None


def grain(img, i, amount=0.035):
    global _grain
    if _grain is None:
        r = np.random.default_rng(9)
        _grain = [cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 0.8) for _ in range(6)]
    return np.clip(img + _grain[i % 6][:, :, None] * amount, 0, 1)


def impact_frame(img, mode="ink", color=(0.92, 0.12, 0.12)):
    """1-2 frame comic impact: high-contrast ink silhouette on colour."""
    g = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    t = np.clip((g - 0.42) * 8 + 0.5, 0, 1)
    if mode == "ink":
        bg = np.array(color, np.float32)
        return bg * t[:, :, None] + np.zeros(3, np.float32) * (1 - t[:, :, None])
    inv = 1 - t
    return np.stack([inv, inv, inv], 2) * np.array([1, 0.97, 0.9], np.float32)


def flash(img, amount, color=(1, 1, 1)):
    return np.clip(img * (1 - amount) + np.array(color, np.float32) * amount, 0, 1)


# ------------------------------------------------------------------ overlay layers (drawn with OpenCV/PIL, composited with alpha)
def blank():
    return np.zeros((H, W, 4), np.float32)


def comp(img, layer):
    a = layer[:, :, 3:4]
    return img * (1 - a) + layer[:, :, :3] * a


def speedlines(img, center, n=90, inner=260, color=(1, 1, 1), alpha=0.85, seed=0, width=(2, 10), outer=2600):
    lay = np.zeros((H, W), np.uint8)
    r = np.random.default_rng(seed)
    cx, cy = center
    for _ in range(n):
        a = r.uniform(0, 2 * np.pi)
        r0 = inner * r.uniform(0.9, 1.8)
        wdt = r.uniform(*width)
        p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        a1, a2 = a - wdt / outer, a + wdt / outer
        pts = np.array([p0, (cx + math.cos(a1) * outer, cy + math.sin(a1) * outer), (cx + math.cos(a2) * outer, cy + math.sin(a2) * outer)], np.int32)
        cv2.fillConvexPoly(lay, pts, 255, cv2.LINE_AA)
    m = lay.astype(np.float32)[:, :, None] / 255 * alpha
    return img * (1 - m) + np.array(color, np.float32) * m


def rings(img, center, radii, color=(0.3, 0.95, 1.0), thick=4, alpha=1.0, squash=1.0):
    lay = np.zeros((H, W), np.uint8)
    for rr, a in radii:
        if rr <= 1:
            continue
        cv2.ellipse(lay, (int(center[0]), int(center[1])), (int(rr), int(rr * squash)), 0, 0, 360, int(255 * a), thick, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8)
    glow = cv2.GaussianBlur(lay, (0, 0), 9)
    m = np.clip(lay.astype(np.float32) / 255 + glow.astype(np.float32) / 255 * 0.8, 0, 1)[:, :, None] * alpha
    return img * (1 - m) + np.array(color, np.float32) * m


def brackets(img, box, color=(0.3, 0.95, 1.0), thick=6, arm=40, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = np.zeros((H, W), np.uint8)
    for (px, py, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv2.line(lay, (px, py), (px + sx * arm, py), 255, thick, cv2.LINE_AA)
        cv2.line(lay, (px, py), (px, py + sy * arm), 255, thick, cv2.LINE_AA)
    m = lay.astype(np.float32)[:, :, None] / 255 * alpha
    return img * (1 - m) + np.array(color, np.float32) * m


def pil_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def layer_to_np(pl):
    a = np.asarray(pl).astype(np.float32) / 255
    return a


def comp_pil(img, pl):
    return comp(img, layer_to_np(pl))


def caption(img, text, sub=None, pos=(70, 150), scale=1.0, rot=-2.0, alpha=1.0, box_color=(255, 214, 10), size=64):
    """Comic narration box: yellow box, heavy black border, drop shadow, heavy serif CJK."""
    if alpha <= 0.01 or scale <= 0.01:
        return img
    f = font(FONT_HEAVY, size)
    fs = font(FONT_SANS_B, int(size * 0.42))
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    tb = d.textbbox((0, 0), text.replace(" ", ""), font=f)
    tw, th = int(math.ceil(_tw(d, text, f))), tb[3] - tb[1]
    tb = (0, tb[1], tw, tb[3])
    sw = sh = 0
    if sub:
        sb = d.textbbox((0, 0), sub, font=fs)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    pad = int(size * 0.38)
    bw = max(tw, sw) + pad * 2
    bh = th + pad * 2 + (sh + int(size * 0.28) if sub else 0)
    box = Image.new("RGBA", (bw + 24, bh + 24), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rectangle([14, 14, bw + 14 + 6, bh + 14 + 6], fill=(0, 0, 0, 255))  # shadow
    bd.rectangle([6, 6, bw + 6, bh + 6], fill=box_color + (255,), outline=(0, 0, 0, 255), width=6)
    _draw(bd, (6 + pad, 6 + pad - tb[1]), text, f, fill=(12, 12, 12, 255))
    if sub:
        bd.text((6 + pad, 6 + pad + th + int(size * 0.28) - sb[1] + 2), sub, font=fs, fill=(40, 40, 40, 255))
    if scale != 1.0:
        box = box.resize((max(1, int(box.width * scale)), max(1, int(box.height * scale))), Image.BICUBIC)
    box = box.rotate(rot, resample=Image.BICUBIC, expand=True)
    pl = pil_layer()
    x, y = pos
    if pos[0] == "center":
        x = (W - box.width) // 2
    pl.alpha_composite(box, (int(x), int(y)))
    lay = layer_to_np(pl)
    lay[:, :, 3] *= alpha
    return comp(img, lay)


def onomatopoeia(img, text, center, size=220, fill=(255, 214, 10), outline=(0, 0, 0), extrude=(230, 40, 40), rot=-8, scale=1.0, alpha=1.0, depth=14):
    if alpha <= 0.01 or scale <= 0.01:
        return img
    f = font(FONT_IMPACT, int(size * scale))
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tb = tmp.textbbox((0, 0), text, font=f, stroke_width=int(size * scale * 0.06))
    tw, th = tb[2] - tb[0] + 60, tb[3] - tb[1] + 60 + depth
    im = Image.new("RGBA", (tw + depth * 2, th + depth * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sw = max(2, int(size * scale * 0.06))
    ox, oy = 30 - tb[0], 30 - tb[1]
    dark = tuple(int(c * 0.55) for c in extrude)
    d.text((ox + depth + 3, oy + depth + 3), text, font=f, fill=outline + (255,), stroke_width=sw + 2, stroke_fill=outline + (255,))
    for k in range(depth, 0, -1):
        d.text((ox + k, oy + k), text, font=f, fill=extrude + (255,), stroke_width=sw, stroke_fill=(dark if k > 1 else outline) + (255,))
    d.text((ox, oy), text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=outline + (255,))
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    pl = pil_layer()
    pl.alpha_composite(im, (int(center[0] - im.width / 2), int(center[1] - im.height / 2)))
    lay = layer_to_np(pl)
    lay[:, :, 3] *= alpha
    return comp(img, lay)


def label(img, text, sub, anchor, label_pos, alpha=1.0, color=(255, 214, 10), size=40, reveal=1.0):
    """Technical call-out: dot on the part, elbow leader line, label plate."""
    if alpha <= 0.01:
        return img
    pl = pil_layer()
    d = ImageDraw.Draw(pl)
    ax, ay = anchor
    lx, ly = label_pos
    ex = lx
    # leader line reveal
    pts = [(ax, ay), (ex, ay + (ly - ay) * 0.0), (ex, ly)]
    mid = (lx, ay)
    seg1 = math.dist((ax, ay), mid)
    seg2 = math.dist(mid, (lx, ly))
    L = (seg1 + seg2) * reveal
    if L <= seg1:
        p1 = (ax + (mid[0] - ax) * L / max(seg1, 1), ay)
        d.line([(ax, ay), p1], fill=color + (255,), width=4)
    else:
        d.line([(ax, ay), mid], fill=color + (255,), width=4)
        t2 = (L - seg1) / max(seg2, 1)
        d.line([mid, (lx, ay + (ly - ay) * t2)], fill=color + (255,), width=4)
    d.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], fill=color + (255,), outline=(0, 0, 0, 255), width=3)
    if reveal > 0.85:
        f = font(FONT_SANS_B, size)
        fs = font(FONT_SANS_M, int(size * 0.62))
        tb = d.textbbox((0, 0), text, font=f)
        sb = d.textbbox((0, 0), sub, font=fs) if sub else (0, 0, 0, 0)
        bw = max(tb[2] - tb[0], sb[2] - sb[0]) + 36
        bh = (tb[3] - tb[1]) + (sb[3] - sb[1] + 14 if sub else 0) + 30
        bx = lx - bw if lx > W / 2 else lx
        by = ly - bh / 2
        d.rectangle([bx + 6, by + 6, bx + bw + 6, by + bh + 6], fill=(0, 0, 0, 200))
        d.rectangle([bx, by, bx + bw, by + bh], fill=(16, 16, 18, 235), outline=color + (255,), width=3)
        d.text((bx + 18, by + 13 - tb[1]), text, font=f, fill=(255, 255, 255, 255))
        if sub:
            d.text((bx + 18, by + 13 + (tb[3] - tb[1]) + 12 - sb[1]), sub, font=fs, fill=color + (255,))
    lay = layer_to_np(pl)
    lay[:, :, 3] *= alpha
    return comp(img, lay)


def text_plain(img, text, pos, size=48, fill=(255, 255, 255), fontpath=None, alpha=1.0, anchor="mm", stroke=0, stroke_fill=(0, 0, 0), spacing=0):
    if alpha <= 0.01:
        return img
    pl = pil_layer()
    d = ImageDraw.Draw(pl)
    f = font(fontpath or FONT_SANS_B, size)
    if spacing:
        # manual letter spacing
        total = sum(d.textlength(ch, font=f) for ch in text) + spacing * (len(text) - 1)
        x = pos[0] - total / 2 if anchor[0] == "m" else pos[0]
        for ch in text:
            d.text((x, pos[1]), ch, font=f, fill=fill + (255,), anchor="l" + anchor[1], stroke_width=stroke, stroke_fill=stroke_fill + (255,))
            x += d.textlength(ch, font=f) + spacing
    elif " " in text and fontpath == FONT_HEAVY:
        total = _tw(d, text, f)
        x = pos[0] - total / 2 if anchor[0] == "m" else (pos[0] - total if anchor[0] == "r" else pos[0])
        _draw(d, (x, pos[1]), text, f, fill=fill + (255,), anchor="l" + anchor[1], stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    else:
        d.text(pos, text, font=f, fill=fill + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    lay = layer_to_np(pl)
    lay[:, :, 3] *= alpha
    return comp(img, lay)


def panel_border(img, thick=14, color=(0.06, 0.06, 0.06), inset=0):
    out = img.copy()
    t = thick
    out[inset : inset + t, :] = color
    out[H - inset - t : H - inset, :] = color
    out[:, inset : inset + t] = color
    out[:, W - inset - t : W - inset] = color
    return out


def wave_graph(img, t, y0, amp, phase, color, thick=6, alpha=1.0, invert=False, flat=0.0, seed=1, x0=60, x1=W - 60):
    """Draw a noise-like waveform (sum of sines). invert flips it; flat (0..1) blends towards a straight line."""
    xs = np.linspace(x0, x1, 400)
    r = np.random.default_rng(seed)
    comps = [(r.uniform(0.004, 0.03), r.uniform(0, 6), r.uniform(0.3, 1)) for _ in range(7)]
    ys = sum(a * np.sin(xs * f + p + phase) for f, p, a in comps)
    ys = ys / np.abs(ys).max()
    if invert:
        ys = -ys
    ys = ys * amp * (1 - flat)
    pts = np.stack([xs, y0 + ys], 1).astype(np.int32)
    lay = np.zeros((H, W), np.uint8)
    cv2.polylines(lay, [pts], False, 255, thick, cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), 10)
    m = np.clip(lay / 255 + glow / 255 * 0.9, 0, 1)[:, :, None].astype(np.float32) * alpha
    return img * (1 - m) + np.array(color, np.float32) * m


def letterbox_bars(img, amount):
    if amount <= 0:
        return img
    out = img.copy()
    b = int(H * 0.08 * amount)
    out[:b] = 0
    out[H - b :] = 0
    return out
