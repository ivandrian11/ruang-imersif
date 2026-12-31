"""Penyaring cacat gerak.   blender -b adegan.blend --python-exit-code 1 -P cek_gerak.py -- --dari 1 --sampai 240 [--langkah 1] [--tanah NAMA,NAMA] [--tokoh NAMA,NAMA] [--benda]
Melaporkan: tulang yang melompat dalam satu bingkai, pergelangan lebih dari 40 derajat, telapak melayang atau tertanam lebih dari 2 cm, dan (--benda) benda yang tidak bertumpu.
Hanya membaca, berkas tidak diubah. Jari cacat, kain tembus, dan pegangan longgar tidak terdeteksi: lihat sendiri gambarnya."""
import bpy, sys, re, math, argparse, numpy as np; from mathutils import Vector as V; from mathutils.bvhtree import BVHTree
a = argparse.ArgumentParser(); [a.add_argument(k, type=int, default=d) for k, d in (("--dari", None), ("--sampai", None), ("--langkah", 1))]; a.add_argument("--tanah", default=""); a.add_argument("--tokoh", default=""); a.add_argument("--benda", action="store_true")
A = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []); sc = bpy.context.scene; F = range(A.dari if A.dari is not None else sc.frame_start, (A.sampai if A.sampai is not None else sc.frame_end) + 1, A.langkah)
L = [o for o in sc.objects if o.type == "ARMATURE" and not o.hide_render and (not A.tokoh or o.name in A.tokoh.split(","))]; T = [bpy.data.objects[n] for n in A.tanah.split(",") if n]; n = 0
KULIT = {o.name: [m for m in sc.objects if m.type == "MESH" and not m.hide_render and any(x.type == "ARMATURE" and x.object == o for x in m.modifiers)] for o in L}
def lapor(*x): global n; n += 1; print("CEK", *x, flush=True)
def titik(o, dg): e = o.evaluated_get(dg); m = e.to_mesh(); q = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", q); M = np.array(e.matrix_world); q = q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return q
def pohon(o, dg): e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); w = e.matrix_world; b = BVHTree.FromPolygons([w @ v.co for v in m.vertices], [t.vertices for t in m.loop_triangles]); e.to_mesh_clear(); return b
def ringkas(f):                                                # bingkai berurutan digabung jadi rentang
    r = []
    for x in f:
        if r and x - r[-1][1] <= A.langkah: r[-1][1] = x
        else: r.append([x, x])
    return ", ".join(f"{p}" if p == q else f"{p}-{q}" for p, q in r)
P = {o.name: [] for o in L}; W = {}; K = {}
for f in F:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); B = [pohon(t, dg) for t in T] if L else []
    for o in L:
        e = o.evaluated_get(dg); mw = e.matrix_world; P[o.name].append([tuple(mw @ b.tail) for b in e.pose.bones])
        for b in e.pose.bones:
            if b.parent and re.search(r"hand|wrist|tangan|telapak_?t|pergelangan", b.name, re.I) and not re.search(r"thumb|index|middle|ring|pinky|finger|jari|ik|ctrl|target|pole", b.name, re.I):
                s = math.degrees((mw.to_3x3() @ (b.tail - b.head)).angle(mw.to_3x3() @ (b.parent.tail - b.parent.head), 0.))
                if s > 40: W.setdefault((o.name, b.name), []).append((f, s))
        if B and KULIT[o.name]:
            q = np.vstack([titik(m, dg) for m in KULIT[o.name]]); z = q[:, 2].min(); s = q[q[:, 2] < z + .03]; s = s[:: max(1, len(s) // 60)]; g = []
            for x in s:
                h = [r[0].z for r in (b.ray_cast(V((x[0], x[1], x[2] + .5)), V((0, 0, -1)), 5) for b in B) if r[0]]
                if h: g.append(x[2] - max(h))
            if g and min(g) > .02: K.setdefault((o.name, "telapak melayang"), []).append((f, min(g)))
            if g and min(g) < -.02: K.setdefault((o.name, "telapak tertanam"), []).append((f, -min(g)))
for o in L:
    p = np.array(P[o.name]); J = {}
    if len(p) < 4: continue
    s = np.linalg.norm(np.diff(p, axis=0), axis=2)
    for i in range(len(s)):
        t = np.concatenate([s[max(0, i - 3):i], s[i + 1:i + 4]]); m = np.median(t, 0)
        for j in np.where((s[i] > .06) & (s[i] > 4 * m + .02))[0]: J.setdefault(i, []).append((s[i, j], o.pose.bones[j].name))
    for i, x in J.items(): d, b = max(x); lapor(f"{o.name}: melompat {d * 100:.0f} cm di bingkai {F[i]}-{F[i + 1]} ({len(x)} tulang, terbesar {b})")
for (o, b), x in W.items(): lapor(f"{o}: pergelangan {b} menekuk sampai {max(s for _, s in x):.0f} derajat di bingkai {ringkas([f for f, _ in x])}")
for (o, k), x in K.items(): lapor(f"{o}: {k} sampai {max(s for _, s in x) * 100:.0f} cm di bingkai {ringkas([f for f, _ in x])}")
if A.benda:
    dg = bpy.context.evaluated_depsgraph_get(); badan = {m.name for v in KULIT.values() for m in v}
    for o in sc.objects:
        if o.type != "MESH" or o.hide_render or o.name in badan or o in T or max(o.dimensions) > 30 or not o.data.vertices: continue
        q = titik(o, dg); z = q[:, 2].min(); s = q[q[:, 2] < z + .02]; s = s[:: max(1, len(s) // 25)]; c = np.inf
        for x in s:
            y = V((x[0], x[1], x[2] + .02))                    # tembakkan ke bawah, lewati benda itu sendiri
            for _ in range(6):
                ok, h, _, _, k, _ = sc.ray_cast(dg, y, V((0, 0, -1)))
                if not ok: break
                if k.original.name != o.name: c = min(c, x[2] - h.z); break
                y = h - V((0, 0, .001))
        if c > .02: lapor(f"{o.name}: tidak bertumpu, jarak ke bawah {'tidak ada apa-apa' if c == np.inf else f'{c * 100:.0f} cm'} (abaikan kalau memang digantung atau ditempel)")
if not L or not len(F) or (T and not any(KULIT.values())):
    print("TIDAK DIPERIKSA: tidak ada tokoh bertulang yang tampil (atau kulitnya tidak ditemukan) di adegan ini. Buka berkas yang memuat rangkanya; gerak yang sudah dipanggang ke mesh harus diperiksa dengan mata."); sys.exit(2)
if not T: print("Telapak TIDAK diperiksa: beri --tanah NAMA_TANAH")
if len(F) > 1 and A.langkah > 1: print("Lompatan kurang teliti dengan --langkah di atas 1")
print(f"{n} hal perlu dilihat dari {len(L)} tokoh, {len(F)} bingkai" if n else f"BERSIH menurut alat ({len(L)} tokoh, {len(F)} bingkai); tetap lihat gambarnya")
