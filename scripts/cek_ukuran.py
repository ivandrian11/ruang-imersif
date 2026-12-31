"""Pemeriksaan wajib sebelum berkas dikirim ke Resolume.   python cek_ukuran.py <File 1 depan> <File 2 tumpukan> <suara.wav> [--final]
Memeriksa ukuran tiap layar, jumlah gambar, kecepatan, durasi, suara 48 kHz stereo, video tanpa suara, dan ARAH tiap layar (dari kecocokan sudut).  Keluar 1 kalau ada yang salah.
--final: juga meminta keterangan bahwa render aslinya memang sebesar itu, karena ukuran berkas tidak membuktikan ketajaman gambar."""
import sys, json, subprocess, numpy as np
A = [x for x in sys.argv[1:] if x != "--final"]; assert len(A) == 3, __doc__; UK = {"File 1 depan": (3840, 2160), "File 2 kiri + lantai + kanan": (1920, 4080)}; salah = []
PANEL = {"kiri": (0, 1080), "lantai": (1080, 3000), "kanan": (3000, 4080)}      # baris di File 2: 1920x1080, 1920x1920, 1920x1080 (kanan diputar 180)
def info(p): return json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-of", "json", p], capture_output=True, text=True, check=True).stdout)["streams"]
def cek(ok, t): print("  cocok " if ok else "  SALAH ", t); salah.extend([] if ok else [t])
V = []
for (nm, (w, h)), p in zip(UK.items(), A):
    S = info(p); v = next(x for x in S if x["codec_type"] == "video"); print(nm); a, b = (int(x) for x in v["avg_frame_rate"].split("/")); V.append((int(v["nb_read_packets"]), a / b, float(v["duration"])))
    cek((v["width"], v["height"]) == (w, h), f"ukuran {v['width']}x{v['height']}, seharusnya {w}x{h}"); cek(v.get("sample_aspect_ratio", "1:1") in ("1:1", "0:1") and not any(x.get("rotation") for x in v.get("side_data_list", [])), "titik gambar persegi, tanpa tanda putar"); cek(all(x["codec_type"] != "audio" for x in S), "tanpa suara di dalam video")
print("Keduanya"); cek(V[0][0] == V[1][0] and abs(V[0][1] - V[1][1]) < 1e-3, f"jumlah gambar {V[0][0]} dan {V[1][0]}, kecepatan {V[0][1]:g} dan {V[1][1]:g}")
s = next(x for x in info(A[2]) if x["codec_type"] == "audio"); print("Suara"); cek(s["sample_rate"] == "48000" and s["channels"] == 2, f"{s['sample_rate']} Hz, {s['channels']} kanal"); cek(abs(float(s["duration"]) - V[0][2]) < .05, f"durasi suara {float(s['duration']):.2f}, video {V[0][2]:.2f} detik")
if not any("ukuran" in x for x in salah):                                                  # arah: tepi tiap layar harus cocok dengan tetangganya, dan lebih cocok daripada kalau dibalik
    def ambil(p, t, w, h): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", p, "-frames:v", "1", "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(h, w, 3).astype(np.float32)
    N = {k: 0. for k in ("depan-kiri", "depan-kanan", "depan-lantai", "kiri-lantai", "kanan-lantai")}; B = dict(N); n = 0
    for t in np.linspace(.08, .92, 9) * V[0][2]:
        f, g = ambil(A[0], t, 480, 270), ambil(A[1], t, 480, 1020); l, q, r = g[:270], g[270:750], g[750:][::-1, ::-1]
        if f.std() < 12: continue
        n += 1
        for k, (a, b) in {"depan-kiri": (f[:, 1], l[:, -2]), "depan-kanan": (f[:, -2], r[:, 1]), "depan-lantai": (f[-2], q[1]), "kiri-lantai": (l[-2][::-1], q[:, 1]), "kanan-lantai": (r[-2], q[:, -2])}.items(): N[k] += abs(a - b).mean(); B[k] += abs(a - b[::-1]).mean()
    print(f"Arah layar ({n} gambar)")
    for k in N: cek(n and N[k] < B[k] and N[k] / n < 20, f"{k}: selisih {N[k] / max(n, 1):.1f}, kalau dibalik {B[k] / max(n, 1):.1f}")
if "--final" in sys.argv: print("Ingat: pastikan render asli layar depan memang 3840x2160 dan layar samping 1920 lebar, bukan hasil perbesaran.")
print("SEMUA COCOK" if not salah else f"{len(salah)} SALAH, jangan dikirim"); sys.exit(bool(salah))
