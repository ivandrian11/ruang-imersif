"""Layar kiri, lantai, kanan untuk skrip klip mana pun, tanpa mengubah skripnya.
Jalankan sebelum skrip klip:   SISI=left,floor,right blender -b x.blend -P sisi_ruangan.py -P klip.py -- ...
Setiap bpy.ops.render.render() lalu merender layar samping (nama_left, nama_floor, nama_right), bukan layar depan.
Ruang bawaan lebar 8, tinggi 4,5, dalam 8 m; ubah dengan RUANG_LEBAR, RUANG_TINGGI, RUANG_DALAM. Perbandingan gambar layar depan harus sama dengan lebar : tinggi ruangan. Titik mata = kamera depan, jadi keempat gambar bersambung di sudut ruangan untuk lensa apa pun.
SISI_BINGKAI=0,50,..  hanya bingkai itu (angka terakhir di nama berkas).   SISI_KAIT=<berkas.py>  dijalankan sekali sebelum gambar pertama (pembetulan yang hanya terlihat dari samping).   SISI_ALFA=1  PNG tembus pandang, benda bernama LATAR disembunyikan."""
import bpy, os, re, math, time, ctypes; from mathutils import Matrix as M_
LB, TG = float(os.environ.get("RUANG_LEBAR", 8)), float(os.environ.get("RUANG_TINGGI", 4.5)); DL = float(os.environ.get("RUANG_DALAM", LB)); LAYAR = os.environ["SISI"].split(","); PILIH = {int(x) for x in os.environ.get("SISI_BINGKAI", "").split(",") if x}; ALFA = os.environ.get("SISI_ALFA") == "1"; UK = float(os.environ.get("SISI_SKALA", 1)); CM = {}; ASLI = bpy.ops; T0 = time.time(); NN = [0]
def kamera(cm, s):
    c = cm.data; assert c.type == 'PERSP' and c.sensor_fit in ('AUTO', 'HORIZONTAL') and abs(c.shift_x) < 1e-6
    d = c.lens / c.sensor_width * LB; mata = TG / 2 - c.shift_y * LB; o = CM.get(s)
    if not o: o = CM[s] = bpy.data.objects.new("SISI_" + s, bpy.data.cameras.new("SISI_" + s)); bpy.context.scene.collection.objects.link(o)
    q = o.data; q.sensor_fit = 'HORIZONTAL'; q.sensor_width = 36; q.clip_start, q.clip_end = c.clip_start, c.clip_end
    jr = mata if s == "floor" else LB / 2; pj = LB if s == "floor" else DL; q.lens = 36 * jr / pj; mj = (d - DL / 2) / pj      # mj: titik tengah dinding di depan mata
    if s in ("datar", "dkiri", "dkanan"):                                           # gambar layar depan yang diteruskan ke bawah sejauh satu lebar layar: proporsi tokoh sama dengan layar depan, tidak melar
        q.lens = c.lens * 36 / c.sensor_width; q.shift_x, q.shift_y = {"datar": (0, c.shift_y - (TG / 2 + LB / 2) / LB), "dkiri": (-1, c.shift_y), "dkanan": (1, c.shift_y)}[s]; o.parent = None; o.matrix_world = M_.LocRotScale(*cm.matrix_world.decompose()[:2], None); e, f = q.dof, c.dof; e.use_dof = f.use_dof; print("DATAR_JARAK", bpy.context.scene.frame_current, round(d, 5), round(mata, 5))
        if f.use_dof: e.focus_object = f.focus_object; e.focus_distance = f.focus_distance; e.aperture_fstop = f.aperture_fstop; e.aperture_blades = f.aperture_blades
        return o
    if s == "floor": q.shift_x, q.shift_y = 0, mj; R = M_.Rotation(-math.pi / 2, 4, 'X')
    else: q.shift_x, q.shift_y = (mj if s == "left" else -mj), c.shift_y * LB / DL; R = M_.Rotation(math.pi / 2 if s == "left" else -math.pi / 2, 4, 'Y')
    o.parent = None; L, r, _ = cm.matrix_world.decompose(); o.matrix_world = M_.LocRotScale(L, r, None) @ R; e, f = q.dof, c.dof; e.use_dof = f.use_dof
    if f.use_dof:                                              # buram sama besar di sambungan: bukaan sama, bidang fokus diukur searah kamera samping
        fk = f.focus_distance if not f.focus_object else (cm.matrix_world.inverted() @ f.focus_object.matrix_world.translation).z * -1
        e.focus_distance = fk * jr / d; e.aperture_fstop = f.aperture_fstop * q.lens / (c.lens * 36 / c.sensor_width); e.aperture_blades = f.aperture_blades
    return o
KAIT = [os.environ.get('SISI_KAIT')]
def render(*a, **k):
    if KAIT[0]: f = KAIT[0]; KAIT[0] = None; exec(compile(open(f, encoding='utf8').read(), f, 'exec'), {'__file__': f})
    sc = bpy.context.scene; r = sc.render; p = r.filepath; b, x = os.path.splitext(p); n = re.findall(r"\d+", os.path.basename(b))
    if PILIH and int(n[-1]) not in PILIH: return {'FINISHED'}
    cm = sc.camera; assert abs(r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y) * TG / LB - 1) < .01, "perbandingan layar depan tidak sama dengan ruangan"; sim = r.resolution_x, r.resolution_y, r.image_settings.file_format, r.image_settings.color_mode, r.film_transparent; bpy.context.view_layer.update()
    if ALFA:
        r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; x = ".png"
        for o in bpy.data.objects:
            if o.name == "LATAR": o.hide_render = True
    for s in LAYAR:
        f = f"{b}_{s}{x}"
        if os.path.exists(f) and os.path.getsize(f) > 1000: continue
        sc.camera = kamera(cm, s); r.resolution_x = int(1920 * UK); r.resolution_y = round(r.resolution_x * {"floor": DL / LB, "datar": 1, "dkiri": TG / LB, "dkanan": TG / LB}.get(s, TG / DL)); bpy.context.view_layer.update(); r.filepath = f + ".sementara" + x; t = time.time(); ASLI.render.render(write_still=True); os.replace(r.filepath, f); NN[0] += 1
        print("SISI", os.path.basename(f), round(time.time() - t, 1), "dtk", flush=True); ctypes.CDLL('ucrtbase' if os.name == 'nt' else None).fflush(None)
    sc.camera = cm; r.filepath = p; r.resolution_x, r.resolution_y, r.image_settings.file_format = sim[:3]; r.image_settings.color_mode, r.film_transparent = sim[3:]; return {'FINISHED'}
class _R:
    render = staticmethod(render)
    def __getattr__(s, n): return getattr(ASLI.render, n)
class _O:
    render = _R()
    def __getattr__(s, n): return getattr(ASLI, n)
bpy.ops = _O()
