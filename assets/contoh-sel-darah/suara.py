"""Mixes audio/campuran.wav (60 s, 48 kHz stereo): synthesized music, heartbeat, effects + narration."""
import json, math, os
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve

story = json.load(open("cerita.json", encoding="utf-8"))
SR, DUR = 48000, story["durasi"]
N = SR * DUR
rng = np.random.default_rng(5)
CATCH = (55., 56.8, 58.4, 60., 61.6)                # same moments as adegan.py
tt = np.arange(N) / SR


def bus():
    return np.zeros((N, 2))


def put(b, t, x, gain=1., pan=0.):
    i = int(t * SR)
    x = x[:max(0, N - i)]
    b[i:i + len(x), 0] += x * gain * math.cos((pan + 1) * math.pi / 4)
    b[i:i + len(x), 1] += x * gain * math.sin((pan + 1) * math.pi / 4)


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0)


def curve(*pts):
    return np.interp(tt, [p[0] for p in pts], [p[1] for p in pts])


# --- heartbeat, locked to the visual pulse (0.15 s and 0.42 s of every second)
heart = bus()
for s in range(DUR):
    for off, f0, g in ((.10, 62, 1.), (.37, 78, .6)):
        x = np.arange(int(.3 * SR)) / SR
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 1.1 * np.exp(-x * 38))) / SR
        low = np.tanh(1.8 * np.sin(ph) * np.exp(-x * 15) * np.clip(x / .006, 0, 1))
        # audible on small speakers too: overtones plus a soft thump
        body = np.tanh(3 * (np.sin(2.6 * ph) + .6 * np.sin(4.1 * ph)) * np.exp(-x * 20)) * np.clip(x / .004, 0, 1)
        thump = filt(rng.normal(0, 1, len(x)), 'band', (140, 480)) * np.exp(-x * 34)
        put(heart, s + off, low * .8 + body * .5 + thump * .9, g)
heart *= curve((0, .22), (13, .2), (24, .25), (27.5, .7), (29, 1.2), (30.8, 1.2), (31.5, .85), (43, .85), (46, .25), (68, .2))[:, None]

# --- music: warm pad + bells, one chord every 4 s, bells on the heartbeat grid
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
prog = [(48, 64, 67, 71), (45, 60, 64, 67), (41, 57, 60, 64), (43, 59, 62, 67)]
pad, bells = bus(), bus()
for c in range(DUR // 4):
    x = np.arange(int(5.5 * SR)) / SR
    env = np.clip(x / 1.4, 0, 1) * np.clip((5.5 - x) / 1.5, 0, 1)
    for k, m in enumerate(prog[c % 4]):
        for d in (-.07, .07):
            f = hz(m + d)
            put(pad, c * 4, (np.sin(2 * np.pi * f * x) + .28 * np.sin(4 * np.pi * f * x) + .1 * np.sin(6 * np.pi * f * x)) * env, .1, d * 9)
    for b in range(8):
        if rng.random() < (.55 if 10 < c * 4 < 66 else .4):
            x = np.arange(int(1.8 * SR)) / SR
            f = hz(prog[c % 4][1 + rng.integers(3)] + 12 * rng.integers(1, 3))
            put(bells, c * 4 + b * .5, (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 6)) * np.exp(-x * 3.2) * np.clip(x / .004, 0, 1), .1, rng.uniform(-.7, .7))

# --- effects
fx = bus()
noise = rng.normal(0, 1, (N, 2))
flow = filt(filt(noise, 'high', 120), 'low', 520)
fx += flow * (curve((0, 0), (2, .1), (30, .1), (37, .08), (42, .1), (43.6, .45), (46, .22), (52, .1), (66, .1), (68, 0)) * (1 + .25 * np.sin(2 * np.pi * tt)))[:, None]
x = np.arange(int(2.6 * SR)) / SR                     # rush through the valve
put(fx, 42.4, filt(rng.normal(0, 1, len(x)), 'band', (350, 2600)) * np.sin(np.pi * x / 2.6) ** 3, .3)


def blip(f0, f1, d):
    x = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (x / d)) / SR) * np.sin(np.pi * x / d) ** .6 * np.exp(-x * 5 / d * .5)


for _ in range(46):                                  # oxygen bubbles
    f = rng.uniform(420, 1100)
    put(fx, rng.uniform(14.5, 27), blip(f, f * 1.7, rng.uniform(.05, .11)), rng.uniform(.03, .09), rng.uniform(-1, 1))


def chime(t, notes, g=.14, step=.07):
    for i, m in enumerate(notes):
        x = np.arange(int(1.2 * SR)) / SR
        put(fx, t + i * step, np.sin(2 * np.pi * hz(m) * x) * np.exp(-x * 4.5) * np.clip(x / .003, 0, 1), g, -.3 + .2 * i)


chime(21.4, (76, 79, 83, 88))
for i, c in enumerate(CATCH):
    put(fx, c - .12, blip(300, 90, .2), .45)           # gulp
    chime(c + .05, (72 + 2 * i, 79 + 2 * i), .13)
chime(62.9, (72, 76, 79, 84, 88), .16, .09)

# --- narration
voice, talk = bus(), np.zeros(N)
last = 0
ERI = os.path.isdir("audio/narasi_eri")             # recorded voice wins over the offline draft voice
for i, (t, line, *_) in enumerate(story["narasi"]):
    sr, a = wavfile.read(f"audio/{'narasi_eri' if ERI else 'narasi'}/{i:02d}.wav")
    a = a.astype(float) / 32768
    if a.ndim > 1:
        a = a.mean(1)
    loud = np.where(np.abs(a) > .012)[0]
    a = a[max(0, loud[0] - int(.02 * sr)):loud[-1] + int((.12 if ERI else .06) * sr)]
    a = resample_poly(a, SR, sr)
    a = filt(a, 'high', 90)
    a *= .13 / np.sqrt(np.mean(a[np.abs(a) > .02] ** 2))
    if t < last - .01:
        print(f"!! '{line[:30]}' starts {last - t:.2f}s before the previous line ends")
    last = t + len(a) / SR
    print(f"{t:5.1f} - {last:5.1f}  {line}")
    put(voice, t, a, 1.41)
    talk[int(t * SR):int(last * SR)] = 1
k = int(.25 * SR)
duck = uniform_filter1d(talk, k)

ir = rng.normal(0, 1, (int(1.6 * SR), 2)) * np.exp(-np.arange(int(1.6 * SR)) / SR * 4.2)[:, None]
ir = filt(ir, 'low', 3500) / 60
wet = np.stack([fftconvolve((bells + fx * .4)[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
solo = curve((27.6, 1), (28.6, .22), (31, .22), (32.5, .6), (43, .6), (46, 1))[:, None]   # music steps back for the heart
fade = curve((0, 0), (1.5, 1), (66, 1), (67.9, 0))[:, None]
mix = (((pad * .55 + bells * .8 + wet * .8) * solo + fx) * (1 - .55 * duck[:, None]) + heart * .62 * (1 - .3 * duck[:, None])) * fade + voice * 1.25
peak = np.abs(mix).max()
mix = np.tanh(mix / max(peak, 1e-9) * 1.25) / np.tanh(1.25) * .84
os.makedirs("audio", exist_ok=True)
wavfile.write("audio/campuran.wav", SR, (mix * 32767).astype(np.int16))
# lip sync for adegan.py: per video frame, how open (0..1) and how wide (0 = "oo", 1 = "ee") the mouth is
nf = DUR * 30
v = voice.sum(1)[:nf * SR // 30].reshape(nf, -1)
rms = np.sqrt((v ** 2).mean(1))
op = np.clip(rms / np.percentile(rms[rms > .01], 88), 0, 1) ** .75
op[rms < .012] = 0
sp = np.abs(np.fft.rfft(v * np.hanning(v.shape[1]), axis=1))
fr = np.fft.rfftfreq(v.shape[1], 1 / SR)
band = lambda a, b: sp[:, (fr >= a) & (fr < b)].sum(1)
wide = np.clip(band(1700, 3500) / (band(300, 1100) + 1e-6) * 1.6, 0, 1)
op = np.maximum(op, np.concatenate([[0], op[:-1]]) * .45)   # closes a little slower than it opens
np.save("audio/bibir.npy", np.stack([op, np.convolve(wide, [.25, .5, .25], "same")]))
print("peak before limit %.2f" % peak)
