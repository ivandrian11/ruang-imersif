"""Petualangan Sel Darah: 60 s immersive test for 4 surfaces (front, left, floor, right).

blender -b --factory-startup -P adegan.py -- --frames 1-1800 --scale 1.0 --out frames
The viewer stays still; the blood vessel streams past. All cameras share one eye point and
every glow/fog effect depends only on distance and direction, so wall corners always match.
"""
import bpy, sys, os, math, time, argparse
import numpy as np
from mathutils import Vector as V, Matrix, Euler

ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="1")
ap.add_argument("--scale", type=float, default=1.)
ap.add_argument("--out", default="frames")
ap.add_argument("--cams", default="front,left,floor,right")
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--save", default="")
ap.add_argument("--view", action="store_true", help="open in the Blender window with a playable timeline")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

FPS, DUR = 30, 68
ROOM_W, ROOM_H, EYE = 8.0, 4.5, 1.2                # metres; default room, still to be measured on site
rng = np.random.default_rng(11)
if A.view:
    for o in list(bpy.data.objects):                 # startup cube, light and camera of this new window only
        bpy.data.objects.remove(o)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ story
LUNG, HEART = 13, 27
VALVE_T = 43.7                                     # moment we pass through the valve ("meluncur!")
WC = 45.5                                          # white cell sets off towards us
LIPS = np.load("audio/bibir.npy") if os.path.exists("audio/bibir.npy") else np.zeros((2, FPS * DUR))
PALETTE = [  # time, fog dark, fog glow ahead, vessel wall
    (0, "3A0F2C", "F0527E", "B23A60"), (12, "3A0F2C", "F0527E", "B23A60"),
    (16, "1D3F70", "8FE0F5", "E0809C"), (26, "1D3F70", "8FE0F5", "E0809C"),
    (30, "5A1024", "FFB878", "E2475A"), (36, "5A1024", "FFB070", "E2475A"),
    (38.5, "4A0C1E", "F08A60", "D83C50"), (41.5, "5A1024", "FFD08A", "E2475A"), (44, "5A1024", "FFD08A", "E2475A"),
    (48, "641530", "FF9C78", "E85A62"), (68, "641530", "FF9C78", "E85A62")]
PT = np.array([p[0] for p in PALETTE], float)
PC = np.array([[lin(c) for c in p[1:]] for p in PALETTE])


def palette(t):
    return [[np.interp(t, PT, PC[:, k, c]) for c in range(3)] for k in range(3)]


def beat(t):
    """Soft heartbeat, 1 per second, 0..1."""
    p = t % 1
    return math.exp(-((p - .15) / .09) ** 2) + .5 * math.exp(-((p - .42) / .09) ** 2)


_t = np.arange(0, DUR + 1, 1 / 240)
_v = np.interp(_t, [0, 4, 13, 16, 26, 33, 36, 38.2, 42.3, 43.3, 45.5, 49, 54, 68], [3, 5, 5.5, 4, 4, 4.2, 4, 1.6, 1.4, 9, 9, 6.5, 5, 5])
_s = np.concatenate([[0], np.cumsum(_v[:-1] * (1 + .28 * (np.array([beat(x) for x in _t[:-1]]) - .24))) / 240])


def dist(t):
    return np.interp(t, _t, _s)


# ------------------------------------------------------------------ shading
ctrl = bpy.data.node_groups.new("Ctrl", 'ShaderNodeTree')
go = None
for nm, kind in (("Dark", 'NodeSocketColor'), ("Glow", 'NodeSocketColor'), ("Wall", 'NodeSocketColor'), ("Fade", 'NodeSocketFloat')):
    ctrl.interface.new_socket(nm, in_out='OUTPUT', socket_type=kind)
go = ctrl.nodes.new('NodeGroupOutput')
CT = {}
for nm in ("Dark", "Glow", "Wall"):
    CT[nm] = ctrl.nodes.new('ShaderNodeRGB')
    ctrl.links.new(CT[nm].outputs[0], go.inputs[nm])
CT["Fade"] = ctrl.nodes.new('ShaderNodeValue')
ctrl.links.new(CT["Fade"].outputs[0], go.inputs["Fade"])


class T:
    """Node tree helper: methods return sockets."""

    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()
        self.c = self.n('ShaderNodeGroup', node_tree=ctrl).outputs

    def n(self, kind, **p):
        x = self.t.nodes.new(kind)
        for k, v in p.items():
            setattr(x, k, v)
        return x

    def put(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        elif hasattr(v, '__len__') and len(v) == 3 and s.type == 'RGBA':
            s.default_value = (*v, 1)
        else:
            s.default_value = v

    def m(self, op, a, b=0., clamp=False):
        x = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        return x.outputs[0]

    def mix(self, f, a, b, blend='MIX'):
        x = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self.put(x.inputs[0], f)
        self.put(x.inputs[6], a)
        self.put(x.inputs[7], b)
        return x.outputs[2]

    def attr(self, name, kind='GEOMETRY'):
        return self.n('ShaderNodeAttribute', attribute_name=name, attribute_type=kind).outputs['Fac']

    def fogcol(self, direction, sign):
        d = self.n('ShaderNodeSeparateXYZ')
        self.put(d.inputs[0], direction)
        ahead = self.m('POWER', self.m('MULTIPLY', d.outputs[1], sign, True), 5.)
        col = self.mix(ahead, self.c["Dark"], self.c["Glow"])
        return self.mix(self.c["Fade"], (0, 0, 0), col)


def material(name, color, rim=(1, 1, 1), rim_s=.5, glow=0., rough=.45, alpha=1., near=9., far=26., tex=0.):
    """color: rgb tuple or function(T) -> socket."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    t = T(mt.node_tree)
    col = color(t) if callable(color) else tuple(color)
    if tex:                                          # soft organic mottling in object space
        nz = t.n('ShaderNodeTexNoise')
        t.put(nz.inputs['Vector'], t.n('ShaderNodeTexCoord').outputs['Object'])
        nz.inputs['Scale'].default_value = tex
        k = t.m('ADD', t.m('MULTIPLY', nz.outputs[0], .9), .5)
        g = t.n('ShaderNodeCombineColor')
        for i in range(3):
            t.put(g.inputs[i], k)
        col = t.mix(1., col, g.outputs[0], 'MULTIPLY')
    b = t.n('ShaderNodeBsdfPrincipled')
    t.put(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = rough
    lw = t.n('ShaderNodeLayerWeight')
    edge = t.m('POWER', lw.outputs['Facing'], 2.5)
    em = t.mix(edge, col, rim)
    t.put(b.inputs['Emission Color'], em)
    t.put(b.inputs['Emission Strength'], t.m('ADD', t.m('MULTIPLY', edge, rim_s), glow))
    fog = t.n('ShaderNodeEmission')
    geo = t.n('ShaderNodeNewGeometry')
    t.put(fog.inputs[0], t.fogcol(geo.outputs['Incoming'], -1.))
    d = t.n('ShaderNodeCameraData').outputs['View Distance']
    f = t.m('SUBTRACT', 1., t.m('EXPONENT', t.m('MULTIPLY', t.m('MAXIMUM', t.m('SUBTRACT', d, near), 0.), -1 / far)))
    f = t.m('MAXIMUM', f, t.m('SUBTRACT', 1., t.c["Fade"]))
    ms = t.n('ShaderNodeMixShader')
    t.put(ms.inputs[0], f)
    t.t.links.new(b.outputs[0], ms.inputs[1])
    t.t.links.new(fog.outputs[0], ms.inputs[2])
    out = ms.outputs[0]
    if alpha < 1:
        mt.surface_render_method = 'BLENDED'
        tr = t.n('ShaderNodeBsdfTransparent')
        m2 = t.n('ShaderNodeMixShader')
        t.put(m2.inputs[0], t.m('ADD', t.m('MULTIPLY', edge, .9), alpha, True))
        t.t.links.new(tr.outputs[0], m2.inputs[1])
        t.t.links.new(out, m2.inputs[2])
        out = m2.outputs[0]
    t.t.links.new(out, t.n('ShaderNodeOutputMaterial').inputs[0])
    return mt


DEOX, OX = lin("8A1A3C"), lin("F5382E")


def cell_col(t):
    c = t.mix(t.attr("ox", 'INSTANCER'), DEOX, OX)
    v = t.m('ADD', t.m('MULTIPLY', t.attr("tone", 'INSTANCER'), .5), .7)
    g = t.n('ShaderNodeCombineColor')
    for i in range(3):
        t.put(g.inputs[i], v)
    return t.mix(1., c, g.outputs[0], 'MULTIPLY')


def eri_col(t):
    x = t.n('ShaderNodeRGB')
    x.name = "EriColor"
    return x.outputs[0]


def valve_col(t):
    c = t.mix(t.attr("edge"), lin("E8707A"), lin("FFE9CE"))   # pale free edge, fleshy cusp
    return t.mix(t.attr("fib"), c, lin("B02C48"))


def wall_col(t):
    v = t.m('ADD', t.m('MULTIPLY', t.attr("rnd"), .5), .62)
    g = t.n('ShaderNodeCombineColor')
    for i in range(3):
        t.put(g.inputs[i], v)
    c = t.mix(1., t.c["Wall"], g.outputs[0], 'MULTIPLY')
    return t.mix(t.attr("vein"), c, t.mix(.5, t.c["Glow"], t.c["Wall"]))


M = dict(
    wall=material("Wall", wall_col, lin("FFB0A0"), .12, .16, .55, near=10, far=24),
    cell=material("RedCell", cell_col, lin("FF9A88"), .7, .14, .38, tex=2.2),
    eri=material("Eri", eri_col, lin("FFC0A8"), .7, .28, .35, tex=1.6),
    plate=material("Platelet", lin("FFC44A"), lin("FFF0B0"), .6, .25),
    o2=material("Oxygen", lin("35C8FF"), lin("E0FBFF"), .7, .18, .15),
    white=material("WhiteCell", lin("DCD6FF"), lin("FFFFFF"), .8, .3, .4, alpha=.5),
    nucleus=material("Nucleus", lin("8A5BE0"), lin("D8B8FF"), .5, .3, tex=.8),
    germ=material("Germ", lin("7CD62E"), lin("E8FF9A"), .6, .25, tex=3),
    valve=material("Valve", valve_col, lin("FFE0D0"), .35, .2, .45, tex=.5),
    heart=material("Heart", lin("D9203A"), lin("FFB0A0"), .8, .22, .35, tex=1.4),
    aorta=material("Aorta", lin("FF5B48"), lin("FFD0C0"), .7, .28, .35),
    cava=material("VenaCava", lin("8A2450"), lin("E890B0"), .7, .25, .35),
    coro=material("Coronary", lin("FFB25E"), lin("FFE8C0"), .5, .35),
    lung=material("Lung", lin("FF8FAE"), lin("FFF0F4"), .8, .28, .45, tex=1.6),
    airway=material("Airway", lin("FFE9D0"), lin("FFFFFF"), .6, .35),
    eye=material("EyeWhite", (1, 1, 1), (1, 1, 1), .1, .45, .2),
    dark=material("EyeDark", lin("1A1030"), (.3, .3, .5), .1, 0., .15),
    throat=material("Throat", lin("5A0A22"), lin("5A0A22"), 0., .35, .6),
    tongue=material("Tongue", lin("FF6F88"), lin("FFB0C0"), .3, .35, .4),
    cheek=material("Cheek", lin("FF8FA8"), (1, .7, .7), .1, .3),
)


# ------------------------------------------------------------------ geometry
class Part:
    def __init__(self):
        self.v, self.f, self.mi, self.sm, self.mats = [], [], [], [], []

    def add(self, vs, fs, mat, smooth_=False):
        b = len(self.v)
        self.v += [tuple(p) for p in vs]
        if mat not in self.mats:
            self.mats.append(mat)
        self.f += [[b + i for i in f] for f in fs]
        self.mi += [self.mats.index(mat)] * len(fs)
        self.sm += [smooth_] * len(fs)

    def ball(self, c, r, mat, sub=2, smooth_=False, lump=0.):
        import bmesh
        from mathutils import noise
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        r = V(r) if hasattr(r, '__len__') else V((r, r, r))
        vs = [V(c) + V((p.co.x * r.x, p.co.y * r.y, p.co.z * r.z)) * (1 + lump * noise.noise(p.co * 2.1 + V((5, 2, 1)))) for p in bm.verts]
        self.add(vs, [[q.index for q in f.verts] for f in bm.faces], mat, smooth_)
        bm.free()

    def tube(self, pts, radii, mat, seg=6):
        pts = [V(p) for p in pts]
        vs, fs = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0))).normalized()
            b = d.cross(a)
            vs += [p + (a * math.cos(k * math.tau / seg) + b * math.sin(k * math.tau / seg)) * radii[i] for k in range(seg)]
        for i in range(len(pts) - 1):
            fs += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
        fs += [tuple(range(seg)), tuple(range(len(vs) - 1, len(vs) - seg - 1, -1))]
        self.add(vs, fs, mat, True)

    def disc(self, mat, seg=20, rings=5):
        """Biconcave red blood cell, axis along Y, radius 1."""
        prof = []
        for i in range(rings + 1):
            x = i / rings * .97
            prof.append((x, .5 * math.sqrt(max(0, 1 - x * x)) * (.32 + 2.0 * x * x - 1.12 * x ** 4)))
        full = [(x, -y) for x, y in prof] + [(1., 0.)] + [(x, y) for x, y in reversed(prof)]
        vs, fs = [(0, full[0][1], 0)], []
        for x, y in full[1:-1]:
            vs += [(x * math.cos(k * math.tau / seg), y, x * math.sin(k * math.tau / seg)) for k in range(seg)]
        vs.append((0, full[-1][1], 0))
        n = len(full) - 2
        fs += [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
        for i in range(n - 1):
            fs += [(1 + i * seg + k, 1 + (i + 1) * seg + k, 1 + (i + 1) * seg + (k + 1) % seg, 1 + i * seg + (k + 1) % seg) for k in range(seg)]
        fs += [(len(vs) - 1, 1 + (n - 1) * seg + (k + 1) % seg, 1 + (n - 1) * seg + k) for k in range(seg)]
        self.add(vs, fs, mat)

    def face(self, y, s, up=.1, gap=.34, brow=False, eyes=True, mouth=True):
        """Friendly face on the -Y side; y = surface depth, s = scale."""
        for k in (-1, 1):
            if not eyes:
                self.ball((k * (gap + .2) * s, y + .0 * s, (up - .28) * s), (.1 * s, .04 * s, .06 * s), 'cheek', 2, True)
                continue
            self.ball((k * gap * s, y - .02 * s, up * s), (.2 * s, .13 * s, .25 * s), 'eye', 3, True)
            self.ball((k * (gap - .04) * s, y - .115 * s, up * s), (.115 * s, .06 * s, .16 * s), 'dark', 3, True)
            self.ball((k * (gap - .04) * s - .04 * s, y - .17 * s, (up + .07) * s), .035 * s, 'eye', 2, True)
            self.ball((k * (gap + .2) * s, y + .0 * s, (up - .28) * s), (.1 * s, .04 * s, .06 * s), 'cheek', 2, True)
            if brow:
                self.tube([(k * .14 * s, y - .16 * s, (up + .2) * s), (k * .5 * s, y - .12 * s, (up + .4) * s)], [.035 * s] * 2, 'dark')
        if not mouth:
            return
        pts = [(x * s, y - .07 * s, (up - .3 - .13 * (1 - (x / .2) ** 2) * (-.6 if brow else 1)) * s) for x in np.linspace(-.2, .2, 9)]
        self.tube(pts, [.028 * s] * 9, 'dark')

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for k in self.mats:
            me.materials.append(M[k])
        me.polygons.foreach_set("material_index", self.mi)
        me.polygons.foreach_set("use_smooth", self.sm)
        me.update()
        return me

    def obj(self, name, link=True):
        o = bpy.data.objects.new(name, self.mesh(name))
        if link:
            sc.collection.objects.link(o)
        return o


def swarm(name, src, n, attrs):
    """n instances of src whose transforms come from numpy arrays every frame."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0)] * n, [], [])
    for a, k in (("rot", 'FLOAT_VECTOR'), ("scl", 'FLOAT')) + tuple((x, 'FLOAT') for x in attrs):
        me.attributes.new(a, k, 'POINT')
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go_ = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    ip, oi = g.nodes.new('GeometryNodeInstanceOnPoints'), g.nodes.new('GeometryNodeObjectInfo')
    oi.inputs['Object'].default_value = src
    r, s = (g.nodes.new('GeometryNodeInputNamedAttribute') for _ in range(2))
    r.data_type, s.data_type = 'FLOAT_VECTOR', 'FLOAT'
    r.inputs[0].default_value, s.inputs[0].default_value = "rot", "scl"
    e2r = g.nodes.new('FunctionNodeEulerToRotation')
    L = g.links.new
    L(gi.outputs[0], ip.inputs['Points'])
    L(oi.outputs['Geometry'], ip.inputs['Instance'])
    L(r.outputs[0], e2r.inputs[0])
    L(e2r.outputs[0], ip.inputs['Rotation'])
    L(s.outputs[0], ip.inputs['Scale'])
    L(ip.outputs[0], go_.inputs[0])
    o.modifiers.new("inst", 'NODES').node_group = g
    return o


def feed(o, pos, rot, scl, **attrs):
    me = o.data
    me.attributes["position"].data.foreach_set("vector", pos.astype(np.float32).ravel())
    me.attributes["rot"].data.foreach_set("vector", rot.astype(np.float32).ravel())
    me.attributes["scl"].data.foreach_set("value", scl.astype(np.float32))
    for k, v in attrs.items():
        me.attributes[k].data.foreach_set("value", v.astype(np.float32))
    me.update()


p = Part(); p.disc('cell'); cell_src = p.obj("CellSrc", False)
p = Part(); p.ball((0, 0, 0), (1, .45, 1), 'plate', 1, lump=.9); plate_src = p.obj("PlateSrc", False)
p = Part()
for k in (-1, 1):                                   # O2 = two bonded atoms
    p.ball((k * .55, 0, 0), .72, 'o2', 2, True)
o2_src = p.obj("O2Src", False)

LEN, BACK = 108., 36.                             # particle belt
WLEN, WBACK = 84., 52.                            # wall pattern period; reaches far behind for the floor view
NC, NP, NO = 900, 170, 280
cells = swarm("RedCells", cell_src, NC, ("ox", "tone"))
plates = swarm("Platelets", plate_src, NP, ())
oxy = swarm("OxygenMolecules", o2_src, NO, ())


def field(n, rmin, rmax):
    return dict(a=rng.uniform(0, math.tau, n), r=np.sqrt(rng.uniform(rmin ** 2, rmax ** 2, n)), u=rng.uniform(0, LEN, n),
                f=rng.uniform(.85, 1.2, n), rot=rng.uniform(0, math.tau, (n, 3)), w=rng.uniform(-.8, .8, (n, 3)), x=rng.uniform(0, 1, n))


FC, FP, FO = field(NC, 2.5, 10.), field(NP, 2.3, 10.), field(NO, 0, 1)
ODIST = rng.uniform(dist(LUNG) + 8, dist(HEART) + 12, NO)

p = Part(); p.disc('eri', 36, 8); p.face(-.2, 1.0, .1, eyes=False, mouth=False); eri = p.obj("Eri")
eri_mat = M['eri'].node_tree.nodes["EriColor"]
p = Part()
for k in (-1, 1):
    p.ball((k * .55, 0, 0), .72, 'o2', 3, True)
cargo = p.obj("EriOxygen")
p = Part()
p.ball((0, 0, 0), 1., 'white', 4, False, .22)
for c, r in (((-.36, .28, .22), .36), ((.1, .4, -.12), .38), ((.42, .3, .2), .32)):
    p.ball(c, r, 'nucleus', 2, False, .2)
p.face(-.98, .85, .1, mouth=False)
white = p.obj("WhiteCell")


class Mouth:
    """Mouth that opens: a filled shape with a tongue, framed by a lip line, on the -Y side of its owner."""
    NX, NY, NK, NS = 21, 7, 48, 6

    def __init__(self, owner, s, zc, surface):
        self.o, self.s, self.zc, self.f = owner, s, zc, surface
        X, Y, K, S = self.NX, self.NY, self.NK, self.NS
        fs = [(i * X + j, (i + 1) * X + j, (i + 1) * X + j + 1, i * X + j + 1) for i in range(Y - 1) for j in range(X - 1)]
        b = X * Y
        fs += [(b + i * S + j, b + i * S + (j + 1) % S, b + (i + 1) % K * S + (j + 1) % S, b + (i + 1) % K * S + j) for i in range(K) for j in range(S)]
        me = bpy.data.meshes.new(owner.name + "Mouth")
        me.from_pydata([(0, 0, 0)] * (b + K * S), [], fs)
        for k in ('throat', 'tongue', 'dark'):
            me.materials.append(M[k])
        mi = [1 if i >= Y - 3 and 4 <= j < X - 5 else 0 for i in range(Y - 1) for j in range(X - 1)] + [2] * (K * S)
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(fs))
        self.me = me
        self.ob = bpy.data.objects.new(me.name, me)
        self.ob.parent = owner
        sc.collection.objects.link(self.ob)

    def pose(self, op, wide=.5):
        s = self.s
        w = s * (.25 + .05 * wide - .07 * op * (1 - wide))

        def lips(u):
            arc = 1 - u * u
            top = self.zc - s * .11 * arc * (1 - .85 * op)
            return top, top - s * .36 * op * np.sqrt(np.clip(arc, 0, 1))
        u = np.linspace(-1, 1, self.NX)
        t_, b_ = lips(u)
        v = np.linspace(0, 1, self.NY)[:, None]
        x, z = np.broadcast_to(u * w, (self.NY, self.NX)), t_ + (b_ - t_) * v
        fill = np.stack([x, self.f(x, z), z], -1).reshape(-1, 3)
        h = self.NK // 2
        c = np.cos(np.linspace(0, math.pi, h, endpoint=False))
        uu = np.concatenate([-c, c])
        t2, b2 = lips(uu)
        zz = np.where(np.arange(self.NK) < h, t2, b2)
        P = np.stack([uu * w, zz], -1)
        T_ = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9
        a = np.arange(self.NS) * math.tau / self.NS
        r = s * .026
        px = P[:, :1] - T_[:, 1:] * r * np.cos(a)
        pz = P[:, 1:] + T_[:, :1] * r * np.cos(a)
        py = self.f(P[:, 0], P[:, 1])[:, None] - r * .5 - r * np.sin(a)
        ring = np.stack([px, py, pz], -1).reshape(-1, 3)
        self.me.attributes["position"].data.foreach_set("vector", np.concatenate([fill, ring]).astype(np.float32).ravel())
        self.me.update()


def disc_front(x, z):
    r2 = np.clip(x * x + z * z, 0, .9)
    return -(.5 * np.sqrt(1 - r2) * (.32 + 2.0 * r2 - 1.12 * r2 ** 2) + .05)


eri_mouth = Mouth(eri, 1.12, -.2, disc_front)
white_mouth = Mouth(white, .95, -.2, lambda x, z: -(np.sqrt(np.clip(1 - x * x - z * z, .1, 1)) * 1.0 + .12))
p = Part()
for k in (-1, 1):                                   # eyes separate, so Eri can blink
    p.ball((k * .34, -.22, 0), (.2, .13, .25), 'eye', 3, True)
    p.ball((k * .3, -.315, 0), (.115, .06, .16), 'dark', 3, True)
    p.ball((k * .3 - .04, -.37, .07), .035, 'eye', 2, True)
eri_eyes = p.obj("EriEyes")
eri_eyes.parent, eri_eyes.location = eri, (0, 0, .13)
germs = []
for i in range(5):
    p = Part()
    p.tube([(x, 0, 0) for x in (-1., -.88, -.6, 0, .6, .88, 1.)], [.12, .34, .47, .5, .47, .34, .12], 'germ', 9)
    for k in range(9):
        a, x = k * 2.4, -.7 + k * .175
        d = V((0, math.cos(a), math.sin(a)))
        p.tube([V((x, 0, 0)) + d * .45, V((x, 0, 0)) + d * .72], [.05, .015], 'germ', 4)
    p.tube([(-1 - k * .16, .1 * math.sin(k), .14 * math.sin(k * 1.5)) for k in range(7)], [.06 - .007 * k for k in range(7)], 'germ', 4)
    p.face(-.46, .75, .12, .3, True)
    germs.append(p.obj(f"Germ{i}"))

# --- organs shown exactly while Eri names them
def shaped(part, fn, mat, sub=4):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    part.add([fn(v.co) for v in bm.verts], [[q.index for q in f.verts] for f in bm.faces], mat)
    bm.free()


def heart_shape(p):
    """Rounded top, tapering to a tip that leans to the viewer's right, as in a real chest seen from the front."""
    k = float(smooth(-1.15, .35, p.z))
    groove = .07 * math.exp(-((p.x + .1 + .35 * p.z) / .13) ** 2) * (p.y < 0)
    return V((p.x * (.3 + .62 * k) + .42 * max(0, .3 - p.z) ** 1.3, p.y * (.32 + .42 * k) * (1 - groove * 1.6), p.z * .98 - .12))


p = Part()
shaped(p, heart_shape, 'heart', 3)
p.tube([(.02, .05, .6), (.05, .05, 1.0), (.2, .05, 1.28), (.45, .08, 1.36), (.68, .15, 1.2), (.72, .3, .8)], [.21, .21, .2, .19, .17, .15], 'aorta', 10)
for x, h in ((.2, 1.62), (.4, 1.7), (.58, 1.62)):
    p.tube([(x, .06, 1.25), (x + .02, .06, h)], [.075, .065], 'aorta', 8)
p.tube([(.3, -.3, .5), (.26, -.22, .85), (.05, -.02, 1.02), (-.35, .15, 1.04)], [.19, .18, .15, .13], 'cava', 10)
p.tube([(-.52, .08, .3), (-.5, .08, .8), (-.48, .08, 1.45)], [.17, .16, .15], 'cava', 10)


def on_heart(x, z):
    q = V((x, -math.sqrt(max(.02, 1 - x * x - z * z)), z))
    w_ = heart_shape(q)
    return w_ + V((0, -.03, 0))


for line in ([(-.05, .62), (-.12, .35), (-.2, .05), (-.26, -.3), (-.28, -.6)], [(-.2, .05), (.1, -.1), (.32, -.35)],
             [(-.12, .35), (.25, .25), (.55, .02)], [(-.12, .3), (-.45, .15), (-.65, -.1)]):
    p.tube([on_heart(*q) for q in line], [.04 - .006 * i for i in range(len(line))], 'coro', 6)
organ_heart = p.obj("OrganHeart")


def lung_shape(side, big):
    def fn(p):
        k = float(smooth(1.15, -.5, p.z))
        x = p.x * side                               # + = outer side
        x = x * (.3 + .3 * k) if x > 0 else x * (.18 + .12 * k)
        cleft = 1 - .1 * math.exp(-((p.z + .15 + .4 * p.x * side) / .07) ** 2)
        return V((side * (x * cleft * big + .52), p.y * (.3 + .22 * k) * cleft, p.z * 1.08 - .12 + .12 * max(0, -p.z) * (x < 0)))
    return fn


p = Part()
shaped(p, lung_shape(-1, 1.12), 'lung', 4)
shaped(p, lung_shape(1, .98), 'lung', 4)
p.tube([(0, -.05, 1.5), (0, -.05, .62)], [.105, .1], 'airway', 10)
for i in range(6):
    p.tube([(0, -.05, .74 + i * .13), (0, -.05, .79 + i * .13)], [.128, .128], 'airway', 10)
for k in (-1, 1):
    p.tube([(0, -.05, .66), (k * .2, -.12, .45), (k * .42, -.32, .22), (k * .5, -.5, -.05)], [.09, .08, .06, .04], 'airway', 8)
    p.tube([(k * .42, -.33, .22), (k * .62, -.5, .12)], [.045, .025], 'airway', 6)
organ_lungs = p.obj("OrganLungs")
# name, object, sets off, arrives, starts passing, gone, size, side it passes on (+1 right, -1 left)
SHOW = (("lungs", organ_lungs, 11.6, 15.6, 19.4, 23.2, 4.7, 1), ("heart", organ_heart, 27.6, 32.0, 34.8, 38.4, 4.6, -1))

# --- vessel wall: vertices recomputed each frame (bend, pulse, chamber sizes)
SEG, ROW = 44, 1.75
NR = int(WLEN / ROW)
rows = 2 * NR
I, J = np.meshgrid(np.arange(rows + 1), np.arange(SEG), indexing='ij')
TH = (J + .5 * (I % 2)) * math.tau / SEG
quads = []
for i in range(rows):
    for j in range(SEG):
        a, b, c, d = i * SEG + j, i * SEG + (j + 1) % SEG, (i + 1) * SEG + j, (i + 1) * SEG + (j + 1) % SEG
        quads += [(a, b, c), (b, d, c)] if i % 2 == 0 else [(a, d, c), (a, b, d)]
wm = bpy.data.meshes.new("Vessel")
wm.from_pydata([(0, 0, 0)] * ((rows + 1) * SEG), [], quads)
wm.materials.append(M['wall'])
hr = rng.uniform(0, 1, NR * SEG * 2)
wm.attributes.new("rnd", 'FLOAT', 'FACE').data.foreach_set("value", np.concatenate([hr, hr]).astype(np.float32))
wm.attributes.new("vein", 'FLOAT', 'POINT')
vessel = bpy.data.objects.new("Vessel", wm)
sc.collection.objects.link(vessel)
jit = rng.uniform(-1, 1, (NR, SEG))

# --- heart valve: three leaflets hinged on a ring
VN, VM = 16, 60
vr, vth = np.meshgrid(np.linspace(0, 1, VN), np.linspace(-1, 1, VM), indexing='ij')
vq = [(i * VM + j, i * VM + j + 1, (i + 1) * VM + j + 1, (i + 1) * VM + j) for i in range(VN - 1) for j in range(VM - 1)]
vm_ = bpy.data.meshes.new("Valve")
vm_.from_pydata([(0, 0, 0)] * (3 * VN * VM), [], [tuple(q + k * VN * VM for q in f) for k in range(3) for f in vq])
vm_.materials.append(M['valve'])
_e = np.clip(1 - vr * 7, 0, 1) ** .6
_f = np.clip(np.sin(vth * 16 + np.sin(vr * 9) * .8), 0, 1) ** 3 * .5 * np.clip(vr * 1.6, 0, 1)
for nm, arr_ in (("edge", _e), ("fib", _f)):
    vm_.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set("value", np.tile(arr_.ravel(), 3).astype(np.float32))
valve = bpy.data.objects.new("Valve", vm_)
sc.collection.objects.link(valve)
p = Part()
p.tube([(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, math.tau, 49)], [.085] * 49, 'cava', 8)
valve_ring = p.obj("ValveRing")
DVALVE = float(dist(VALVE_T))


def bend(y, t):
    k = (y / 70) ** 2 * np.sign(y)
    return 15 * math.sin(t * .23) * k, 8 * math.sin(t * .17 + .8) * k


def radius(D):
    """Vessel radius at travelled distance D."""
    dv = D - DVALVE
    return 12.5 + 5.5 * smooth(-42, -26, dv) * (1 - smooth(-12, 0, dv)) + 1.0 * smooth(3, 12, dv)


def lookat(o, target, extra=(0, 0, 0)):
    """Turn the -Y side of o to the target."""
    q = (V(target) - o.location).to_track_quat('-Y', 'Z')
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = q @ Euler(extra).to_quaternion()


CATCH = (55., 56.8, 58.4, 60., 61.6)
EYEP = V((0, 0, EYE))


def update(t):
    s, bt = float(dist(t)), beat(t)
    dark, glow, wall = palette(t)
    for k, v in (("Dark", dark), ("Glow", [c * (1 + .45 * bt * float(smooth(27, 28.5, t) * (1 - smooth(43, 46, t)))) for c in glow]), ("Wall", wall)):
        CT[k].outputs[0].default_value = (*v, 1)
    fade = float(smooth(0, 1.8, t) * (1 - smooth(DUR - 1.8, DUR - .1, t)))
    CT["Fade"].outputs[0].default_value = fade
    # vessel
    off = s % ROW
    first = math.floor(s / ROW)
    first -= first % 2                               # keep the triangle pattern stable
    y = I * ROW - (s - first * ROW) - WBACK
    gi = (I + first) % NR
    Dw = y + s
    g = (gi / NR) * math.tau
    base = radius(Dw) * (1 + .025 * bt)
    lump = .5 * np.sin(3 * TH + 4 * g) + .45 * np.sin(5 * TH - 7 * g) + .35 * jit[gi, J]
    lung = smooth(dist(LUNG) + 4, dist(LUNG) + 16, Dw) * (1 - smooth(dist(HEART) - 2, dist(HEART) + 10, Dw))
    alveoli = np.abs(np.sin(4 * TH + g * 6)) * np.abs(np.sin(g * 14))
    r = base + lump - lung * (1.4 - 3.2 * np.sqrt(alveoli))
    bx, bz = bend(y, t)
    P = np.stack([np.cos(TH) * r + bx, y, np.sin(TH) * r + EYE + bz], -1)
    wm.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    vein = np.clip(1 - np.abs(np.sin(2 * TH + 1.3 * np.sin(5 * g) + 3 * g)) * 5, 0, 1) * (1 - lung)
    wm.attributes["vein"].data.foreach_set("value", vein.astype(np.float32).ravel())
    fl = np.repeat(np.concatenate([np.roll(hr.reshape(NR, -1), -(first % NR), 0)] * 2).ravel(), 1)
    wm.attributes["rnd"].data.foreach_set("value", fl.astype(np.float32))
    wm.update()

    # organs: placed first, because particles make room for them
    present = 0.
    keep = []
    lean = 0.
    for nm, o, a, b, c, d, size, sd in SHOW:
        k = float(smooth(a, a + 1.2, t))
        go_ = float(np.clip((t - c) / (d - c), 0, 1)) ** 1.7
        o.hide_render = not (a < t < d)
        pr = float(smooth(a + 1.5, b, t) * (1 - smooth(c + .6, d - .4, t)))
        if pr > present:
            present, lean = pr, -sd
        if o.hide_render:
            continue
        o.location = (sd * (2.8 + 5.4 * float(smooth(0, .55, go_))) + .3 * math.sin(t * .6), 13.5 + 62 * (1 - float(np.clip((t - a) / (b - a), 0, 1))) ** 2 - 1.5 * float(smooth(b, c, t)) - 30 * go_,
                      2.75 + .2 * math.sin(t * .9))
        z_ = size * k
        if nm == "heart":                            # squeezes with the audible beat
            o.scale = (z_ * (1 + .1 * bt), z_ * (1 + .1 * bt), z_ * (1 - .05 * bt))
        else:                                        # breathes in and out
            br = .5 - .5 * math.cos((t - 15) * math.tau / 2.6)
            o.scale = (z_ * (.95 + .12 * br), z_ * (.95 + .14 * br), z_ * (.98 + .05 * br))
        lookat(o, EYEP, (0, .0, .32 * math.sin(t * .8)))
        keep.append((np.array(o.location), size * 1.25 * k))

    keep.append((np.array(eri.location), 1.25))      # faces stay readable
    if t > WC - .1:
        keep.append((np.array(white.location), float(white.scale.x) * 1.0))

    shut_ = 1 - float(smooth(40.2, 42.2, t))
    def room_for(P, size_):
        """Shrink particles that touch an organ or block the view of it."""
        for c, R_ in keep:
            e = np.array(EYEP)
            ax = c - e
            L_ = np.linalg.norm(ax)
            q = P - e
            along = q @ (ax / L_)
            off = np.linalg.norm(q - along[:, None] * (ax / L_), axis=1)
            cone = R_ * np.clip(along / L_, 0, 1.3) * .95
            free = np.where((along > 0) & (along < L_ + R_), smooth(cone, cone + .8, off + 1e-6), 1)
            size_ = size_ * free
        if -12 < DVALVE - s < 72:
            size_ = size_ * (1 - shut_ * (1 - smooth(.6, 3.2, np.abs(P[:, 1] - (DVALVE - s)))))
        return size_

    def place(F, r_, y_):
        a = F['a'] + .25 * np.sin(t * .3 + F['x'] * 6)
        bx, bz = bend(y_, t)
        return np.stack([np.cos(a) * r_ + bx, y_, np.sin(a) * r_ + EYE + bz], -1)
    for F, o, lo, hi in ((FC, cells, .42, .82), (FP, plates, .14, .26)):
        y_ = (F['u'] - s * F['f']) % LEN - BACK
        ends = smooth(-BACK, -BACK + 3, y_) * (1 - smooth(LEN - BACK - 8, LEN - BACK, y_))
        kw = dict(ox=smooth(0, 2.5, t - (LUNG + 4 + F['x'] * 8)), tone=F['x']) if o is cells else {}
        P = place(F, F['r'] * (1 + .02 * bt), y_)
        if t > WC - .5:                                   # nothing pokes through the white cell
            ends = ends * smooth(white.scale.x * 1.02, white.scale.x * 1.02 + 1.6, np.linalg.norm(P - np.array(white.location), axis=1))
        feed(o, P, F['rot'] + F['w'] * t, room_for(P, (lo + (hi - lo) * F['x']) * ends), **kw)
    y_ = ODIST - s
    vis = smooth(-BACK, -BACK + 2, y_) * (1 - smooth(55, 70, y_))
    P = place(FO, 2.6 + (1.5 + 7.5 * FO['x']) * np.clip((y_ + 6) / 45, .12, 1) ** .7, np.clip(y_, -BACK, 80))
    feed(oxy, P, FO['rot'] + FO['w'] * t, room_for(P, (.16 + .2 * FO['f'] - .1) * vis * 1.35))
    # valve
    yv = DVALVE - s
    valve.hide_render = not (-12 < yv < 72)
    # closed cusps meet in a Y; they tremble on two beats, then swing open from the centre
    op = float(smooth(39.1, 42.4, t))
    op = min(1., op + .05 * bt * (1 - op) * float(smooth(35, 37, t)))
    R = float(radius(DVALVE)) + 1.2
    out = []
    for k in range(3):
        mid = k * math.tau / 3 + math.pi / 2
        side_, wall_ = mid + np.sign(vth) * math.pi / 3, mid + vth * math.pi / 3
        A_ = np.stack([np.cos(wall_) * R, np.sin(wall_) * R], -1)
        shut = np.stack([np.cos(side_), np.sin(side_)], -1) * (R * np.abs(vth))[..., None]
        edge_ = shut + (A_ * .94 - shut) * op
        q = edge_ + (A_ - edge_) * vr[..., None]
        yy = yv + (1 - vr) * (1 - vth ** 2) ** .6 * (1.2 + 5.5 * op) - np.sin(vr * math.pi) * (1 - vth ** 2) * 2.4 * (1 - op)
        bx, bz = bend(yy, t)
        out.append(np.stack([q[..., 0] + bx, yy, q[..., 1] + EYE + bz], -1).reshape(-1, 3))
    vm_.attributes["position"].data.foreach_set("vector", np.concatenate(out).astype(np.float32).ravel())
    vm_.update()
    valve_ring.hide_render = valve.hide_render
    bx, bz = bend(np.array(yv), t)
    valve_ring.location, valve_ring.scale = (float(bx), yv, EYE + float(bz)), (R, R, R)
    # Eri the red cell guide
    aside = float(smooth(46.5, 49.5, t) * (1 - smooth(63.5, 66, t)))
    eri.location = (1.3 * math.sin(t * .5) * (1 - aside) * (1 - present) - 2.9 * aside + 2.7 * present * lean, 6.6 - 6 * (1 - float(smooth(1, 4, t))) * -1,
                    1.75 + .3 * math.sin(t * 1.1) + .25 * aside)
    eri.scale = (1.12 * (1 + .03 * bt),) * 3
    lookat(eri, EYEP, (.12 * math.sin(t * .9), .22 * math.sin(t * .8), .3 * math.sin(t * .6)))
    fi = min(int(round(t * FPS)), LIPS.shape[1] - 1)
    say, wide = float(LIPS[0, fi]), float(LIPS[1, fi])
    eri_mouth.pose(say, wide)
    bl = min(abs(((t + 1.1) % 3.7) - 1.9), abs(((t + 1.1) % 7.4) - 2.25)) / .11
    eri_eyes.scale = (1, 1, .12 + .88 * min(1., bl) ** 1.5 + .06 * say)
    talk_ = float(LIPS[0, max(0, fi - 3):fi + 4].mean())
    eri.location.z += .07 * talk_
    eri.scale = (eri.scale.x * (1 - .015 * talk_), eri.scale.y, eri.scale.z * (1 + .04 * talk_))
    ox = float(smooth(22.9, 24.9, t))            # turns bright on the words "Lihat, warnaku"
    eri_mat.outputs[0].default_value = (*(DEOX * (1 - ox) + OX * ox) * 1.0, 1)
    got = float(smooth(19, 21.5, t))
    side = V((3.8 * (1 - got) + 1.18, -.25, 1.6 * (1 - got) + .62))
    cargo.location = eri.location + side
    cargo.scale = (.3 * float(smooth(17.5, 19, t)),) * 3
    cargo.rotation_euler = (.3, t * .8, .4)
    cargo.hide_render = t < 17.5
    # white cell and germs
    show = t > WC - .1
    white.hide_render = white_mouth.ob.hide_render = not show
    white_mouth.pose(max(float(smooth(c - .75, c - .3, t) * (1 - smooth(c + .08, c + .32, t))) for c in CATCH), .8)
    arr, leave = float(smooth(WC, WC + 4.3, t)), float(smooth(63, 67.5, t))
    az = 1.35 * leave
    dw = 74 - 59.5 * arr
    x0 = 3.4 + .9 * math.sin(t * .7) * (1 - leave)
    white.location = (x0 * (1 - leave) + math.sin(az) * dw * leave, dw * (math.cos(az) if leave else 1), 4.3 + .4 * math.sin(t * .9))
    gulp = sum(math.exp(-((t - c - .15) / .22) ** 2) for c in CATCH)
    w_ = 5.4 * (1 + .015 * math.sin(t * 3)) + .4 * gulp
    white.scale = (w_, w_, w_ * (1 - .05 * gulp))
    lookat(white, EYEP, (0, .1 * math.sin(t * 1.3), .1 * math.sin(t * .8)))
    for i, (g_, tc) in enumerate(zip(germs, CATCH)):
        g_.hide_render = not (WC - .1 < t < tc + .25)
        a = i * math.tau / 5 + t * .45
        orbit = V((white.location.x + math.cos(a) * 8.2, dw - 3.4 + .8 * math.sin(a * 2), 4.2 + math.sin(a) * 4.6))
        k = float(smooth(tc - .9, tc + .2, t))
        g_.location = orbit.lerp(white.location + (EYEP - white.location).normalized() * 5.6 + V((0, 0, -2.0)), k)   # into the open mouth
        g_.scale = (1.05 * (1 - .85 * k ** 2),) * 3
        lookat(g_, EYEP, (.2 * math.sin(t * 5 + i), .5 * math.sin(t * 2 + i), .3 * math.sin(t * 3 + i)))


# ------------------------------------------------------------------ light, world, cameras
def light(kind, loc, energy, color, size=1., target=(0, 8, 1)):
    l = bpy.data.lights.new("L", kind)
    l.energy, l.color, l.use_shadow = energy, color, False
    if kind == 'AREA':
        l.size = size
    o = bpy.data.objects.new("L", l)
    o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


light('SUN', (-5, -9, 9), 2.6, (1, .93, .88))
light('SUN', (7, 14, -4), 1.1, (.7, .6, 1), target=(0, 0, 0))
w = bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
t_ = T(w.node_tree)
bg = t_.n('ShaderNodeBackground')
t_.put(bg.inputs[0], t_.fogcol(t_.n('ShaderNodeTexCoord').outputs['Generated'], 1.))
t_.t.links.new(bg.outputs[0], t_.n('ShaderNodeOutputWorld').inputs[0])

CAMS = {}
H = ROOM_W / 2
side_shift = (ROOM_H / 2 - EYE) / ROOM_W
for name, right, up, dist_, res, sh in (
        ("front", (1, 0, 0), (0, 0, 1), H, (3840, 2160), side_shift),
        ("left", (0, 1, 0), (0, 0, 1), H, (1920, 1080), side_shift),
        ("right", (0, -1, 0), (0, 0, 1), H, (1920, 1080), side_shift),
        ("floor", (0, 1, 0), (-1, 0, 0), EYE, (1920, 1920), 0)):   # floor: image right = front wall
    c = bpy.data.cameras.new("CAM_" + name)
    c.sensor_fit, c.sensor_width = 'HORIZONTAL', 36
    c.lens, c.shift_y, c.clip_start, c.clip_end = 36 * dist_ / ROOM_W, sh, .05, 300
    o = bpy.data.objects.new("CAM_" + name, c)
    r_, u_ = V(right), V(up)
    o.matrix_world = Matrix.Translation(EYEP) @ Matrix((r_, u_, r_.cross(u_))).transposed().to_4x4()
    sc.collection.objects.link(o)
    CAMS[name] = (o, res)

sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = A.samples
sc.eevee.use_raytracing = False
sc.eevee.use_shadows = False
sc.view_settings.view_transform = 'Standard'
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, FPS * DUR
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.compression = 15
sc.render.resolution_percentage = 100

frames = []
for part in ([] if A.view else A.frames.split(",")):
    a, _, b = part.partition("-")
    b, _, st = b.partition("x")                      # 1-1800x30 = every 30th frame
    frames += range(int(a), int(b or a) + 1, int(st or 1))
spent = {}
if frames:
    update((frames[0] - 1) / FPS)                    # settles white-cell position before the first frame
for f in frames:
    todo = [c for c in A.cams.split(",") if not os.path.exists(os.path.join(A.out, c, f"{c}_{f:04d}.png"))]
    if not todo:
        continue                                     # resume where an interrupted render stopped
    t0 = time.time()
    update((f - 1) / FPS)
    spent["update"] = spent.get("update", 0) + time.time() - t0
    for c in todo:
        t0 = time.time()
        o, res = CAMS[c]
        sc.camera = o
        sc.render.resolution_x, sc.render.resolution_y = (round(x * A.scale / 2) * 2 for x in res)
        dst = os.path.abspath(os.path.join(A.out, c, f"{c}_{f:04d}.png"))
        sc.render.filepath = dst[:-4] + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        os.replace(sc.render.filepath, dst)
        spent[c] = spent.get(c, 0) + time.time() - t0
if A.view:
    def on_frame(scene, _dg=None):
        update((scene.frame_current - 1) / FPS)
        for o in (valve, valve_ring, cargo, white, white_mouth.ob, organ_heart, organ_lungs, *germs):
            if o.hide_viewport != o.hide_render:
                o.hide_viewport = o.hide_render

    def setup():
        sc.camera = CAMS["front"][0]
        sc.render.resolution_x, sc.render.resolution_y = CAMS["front"][1]
        for area in bpy.context.window_manager.windows[0].screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.shading.type = 'RENDERED'
                sp.overlay.show_overlays = False
                sp.region_3d.view_perspective = 'CAMERA'
        sc.frame_set(1)                           # the white cell moment
        if A.save:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
        print("VIEW READY", flush=True)

    def shot():
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.screen.screenshot(filepath=os.path.join(os.environ["TEMP"], "lph_view.png"))
        print("SHOT", sc.frame_current, flush=True)

    bpy.app.handlers.frame_change_post.append(on_frame)
    bpy.app.timers.register(setup, first_interval=1)
    bpy.app.timers.register(shot, first_interval=25)
elif A.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
print("TIMING", len(frames), {k: round(v, 2) for k, v in spent.items()})
