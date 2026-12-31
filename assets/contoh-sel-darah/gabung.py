"""Adds on-screen text and sound to rendered frames.
python gabung.py pratinjau pratinjau 2      room simulation video (3rd arg = frame step)
python gabung.py final frames               File 1 and File 2 for Resolume (DXV, silent) + separate WAV
Text comes from cerita.json, so wording changes never need a new 3D render.
"""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import susun

FPS = 30
STORY = json.load(open("cerita.json", encoding="utf-8"))
CARDS = STORY["teks"]
FONT = "C:/Windows/Fonts/ARLRDBD.TTF"
AUDIO = "audio/campuran.wav"
cache = {}


def card(i, w):
    """Text card for the front wall, w = wall width in pixels (design size 3840)."""
    if (i, w) not in cache:
        k = w / 3840
        _, _, big, small = CARDS[i]
        num = big.isdigit()
        im = Image.new("RGBA", (w, round(w * 9 / 16)))
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, round((560 if num else 230) * k))
        o = dict(anchor="mm", stroke_fill=(48, 8, 32, 255))
        x, y = (w * .27, w * .13) if num else (w / 2, 205 * k)
        d.text((x, y), big, font=f, fill="#FFD84A", stroke_width=round((34 if num else 20) * k), **o)
        if small:
            d.text((w / 2, 415 * k), small, font=ImageFont.truetype(FONT, round(145 * k)), fill="white", stroke_width=round(14 * k), **o)
        box = im.getbbox()
        cache[i, w] = im.crop(box), box
    return cache[i, w]


def overlay(front, t):
    for i, (a, b, *_) in enumerate(CARDS):
        if a <= t < b:
            s = min(1, (t - a) / .3, (b - t) / .25)
            s = s * s * (3 - 2 * s)
            im, box = card(i, front.width)
            z = .8 + .2 * s
            m = im.resize((max(1, round(im.width * z)), max(1, round(im.height * z))), Image.BILINEAR)
            m.putalpha(m.getchannel("A").point(lambda v: int(v * s)))
            front.paste(m, (round((box[0] + box[2] - m.width) / 2), round((box[1] + box[3] - m.height) / 2)), m)
    return front


def load(d, n, f):
    return Image.open(os.path.join(d, n, f"{n}_{f:04d}.png")).convert("RGB")


def room(d, f):
    im = {n: np.asarray(load(d, n, f)) for n in ("left", "right", "floor")}
    im["front"] = np.asarray(overlay(load(d, "front", f), (f - 1) / FPS))
    out = np.full((susun.VH, susun.VW, 3), 10, np.uint8)
    for n, ok, u, v in susun.BACK:
        h, w, _ = im[n].shape
        out[ok] = im[n][(v * (h - 1)).round().astype(int), (u * (w - 1)).round().astype(int)]
    return [out]


def files(d, f):
    b = Image.new("RGB", (1920, 4080))
    b.paste(load(d, "left", f), (0, 0))
    b.paste(load(d, "floor", f).rotate(90), (0, 1080))   # top edge = front wall
    b.paste(load(d, "right", f).rotate(180), (0, 3000))
    return [np.asarray(overlay(load(d, "front", f), (f - 1) / FPS)), np.asarray(b)]


def pipe(size, fps, dst, codec, audio):
    c = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", size, "-r", str(fps), "-i", "-"]
    if audio:
        c += ["-i", AUDIO]
    return subprocess.Popen(c + codec + ([] if not audio else ["-shortest"]) + [dst], stdin=subprocess.PIPE)


if __name__ == "__main__":
    mode, d = sys.argv[1:3]
    step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    frames = sorted(int(x.split("_")[1][:-4]) for x in os.listdir(os.path.join(d, "front")) if x.count(".") == 1)
    want = list(range(1, FPS * STORY["durasi"] + 1, step))
    if frames != want and "--sebagian" not in sys.argv:
        sys.exit(f"Frames incomplete: {len(frames)} of {len(want)}")
    if mode == "pratinjau":
        work = room
        outs = [pipe(f"{susun.VW}x{susun.VH}", FPS / step, "pratinjau_ruangan_v2.mp4",
                     ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-colorspace", "bt709",
                      "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], True)]
    else:
        work = files
        dxv = ["-c:v", "dxv", "-pix_fmt", "rgba"]
        outs = [pipe("3840x2160", FPS, "File1_Depan_3840x2160.mov", dxv, False),
                pipe("1920x4080", FPS, "File2_Kiri-Lantai-Kanan_1920x4080.mov", dxv, False)]
        shutil.copy(AUDIO, "Audio_48kHz_stereo.wav")   # sound is delivered on its own, both videos are silent
    with ThreadPoolExecutor(6) as ex:
        for k in range(0, len(frames), 24):
            for ims in ex.map(lambda f: work(d, f), frames[k:k + 24]):
                for p, im in zip(outs, ims):
                    p.stdin.write(im.tobytes())
    for p in outs:
        p.stdin.close()
    sys.exit(max(p.wait() for p in outs))
