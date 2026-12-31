"""Lembar pemeriksaan gambar ruangan, supaya tubuh melar dan sambungan putus terlihat sebelum dikirim.
python periksa.py <mode> <keluar.jpg> <bingkai,..> --depan "jadi/%04d.jpg" --tumpuk "samping/%04d.jpg"                        tumpuk = File 2 (kiri, lantai, kanan diputar 180)
python periksa.py <mode> <keluar.jpg> <bingkai,..> --depan "f/%04d_front.jpg" --sisi "f/%04d_{s}.jpg"                        {s} = left, floor, right
mode: lantai = layar depan disambung lantai (proporsi tubuh, pijakan)   sudut = dinding dibentangkan menempel ke lantai   empat = keempat layar   Tambah --kolom N, --potong x0,y0,x1,y1 (0-1, memperbesar sebagian)
Juga mencetak selisih warna di kelima sudut; angka kecil hanya berarti tepinya cocok, bukan berarti gambarnya benar."""
import argparse, numpy as np; from PIL import Image, ImageDraw
a = argparse.ArgumentParser(); a.add_argument("mode", choices=("lantai", "sudut", "empat")); a.add_argument("keluar"); a.add_argument("bingkai"); a.add_argument("--depan", required=True); a.add_argument("--tumpuk"); a.add_argument("--sisi"); a.add_argument("--kolom", type=int, default=3); a.add_argument("--potong"); a.add_argument("--ruang", default="8,4.5,8", help="lebar,tinggi,dalam (m)"); A = a.parse_args()
assert A.tumpuk or A.sisi, "isi --tumpuk atau --sisi"
lb, tg, dl = (float(x) for x in A.ruang.split(",")); W, H, V = 960, round(960 * tg / lb), round(960 * dl / lb); UK = {"left": (V, H), "floor": (W, V), "right": (V, H)}; buka = lambda p, z: Image.open(p).convert("RGB").resize(z, Image.BOX)
def empat(n):
    f = buka(A.depan % n, (W, H))
    if A.sisi: return f, *(buka(A.sisi.replace("{s}", s) % n, UK[s]) for s in ("left", "floor", "right"))
    b = Image.open(A.tumpuk % n).convert("RGB"); w = b.width; h = round(w * tg / dl); t = b.height; return f, *(q.resize(UK[s], Image.BOX) for s, q in (("left", b.crop((0, 0, w, h))), ("floor", b.crop((0, h, w, t - h))), ("right", b.crop((0, t - h, w, t)).rotate(180))))
def susun(n):
    f, l, q, r = empat(n); X = [np.asarray(x, np.float32) for x in (f, l, q, r)]; F, L, Q, R = X; bl = lambda x: x[:len(x) // 12 * 12].reshape(-1, 12, 3).mean(1); s = lambda a, b: round(float(abs(bl(a) - bl(b)).mean()), 1)
    print(n, dict(depan_kiri=s(F[:, 1], L[:, -2]), depan_kanan=s(F[:, -2], R[:, 1]), depan_lantai=s(F[-2], Q[1]), kiri_lantai=s(L[-2][::-1], Q[:, 1]), kanan_lantai=s(R[-2], Q[:, -2])))
    if A.mode == "lantai": c = Image.new("RGB", (W, H + V)); c.paste(f, (0, 0)); c.paste(q, (0, H)); return c
    if A.mode == "empat": c = Image.new("RGB", (W + 2 * V, H + V)); [c.paste(i, p) for i, p in ((l, (0, 0)), (f, (V, 0)), (r, (V + W, 0)), (q, (V, H)))]; return c
    c = Image.new("RGB", (W + 2 * H, H + V), (90, 0, 90)); [c.paste(i, p) for i, p in ((f, (H, 0)), (l.rotate(90, expand=True), (0, H)), (q, (H, H)), (r.rotate(-90, expand=True), (H + W, H)))]; return c
D = [int(x) for x in A.bingkai.split(",")]; G = [susun(n) for n in D]
if A.potong: u = [float(x) for x in A.potong.split(",")]; G = [g.crop(tuple(int(k * z) for k, z in zip(u, (g.width, g.height) * 2))) for g in G]
k = min(A.kolom, len(G)); w = 1920 // k; h = w * G[0].height // G[0].width; y = Image.new("RGB", (w * k, h * -(-len(G) // k)))
for i, (n, g) in enumerate(zip(D, G)): g = g.resize((w - 4, h - 4), Image.LANCZOS); ImageDraw.Draw(g).text((6, 6), str(n), fill="red"); y.paste(g, (i % k * w, i // k * h))
y.save(A.keluar, quality=93)
