"""Starting scene: a character ahead, objects streaming past. Copy next to proyek.json and replace the content.
blender -b --factory-startup -P adegan.py -- --frames 1-300x2 --scale 0.35 --out pratinjau
"""
import math, os, random, sys
import bpy
sys.path.insert(0, os.environ.get("RUANG_IMERSIF", os.path.expanduser("~/.claude/skills/ruang-imersif/scripts")))
import rig

A, P = rig.args(), rig.project()
sc, cams = rig.new_scene(P, A.samples)
EYE, DUR = P["ruang"]["mata"], P["durasi"]
DARK, GLOW = (.02, .03, .12), (.25, .55, .9)
rig.fog_world(sc, DARK, GLOW)


def material(name, col):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = .25
    rig.add_fog(m, DARK, GLOW)
    return m


def ball(name, r, mat, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
sun.data.energy, sun.data.use_shadow, sun.rotation_euler = 2.5, False, (.7, -.4, 0)
sc.collection.objects.link(sun)

rnd = random.Random(3)
rock = [material(f"Rock{i}", c) for i, c in enumerate(((.8, .35, .2), (.3, .5, .8), (.8, .7, .3)))]
rocks = []
for i in range(120):
    o = ball(f"Rock{i}", rnd.uniform(.3, .9), rock[i % 3])
    a, r = rnd.uniform(0, math.tau), rnd.uniform(3.2, 11)      # keeps 3.2 m clear around the viewer
    rocks.append((o, math.cos(a) * r, math.sin(a) * r + EYE, rnd.uniform(0, 100)))
hero = ball("Hero", .9, material("Hero", (1., .8, .2)), 4)


def update(t):
    for o, x, z, y0 in rocks:
        o.location = (x, (y0 - 5 * t) % 100 - 30, z)           # 30 m behind the viewer too: the floor sees it
        o.rotation_euler = (t * .3 + y0, t * .2, 0)
    hero.location = (1.2 * math.sin(t * .5), 6.5, 1.8 + .3 * math.sin(t * 1.1))
    rig.face_viewer(hero, EYE)


rig.render(sc, cams, A, update)
