"""Assembles rendered frames (DIR/front|left|floor|right/NAME_0001.png). Run inside the project folder.
  susun.py cek DIR                    corner check on up to 6 moments: exits 1 when a seam does not match
  susun.py lembar DIR OUT.png 1,300   room simulation stills
  susun.py pratinjau DIR OUT.mp4      room simulation video with sound
  susun.py mp4 DIR OUTDIR             two silent MP4 files + separate WAV
  susun.py dxv DIR OUTDIR             the same as DXV .mov for Resolume
Viewer position: --mata 0,0,1.2 = sweet spot, --mata 2.6,-2,1.2 = at the side (checks how far the 3D illusion holds)
Options: --audio audio/campuran.wav  --sebagian (allow an incomplete set)  --lantai-lama (frames whose floor RIGHT edge faces the main screen)
"""
import argparse, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=("cek", "lembar", "pratinjau", "mp4", "dxv"))
ap.add_argument("dir")
ap.add_argument("out", nargs="?")
ap.add_argument("moments", nargs="?")
ap.add_argument("--audio", default="audio/campuran.wav")
ap.add_argument("--sebagian", action="store_true")
ap.add_argument("--lantai-lama", action="store_true")
ap.add_argument("--mata", help="x,y,z of the viewer in metres (0,0,1.2 = sweet spot, x right, y to the main screen); default: overview from behind")
ap.add_argument("--lihat", default="0,4,1.5", help="x,y,z the viewer looks at, with --mata")
ap.add_argument("--lebar", type=float, default=2.2, help="view width, with --mata (2.0 = 90 degrees)")
A = ap.parse_args()
if A.mode != "cek" and not A.out:
    ap.error("OUT is required")
P = json.load(open("proyek.json" if os.path.exists("proyek.json") else "cerita.json", encoding="utf-8"))
FPS, DUR, ROOM = P.get("fps", 30), P["durasi"], P.get("ruang", {})
HH = ROOM.get("tinggi", 4.5) / ROOM.get("lebar", 8.)
frames = sorted(int(x.split("_")[1][:-4]) for x in os.listdir(f"{A.dir}/front") if x.count(".") == 1)
step = frames[1] - frames[0] if len(frames) > 1 else 1
VW, VH = 1280, 720


def load(n, f):
    im = Image.open(f"{A.dir}/{n}/{n}_{f:04d}.png").convert("RGB")
    return im.rotate(90) if n == "floor" and A.lantai_lama else im


def seams(f):
    m, l, fl, r = (np.asarray(load(n, f)).astype(float) for n in ("front", "left", "floor", "right"))

    def d(a, b):
        n = min(len(a), len(b))
        a, b = (np.asarray(Image.fromarray(x[None].astype(np.uint8)).resize((n, 1), Image.BOX))[0].astype(float) for x in (a, b))
        return abs(a - b).mean()
    return {"depan-kiri": d(m[:, 0], l[:, -1]), "depan-kanan": d(m[:, -1], r[:, 0]), "depan-lantai": d(m[-1], fl[0]),
            "kiri-lantai": d(l[-1][::-1], fl[:, 0]), "kanan-lantai": d(r[-1], fl[:, -1])}


def view():
    eye, fw, wide = np.array((.5, -.62, .42)), np.array((0, 1, -.13)), 1.5
    if A.mata:
        rw = ROOM.get("lebar", 8.)
        eye, tgt = (np.array([float(q) for q in x.split(",")]) / rw + (.5, .5, 0) for x in (A.mata, A.lihat))
        fw, wide = tgt - eye, A.lebar
    fw = fw / np.linalg.norm(fw)
    s = np.cross(fw, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, fw)
    px, py = np.meshgrid((np.arange(VW) + .5 - VW / 2) / VW * wide, -(np.arange(VH) + .5 - VH / 2) / VW * wide)
    D, out = fw + px[..., None] * s + py[..., None] * u, []
    with np.errstate(divide="ignore", invalid="ignore"):
        for n, ax, at in (("left", 0, 0), ("right", 0, 1), ("front", 1, 1), ("floor", 2, 0)):
            t = (at - eye[ax]) / D[..., ax]
            Q = eye + t[..., None] * D
            Q[..., ax] = at
            X, Y, Z = Q[..., 0], Q[..., 1], Q[..., 2]
            ok = (t > 0) & (X >= 0) & (X <= 1) & (Y >= 0) & (Y <= 1) & (Z >= 0) & (Z <= HH)
            X, Y, W = X[ok], Y[ok], 1 - Z[ok] / HH
            out.append((n, ok) + {"front": (X, W), "left": (Y, W), "right": (1 - Y, W), "floor": (X, 1 - Y)}[n])
    return out


VIEW = view()


def room(f):
    out = np.full((VH, VW, 3), 10, np.uint8)
    for n, ok, u, v in VIEW:
        im = np.asarray(load(n, f))
        h, w, _ = im.shape
        out[ok] = im[(v * (h - 1)).round().astype(int), (u * (w - 1)).round().astype(int)]
    return [out]


def pair(f):
    """File 1 = front. File 2 = left / floor (top edge = main screen) / right turned 180 degrees."""
    l, fl, r = load("left", f), load("floor", f), load("right", f).rotate(180)
    b = Image.new("RGB", (l.width, l.height * 2 + fl.height))
    b.paste(l, (0, 0)); b.paste(fl, (0, l.height)); b.paste(r, (0, l.height + fl.height))
    return [np.asarray(load("front", f)), np.asarray(b)]


BT = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]


def enc(im, dst, size=None, audio=None, dxv=False):
    h, w, _ = im.shape
    c = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS / step), "-i", "-"]
    c += ["-i", audio] if audio else []
    sc = f"scale={size}:flags=lanczos" if size else "scale=iw:ih"
    c += ["-vf", sc, "-c:v", "dxv", "-pix_fmt", "rgba"] if dxv else \
         ["-vf", sc + ":out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18"] + BT
    c += ["-c:a", "aac", "-b:a", "192k", "-shortest"] if audio else []
    return subprocess.Popen(c + [dst], stdin=subprocess.PIPE)


if A.mode == "cek":
    bad = False
    for f in frames[:: max(1, len(frames) // 6)][:6]:
        s = seams(f)
        bad |= max(s.values()) > 6
        print(f, {k: round(float(v), 1) for k, v in s.items()}, "SALAH" if max(s.values()) > 6 else "cocok")
    sys.exit(int(bad))
if A.mode == "lembar":
    fs = [int(x) for x in A.moments.split(",")] if A.moments else frames[:: max(1, len(frames) // 8)][:8]
    g = Image.new("RGB", (1600, (len(fs) + 1) // 2 * 450))
    for i, f in enumerate(fs):
        g.paste(Image.fromarray(room(f)[0]).resize((796, 446), Image.LANCZOS), (i % 2 * 800, i // 2 * 450))
    g.save(A.out)
    sys.exit()
if frames != list(range(1, FPS * DUR + 1, step)) and not A.sebagian:
    sys.exit(f"Gambar belum lengkap: {len(frames)} dari {len(range(1, FPS * DUR + 1, step))}")
snd = A.audio if os.path.exists(A.audio) else None
if A.mode == "pratinjau":
    work, ps = room, [enc(room(frames[0])[0], A.out, audio=snd)]
else:
    os.makedirs(A.out, exist_ok=True)
    x, dx, (a, b) = ("mov", True, pair(frames[0])) if A.mode == "dxv" else ("mp4", False, pair(frames[0]))
    work = pair
    ps = [enc(a, f"{A.out}/File1_Depan_3840x2160.{x}", "3840:2160", dxv=dx), enc(b, f"{A.out}/File2_Kiri-Lantai-Kanan_1920x4080.{x}", "1920:4080", dxv=dx)]
    if snd:
        shutil.copy(snd, f"{A.out}/Audio_48kHz_stereo.wav")
    else:
        print("! tidak ada audio:", A.audio)
    if load("front", frames[0]).width < 3840:
        print("! gambar diperbesar dari", load("front", frames[0]).size, "- kualitas uji coba, bukan 4K asli")
with ThreadPoolExecutor(6) as ex:
    for k in range(0, len(frames), 24):
        for ims in ex.map(work, frames[k:k + 24]):
            for p, im in zip(ps, ims):
                p.stdin.write(im.tobytes())
for p in ps:
    p.stdin.close()
sys.exit(max([p.wait() for p in ps]))
