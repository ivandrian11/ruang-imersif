"""Projection test pattern for the immersive room.

A_main  3840x2160 : main screen
B_side  1920x4080 : left (1920x1080) / floor (1920x1920) / right (1920x1080, rotated 180)
In B, the main screen touches the right edge of left/right and the TOP edge of the floor.
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS, SECONDS = 30, 10
N = FPS * SECONDS
W, H, S = 1920, 1080, 1920
R = 110                                            # ball radius
FONT = "C:/Windows/Fonts/arialbd.ttf"
SEAM = {"LM": "#FF3B30", "MR": "#34C759", "LF": "#FFD60A", "MF": "#FF4FD8", "RF": "#32D7FF"}


def font(px):
    return ImageFont.truetype(FONT, int(px))


def text(img, xy, s, px, fill="white", rot=0):
    f = font(px)
    b = f.getbbox(s, stroke_width=int(px / 14))
    t = Image.new("RGBA", (int(b[2] - b[0]) + 8, int(b[3] - b[1]) + 8))
    ImageDraw.Draw(t).text((4 - b[0], 4 - b[1]), s, font=f, fill=fill, stroke_width=int(px / 14), stroke_fill="black")
    t = t.rotate(rot, expand=True)
    img.paste(t, (int(xy[0] - t.width / 2), int(xy[1] - t.height / 2)), t)


def base(w, h, k, bg, seams):
    """seams: {'l'|'r'|'t'|'b': seam key}; k = pixel scale."""
    im = Image.new("RGB", (w * k, h * k), bg)
    d = ImageDraw.Draw(im)
    for i in range(0, max(w, h) + 1, 120):
        c, t = ("#FFFFFF", 3 * k) if i % 480 == 0 else ("#8A93A6", k)
        if i <= w:
            d.line([(i * k, 0), (i * k, h * k)], fill=c, width=t)
        if i <= h:
            d.line([(0, i * k), (w * k, i * k)], fill=c, width=t)
    rad = min(w, h) / 2 - 60
    for cx, cy, r in [(w / 2, h / 2, rad)] + [(x, y, 110) for x in (180, w - 180) for y in (180, h - 180)]:
        d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], outline="white", width=4 * k)
    b = 36 * k
    box = {"l": (0, 0, b, h * k), "r": (w * k - b, 0, w * k, h * k), "t": (0, 0, w * k, b), "b": (0, h * k - b, w * k, h * k)}
    for side, key in seams.items():
        d.rectangle(box[side], fill=SEAM[key])
    d.rectangle([0, 0, w * k - 1, h * k - 1], outline="white", width=2 * k)   # outermost pixels: reveals cropping
    return im


main = base(W, H, 2, "#16203A", {"l": "LM", "r": "MR", "b": "MF"})
left = base(W, H, 1, "#3A1620", {"r": "LM", "b": "LF"})
right = base(W, H, 1, "#251640", {"l": "MR", "b": "RF"})
floor = base(S, S, 1, "#0F3634", {"t": "LF", "r": "MF", "b": "RF"})
text(main, (W, 760), "MAIN SCREEN", 230)
text(main, (W, 960), "3840 x 2160", 100)
text(main, (W, 330), "▲ ATAS", 130)
for im, name in ((left, "KIRI"), (right, "KANAN")):
    text(im, (W / 2, 350), name, 170)
    text(im, (W / 2, 470), "1920 x 1080", 60)
    text(im, (W / 2, 165), "▲ ATAS", 65)
# Floor labels read upright for someone facing the main screen (= top of the floor part in the video).
text(floor, (1130, S / 2), "LANTAI", 170, rot=-90)
text(floor, (1010, S / 2), "1920 x 1920", 60, rot=-90)
text(floor, (1780, S / 2), "▲ KE MAIN SCREEN", 75, rot=-90)
text(floor, (S / 2, 120), "▲ KE KIRI", 75)
text(floor, (S / 2, S - 120), "▲ KE KANAN", 75, rot=180)


def ball(r, col):
    im = Image.new("RGBA", (r * 8, r * 8))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, r * 8 - 4, r * 8 - 4], fill="white")
    d.ellipse([r * .6, r * .6, r * 7.4, r * 7.4], fill=col)
    d.ellipse([r * 3, r * 3, r * 5, r * 5], fill="white")
    return im.resize((r * 2, r * 2), Image.LANCZOS)


COL = ("#FF9500", "#0A84FF", "#BF5AF2")
B1, B2 = [ball(R, c) for c in COL], [ball(R * 2, c) for c in COL]


def stamp(im, i, x, y, k=1):
    s = (B2 if k == 2 else B1)[i]
    im.paste(s, (round((x - R) * k), round((y - R) * k)), s)


def frame(n):
    t = n / N
    m, l, r, f = main.copy(), left.copy(), right.copy(), floor.copy()
    s = -R + t * (3 * W + 2 * R)                   # orange: left > main > right
    stamp(l, 0, s, 660); stamp(m, 0, s - W, 660, 2); stamp(r, 0, s - 2 * W, 660)
    y = -R + t * (2 * H + S + 2 * R)               # blue: left > floor > right
    stamp(l, 1, 600, y); stamp(f, 1, 600, y - H); stamp(r, 1, W - 600, H - (y - H - S))
    q = -R + t * (H + S + 2 * R)                   # purple: main > floor, towards the back
    stamp(m, 2, 1440, q, 2); stamp(f, 2, S - (q - H), 1440)
    tag = f"{n // FPS:02d}:{n % FPS:02d}"
    text(m, (W, 1500), tag, 190, "#FFD60A")
    for im in (l, r):
        text(im, (W / 2, 880), tag, 95, "#FFD60A")
    text(f, (840, S / 2), tag, 95, "#FFD60A", rot=-90)
    b = Image.new("RGB", (W, 2 * H + S))
    b.paste(l, (0, 0)); b.paste(f.rotate(90), (0, H)); b.paste(r.rotate(180), (0, H + S))
    return m, b


# ---- room simulation: rays against the real room planes, sampling A and B
VW, VH, HH = 1280, 720, H / W                      # room is 1 x 1 x 0.5625
eye = np.array([.5, -.72, .62])
fwd = np.array([0, 1, -.27]); fwd /= np.linalg.norm(fwd)
side = np.array([1., 0, 0]); up = np.cross(side, fwd)
px, py = np.meshgrid((np.arange(VW) + .5 - VW / 2) / VW * 1.45, -(np.arange(VH) + .5 - VH / 2) / VW * 1.45)
D = fwd + px[..., None] * side + py[..., None] * up
sim_map = []
with np.errstate(divide="ignore", invalid="ignore"):
    for name, ax, at in (("L", 0, 0), ("R", 0, 1), ("M", 1, 1), ("F", 2, 0)):
        t = (at - eye[ax]) / D[..., ax]
        P = eye + t[..., None] * D
        P[..., ax] = at
        X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
        ok = (t > 0) & (X >= 0) & (X <= 1) & (Y >= 0) & (Y <= 1) & (Z >= 0) & (Z <= HH)
        X, Y, V = X[ok], Y[ok], 1 - Z[ok] / HH
        if name == "M":
            c, r_ = X * 3839, V * 2159
        elif name == "L":
            c, r_ = Y * 1919, V * 1079
        elif name == "F":
            c, r_ = X * 1919, 1080 + (1 - Y) * 1919
        else:                                      # right: upright (1-Y, V), then rotated 180
            c, r_ = 1919 - (1 - Y) * 1919, 3000 + 1079 - V * 1079
        sim_map.append((name == "M", ok, r_.astype(int), c.astype(int)))


def simulate(a, b):
    out = np.full((VH, VW, 3), 12, np.uint8)
    for is_main, ok, r_, c in sim_map:
        out[ok] = (a if is_main else b)[r_, c]
    return out


def enc(name, w, h, dxv=True):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "16",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", name + ".mp4"]
    if dxv:
        cmd += ["-c:v", "dxv", "-pix_fmt", "rgba", name + "_DXV.mov"]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


ps = [enc("A_main_3840x2160", 3840, 2160), enc("B_kiri-lantai-kanan_1920x4080", 1920, 4080), enc("simulasi_ruangan", VW, VH, False)]
for n in range(N):
    a, b = (np.asarray(i) for i in frame(n))
    for p, arr in zip(ps, (a, b, simulate(a, b))):
        p.stdin.write(arr.tobytes())
for p in ps:
    p.stdin.close()
sys.exit(max(p.wait() for p in ps))
