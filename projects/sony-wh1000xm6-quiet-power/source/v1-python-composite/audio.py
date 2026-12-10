"""Original score + sound design for 《静，是超能力》, synthesised in code.
144 BPM, D minor -> D major ending. Outputs stems and a mix to ../05_音频/.
"""
import os, sys
import numpy as np
from scipy import signal as ss
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(__file__))
from timeline import FPS, BPM, TOTAL, CUE

SR = 48000
N = int(TOTAL / FPS * SR) + SR  # +1 s of safety tail
OUT = os.path.join(os.path.dirname(__file__), "..", "05_音频")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(144)
BEAT_S = 60 / BPM


def T(fr):
    return fr / FPS


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def bus():
    return np.zeros((N, 2), np.float32)


def place(b, sig, t, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        s = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * np.sqrt(2)
    else:
        s = sig
    if i < 0:
        s = s[-i:]
        i = 0
    if i >= N:
        return
    j = min(N, i + len(s))
    b[i:j] += (s[: j - i] * gain).astype(np.float32)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lp(x, fc, order=2):
    sos = ss.butter(order, min(fc, SR * 0.45), "low", fs=SR, output="sos")
    return ss.sosfilt(sos, x, axis=0)


def hp(x, fc, order=2):
    sos = ss.butter(order, fc, "high", fs=SR, output="sos")
    return ss.sosfilt(sos, x, axis=0)


def bp(x, lo, hi, order=2):
    sos = ss.butter(order, [lo, min(hi, SR * 0.45)], "band", fs=SR, output="sos")
    return ss.sosfilt(sos, x, axis=0)


def sweep_lp(x, curve):
    """Time-varying low-pass by crossfading a bank of static filters. curve = cutoff Hz per sample."""
    bank_f = np.array([80, 160, 320, 640, 1280, 2560, 5120, 10240, 18000.0])
    bank = [lp(x, f, 2) for f in bank_f]
    idx = np.interp(np.log2(np.clip(curve, 80, 18000)), np.log2(bank_f), np.arange(len(bank_f)))
    lo = np.floor(idx).astype(int)
    hi = np.minimum(lo + 1, len(bank_f) - 1)
    fr = idx - lo
    out = np.zeros_like(x)
    stack = np.stack(bank)
    ar = np.arange(len(x))
    out = stack[lo, ar] * (1 - fr) + stack[hi, ar] * fr
    return out


def noise(n):
    return rng.standard_normal(n)


def env_ad(n, a, d):
    t = np.arange(n) / SR
    e = np.exp(-np.maximum(t - a, 0) / d)
    if a > 0:
        e = np.where(t < a, t / a, e)
    return e


def saw(f, t, phase=0.0):
    return 2 * ((f * t + phase) % 1.0) - 1


def softclip(x, drive=1.0):
    return np.tanh(x * drive) / np.tanh(drive)


def make_ir(dur=2.6, damp=5000, seed=3):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.exp(-t * 6.9 / dur)
    ir = np.stack([r.standard_normal(n) * e, r.standard_normal(n) * e], 1)
    ir = lp(ir, damp)
    ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
    return ir / np.sqrt((ir ** 2).sum(0, keepdims=True)) * 0.9


IR_HALL = make_ir(2.8, 6000)
IR_ROOM = make_ir(0.9, 9000, 5)


def reverb(x, ir, wet=0.3):
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    y = np.stack([ss.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1)
    return x * (1 - wet) + y * wet


# ---------------------------------------------------------------- drums
def kick(hard=1.0):
    t = tt(0.55)
    f = 44 + 120 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / (0.22 * hard))
    click = hp(noise(len(t)), 2500) * np.exp(-t / 0.003) * 0.35
    return softclip(body * 1.1 + click, 1.6)


def snare():
    t = tt(0.45)
    tone = np.sin(2 * np.pi * 186 * t) * np.exp(-t / 0.07) * 0.55
    nz = bp(noise(len(t)), 900, 9000) * np.exp(-t / 0.13) * 0.9
    return softclip(tone + nz, 1.3)


def clap():
    t = tt(0.4)
    n = bp(noise(len(t)), 900, 4000)
    e = np.zeros(len(t))
    for d in (0, 0.009, 0.018):
        e += np.where(t >= d, np.exp(-(t - d) / 0.008), 0)
    e += np.where(t >= 0.027, np.exp(-(t - 0.027) / 0.12), 0) * 0.8
    return n * e * 0.8


def hat(open_=False):
    t = tt(0.3 if open_ else 0.07)
    return hp(noise(len(t)), 7500, 3) * np.exp(-t / (0.11 if open_ else 0.022)) * 0.5


def tom(f0=110, dec=0.35):
    t = tt(0.9)
    f = f0 * (1 + 0.6 * np.exp(-t / 0.05))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return softclip(np.sin(ph) * np.exp(-t / dec) + lp(noise(len(t)), 1800) * np.exp(-t / 0.05) * 0.3, 1.4)


def boom(f0=52, dec=0.9):
    t = tt(2.2)
    f = f0 * (1 + 1.2 * np.exp(-t / 0.06))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / dec)
    nz = lp(noise(len(t)), 2200) * np.exp(-t / 0.25) * 0.5
    return softclip(body + nz, 2.0)


def impact(size=1.0):
    """Cinematic hit: boom + sub drop + noise crack, with hall tail."""
    t = tt(3.0)
    sub_f = 70 * np.exp(-t / 0.9) + 28
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-t / 1.1)
    crack = bp(noise(len(t)), 300, 9000) * np.exp(-t / 0.18)
    metal = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / d) for f, d in ((1870, 0.5), (3110, 0.35), (4730, 0.25))) * 0.12
    b = np.zeros(len(t))
    bm = boom(46, 1.0)
    b[: len(bm)] += bm
    x = softclip(sub * 0.9 * size + crack * 0.55 + metal + b * 0.8, 1.5)
    return reverb(x, IR_HALL, 0.35)


def riser(dur, f0=300, f1=9000):
    t = tt(dur)
    n = noise(len(t))
    curve = f0 * (f1 / f0) ** ((t / dur) ** 1.6)
    x = sweep_lp(n, curve) * (t / dur) ** 2.2
    tone_f = 110 * 2 ** (3 * (t / dur) ** 1.5)
    tone = saw(tone_f, t) * 0.0
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.25 * (t / dur) ** 2
    return x * 0.6 + tone


def reverse_swell(dur, chord_midi=(50, 57, 62, 65)):
    t = tt(dur)
    x = sum(saw(midi(m), t, rng.uniform()) for m in chord_midi) / len(chord_midi)
    x = lp(x, 2500) + noise(len(t)) * 0.15
    x = x * np.exp(-t / (dur * 0.35))
    y = reverb(x, IR_HALL, 0.8)[::-1]
    return y * 0.7


def whoosh(dur=0.6, up=True):
    t = tt(dur)
    k = t / dur
    curve = 400 * (25 ** (k if up else 1 - k))
    e = np.sin(np.pi * k) ** 1.5
    return sweep_lp(noise(len(t)), curve) * e * 0.9


# ---------------------------------------------------------------- synths
def supersaw(freqs, dur, voices=7, detune=0.012, cutoff=4000, a=0.005, d=0.6, sustain=None):
    t = tt(dur)
    x = np.zeros(len(t))
    for f in freqs:
        for v in range(voices):
            dt = (v - (voices - 1) / 2) / ((voices - 1) / 2) * detune
            x += saw(f * (1 + dt), t, rng.uniform())
    x /= voices * len(freqs) ** 0.7
    x = lp(x, cutoff, 2)
    e = env_ad(len(t), a, d) if sustain is None else np.minimum(1, np.where(t < a, t / max(a, 1e-4), 1.0)) * np.where(t > dur - 0.08, (dur - t) / 0.08, 1)
    return x * e


def pluck(f, dur=0.25, cutoff=3500):
    t = tt(dur)
    x = saw(f, t) * 0.6 + np.sign(np.sin(2 * np.pi * f * 2 * t)) * 0.25
    x = sweep_lp(x, cutoff * np.exp(-t / 0.06) + 300)
    return x * env_ad(len(t), 0.002, 0.09)


def sub(f, dur):
    t = tt(dur)
    e = np.minimum(1, t / 0.006) * np.where(t > dur - 0.03, (dur - t) / 0.03, 1)
    return np.sin(2 * np.pi * f * t) * e


def reese(f, dur, cutoff_lo=250, cutoff_hi=1400, lfo=2.4):
    t = tt(dur)
    x = saw(f * 0.993, t) + saw(f * 1.007, t, 0.3) + saw(f / 2, t) * 0.5
    curve = cutoff_lo + (cutoff_hi - cutoff_lo) * (0.5 + 0.5 * np.sin(2 * np.pi * lfo * t))
    x = sweep_lp(x, curve)
    e = np.minimum(1, t / 0.01) * np.where(t > dur - 0.03, (dur - t) / 0.03, 1)
    return softclip(x * e * 0.7, 2.2)


def brass(freqs, dur=0.5):
    t = tt(dur)
    x = np.zeros(len(t))
    for f in freqs:
        for v in range(5):
            x += saw(f * (1 + (v - 2) * 0.004), t, rng.uniform())
    x /= 5 * len(freqs) ** 0.7
    x = sweep_lp(x, 600 + 4200 * np.exp(-t / 0.12))
    return softclip(x * env_ad(len(t), 0.012, 0.35) * 1.2, 1.3)


def pad(freqs, dur, cutoff=2200, attack=0.4):
    t = tt(dur)
    x = np.zeros(len(t))
    for f in freqs:
        for v in range(6):
            x += saw(f * (1 + (v - 2.5) * 0.005), t, rng.uniform())
    x /= 6 * len(freqs) ** 0.7
    x = lp(x, cutoff)
    e = np.minimum(1, t / attack) * np.where(t > dur - 0.3, np.maximum(dur - t, 0) / 0.3, 1)
    return x * e


# ---------------------------------------------------------------- noise villains (diegetic SFX)
def horn():
    t = tt(0.55)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 6 * t)
    x = np.sign(np.sin(2 * np.pi * 415 * vib * t)) + np.sign(np.sin(2 * np.pi * 523 * vib * t))
    x = lp(x, 2800) * np.minimum(1, t / 0.02) * np.where(t > 0.45, (0.55 - t) / 0.1, 1)
    return softclip(x * 0.5, 2)


def beep(n=2):
    out = np.zeros(int(SR * 0.5))
    t = tt(0.07)
    b = np.sin(2 * np.pi * 2100 * t) * np.minimum(1, np.minimum(t, 0.07 - t) / 0.004)
    for k in range(n):
        i = int(k * 0.12 * SR)
        out[i : i + len(b)] += b
    return out * 0.6


def bzzzt():
    t = tt(0.7)
    x = saw(96, t) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 31 * t)))
    x = hp(x, 180) + saw(192, t) * 0.3
    return softclip(x * np.minimum(1, t / 0.01) * np.where(t > 0.6, (0.7 - t) / 0.1, 1), 3) * 0.5


def krakk():
    t = tt(0.8)
    crack = bp(noise(len(t)), 600, 7000) * np.exp(-t / 0.06)
    crackle = np.zeros(len(t))
    for _ in range(40):
        i = rng.integers(0, int(0.5 * SR))
        crackle[i : i + 60] += rng.uniform(-1, 1) * np.exp(-np.arange(60) / 12)
    thump = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.15)
    return softclip(crack + crackle * 0.6 + thump, 1.8) * 0.8


def city_bed(dur):
    t = tt(dur)
    brown = np.cumsum(noise(len(t)))
    brown = hp(brown - np.mean(brown), 30)
    brown = lp(brown, 400)
    brown /= np.abs(brown).max() + 1e-9
    return brown * 0.5 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t))


# ---------------------------------------------------------------- mechanical motifs
def clunk(pitch=1.0, weight=1.0):
    t = tt(0.6)
    click = hp(noise(len(t)), 3000) * np.exp(-t / 0.0025) * 0.7
    ping = sum(np.sin(2 * np.pi * f * pitch * t) * np.exp(-t / d) for f, d in ((2150, 0.09), (3420, 0.06), (5710, 0.04), (7930, 0.03))) * 0.18
    thump = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.07) * weight
    return reverb(softclip(click + ping + thump, 1.4), IR_ROOM, 0.18)


def kachunk():
    a = clunk(1.25, 0.4)
    b = clunk(0.8, 1.2)
    out = np.zeros((len(a) + int(0.075 * SR), 2))
    out[: len(a)] += a
    out[int(0.075 * SR) : int(0.075 * SR) + len(b)] += b * 1.1
    return out


def servo(dur=0.3, f0=280, f1=900):
    t = tt(dur)
    f = f0 + (f1 - f0) * (t / dur)
    ph = np.cumsum(f) / SR
    x = 2 * (ph % 1.0) - 1
    x = bp(x, 400, 4000) * np.sin(np.pi * t / dur) ** 0.7
    return x * 0.25


def ping(i):
    t = tt(0.5)
    f = 1320 * 2 ** (i / 12 * 1.0)
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.09) * 0.5 + np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t / 0.04) * 0.15


def lockon():
    t = tt(0.06)
    return np.sign(np.sin(2 * np.pi * 1760 * t)) * 0.25 * np.minimum(1, np.minimum(t, 0.06 - t) / 0.003)


def glitch(dur=0.25):
    t = tt(dur)
    x = np.sign(np.sin(2 * np.pi * rng.uniform(200, 1200) * t))
    seg = int(SR * 0.012)
    for k in range(0, len(x), seg):
        x[k : k + seg] *= rng.choice([0, 1, 1, 0.5])
    x = np.round(x * 6) / 6
    return hp(x, 300) * 0.25


# ================================================================ ARRANGEMENT
music = bus()   # tonal elements (side-chained)
drums = bus()
sfx = bus()     # diegetic / mechanical / villain sounds
noisebed = bus()  # the "noise" that gets cancelled
air = bus()  # never ducked: the sound of silence

D_MIN = {"Dm": (50, 53, 57), "Bb": (46, 50, 53), "F": (53, 57, 60), "C": (48, 52, 55), "Gm": (55, 58, 62), "A": (45, 49, 52), "D": (50, 54, 57)}

kick_times = []


def K(fr, g=1.0, hard=1.0):
    place(drums, kick(hard), T(fr), 0.9 * g)
    kick_times.append(T(fr))


# ---- S1 hook (0-60): sub drone, room tone, heartbeat ticks, noise intrusion
place(music, sub(midi(26), T(60)) * np.linspace(0, 1, int(T(60) * SR)) ** 2, 0, 0.35)
for fr in (10, 20):
    place(sfx, clunk(1.6, 0.2)[:, 0] * 0.25, T(fr), 0.6)
place(sfx, reverse_swell(T(26)), T(10), 0.35)
place(noisebed, beep(2), T(CUE["noise_intrude"]), 0.9, 0.3)
place(sfx, glitch(0.3), T(CUE["noise_intrude"]), 0.7)
place(noisebed, horn(), T(46), 0.5, -0.4)
place(sfx, riser(T(14), 500, 7000), T(46), 0.6)

# ---- S2 noise city (60-160): half-time heavy groove + villain hits
place(noisebed, city_bed(T(100)), T(60), 0.55)
bars = range(60, 160, 40)
for b0 in bars:
    K(b0, 1.1)
    K(b0 + 25, 0.8)
    place(drums, snare(), T(b0 + 20), 0.7)
    place(drums, clap(), T(b0 + 20), 0.5)
    for h in range(0, 40, 5):
        place(drums, hat(), T(b0 + h), 0.35 if h % 10 else 0.5, 0.2)
# reese bass riff D - D - F - E
riff = [(60, 26, 20), (80, 26, 10), (90, 29, 10), (100, 26, 20), (120, 26, 10), (130, 31, 5), (135, 29, 5), (140, 28, 20)]
for fr, m, ln in riff:
    place(music, reese(midi(m + 12), T(ln)), T(fr), 0.55)
    place(music, sub(midi(m), T(ln)), T(fr), 0.45)
# villain hits on the letters
h = CUE["city_hits"]
place(noisebed, krakk(), T(h[0]), 1.0, 0.2)
place(sfx, impact(0.7), T(h[0]), 0.45)
place(noisebed, horn(), T(h[1]), 0.9, -0.5)
place(noisebed, horn(), T(h[1] + 4), 0.6, -0.3)
place(noisebed, beep(3), T(h[2]), 0.9, 0.5)
place(noisebed, bzzzt(), T(h[3]), 0.9, -0.2)
place(noisebed, krakk(), T(h[4]), 0.9, 0)
place(sfx, impact(1.0), T(h[4]), 0.55)
place(music, brass(tuple(midi(m) for m in (50, 53, 56)), 0.6), T(h[4]), 0.4)  # dissonant stab
place(sfx, riser(T(20), 300, 9000), T(140), 0.7)

# ---- S3 unfold (160-240)
place(sfx, impact(0.6), T(CUE["folded_cut"]), 0.4)
for fr in range(160, 200, 5):
    place(drums, hat(), T(fr), 0.28, -0.2)  # clock ticks
place(music, pad(tuple(midi(m) for m in (38, 50, 53, 57)), T(40), 1200, 0.5), T(160), 0.35)
place(sfx, servo(0.35, 200, 700), T(CUE["unfold"] - 8), 0.8)
place(sfx, kachunk(), T(CUE["unfold"]), 1.25)
K(CUE["unfold"], 1.2, 1.3)
place(sfx, impact(0.9), T(CUE["unfold"]), 0.5)
# hero motif D-F-A ... C on brass
for k, (fr, m) in enumerate([(200, 62), (210, 65), (215, 69), (225, 72), (230, 69)]):
    place(music, brass((midi(m), midi(m - 12)), 0.45), T(fr), 0.42)
for fr in (200, 220):
    place(drums, snare(), T(fr + 10), 0.6)
for fr in (232, 234, 236, 238):
    place(drums, tom(140 - (fr - 232) * 8, 0.2), T(fr), 0.55)

# ---- S4 scan (240-320): 8th pulse bass, 12 pings, lock-ons
for fr in range(240, 320, 5):
    place(music, pluck(midi(38), 0.18, 900), T(fr), 0.55)
for b0 in (240, 280):
    K(b0)
    K(b0 + 20, 0.9)
    place(drums, clap(), T(b0 + 10), 0.35)
    place(drums, clap(), T(b0 + 30), 0.35)
for i, fr in enumerate(CUE["pings"]):
    place(sfx, reverb(ping(i), IR_HALL, 0.35), T(fr), 0.55, -0.6 + 1.2 * (i % 2))
for fr in CUE["lockons"]:
    place(sfx, lockon(), T(fr), 0.8)
    place(sfx, lockon(), T(fr + 1.2), 0.6)
place(music, pad(tuple(midi(m) for m in (50, 53, 57, 60)), T(80), 2400, 0.8), T(240), 0.3)
place(sfx, riser(T(16), 600, 8000), T(304), 0.45)

# ---- S5 compute (320-400): glitch arps 16ths, inversion whoop, tape stop
arp = [62, 65, 69, 74, 69, 65]
for k, fr in enumerate(np.arange(320, 388, 2.5)):
    place(music, pluck(midi(arp[k % len(arp)] + (0 if fr < 360 else 3)), 0.12, 5000), T(fr), 0.32, -0.5 + (k % 2))
for b0 in (320, 360):
    K(b0)
    K(b0 + 10, 0.7)
    K(b0 + 20)
    place(drums, snare(), T(b0 + 30), 0.6)
    for hh in range(0, 40, 2):
        place(drums, hat(), T(b0 + hh * 1.25), 0.22)
place(sfx, glitch(0.25), T(CUE["chip_cut"]), 0.7)
place(sfx, whoosh(0.5), T(CUE["data_cut"] - 6), 0.7)
place(sfx, glitch(0.4), T(CUE["data_cut"]), 0.5)
place(sfx, whoosh(0.8, False), T(CUE["invert"]), 0.6)
place(music, sub(midi(26), T(40)), T(360), 0.4)
place(noisebed, horn(), T(372), 0.4, 0.6)  # the noise is still coming

# ---- S6 explode + assemble (400-600)
place(sfx, impact(1.1), T(CUE["explode"]), 0.7)
place(sfx, kachunk(), T(CUE["explode"]), 0.8)
place(music, sub(midi(26), T(40)) * np.exp(-tt(T(40)) / 0.8), T(400), 0.5)
place(sfx, reverse_swell(T(40), (50, 57, 62, 65, 69)), T(400), 0.55)
place(sfx, whoosh(1.2), T(410), 0.4)
# assembly groove 440-560: four on the floor, snare 2/4, 16th hats
for b0 in range(440, 560, 40):
    for q in range(4):
        K(b0 + q * 10, 1.0)
    place(drums, snare(), T(b0 + 10), 0.65)
    place(drums, snare(), T(b0 + 30), 0.65)
    place(drums, clap(), T(b0 + 30), 0.4)
    for hh in range(16):
        place(drums, hat(hh % 4 == 2), T(b0 + hh * 2.5), 0.25 if hh % 2 else 0.33, 0.25)
# chords under assembly: Dm Bb F C (1 bar each), filter opening
prog = ["Dm", "Bb", "F"]
for k, b0 in enumerate(range(440, 560, 40)):
    ch = D_MIN[prog[k]]
    place(music, supersaw([midi(m + 12) for m in ch], T(40), cutoff=1200 + 900 * k, a=0.01, d=0.5, sustain=True), T(b0), 0.3)
    place(music, sub(midi(ch[0] - 12), T(40)), T(b0), 0.45)
    for e in range(8):
        place(music, reese(midi(ch[0]), T(4), 300, 900), T(b0 + e * 5), 0.25)
# part locks: servo in, clunk on the lock, pitch rises per part
for i, fr in enumerate(CUE["locks"]):
    place(sfx, servo(0.22, 300 + 40 * i, 1100 + 80 * i), T(fr) - 0.22, 0.7, -0.5 + (i % 2))
    place(sfx, clunk(0.9 + 0.08 * i, 1.0), T(fr), 1.0, -0.3 + 0.6 * (i % 2))
    place(drums, tom(90 + 12 * i, 0.25), T(fr), 0.35)
a0, a1 = CUE["ratchet"]
for k, fr in enumerate(np.arange(a0, a1, 1.0)):
    place(sfx, clunk(1.5 + 0.03 * k, 0.15)[:, 0] * 0.4, T(fr), 0.8, 0.3)
f0, f1 = CUE["final_build"]
place(sfx, riser(T(f1 - f0 + 2), 250, 12000), T(f0), 0.9)
for k, fr in enumerate(np.arange(f0, f1, 2.5)):
    place(drums, snare(), T(fr), 0.25 + 0.4 * k / 16)
place(music, supersaw([midi(m + 12) for m in D_MIN["C"]], T(f1 - f0), cutoff=6000, a=0.3, d=1, sustain=True), T(f0), 0.32)
place(music, sub(midi(36), T(f1 - f0)), T(f0), 0.4)

# ---- S7 final lock + blast + silence (600-680)
FL = CUE["final_lock"]
place(sfx, kachunk(), T(FL), 1.4)
place(sfx, impact(1.4), T(FL), 1.0)
K(FL, 1.4, 1.6)
place(music, brass([midi(m) for m in (50, 57, 62, 65, 69)], 1.6), T(FL), 0.55)
place(music, supersaw([midi(m + 12) for m in D_MIN["Dm"]], T(36), cutoff=7000, a=0.002, d=0.7), T(FL), 0.45)
place(sfx, whoosh(1.4), T(FL + 2), 0.8)
# the noise returns one last time... and gets cancelled (anti-phase) -> handled in noisebed automation below
place(noisebed, city_bed(T(40)), T(FL), 0.8)
place(noisebed, horn(), T(FL + 4), 0.9, -0.5)
place(noisebed, bzzzt(), T(FL + 8), 0.8, 0.4)
place(noisebed, beep(3), T(FL + 12), 0.7, 0.6)
s0, s1 = CUE["silence"]
# silence: a single high shimmer and a soft tick
t_sh = tt(T(s1 - s0))
shimmer = np.sin(2 * np.pi * midi(86) * t_sh) * np.exp(-t_sh / 0.9) * 0.05 + np.sin(2 * np.pi * midi(93) * t_sh) * np.exp(-t_sh / 0.6) * 0.03
place(air, reverb(shimmer, IR_HALL, 0.6), T(s0 + 2), 1.4)
place(air, reverse_swell(T(CUE["drop"] - s1 + 2), (50, 57, 62, 66, 69)), T(s1 - 2), 0.75)
place(air, riser(T(CUE["drop"] - s1), 1500, 14000) * 0.5, T(s1), 0.5)

# ---- S8 drop (680-760): heroic, full
DR = CUE["drop"]
place(sfx, impact(1.2), T(DR), 0.7)
prog2 = ["Dm", "Bb", "F", "C"]
for k in range(4):
    fr = DR + k * 20
    ch = D_MIN[prog2[k]]
    place(music, supersaw([midi(m + 12) for m in ch] + [midi(ch[0] + 24)], T(20), cutoff=7500, a=0.003, d=0.9, sustain=True), T(fr), 0.42)
    place(music, sub(midi(ch[0] - 12), T(20)), T(fr), 0.55)
    for e in range(4):
        place(music, reese(midi(ch[0]), T(4.5), 400, 1800), T(fr + e * 5), 0.3)
lead = [(680, 74), (685, 77), (690, 81), (700, 79), (705, 77), (710, 74), (720, 77), (725, 81), (730, 84), (740, 83), (745, 81), (750, 79)]
for fr, m in lead:
    place(music, pluck(midi(m), 0.3, 7000), T(fr), 0.33, 0.2)
for b0 in (680, 720):
    for q in range(4):
        K(b0 + q * 10, 1.05)
    place(drums, snare(), T(b0 + 10), 0.7)
    place(drums, snare(), T(b0 + 30), 0.7)
    place(drums, clap(), T(b0 + 10), 0.45)
    place(drums, clap(), T(b0 + 30), 0.45)
    for hh in range(16):
        place(drums, hat(hh % 4 == 2), T(b0 + hh * 2.5), 0.3, -0.2)
place(sfx, riser(T(16), 600, 9000), T(744), 0.5)

# ---- S9 end card (760-904): Bb -> C -> D major (picardy), logo hit, end hit
KV = CUE["kv_cut"]
place(sfx, impact(0.9), T(KV), 0.55)
place(music, pad([midi(m) for m in (46, 58, 62, 65)], T(20) + 0.3, 3500, 0.05), T(KV), 0.45)
place(music, pad([midi(m) for m in (48, 60, 64, 67)], T(16) + 0.3, 3500, 0.05), T(780), 0.45)
place(music, sub(midi(34), T(20)), T(KV), 0.5)
place(music, sub(midi(36), T(16)), T(780), 0.5)
K(KV, 1.1)
K(780, 1.0)
for fr in (790, 792.5, 795):
    place(drums, tom(150 - (fr - 790) * 6, 0.2), T(fr), 0.5)
TI = CUE["title"]
place(sfx, kachunk(), T(TI), 1.0)
place(sfx, impact(1.1), T(TI), 0.8)
K(TI, 1.3, 1.5)
place(music, brass([midi(m) for m in (50, 57, 62, 66, 69)], 2.5), T(TI), 0.45)
place(music, pad([midi(m) for m in (38, 50, 57, 62, 66, 69, 74)], T(TOTAL - TI), 5000, 0.02), T(TI), 0.5)
place(music, sub(midi(26), T(TOTAL - TI)) * np.exp(-tt(T(TOTAL - TI)) / 2.5), T(TI), 0.5)
place(sfx, whoosh(0.5), T(CUE["tagline"] - 4), 0.35)
place(sfx, clunk(1.3, 0.3), T(CUE["tagline"]), 0.5)
EH = CUE["end_hit"]
place(sfx, impact(1.0), T(EH), 0.6)
place(sfx, kachunk(), T(EH), 0.7)

# ================================================================ MIX
# side-chain pump on the music bus
pump = np.ones(N)
for kt in kick_times:
    i = int(kt * SR)
    L = int(0.32 * SR)
    j = min(N, i + L)
    seg = 1 - 0.55 * np.exp(-np.arange(j - i) / (0.09 * SR))
    pump[i:j] = np.minimum(pump[i:j], seg)
music *= pump[:, None]

# music reverb send
music = reverb(music, IR_HALL, 0.22)
drums = reverb(drums, IR_ROOM, 0.12)

# tape stop at the end of S5: decelerate everything from tapestop -> explode
def tapestop(x, a, b):
    i0, i1 = int(T(a) * SR), int(T(b) * SR)
    seg = x[i0:i1].copy()
    n = len(seg)
    k = np.arange(n) / n
    pos = np.cumsum(1 - k ** 0.8)  # playback speed 1 -> 0
    pos = pos / pos[-1] * n * 0.55
    out = np.stack([np.interp(pos, np.arange(n), seg[:, c]) for c in range(2)], 1)
    out *= (1 - k[:, None]) ** 0.5
    x[i0:i1] = out
    return x

for b in (music, drums):
    tapestop(b, CUE["tapestop"], CUE["explode"])

# anti-noise: the noise bed is cancelled by its own inverted copy, faded in over the blast
anti = np.zeros(N)
a0 = int(T(FL + 2) * SR)
a1 = int(T(s0) * SR)
anti[a0:a1] = np.linspace(0, 1, a1 - a0) ** 0.7
anti[a1:] = 1
nb = noisebed * (1 - anti[:, None])  # noise + (-noise * anti)
# also duck everything into the silence window
duck = np.ones(N)
d0, d1 = int(T(s0) * SR), int(T(s1) * SR)
duck[d0 - int(0.12 * SR) : d0] = np.linspace(1, 0.04, int(0.12 * SR))
duck[d0:d1] = 0.04
duck[d1 : d1 + int(0.3 * SR)] = np.linspace(0.04, 1, int(0.3 * SR))
music_d = music * duck[:, None]
drums_d = drums * duck[:, None]
# keep the shimmer/reverse swell audible in the silence (they are on music/sfx); restore sfx partially
sfx_d = sfx * np.maximum(duck, 0.06)[:, None]

mix = music_d * 0.9 + drums_d * 0.85 + sfx_d * 0.8 + nb * 0.7 + air
# master: gentle glue + soft limit
mix = softclip(mix * 0.8, 1.05)
peak = np.abs(mix).max()
mix = mix / peak * 0.7

end = int(T(TOTAL) * SR)
fade = int(0.6 * SR)
mix[end - fade : end] *= np.linspace(1, 0, fade)[:, None]
mix = mix[:end]


def write(name, x):
    x = x[:end]
    p = np.abs(x).max() + 1e-9
    wavfile.write(os.path.join(OUT, name), SR, (x / max(p, 1.0) * 32767 * 0.98).astype(np.int16))


write("配乐_music.wav", music_d)
write("鼓组_drums.wav", drums_d)
write("音效_sfx.wav", sfx_d)
write("噪音层_noise.wav", nb)
wavfile.write(os.path.join(OUT, "混音总轨_mix.wav"), SR, (mix * 32767).astype(np.int16))
print("ok", mix.shape, end / SR)
