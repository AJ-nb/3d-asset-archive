"""Shared timeline for picture and sound. 24 fps, 144 BPM -> 1 beat = 10 frames, 1 bar = 40 frames."""
FPS = 24
BPM = 144
BEAT = 10          # frames per beat
BAR = 40           # frames per bar
W, H = 1080, 1920
TOTAL = 904        # 37.67 s (880 picture + 24 tail on the end card)

# Scenes (start, end) in frames
S = {
    "S1_hook":     (0, 60),
    "S2_city":     (60, 160),
    "S3_unfold":   (160, 240),
    "S4_scan":     (240, 320),
    "S5_compute":  (320, 400),
    "S6_assemble": (400, 600),
    "S7_blast":    (600, 680),
    "S8_bloom":    (680, 760),
    "S9_kv":       (760, TOTAL),
}

# Event cues (frames). Picture and sound both key off these.
CUE = {
    "noise_intrude": 36,              # first BEEP! breaks into the macro shot
    "city_hits": [60, 80, 100, 120, 140],  # KRAKK, HONK, BEEP, BZZZT, big boom
    "folded_cut": 160,
    "unfold": 200,                    # hinge ka-chunk
    "scan_start": 240,
    "pings": [240 + 5 * i for i in range(12)],   # 12 microphones
    "lockons": [300, 305, 310],
    "chip_cut": 320,
    "data_cut": 344,
    "invert": 360,                    # anti-phase wave computed
    "tapestop": 388,
    "explode": 400,
    "assemble_start": 440,
    "locks": [450, 470, 490, 500, 510, 520, 530, 540],   # 8 parts lock in
    "ratchet": (548, 560),
    "final_build": (560, 598),
    "final_lock": 600,               # everything locks -> anti-noise blast
    "silence": (636, 664),
    "drop": 680,
    "kv_cut": 760,
    "title": 796,
    "tagline": 820,
    "end_hit": 860,
}
