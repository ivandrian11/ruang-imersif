"""Cuts audio/eri_bersih.wav into audio/narasi_eri/NN.wav using the cut points and tempo in cerita.json."""
import glob, json, os, subprocess
os.makedirs("audio/narasi_eri", exist_ok=True)
for f in glob.glob("audio/narasi_eri/*.wav"):
    os.remove(f)
for i, (_, _, a, b, tempo) in enumerate(json.load(open("cerita.json", encoding="utf-8"))["narasi"]):
    a, d = max(0, a - .05), b - max(0, a - .05) + .12
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a}", "-t", f"{d}", "-i", "audio/eri_bersih.wav", "-af",
                    f"afade=t=in:d=0.015,afade=t=out:st={d - .06}:d=0.06,atempo={tempo}", "-c:a", "pcm_s16le", f"audio/narasi_eri/{i:02d}.wav"], check=True)
