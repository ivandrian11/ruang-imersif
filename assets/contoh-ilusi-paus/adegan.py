"""Uji ilusi 3D tanpa kacamata: a whale leaves the aquarium frame on the front wall and swims through the room.
Why it fools the eye: the drawn floor, side walls and frame lie exactly on the real surfaces, so they look real;
only the animals are placed in the space between them and the viewer, with their shadows on the real floor.
blender -b --factory-startup -P adegan.py -- --frames 1-360x2 --scale 0.35 --out pratinjau
"""
import math, os, sys
import bpy
import numpy as np
sys.path.insert(0, os.environ.get("RUANG_IMERSIF", os.path.expanduser("~/.claude/skills/ruang-imersif/scripts")))
import rig
from mathutils import Vector as V

A, P = rig.args(), rig.project()
sc, cams = rig.new_scene(P, A.samples)
EYE, DUR, W, H = P["ruang"]["mata"], P["durasi"], P["ruang"]["lebar"] / 2, P["ruang"]["tinggi"]
rng = np.random.default_rng(8)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


DEEP, GLOW = lin("06365C"), lin("58C6E8")
rig.fog_world(sc, DEEP, GLOW)


def link(name, me):
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def material(name, col=None, glow=.25, rim=.5, rough=.45, fog=(7, 9), metal=0.):
    """col None = colour comes from the mesh attribute "col"."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    lw, pw, ad = t.nodes.new('ShaderNodeLayerWeight'), t.nodes.new('ShaderNodeMath'), t.nodes.new('ShaderNodeMath')
    pw.operation, pw.inputs[1].default_value = 'POWER', 2.5
    ad.operation, ad.inputs[1].default_value, ad.inputs[2].default_value = 'MULTIPLY_ADD', rim, glow
    t.links.new(lw.outputs['Facing'], pw.inputs[0])
    t.links.new(pw.outputs[0], ad.inputs[0])
    t.links.new(ad.outputs[0], b.inputs["Emission Strength"])
    if col is None:
        a = t.nodes.new('ShaderNodeAttribute')
        a.attribute_name = "col"
        for k in ("Base Color", "Emission Color"):
            t.links.new(a.outputs['Color'], b.inputs[k])
    else:
        b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = (*col, 1)
    if fog:
        rig.add_fog(m, DEEP, GLOW, *fog)
    return m


def flat(name, alpha=False):
    """Pure emission from attribute "col" (alpha channel = transparency)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    a, e, o = (t.nodes.new(k) for k in ('ShaderNodeAttribute', 'ShaderNodeEmission', 'ShaderNodeOutputMaterial'))
    a.attribute_name = "col"
    t.links.new(a.outputs['Color'], e.inputs[0])
    s = e.outputs[0]
    if alpha:
        m.surface_render_method = 'BLENDED'
        tr, mx = t.nodes.new('ShaderNodeBsdfTransparent'), t.nodes.new('ShaderNodeMixShader')
        t.links.new(a.outputs['Alpha'], mx.inputs[0])
        t.links.new(tr.outputs[0], mx.inputs[1])
        t.links.new(s, mx.inputs[2])
        s = mx.outputs[0]
    t.links.new(s, o.inputs[0])
    return m


def quads(n, m, base=0, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing='ij')
    k = (j + 1) % m
    return (base + np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1)).reshape(-1, 4)


def mesh(name, v, f, mats, smooth=True, col=None, mi=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v).tolist(), [], [tuple(int(i) for i in q) for q in f])
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if mi is not None:
        me.polygons.foreach_set("material_index", mi)
    if col is not None:
        me.attributes.new("col", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", rgba(col).ravel())
    me.update()
    return me


def rgba(c):
    c = np.asarray(c, np.float32)
    return c if c.shape[-1] == 4 else np.concatenate([c, np.ones((*c.shape[:-1], 1), np.float32)], -1)


def icosphere(sub, r=1.):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=sub, radius=r)
    v, f = np.array([p.co[:] for p in b.verts]), [[q.index for q in p.verts] for p in b.faces]
    b.free()
    return v, f


# ---------------------------------------------------------------- the real surfaces: floor and side walls
def plane(name, n, m, fn):
    a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij')
    v = fn(a, b).reshape(-1, 3)
    return link(name, mesh(name, v, quads(n, m), [flat(name)], col=np.zeros((n * m, 3)))), v


floor, FV = plane("Lantai", 241, 241, lambda a, b: np.stack([(a * 2 - 1) * W, (b * 2 - 1) * W, a * 0], -1))
wallL, LV = plane("DindingKiri", 161, 91, lambda a, b: np.stack([a * 0 - W, (a * 2 - 1) * W, b * H], -1))
wallR, RV = plane("DindingKanan", 161, 91, lambda a, b: np.stack([a * 0 + W, (a * 2 - 1) * W, b * H], -1))


def line(x, period, w=.03):
    d = np.abs((x + period / 2) % period - period / 2)
    return 1 - ss(w * .4, w * 1.6, d)


def caustic(x, y, t):
    for k in range(3):
        x, y = x + .45 * np.sin(1.9 * y + t * (.9 + .2 * k) + k), y + .45 * np.sin(1.7 * x - t * (.8 + .15 * k) + 2 * k)
    return (1 - np.abs(np.sin(1.6 * x + .8 * y))) ** 3 + .6 * (1 - np.abs(np.sin(1.3 * y - .9 * x))) ** 4


TILE = 1 - .55 * np.maximum(line(FV[:, 0], 1.), line(FV[:, 1], 1.))
FTONE = .85 + .15 * np.sin(np.floor(FV[:, 0]) * 12.9 + np.floor(FV[:, 1]) * 78.2)
SLATE, SPILL, PANEL = lin("3B4A63"), lin("4FC3EE"), lin("33405E")
FSP = np.exp(-(W - FV[:, 1]) / 2.6)
WALLS = []
for o, v in ((wallL, LV), (wallR, RV)):
    pan = 1 - .5 * np.maximum(line(v[:, 1], 2.), np.maximum(line(v[:, 2] - .5, 9.), line(v[:, 2] - 3.9, 9.)))
    WALLS.append((o, v, pan, np.exp(-(W - v[:, 1]) / 2.2) * (.5 + .5 * np.exp(-((v[:, 2] - 1.8) / 1.6) ** 2))))


def paint(o, c):
    o.data.attributes["col"].data.foreach_set("color", rgba(c).ravel())
    o.data.update()


CELL, GN = .05, 224                                   # shadow grid is larger than the floor so blur has room
gx = np.fft.fftfreq(GN)[:, None] * 2 * np.pi
gy = np.fft.rfftfreq(GN)[None] * 2 * np.pi


def shadow(pts):
    """Soft contact shadow on the floor under every point of the animals inside the room."""
    out = np.zeros((GN, GN))
    for lo, hi, sig, k in ((0, 1.2, .10, .85), (1.2, 2.2, .2, .75), (2.2, 5, .3, .7)):
        q = pts[(pts[:, 2] > lo) & (pts[:, 2] <= hi) & (pts[:, 1] < W + .4)]
        ij = np.floor(q[:, :2] / CELL + GN / 2).astype(int)
        ij = ij[((ij >= 1) & (ij < GN - 1)).all(1)]
        g = np.zeros((GN, GN))
        for d in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            g[ij[:, 0] + d[0], ij[:, 1] + d[1]] = 1
        g = np.fft.irfft2(np.fft.rfft2(g) * np.exp(-(gx ** 2 + gy ** 2) * (sig / CELL) ** 2 / 2), (GN, GN))
        out = np.maximum(out, np.clip(g * 1.15, 0, 1) * k)
    u, v = FV[:, 0] / CELL + GN / 2 - .5, FV[:, 1] / CELL + GN / 2 - .5
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    return (out[i, j] * (1 - a) + out[i + 1, j] * a) * (1 - b) + (out[i, j + 1] * (1 - a) + out[i + 1, j + 1] * a) * b


# ---------------------------------------------------------------- the frame, standing 25 cm proud of the front wall
FX, FB, FT, FD = .5, .42, .42, .28                     # border left/right, bottom, top, depth
gold = material("Emas", lin("D9A441"), .16, .35, .35, None)
edge = material("EmasTua", lin("7A5420"), .12, .2, .5, None)


def ring(x, b, t, y):
    return [(-x, y, b), (x, y, b), (x, y, t), (-x, y, t)]


prof = [ring(W, 0, H, W - .02), ring(W, 0, H, W - FD * .7), ring(W - .1, .09, H - .09, W - FD), ring(W - FX * .6, FB * .6, H - FT * .6, W - FD * .8),
        ring(W - FX * .72, FB * .72, H - FT * .72, W - FD * .45), ring(W - FX, FB, H - FT, W - FD * .55), ring(W - FX, FB, H - FT, W + .5)]
fv = [p for r in prof for p in r]
ff = [(i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k) for i in range(len(prof) - 1) for k in range(4)]
link("Bingkai", mesh("Bingkai", fv, ff, [gold, edge], False, mi=[1 if i in (3, 5) else 0 for i in range(len(prof) - 1) for _ in range(4)]))

# ---------------------------------------------------------------- the sea behind the glass
n = 110
a, b = np.meshgrid(np.linspace(-26, 26, n), np.linspace(W + .5, 46, n), indexing='ij')
gz = -1.1 + .5 * np.sin(a * .35 + 1) * np.cos(b * .3) + .22 * np.sin(a * 1.1 + b * .7) + .05 * np.sin(a * 5 + np.sin(b * 2) * 2) + ss(6, 22, np.abs(a)) * 3
ground = lambda x, y: float(-1.1 + .5 * math.sin(x * .35 + 1) * math.cos(y * .3) + .22 * math.sin(x * 1.1 + y * .7) + ss(6, 22, abs(x)) * 3)
sand = np.stack([a, b, gz], -1).reshape(-1, 3)
link("Pasir", mesh("Pasir", sand, quads(n, n), [material("Pasir", None, .12, 0, .9)], col=lin("E8D3A0") * (.8 + .25 * np.sin(a * 5 + np.sin(b * 2) * 2)).reshape(-1, 1)))
CORAL = [material(f"Karang{i}", lin(c), .3, .5) for i, c in enumerate(("FF6B8A", "FF9F45", "B77BFF", "FFD94F", "3FD6B0"))]
ROCK = material("Batu", lin("5B6B86"), .1, .2, .9)
sv, sf = icosphere(2)


def tube(pts, rad, seg=7):
    pts = np.asarray(pts, float)
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    e = np.cross(d, np.where(abs(d[:, 2:]) < .9, (0, 0, 1.), (1., 0, 0)))
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    g, k = np.cross(d, e), np.arange(seg) * 2 * np.pi / seg
    return (pts[:, None] + (e[:, None] * np.cos(k)[:, None] + g[:, None] * np.sin(k)[:, None]) * np.asarray(rad)[:, None, None]).reshape(-1, 3), quads(len(pts), seg, wrap=True)


def merged(name, parts, mat):
    v, f, base = [], [], 0
    for pv, pf in parts:
        v.append(pv)
        f += [[base + i for i in q] for q in pf]
        base += len(pv)
    return link(name, mesh(name, np.concatenate(v), f, [mat]))


for i in range(46):
    y = rng.uniform(5.2, 20)
    x = rng.uniform(1.2, 3.6 + y * .5) * rng.choice([-1, 1])
    z, s = ground(x, y), rng.uniform(.5, 1.1)
    kind = i % 4
    if kind == 0:
        merged(f"Batu{i}", [(sv * (s, s * .8, s * .6) * (1 + .18 * np.sin(sv @ rng.uniform(-4, 4, 3)))[:, None] + (x, y, z), sf)], ROCK)
    elif kind == 1:                                   # branching coral
        parts = []
        for k in range(8):
            q, h = rng.uniform(0, 6.28), rng.uniform(.7, 1.3) * s
            u = np.linspace(0, 1, 7)[:, None]
            parts.append(tube(np.array([x, y, z - .1]) + u * (0, 0, h) + u ** 1.6 * (math.cos(q) * .6 * s, math.sin(q) * .6 * s, 0), np.linspace(.1, .05, 7) * s))
            parts.append((sv * .075 * s + parts[-1][0][-7:].mean(0), sf))
        merged(f"Karang{i}", parts, CORAL[rng.integers(5)])
    else:                                             # rounded coral heads
        merged(f"Karang{i}", [(sv * r * s + (x + dx * s, y + dy * s, z + r * .5 * s), sf) for r, dx, dy in zip(rng.uniform(.18, .42, 5), rng.uniform(-.5, .5, 5), rng.uniform(-.4, .4, 5))], CORAL[rng.integers(5)])

KN, KM = 26, 34
kelp_xy = np.stack([rng.uniform(2.3, 9, KM) * rng.choice([-1, 1], KM), rng.uniform(5.5, 17, KM)], -1)
kelp_h, kelp_p = rng.uniform(2.5, 6, KM), rng.uniform(0, 6.28, KM)
kelp_z = np.array([ground(*q) for q in kelp_xy])
kelp = link("Rumput", mesh("Rumput", np.zeros((KM * KN * 2, 3)), np.concatenate([quads(KN, 2, k * KN * 2) for k in range(KM)]), [material("Rumput", lin("2FA36B"), .2, .3, .6)]))
RAY = 7                                               # light shafts
rx, ry = np.linspace(-9, 9, RAY) + rng.uniform(-1, 1, RAY), rng.uniform(9, 19, RAY)
rv = np.concatenate([[(x - .5, y, 14), (x, y, 14), (x + .5, y, 14), (x - 3.4, y, -1), (x - 2.2, y, -1), (x - 1, y, -1)] for x, y in zip(rx, ry)])
rays = link("Cahaya", mesh("Cahaya", rv, np.concatenate([quads(2, 3, 6 * k) for k in range(RAY)]), [flat("Cahaya", True)], col=np.zeros((RAY * 6, 4))))


# ---------------------------------------------------------------- the whale, built as (distance behind the nose, side, up)
L = 6.3
U = np.array([0, .012, .04, .09, .16, .27, .4, .55, .7, .84, 1.])
uu = np.linspace(0, 1, 801)


def prof_(v):
    q = np.interp(uu, U, v)
    k = np.hanning(61); k /= k.sum()
    s = np.convolve(np.pad(q, 30, mode='edge'), k, 'valid')
    return q + (s - q) * ss(.02, .1, uu)


CAP = np.sqrt(1 - (1 - np.clip(uu / .17, 0, 1)) ** 2)           # round snout
PW, PT, PB = (CAP * prof_(v) for v in ([.86, .86, .86, .86, .88, .95, .9, .68, .4, .2, .1], [.6, .6, .6, .6, .62, .68, .66, .52, .34, .2, .13], [.72, .72, .72, .72, .75, .82, .76, .54, .32, .19, .12]))
at = lambda q, u: np.interp(u, uu, q)
NAVY, SKYB, PALE = lin("2E5FA8"), lin("6FB2E6"), lin("F1F6FA")
wv, wf, wc, wm, flap = [], [], [], [], []
wbase = 0


def put(v, f, c, m=0, fl=None):
    global wbase
    v = np.asarray(v, float).reshape(-1, 3)
    wv.append(v)
    wf.extend([[wbase + int(i) for i in q] for q in f])
    wc.append(np.broadcast_to(c, v.shape))
    wm.extend([m] * len(f))
    flap.append(np.zeros(len(v)) if fl is None else np.asarray(fl).ravel())
    wbase += len(v)


NS, NR = 120, 56
u_, ph = np.meshgrid(np.linspace(0, 1, NS) ** 1.8, np.arange(NR) * 2 * np.pi / NR, indexing='ij')
sx, sz = np.cos(ph) * at(PW, u_), np.sin(ph) * np.where(np.sin(ph) > 0, at(PT, u_), at(PB, u_))
el = np.where(sz > 0, sz / np.maximum(at(PT, u_), .6 * (u_ < .3)), sz / np.maximum(at(PB, u_), .72 * (u_ < .3)))   # height on the body, -1..1
belly = ss(-.2, -.42, el + .25 * ss(.35, .9, u_))
groove = .5 + .5 * np.cos(ph * 34)
back = NAVY + (SKYB - NAVY) * (ss(.75, -.35, el) * .75)[..., None]
spot = ss(.86, .95, np.sin(u_ * 47 + np.sin(ph * 5) * 2) * np.cos(ph * 7 + u_ * 23)) * ss(-.1, .2, el) * ss(.12, .2, u_) * .45
back = back + (PALE - back) * spot[..., None]
cw = back + (PALE * (1 - .32 * groove * ss(.62, .4, u_) * ss(.02, .08, u_))[..., None] - back) * belly[..., None]
put(np.stack([u_ * L, sx, sz], -1), quads(NS, NR, wrap=True), cw.reshape(-1, 3))


def blade(fn, na=26, nb=12):
    """Closed thin fin: fn(a, b) -> centre position, half thickness vector."""
    a, b = np.meshgrid(np.linspace(0, 1, na), np.linspace(0, 1, nb), indexing='ij')
    c, h, col, fl = fn(a, b)
    for s in (-1, 1):
        put(c + h * s, quads(na, nb), col.reshape(-1, 3), 0, fl)


shade = lambda k: NAVY + (SKYB - NAVY) * k[..., None]
for side in (-1, 1):
    def pec(a, b):
        ch = (.95 * (1 - a) ** .45 * (.55 + .45 * (1 - a)) + .02)
        s = .25 * L + .75 * a ** 1.3 + (b - .15) * ch
        return np.stack([s, side * (.68 + 1.3 * a), -.42 - .5 * a], -1), np.stack([a * 0, side * a * 0 + .02 * side, .075 * (1 - a * .7) * np.sin(np.pi * np.clip(b, .02, .98)) ** .6], -1), shade(.25 + .5 * a), a
    blade(pec)

    def fluke(a, b):
        ch = .72 * (1 - a) ** .6 * (1 - .25 * a) + .02
        s = .955 * L + .62 * a ** 1.25 + b * (ch - .16 * (1 - a) ** 6)
        return np.stack([s, side * (.0 + 1.45 * a), .02 + .1 * a], -1), np.stack([a * 0, a * 0, (.02 + .07 * (1 - a)) * np.sin(np.pi * np.clip(b, .02, .98)) ** .6], -1), shade(.2 + .5 * a), a * 0
    blade(fluke)


def dorsal(a, b):
    return np.stack([.66 * L + .4 * a + b * .55 * (1 - a) ** .7, a * 0, at(PT, .7) - .05 + .32 * a], -1), np.stack([a * 0, .05 * (1 - a * .8) * np.sin(np.pi * np.clip(b, .02, .98)) ** .6, a * 0], -1), shade(.2 + .3 * a), a * 0


blade(dorsal, 12, 8)
ev, ef = icosphere(3)
for side in (-1, 1):                                  # large friendly eyes that also show from the front
    ue, el_ = .1, math.radians(6)
    c = np.array([ue * L, side * at(PW, ue) * math.cos(el_), at(PT, ue) * math.sin(el_)])
    o = np.array([-.8, side * .6, .03])
    put(ev * .15 + c - o * .05, ef, (1, 1, 1), 1)
    put(ev * .1 + c + o * .022, ef, lin("14223C"), 2)
    put(ev * .034 + c + o * .115 + (0, side * -.02, .045), ef, (1, 1, 1), 1)
mx = np.linspace(-.5, .5, 61)                       # smiling mouth line on the surface
mz = -.3 + .2 * (np.abs(mx) / .5) ** 2.2
us = np.linspace(.004, .3, 900)
g = (mx[:, None] / at(PW, us)) ** 2 + (mz[:, None] / np.where(mz[:, None] > 0, at(PT, us), at(PB, us))) ** 2
mu = us[np.argmax(g <= 1, axis=1)]
mu = np.convolve(np.pad(mu, 2, mode='edge'), np.ones(5) / 5, 'valid')
tv, tf = tube(np.stack([mu * L - .012, mx, mz], -1), .022 * np.ones(61), 8)
put(tv, tf, lin("1B2F55"), 2)
WV, WC, FLAP = np.concatenate(wv), np.concatenate(wc), np.concatenate(flap)
whale = link("Paus", mesh("Paus", WV, wf, [material("Kulit", None, .22, .45, .4), material("Mata", (1, 1, 1), .55, 0, .2), material("Gelap", lin("0E1A30"), .05, .1, .15)], col=WC, mi=wm))

# path of the nose, metres; 4.0 = the glass
PATH = np.array([(-9, 50, .6), (-5, 34, 1.), (-2.6, 22, 1.5), (-1.1, 13, 1.85), (-.4, 8, 1.95), (-.15, 5, 1.9), (.1, 3.3, 1.8), (.75, 2., 1.7), (1.75, .95, 1.7), (2.45, -.5, 1.75),
                 (2.75, -2.6, 1.85), (2.85, -6, 1.95), (3, -12, 2.), (3, -26, 2)], float)


def catmull(p, k=60):
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, 1, k, endpoint=False)[:, None]
    return np.concatenate([.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2)])


CP = catmull(PATH)
CD = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(CP, axis=0), axis=1))])
along = lambda y: np.interp(-y, -CP[:, 1], CD)
_t = np.linspace(-1, DUR + 1, 700)
_d = np.interp(_t, [-1, 0, 2.6, 4.2, 5.6, 7.2, 9.4, 12, 13], [along(y) for y in (31, 26, 10, 5.2, 2.7, 1.9, -1.8, -9.5, -13)])
_k = np.hanning(75); _k /= _k.sum()
_d = np.convolve(np.pad(_d, 37, mode='edge'), _k, 'valid')
SIDE_T = np.gradient(CP, CD, axis=0)


def whale_points(t):
    fold = .62 * float(ss(6.9, 8.3, t)) * (FLAP > 0)       # tucks its fins in while passing the audience
    q = WV[:, 0] + 1.1 * fold * FLAP
    u = q / L
    d = np.interp(t, _t, _d) - q
    C = np.stack([np.interp(d, CD, CP[:, i]) for i in range(3)], -1)
    T = np.stack([np.interp(d, CD, SIDE_T[:, i]) for i in range(3)], -1)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    S = np.cross(T, (0, 0, 1.))
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    N = np.cross(S, T)
    ph_ = t * 2 * np.pi * .36
    up = WV[:, 2] + (.05 + .42 * np.clip(u, 0, 1.2) ** 2.2) * np.sin(ph_ - u * 3.4) + FLAP ** 1.3 * .42 * np.sin(ph_ * .8 + 1)
    return C + S * (WV[:, 1] - np.sign(WV[:, 1]) * 1.3 * FLAP * fold)[:, None] + N * up[:, None]


# ---------------------------------------------------------------- small fish that follow it into the room
fl_ = 13
fu, fp = np.meshgrid(np.linspace(0, 1, fl_), np.arange(10) * 2 * np.pi / 10, indexing='ij')
fr = np.interp(fu, [0, .08, .3, .55, .8, 1], [0, .13, .24, .2, .07, .04])
fish_v = [np.stack([np.cos(fp) * fr * .5, fu - .4, np.sin(fp) * fr], -1).reshape(-1, 3)]          # nose towards -Y
fish_f = [list(q) for q in quads(fl_, 10, wrap=True)]
b0 = len(fish_v[0])
fish_v.append(np.array([(0, .52, 0), (0, .85, .27), (0, .75, 0), (0, .85, -.27), (0, -.15, .2), (0, .25, .4), (0, .3, .14)]))
fish_f += [[b0, b0 + 1, b0 + 2], [b0, b0 + 2, b0 + 3], [b0 + 4, b0 + 5, b0 + 6]]
fmi = [0] * len(fish_f)
b0 += 7
for s in (-1, 1):
    fish_v += [ev * .06 + (s * .075, -.24, .04), ev * .035 + (s * .115, -.255, .045)]
    for k in range(2):
        fish_f += [[b0 + i for i in q] for q in ef]
        fmi += [1 + k] * len(ef)
        b0 += len(ev)
fish_v = np.concatenate(fish_v)
FM = [mesh(f"Ikan{i}", fish_v, fish_f, [material(f"Ikan{i}", lin(c), .35, .5), bpy.data.materials["Mata"], bpy.data.materials["Gelap"]], mi=fmi)
      for i, c in enumerate(("FF8A2A", "FFD43B", "FF5D8F", "45E0D0"))]
NF = 84
fish = [link(f"Ikan_{i}", FM[i % 4]) for i in range(NF)]
sd = np.where(np.arange(NF) % 5 < 3, -1, 1)           # most go left, the whale goes right
low = np.arange(NF) % 3 == 0                          # a third skims the floor
FT_ = np.sort(rng.uniform(5.2, 10.6, NF))             # moment each one passes the glass
FV_ = rng.uniform(2.1, 3.1, NF)
FSZ = rng.uniform(.34, .56, NF)
FXK = np.stack([rng.uniform(-3, 3, NF), sd * rng.uniform(.5, 2.9, NF), sd * rng.uniform(1.9, 3.3, NF), sd * rng.uniform(2.2, 3.4, NF)], -1)
FZK = np.stack([rng.uniform(.5, 4, NF), np.where(low, rng.uniform(.7, 1.2, NF), rng.uniform(1., 3.5, NF)), np.where(low, rng.uniform(.3, .7, NF), rng.uniform(1.2, 3.3, NF)), np.where(low, .5, rng.uniform(1.2, 3.4, NF))], -1)
FPH = rng.uniform(0, 6.28, NF)
YK = np.array([16, 4, .6, -9.])


def fish_at(t):
    y = 4 + FV_ * (FT_ - t)
    out = []
    for K, w in ((FXK, .12), (FZK, .08)):
        v = K[:, 0].copy()
        for i in range(3):
            k = ss(YK[i], YK[i + 1], y)
            v = v + (K[:, i + 1] - K[:, i]) * k
        out.append(v + w * np.sin(t * 2.2 + FPH))
    return np.stack([out[0], y, out[1]], -1)


# ---------------------------------------------------------------- ripple on the glass and bubbles
RN, RM = 13, 90
rr, ra = np.meshgrid(np.linspace(0, 1, RN), np.arange(RM) * 2 * np.pi / RM, indexing='ij')
ripple = link("Riak", mesh("Riak", np.zeros((RN * RM, 3)), quads(RN, RM, wrap=True), [flat("Riak", True)], col=np.zeros((RN * RM, 4))))
NB = 90
bub = [link(f"Gelembung{i}", bpy.data.meshes["Gel"] if i else mesh("Gel", sv, sf, [material("Gel", lin("BFF1FF"), .35, 1., .1)])) for i in range(NB)]
BT, BL = rng.uniform(4.3, 9.5, NB), rng.uniform(1.6, 3, NB)
BO, BS = rng.normal(0, 1, (NB, 3)) * (.75, .5, .5), rng.uniform(.02, .075, NB)

for rot, e, c in (((.75, -.35, 0), 2.6, (1, .97, .92)), ((-.9, .5, 0), .9, (.5, .75, 1))):
    s = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
    s.data.energy, s.data.color, s.data.use_shadow, s.rotation_euler = e, c, False, rot
    sc.collection.objects.link(s)


def setpos(o, v):
    o.data.attributes["position"].data.foreach_set("vector", np.asarray(v, np.float32).ravel())
    o.data.update()


def nose(t):
    d = np.interp(t, _t, _d)
    return np.array([np.interp(d, CD, CP[:, i]) for i in range(3)])


TCROSS = float(np.interp(along(4.), _d, _t))


def update(t):
    fade = float(ss(0, .8, t) * (1 - ss(DUR - .8, DUR - .05, t)))
    w = whale_points(t)
    setpos(whale, w)
    f = fish_at(t)
    v = (fish_at(t + .04) - f) / .04
    for o, p, q, s, ph_ in zip(fish, f, v, FSZ, FPH):
        o.location = p
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = V(q).to_track_quat('-Y', 'Z')
        o.rotation_quaternion = o.rotation_quaternion @ V((0, -1, 0)).rotation_difference(V((.22 * math.sin(t * 13 + ph_), -1, 0)))
        o.scale = (s * .95, s, s)
        o.hide_render = not -12 < p[1] < 15
    fp_ = (f[:, None] + np.linspace(-.3, .4, 7)[None, :, None] * np.array([0, 1, 0]) * FSZ[:, None, None]).reshape(-1, 3)
    sh = shadow(np.concatenate([w, fp_]))
    # the room, lit by the tank
    ca = caustic(FV[:, 0] * .8, FV[:, 1] * .8, t * .8)
    c = SLATE * (FTONE * TILE * .55)[:, None] + SPILL * (FSP * TILE * (.32 + .42 * ca) + .05 * ca)[:, None]
    paint(floor, c * ((1 - .88 * sh) * fade)[:, None])
    for o, p, pan, sp in WALLS:
        ca = caustic(p[:, 1] * .8 + 3, p[:, 2] * .8, t * .8)
        paint(o, (PANEL * (pan * .5)[:, None] + SPILL * (sp * pan * (.25 + .4 * ca))[:, None]) * fade)
    # sea
    k = np.linspace(0, 1, KN)[None, :]
    sw = .5 * k ** 1.5 * np.sin(t * 1.1 + kelp_p[:, None] + k * 3)
    x = kelp_xy[:, :1] + sw
    wd = .11 * (1 - k ** 3) * (1 + .3 * np.sin(k * 40))
    y, z = np.broadcast_to(kelp_xy[:, 1:], x.shape), kelp_z[:, None] + k * kelp_h[:, None]
    setpos(kelp, np.stack([np.stack([x - wd, y, z], -1), np.stack([x + wd, y + .05, z], -1)], 2))
    al = np.zeros((RAY, 6, 4), np.float32)
    al[..., :3] = lin("CFF4FF")
    al[:, 1, 3] = .3 + .1 * np.sin(t * .7 + np.arange(RAY) * 2)
    al[:, 4, 3] = .03
    paint(rays, al)
    # ripple
    age = t - TCROSS
    ripple.hide_render = not 0 < age < 3.2
    if not ripple.hide_render:
        n0 = nose(TCROSS)
        r = .5 + rr * age * 1.5
        px, pz = np.clip(n0[0] + np.cos(ra) * r, -W + FX, W - FX), np.clip(n0[2] + np.sin(ra) * r, FB, H - FT)
        setpos(ripple, np.stack([px, 0 * px + W + .02, pz], -1))
        q = np.ones((RN, RM, 4), np.float32)
        q[..., 3] = np.clip(np.sin(rr * 5 * np.pi), 0, 1) ** 2 * rr * .5 * (1 - ss(.7, 3.1, age))
        paint(ripple, q)
    for o, b, l, of, s in zip(bub, BT, BL, BO, BS):
        k = (t - b) / l
        o.hide_render = not 0 < k < 1
        if o.hide_render:
            continue
        p = nose(b - .35) + of + np.array((.1 * math.sin(t * 5 + b * 9), .3 * k, .9 * (t - b)))
        away = p - (0, 0, EYE)
        dist = np.linalg.norm(away)
        o.location = p if dist > 1.7 else np.array((0, 0, EYE)) + away / dist * 1.7
        o.scale = (s * float(ss(0, .15, k) * (1 - ss(.8, 1, k))),) * 3


if os.environ.get("CEK_SUDUT"):                       # hides the room so the corner check sees only what must match
    for o in (floor, wallL, wallR, bpy.data.objects["Bingkai"]):
        o.hide_render = True
rig.render(sc, cams, A, update)
