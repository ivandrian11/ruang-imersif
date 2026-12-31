"""Lantai dengan proporsi wajar. Lantai biasa memakai sinar dari satu mata, jadi tubuh yang turun ke lantai melar. Di sini bagian tengah lantai memakai gambar "datar" (layar depan diteruskan ke bawah, sisi_ruangan.py SISI=datar),
lalu di dekat dinding berangsur kembali ke sinar biasa supaya sudutnya tetap bersambung.   satukan(lantai, datar, jarak, mata, tepi_kiri, tepi_kanan)"""
import os, numpy as np; from scipy.ndimage import map_coordinates as mc
LB, TG = float(os.environ.get("RUANG_LEBAR", 8)), float(os.environ.get("RUANG_TINGGI", 4.5)); DL = float(os.environ.get("RUANG_DALAM", LB));      # lebar, tinggi, dalam ruangan (m)
hl = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
def petak(p): h, w = p.shape[:2]; return np.meshgrid((np.arange(h, dtype=np.float32) + .5) / h, (np.arange(w, dtype=np.float32) + .5) / w, indexing="ij")
def ambil(g, x, y):
    h, w = g.shape[:2]; return np.dstack([mc(g[..., c], (y * h - .5, x * w - .5), order=1, mode="nearest") for c in range(g.shape[2])])
def satukan(p, f, d, m=2.25, kiri=.12, kanan=.12):            # p lantai biasa, f datar; array (tinggi, lebar, kanal), kalau RGBA sudah dikalikan alfanya
    v, x = petak(p); t = np.ones_like(x)
    if kiri: t = t * hl(x / kiri)
    if kanan: t = t * hl((1 - x) / kanan)
    k = m / (m + DL * v); xd, vd = .5 + (x - .5) * k, d / DL * (1 - k); xs, vs = x + (xd - x) * t, v + (vd - v) * t      # sinar tiap titik, ditulis sebagai letak di lantai biasa
    D = np.maximum(d - DL * vs, 1e-3); X = .5 + (xs - .5) * d / D; Y = m * (d / D - 1) / LB; di = (X >= 0) & (X <= 1) & (Y >= 0) & (Y <= 1); o = ambil(p, xs, np.clip(vs, 0, 1)); w = (di * np.clip(np.minimum(X, 1 - X) / .01, 0, 1) * np.clip((1 - Y) / .01, 0, 1))[..., None]; w = np.where(t[..., None] > .999, 1, w)
    return o * (1 - w) + ambil(f, np.clip(X, 0, 1), np.clip(Y, 0, 1)) * w
def dinding(p, f, d, kanan=True, m=2.25, tg=TG, u0=.42, u1=.9, bawah=.14):      # dinding: dekat layar depan memakai gambar datar (SISI=dkiri,dkanan), menjauh dan di dekat lantai kembali ke sinar biasa
    if not kanan: return dinding(p[:, ::-1], f[:, ::-1], d, True, m, tg, u0, u1, bawah)[:, ::-1]
    h, w = p.shape[:2]; y, u = np.meshgrid((np.arange(h, dtype=np.float32) + .5) / h, (np.arange(w, dtype=np.float32) + .5) / w, indexing="ij"); t = (1 - hl((u - u0) / (u1 - u0))) * hl((1 - y) / bawah)
    k = 1 / (1 + 2 * u * DL / LB); ud, yd = d / DL * (1 - k), (m - (m - tg * y) * k) / tg; us, ys = u + (ud - u) * t, y + (yd - y) * t; K = d / np.maximum(d - DL * us, 1e-3); U = (K - 1) / 2; Y = (m - (m - tg * ys) * K) / tg
    di = (U <= 1) & (Y >= 0) & (Y <= 1); q = (di * np.clip((1 - U) / .02, 0, 1) * np.clip(np.minimum(Y, 1 - Y) / .01, 0, 1))[..., None]; q = np.where(t[..., None] > .999, 1, q); return ambil(p, us, np.clip(ys, 0, 1)) * (1 - q) + ambil(f, np.clip(U, 0, 1), np.clip(Y, 0, 1)) * q
def tegak(p, d, v0=.17, v1=.72, tepi=.24, m=2.25):            # tanpa render tambahan: lantai p sampai v0 mengikuti proporsi layar depan, kembali ke sinar biasa di v1; pinggir selebar tepi tidak bergeser. Untuk kaki, batu, semburan yang sedikit turun ke lantai
    v, x = petak(p); k = m / (m + DL * v); w = hl(np.minimum(x, 1 - x) / tepi) * (1 - hl((v - v0) / (v1 - v0)))
    ys = v + (d / DL * (1 - k) - v) * w; assert (np.diff(ys, axis=0) > 0).all(), "gambar terlipat: jauhkan v1 dari v0"; return ambil(p, x + (x - .5) * (k - 1) * w, ys)
def jarak(lensa, shift_y=0., sensor=36., tinggi=TG): return lensa / sensor * LB, tinggi / 2 - shift_y * LB      # -> d (jarak mata ke layar depan), m (tinggi mata), untuk semua fungsi di atas
