"""QC sheets for a rendered film: 9-grid overview + per-second strip. Usage: python qc.py <video> <out_prefix>"""
import subprocess, sys, numpy as np, cv2


def grab(video, t, w=270, h=480):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    im = np.frombuffer(raw, np.uint8).reshape(h, w, 3).copy()
    cv2.putText(im, f"{t:.2f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    return im


video, out = sys.argv[1], sys.argv[2]
ts = [1.6, 4.2, 8.6, 11.2, 15.0, 19.5, 22.4, 26.0, 33.8]
ims = [grab(video, t) for t in ts]
grid = np.concatenate([np.concatenate(ims[r * 3:(r + 1) * 3], 1) for r in range(3)], 0)
cv2.imwrite(out + "_9grid.jpg", grid)
ts2 = np.arange(0.5, 37.5, 1.0)
ims2 = [grab(video, t, 180, 320) for t in ts2]
rows = [np.concatenate(ims2[k:k + 10] + [np.zeros_like(ims2[0])] * (10 - len(ims2[k:k + 10])), 1) for k in range(0, len(ims2), 10)]
cv2.imwrite(out + "_strip.jpg", np.concatenate(rows, 0))
print("qc ok")
