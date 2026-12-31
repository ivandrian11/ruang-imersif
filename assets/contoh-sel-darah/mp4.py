"""python mp4.py FRAMES_DIR STEP OUT_DIR : two silent MP4 files (front / left-floor-right) + WAV, from any render size."""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from gabung import load, AUDIO, FPS, STORY

d, step, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
frames = sorted(int(x.split("_")[1][:-4]) for x in os.listdir(f"{d}/front") if x.count(".") == 1)
if len(frames) != len(range(1, FPS * STORY["durasi"] + 1, step)) and "--sebagian" not in sys.argv:
    sys.exit(f"Frames incomplete: {len(frames)}")


def pair(f):
    # in the venue layout the TOP edge of the floor picture touches the front wall
    l, fl, r = load(d, "left", f), load(d, "floor", f).rotate(90), load(d, "right", f).rotate(180)
    b = Image.new("RGB", (l.width, l.height * 2 + fl.height))
    b.paste(l, (0, 0)); b.paste(fl, (0, l.height)); b.paste(r, (0, l.height + fl.height))
    return np.asarray(load(d, "front", f)), np.asarray(b)


a0, b0 = pair(frames[0])


def enc(im, size, name):
    h, w, _ = im.shape
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS / step), "-i", "-",
                             "-vf", f"scale={size}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", f"{out}/{name}.mp4"], stdin=subprocess.PIPE)


only2 = "--file2" in sys.argv                         # rebuild just the left/floor/right file
ps = [enc(b0, "1920:4080", "File2_baru")] if only2 else [enc(a0, "3840:2160", "File1_Depan_3840x2160"), enc(b0, "1920:4080", "File2_baru")]
with ThreadPoolExecutor(6) as ex:
    for k in range(0, len(frames), 24):
        for ims in ex.map(pair, frames[k:k + 24]):
            for p, im in zip(ps, ims[1:] if only2 else ims):
                p.stdin.write(im.tobytes())
for p in ps:
    p.stdin.close()
shutil.copy(AUDIO, f"{out}/Audio_48kHz_stereo.wav")
bad = max(p.wait() for p in ps)
if not bad:
    os.replace(f"{out}/File2_baru.mp4", f"{out}/File2_Kiri-Lantai-Kanan_1920x4080.mp4")
sys.exit(bad)
