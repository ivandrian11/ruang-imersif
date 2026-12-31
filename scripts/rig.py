"""Blender rig for the immersive room: 4 off-axis cameras sharing one eye point, seam-safe fog, resumable render.
Import it from a scene script (see assets/adegan_dasar.py). World: X = right, Y = towards the main screen, Z = up,
floor at Z=0, viewer standing at the room centre (0, 0, eye).
"""
import argparse, json, math, os, sys, time
import bpy
from mathutils import Matrix, Vector as V

SIZE = {"front": (3840, 2160), "left": (1920, 1080), "right": (1920, 1080), "floor": (1920, 1920)}


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="1", help="1-900x30 = every 30th frame; commas join ranges")
    ap.add_argument("--scale", type=float, default=1.)
    ap.add_argument("--out", default="frames")
    ap.add_argument("--cams", default="front,left,floor,right")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--save", default="", help="also save a .blend to look at")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def project(path="proyek.json"):
    p = json.load(open(path, encoding="utf-8"))
    p.setdefault("fps", 30)
    p.setdefault("ruang", {})
    for k, v in (("lebar", 8.), ("tinggi", 4.5), ("mata", 1.2)):
        p["ruang"].setdefault(k, v)
    return p


def smooth(a, b, x):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def new_scene(p, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    # Screen-space effects and per-camera sampling differ between cameras and show up as lines in the corners.
    sc.eevee.taa_render_samples, sc.eevee.use_raytracing, sc.eevee.use_shadows = samples, False, False
    sc.view_settings.view_transform = 'Standard'
    r.fps, sc.frame_start, sc.frame_end = p["fps"], 1, p["fps"] * p["durasi"]
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = 'PNG', 'RGB', 15
    r.resolution_percentage = 100
    w, h, eye = (p["ruang"][k] for k in ("lebar", "tinggi", "mata"))
    shift = (h / 2 - eye) / w
    cams = {}
    # floor: image TOP = main screen, so no rotation is needed when the videos are assembled
    for n, right, up, dist, sh in (("front", (1, 0, 0), (0, 0, 1), w / 2, shift), ("left", (0, 1, 0), (0, 0, 1), w / 2, shift),
                                   ("right", (0, -1, 0), (0, 0, 1), w / 2, shift), ("floor", (1, 0, 0), (0, 1, 0), eye, 0)):
        c = bpy.data.cameras.new("CAM_" + n)
        c.sensor_fit, c.sensor_width, c.lens, c.shift_y, c.clip_start, c.clip_end = 'HORIZONTAL', 36, 36 * dist / w, sh, .05, 400
        o = bpy.data.objects.new("CAM_" + n, c)
        a, b = V(right), V(up)
        o.matrix_world = Matrix.Translation((0, 0, eye)) @ Matrix((a, b, a.cross(b))).transposed().to_4x4()
        sc.collection.objects.link(o)
        cams[n] = o
    sc.camera = cams["front"]
    return sc, cams


def fog_colour(tree, direction, sign, dark, glow, tight=5.):
    """Fog colour depends only on direction: `glow` straight ahead (+Y), `dark` elsewhere."""
    N, L = tree.nodes.new, tree.links.new
    s, m, q, x = N('ShaderNodeSeparateXYZ'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMix')
    L(direction, s.inputs[0])
    m.operation, m.use_clamp, m.inputs[1].default_value = 'MULTIPLY', True, sign
    L(s.outputs[1], m.inputs[0])
    q.operation, q.inputs[1].default_value = 'POWER', tight
    L(m.outputs[0], q.inputs[0])
    x.data_type = 'RGBA'
    L(q.outputs[0], x.inputs[0])
    x.inputs[6].default_value, x.inputs[7].default_value = (*dark, 1), (*glow, 1)
    return x.outputs[2]


def add_fog(mat, dark, glow, near=9., far=26.):
    """Fade a finished material into the fog by View Distance (true distance, not depth: depth differs per camera)."""
    t = mat.node_tree
    N, L = t.nodes.new, t.links.new
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    surf = out.inputs[0].links[0].from_socket
    em, ms, geo, cam = N('ShaderNodeEmission'), N('ShaderNodeMixShader'), N('ShaderNodeNewGeometry'), N('ShaderNodeCameraData')
    L(fog_colour(t, geo.outputs['Incoming'], -1., dark, glow), em.inputs[0])
    v = cam.outputs['View Distance']
    for op, b in (('SUBTRACT', near), ('MAXIMUM', 0.), ('MULTIPLY', -1 / far), ('EXPONENT', None)):
        m = N('ShaderNodeMath')
        m.operation = op
        L(v, m.inputs[0])
        if b is not None:
            m.inputs[1].default_value = b
        v = m.outputs[0]
    L(v, ms.inputs[0])                                # 1 near, 0 far
    L(em.outputs[0], ms.inputs[1])
    L(surf, ms.inputs[2])
    L(ms.outputs[0], out.inputs[0])


def fog_world(sc, dark, glow):
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    bg, tc, out = (t.nodes.new(k) for k in ('ShaderNodeBackground', 'ShaderNodeTexCoord', 'ShaderNodeOutputWorld'))
    t.links.new(fog_colour(t, tc.outputs['Generated'], 1., dark, glow), bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs[0])


def face_viewer(o, eye, roll=0.):
    """Turn the -Y side of a character to the audience."""
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (V((0, 0, eye)) - o.location).to_track_quat('-Y', 'Z') @ Matrix.Rotation(roll, 3, 'Y').to_quaternion()


def render(sc, cams, A, update):
    """update(t) must set the whole scene from t alone, so any frame can be rendered or resumed on its own."""
    fps, frames, t0, n = sc.render.fps, [], time.time(), 0
    for part in A.frames.split(","):
        a, _, b = part.partition("-")
        b, _, st = b.partition("x")
        frames += range(int(a), int(b or a) + 1, int(st or 1))
    for f in frames:
        todo = [c for c in A.cams.split(",") if not os.path.exists(f"{A.out}/{c}/{c}_{f:04d}.png")]
        if not todo:
            continue
        update((f - 1) / fps)
        for c in todo:
            sc.camera = cams[c]
            sc.render.resolution_x, sc.render.resolution_y = (round(x * A.scale / 2) * 2 for x in SIZE[c])
            dst = os.path.abspath(f"{A.out}/{c}/{c}_{f:04d}.png")
            sc.render.filepath = dst[:-4] + ".tmp.png"
            bpy.ops.render.render(write_still=True)
            os.replace(sc.render.filepath, dst)       # a finished name always means a finished picture
        n += 1
    if A.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
    print(f"SELESAI {n} momen baru, {(time.time() - t0) / max(n, 1):.2f} dtk per momen", flush=True)
