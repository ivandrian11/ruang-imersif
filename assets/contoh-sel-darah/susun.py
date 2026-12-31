"""Room simulation from rendered frames.
python susun.py sheet DIR OUT.png f1,f2,...      contact sheet
python susun.py sim DIR OUT.mp4 [first last]     simulation video
"""
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

VW, VH, HH = 1280, 720, 4.5 / 8


def rays(eye, pitch, wide):
    eye = np.array(eye, float)
    f = np.array([0, 1, pitch]); f /= np.linalg.norm(f)
    s = np.array([1., 0, 0]); u = np.cross(s, f)
    px, py = np.meshgrid((np.arange(VW) + .5 - VW / 2) / VW * wide, -(np.arange(VH) + .5 - VH / 2) / VW * wide)
    D = f + px[..., None] * s + py[..., None] * u
    out = []
    with np.errstate(divide="ignore", invalid="ignore"):
        for n, ax, at in (("left", 0, 0), ("right", 0, 1), ("front", 1, 1), ("floor", 2, 0)):
            t = (at - eye[ax]) / D[..., ax]
            P = eye + t[..., None] * D
            P[..., ax] = at
            X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
            ok = (t > 0) & (X >= 0) & (X <= 1) & (Y >= 0) & (Y <= 1) & (Z >= 0) & (Z <= HH)
            X, Y, V = X[ok], Y[ok], 1 - Z[ok] / HH
            out.append((n, ok) + {"front": (X, V), "left": (Y, V), "right": (1 - Y, V), "floor": (Y, X)}[n])
    return out


BACK = rays((.5, -.62, .42), -.13, 1.5)             # seen from behind the audience


def sim(d, f, view=BACK):
    out = np.full((VH, VW, 3), 10, np.uint8)
    for n, ok, u, v in view:
        im = np.asarray(Image.open(os.path.join(d, n, f"{n}_{f:04d}.png")).convert("RGB"))
        h, w, _ = im.shape
        out[ok] = im[(v * (h - 1)).round().astype(int), (u * (w - 1)).round().astype(int)]
    return out


if __name__ == "__main__":
    mode, d, dst = sys.argv[1:4]
    if mode == "sheet":
        fs = [int(x) for x in sys.argv[4].split(",")]
        g = Image.new("RGB", (2 * 960, (len(fs) + 1) // 2 * 540))
        for i, f in enumerate(fs):
            g.paste(Image.fromarray(sim(d, f)).resize((956, 536), Image.LANCZOS), (i % 2 * 960, i // 2 * 540))
        g.save(dst)
    else:
        a, b = (int(x) for x in sys.argv[4:6]) if len(sys.argv) > 5 else (1, len(os.listdir(os.path.join(d, "front"))))
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30", "-i", "-",
                              "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "fast",
                              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
        with ThreadPoolExecutor(6) as ex:
            for k in range(a, b + 1, 60):
                for im in ex.map(lambda f: sim(d, f), range(k, min(b + 1, k + 60))):
                    p.stdin.write(im.tobytes())
        p.stdin.close()
        sys.exit(p.wait())
