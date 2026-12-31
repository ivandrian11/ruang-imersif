"""Places recorded narration on the timeline. Run inside the project folder: python narasi.py REKAMAN.wav
Reads proyek.json "narasi": [[start_s, text, cut_from_s, cut_to_s, tempo], ...]
Writes audio/narasi.wav, audio/campuran.wav (+ audio/latar.wav ducked under the voice, if present) and
audio/bibir.npy: 2 x frames, mouth openness 0..1 and width 0..1, for lip sync.
"""
import json, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d

SR = 48000
P = json.load(open("proyek.json", encoding="utf-8"))
FPS, DUR = P.get("fps", 30), P["durasi"]
N = SR * DUR
os.makedirs("audio", exist_ok=True)


def read(path, extra=(), ch=1):
    # through ffmpeg: AI Studio WAV headers can be wrong and break scipy
    r = subprocess.run(["ffmpeg", "-loglevel", "error", *extra, "-i", path, *(["-af", AF] if extra else []), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(float).reshape(-1, ch)


voice, talk, last, bad = np.zeros(N), np.zeros(N), 0., False
for t, line, a, b, tempo in P["narasi"]:
    a0 = max(0, a - .05); d = b - a0 + .12
    AF = f"afade=t=in:d=0.015,afade=t=out:st={d - .06}:d=0.06,atempo={tempo}"
    x = read(sys.argv[1], ("-ss", str(a0), "-t", str(d)))[:, 0]
    loud = np.where(abs(x) > .012)[0]
    if not len(loud):
        sys.exit(f"Potongan kosong: {line}")
    x = x[max(0, loud[0] - 960):loud[-1] + 5760]
    x *= .13 / np.sqrt(np.mean(x[abs(x) > .02] ** 2))
    i = int(t * SR); x = x[:N - i]
    clash = t < last - .01
    last = t + len(x) / SR
    bad |= clash
    print(f"{t:6.1f} - {last:6.1f}  {line}{'   !! menabrak kalimat sebelumnya' if clash else ''}")
    voice[i:i + len(x)] += x
    talk[i:i + len(x)] = 1
mix = np.repeat(voice[:, None] * 1.25, 2, 1)
if os.path.exists("audio/latar.wav"):
    bg = np.zeros((N, 2)); q = read("audio/latar.wav", ch=2)[:N]; bg[:len(q)] = q
    mix += bg * (1 - .55 * uniform_filter1d(talk, SR // 4))[:, None]   # background steps back while someone speaks
peak = max(abs(mix).max(), 1e-9)
mix *= min(1., .89 / peak)
wavfile.write("audio/narasi.wav", SR, (np.clip(voice, -1, 1) * 32767).astype(np.int16))
wavfile.write("audio/campuran.wav", SR, (mix * 32767).astype(np.int16))
v = voice.reshape(DUR * FPS, -1)
rms = np.sqrt((v ** 2).mean(1))
op = np.clip(rms / np.percentile(rms[rms > .01], 88), 0, 1) ** .75
op[rms < .012] = 0
sp, fr = abs(np.fft.rfft(v * np.hanning(v.shape[1]), axis=1)), np.fft.rfftfreq(v.shape[1], 1 / SR)
band = lambda a, b: sp[:, (fr >= a) & (fr < b)].sum(1)
wide = np.clip(band(1700, 3500) / (band(300, 1100) + 1e-6) * 1.6, 0, 1)
op = np.maximum(op, np.concatenate([[0], op[:-1]]) * .45)            # closes slower than it opens
np.save("audio/bibir.npy", np.stack([op, np.convolve(wide, [.25, .5, .25], "same")]))
sys.exit(bad)
