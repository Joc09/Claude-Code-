"""Escena 3D del anuncio del ventilador (Blender/bpy). Uso:
blender -b --factory-startup -P escena.py -- <salida_dir> <escala> <samples> <frames: a-b | a,b,c | a-b:paso>
Cada cuadro es función pura de f (30 fps). Guarda fNNNNN.png y fNNNNN.json (posición en pantalla del ventilador)."""
import bpy, bmesh, math, sys, json, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
def T(s): return s * FPS

# ── tiempos (segundos), anclados a la voz de Linda ──
S2, S3, S4, S5, S6 = 3.30, 7.40, 9.42, 14.00, 16.00
FIN = 22.20
DROP = 8.29     # «esto»: cae el ventilador
SUDA = 3.94      # «sudas»
AGUA, BRUMA, LUZ = 10.35, 10.95, 12.20   # LUZ = toma de la manija

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/frames"
ESC = float(argv[1]) if len(argv) > 1 else 0.5
SAMP = int(argv[2]) if len(argv) > 2 else 8
FR = argv[3] if len(argv) > 3 else "0"

def parse_frames(s):
    out = []
    for part in s.split(","):
        step = 1
        if ":" in part: part, st = part.split(":"); step = int(st)
        if "-" in part:
            a, b = part.split("-"); out += list(range(int(a), int(b) + 1, step))
        else: out.append(int(part))
    return out

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

# ── escena limpia ──
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(ESC * 100)
sc.render.fps = FPS
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False
ee = sc.eevee
ee.taa_render_samples = SAMP
try: ee.use_shadows = True
except Exception: pass
try: ee.use_raytracing = False
except Exception: pass
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
WBG = world.node_tree.nodes["Background"]; WBG.inputs[1].default_value = 1.0

def mat(name, col, rough=0.5, metal=0.0, emis=None, estr=0.0, alpha=1.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis is not None:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    return m

def obj_from(data_fn, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), m=None, parent=None, bevel=0, seg=3, smooth=False):
    data_fn()
    o = bpy.context.active_object; o.name = name
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    if m: o.data.materials.append(m)
    if bevel:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = seg; md.limit_method = "ANGLE"
    if smooth:
        try: bpy.ops.object.shade_smooth()
        except Exception: pass
    if parent: o.parent = parent
    return o

def cube(name, loc, size, m, parent=None, bevel=0, seg=3, rot=(0, 0, 0)):
    return obj_from(lambda: bpy.ops.mesh.primitive_cube_add(size=1), name, loc, rot, size, m, parent, bevel, seg)

def cyl(name, loc, r, depth, m, rot=(0, 0, 0), parent=None, verts=48, bevel=0):
    return obj_from(lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth), name, loc, rot, (1, 1, 1), m, parent, bevel, smooth=True)

def sphere(name, loc, r, m, scale=(1, 1, 1), parent=None, seg=32):
    o = obj_from(lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r), name, loc, (0, 0, 0), scale, m, parent, smooth=True)
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

# ── materiales ──
M = dict(
    blanco=mat("blanco", (0.86, 0.87, 0.88), 0.32, spec=0.6),
    blanco2=mat("blanco2", (0.78, 0.79, 0.81), 0.4),
    gris=mat("gris", (0.55, 0.57, 0.6), 0.45),
    rejilla=mat("rejilla", (0.9, 0.9, 0.92), 0.3),
    aspas=mat("aspas", (0.8, 0.82, 0.86), 0.35),
    tanque=mat("tanque", (0.72, 0.76, 0.8), 0.12, alpha=0.55),
    agua=mat("agua", (0.15, 0.55, 0.85), 0.05, emis=(0.1, 0.6, 1.0), estr=0.0, alpha=0.75),
    cuero=mat("cuero", (0.42, 0.26, 0.14), 0.7),
    boton=mat("boton", (0.7, 0.72, 0.75), 0.35),
    led=mat("led", (0.2, 0.9, 1.0), 0.3, emis=(0.15, 0.85, 1.0), estr=0.0),
    ledpunto=mat("ledpunto", (0.3, 0.3, 0.3), 0.3, emis=(0.3, 0.9, 1.0), estr=0.0),
    piso=mat("piso", (0.30, 0.22, 0.17), 0.55),
    pared=mat("pared", (0.42, 0.44, 0.5), 0.9),
    madera=mat("madera", (0.35, 0.22, 0.13), 0.5),
    sabana=mat("sabana", (0.75, 0.78, 0.85), 0.85),
    cobija=mat("cobija", (0.32, 0.42, 0.62), 0.85),
    almohada=mat("almohada", (0.88, 0.88, 0.9), 0.9),
    piel=mat("piel", (0.72, 0.48, 0.36), 0.55),
    pelo=mat("pelo", (0.06, 0.04, 0.03), 0.6),
    ojo=mat("ojo", (0.02, 0.02, 0.02), 0.2),
    ojoblanco=mat("ojoblanco", (0.95, 0.95, 0.95), 0.3),
    reloj=mat("reloj", (0.03, 0.03, 0.035), 0.3),
    digitos=mat("digitos", (1.0, 0.1, 0.05), 0.3, emis=(1.0, 0.08, 0.03), estr=12.0),
    ventana=mat("ventana", (0.9, 0.85, 0.7), 0.5, emis=(1.0, 0.86, 0.6), estr=5.0),
    sudor=mat("sudor", (0.8, 0.9, 1.0), 0.05, emis=(0.6, 0.8, 1.0), estr=0.6, alpha=0.8),
    pedestal=mat("pedestal", (0.08, 0.22, 0.36), 0.85),
    fondo=mat("fondo", (0.10, 0.36, 0.55), 0.9),
    aro=mat("aro", (0.1, 0.8, 1.0), 0.3, emis=(0.1, 0.75, 1.0), estr=6.0),
)

# ══════════ VENTILADOR (modelo único; el héroe es una instancia grande) ══════════
fan_col = bpy.data.collections.new("FAN")   # fuera de la escena: solo fuente de instancias
def to_fan(o):
    for c in o.users_collection: c.objects.unlink(o)
    fan_col.objects.link(o)
    for ch in o.children: to_fan(ch)

F = empty("fan_root")
W, D = 1.7, 1.25          # ancho, fondo  (alto total ≈ 2.1)
body = cube("cuerpo", (0, 0, 0.79), (W, D, 1.58), M["blanco"], F, bevel=0.12, seg=5)
banda = cube("banda", (0, 0, 1.53), (W - 0.04, D - 0.04, 0.08), M["blanco2"], F, bevel=0.04)
tank = cube("tanque", (0, 0, 1.79), (W - 0.06, D - 0.06, 0.46), M["tanque"], F, bevel=0.1, seg=4)
water = cube("agua", (0, 0.02, 1.70), (W - 0.24, D - 0.24, 0.26), M["agua"], F, bevel=0.05)
lid = cube("tapa", (0, 0, 2.05), (W + 0.02, D + 0.02, 0.09), M["blanco"], F, bevel=0.04)
# panel de control en el frente del tanque
panel = cube("panel", (0.06, -D / 2 + 0.005, 1.8), (1.05, 0.04, 0.36), M["blanco"], F, bevel=0.03)
for i in range(5):
    x = -0.34 + i * 0.17 + 0.06
    cyl(f"btn{i}", (x, -D / 2 - 0.02, 1.72), 0.052, 0.04, M["boton"], rot=(math.pi / 2, 0, 0), parent=F, verts=24)
for i in range(4):
    x = -0.30 + i * 0.2 + 0.06
    cyl(f"led{i}", (x, -D / 2 - 0.016, 1.88), 0.014, 0.02, M["ledpunto"], rot=(math.pi / 2, 0, 0), parent=F, verts=12)
# marco hundido de la rejilla
frame = cube("marco", (0, -D / 2 + 0.01, 0.72), (1.38, 0.06, 1.24), M["gris"], F, bevel=0.12, seg=5)
inner = cube("fondo_rejilla", (0, -D / 2 + 0.06, 0.72), (1.24, 0.04, 1.1), mat("oscuro", (0.18, 0.19, 0.21), 0.6), F, bevel=0.1)
ledring = cube("aro_led", (0, -D / 2 - 0.035, 0.72), (1.30, 0.012, 1.17), M["led"], F, bevel=0.11, seg=5)
# mezcla: el aro es un marco (solo borde) → booleano con un hueco
hole = cube("_hueco", (0, -D / 2 - 0.035, 0.72), (1.22, 0.1, 1.09), None, None, bevel=0.09, seg=5)
bo = ledring.modifiers.new("h", "BOOLEAN"); bo.object = hole; bo.operation = "DIFFERENCE"; hole.hide_render = True; hole.hide_viewport = True
# aspas (giran)
BL = empty("aspas_root", (0, -D / 2 + 0.03, 0.72), F)
cyl("cubo", (0, 0, 0), 0.16, 0.08, M["aspas"], rot=(math.pi / 2, 0, 0), parent=BL)
for i in range(5):
    a = i * 2 * math.pi / 5
    bl = cube(f"aspa{i}", (0, 0, 0), (0.2, 0.015, 0.3), M["aspas"], BL, bevel=0.05, seg=4)
    bl.location = (math.sin(a) * 0.29, 0, math.cos(a) * 0.29)
    bl.rotation_euler = (0, a, 0.0)
    bl.rotation_euler.rotate(Euler((0, 0, 0.0)))
    bl.rotation_euler[2] = 0.0; bl.rotation_euler[0] = 0.0
    bl.rotation_euler = Euler((0, a, 0)); bl.rotation_mode = "XYZ"
    bl.delta_rotation_euler = Euler((0, 0, 0.35))  # inclinación del aspa
# rejilla: anillos + rayos
G = empty("rejilla_root", (0, -D / 2 - 0.03, 0.72), F)
for r in (0.17, 0.3, 0.43):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.012, major_segments=64, minor_segments=8)
    t = bpy.context.active_object; t.name = f"anillo{r}"; t.rotation_euler = (math.pi / 2, 0, 0); t.data.materials.append(M["rejilla"]); t.parent = G
    bpy.ops.object.shade_smooth()
for i in range(36):
    a = i * 2 * math.pi / 36
    L = 0.36
    c = cube(f"rayo{i}", (math.sin(a) * (0.13 + L / 2), 0, math.cos(a) * (0.13 + L / 2)), (0.014, 0.02, L), M["rejilla"], G)
    c.rotation_euler = (0, a, 0)
# cuadro exterior de la rejilla (borde cuadrado redondeado)
gb = cube("rejilla_borde", (0, -D / 2 - 0.03, 0.72), (1.16, 0.03, 1.03), M["rejilla"], F, bevel=0.1, seg=5)
gh = cube("_hueco2", (0, -D / 2 - 0.03, 0.72), (1.1, 0.1, 0.97), None, None, bevel=0.08, seg=5)
b2 = gb.modifiers.new("h", "BOOLEAN"); b2.object = gh; b2.operation = "DIFFERENCE"; gh.hide_render = True; gh.hide_viewport = True
cyl("tapa_cubo", (0, -D / 2 - 0.045, 0.72), 0.13, 0.03, M["rejilla"], rot=(math.pi / 2, 0, 0), parent=F)
cube("barra_cubo", (0, -D / 2 - 0.05, 0.72), (0.34, 0.02, 0.05), M["rejilla"], F, bevel=0.01)
# asa de cuero a la izquierda
bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.035, major_segments=40, minor_segments=8)
h = bpy.context.active_object; h.name = "asa"; h.data.materials.append(M["cuero"]); h.parent = F
h.location = (-W / 2 - 0.02, 0.1, 1.78); h.rotation_euler = (math.pi / 2, 0, math.pi / 2 + 0.3); h.scale = (1, 1.0, 2.2)
bpy.ops.object.shade_smooth()
for o in list(F.children_recursive) + [F]:
    to_fan(o)

def fan_instance(name, loc, s):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = fan_col
    sc.collection.objects.link(e); e.location = loc; e.scale = (s, s, s); return e

# ══════════ HABITACIÓN ══════════
R = empty("cuarto")
cube("piso", (0, 1.5, -0.05), (10, 10, 0.1), M["piso"], R)
cube("pared_fondo", (0, 4.05, 2), (10, 0.1, 4.2), M["pared"], R)
cube("pared_izq", (-3.2, 1.5, 2), (0.1, 10, 4.2), M["pared"], R)
# ventana con luz de luna
cube("ventana", (-1.6, 3.99, 2.1), (1.1, 0.02, 1.2), M["ventana"], R)
for dx in (-0.57, 0.57):
    cube("vmarco", (-1.6 + dx, 3.97, 2.1), (0.06, 0.05, 1.28), M["madera"], R)
for dz in (-0.62, 0.62, 0):
    cube("vmarcoh", (-1.6, 3.97, 2.1 + dz), (1.2, 0.05, 0.06), M["madera"], R)
# cama
cube("cabecero", (0, 3.92, 1.0), (2.2, 0.12, 1.2), M["madera"], R, bevel=0.04)
cube("base_cama", (0, 2.2, 0.22), (2.1, 3.4, 0.36), M["madera"], R, bevel=0.04)
cube("colchon", (0, 2.2, 0.52), (2.0, 3.3, 0.26), M["sabana"], R, bevel=0.08, seg=4)
pill = cube("almohada", (0, 3.45, 0.72), (1.1, 0.5, 0.18), M["almohada"], R, bevel=0.08, seg=5)
# cobija arrugada (subdividida + ruido)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=70, size=1)
cob = bpy.context.active_object; cob.name = "cobija"; cob.scale = (2.2, 2.4, 1); cob.location = (0, 1.55, 0.68)
cob.data.materials.append(M["cobija"]); cob.parent = R
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
tex = bpy.data.textures.new("arrugas", "CLOUDS"); tex.noise_scale = 0.35
dm = cob.modifiers.new("d", "DISPLACE"); dm.texture = tex; dm.strength = 0.08
sol = cob.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.04
bpy.ops.object.shade_smooth()
# bulto del cuerpo: deformamos la cobija con un gancho simple → usamos una forma aparte
lump = sphere("cuerpo_bulto", (0, 1.9, 0.72), 1.0, M["cobija"], scale=(0.42, 1.05, 0.16), parent=R)
# cabeza
HEAD = empty("cabeza_root", (0, 3.12, 0.86), R)
sphere("cabeza", (0, 0, 0), 0.15, M["piel"], scale=(1, 1.12, 1), parent=HEAD)
sphere("pelo", (0, 0.05, -0.015), 0.158, M["pelo"], scale=(1.04, 1.1, 0.92), parent=HEAD)
sphere("nariz", (0, -0.03, 0.15), 0.025, M["piel"], parent=HEAD)
EYES = []
for sx in (-1, 1):
    e = empty(f"ojo_root{sx}", (sx * 0.055, 0.02, 0.128), HEAD)
    wb = sphere(f"ojo_b{sx}", (0, 0, 0), 0.026, M["ojoblanco"], parent=e)
    pu = sphere(f"ojo_p{sx}", (0, -0.004, 0.018), 0.013, M["ojo"], parent=e)
    cejas = cube(f"ceja{sx}", (sx * 0.06, 0.06, 0.13), (0.06, 0.012, 0.012), M["pelo"], HEAD)
    cejas.rotation_euler = (0, 0, sx * 0.35)
    EYES.append((e, wb, pu, cejas, sx))
SWEAT = [sphere(f"sudor{i}", (0, 0, 0), 0.022, M["sudor"], scale=(1, 1.4, 1), parent=HEAD) for i in range(4)]
# mesa de noche, reloj
cube("mesa", (1.55, 3.45, 0.32), (0.75, 0.6, 0.64), M["madera"], R, bevel=0.03)
cube("cajon", (1.55, 3.145, 0.38), (0.6, 0.02, 0.18), mat("cajon", (0.28, 0.17, 0.1), 0.5), R, bevel=0.01)
CLK = empty("reloj_root", (1.3, 3.5, 0.64), R)
cube("reloj", (0, 0, 0.075), (0.3, 0.12, 0.15), M["reloj"], CLK, bevel=0.025)
bpy.ops.object.text_add(location=(0, -0.062, 0.073), rotation=(math.pi / 2, 0, 0))
txt = bpy.context.active_object; txt.name = "digitos"; txt.data.body = "2:17"; txt.data.align_x = "CENTER"; txt.data.align_y = "CENTER"
txt.data.size = 0.1; txt.data.extrude = 0.002; txt.data.materials.append(M["digitos"]); txt.parent = CLK
FAN_ROOM = fan_instance("ventilador_cuarto", (1.72, 3.5, 0.64), 0.1)

# ══════════ SET DEL HÉROE (lejos del cuarto) ══════════
HX = 40.0
cyl("pedestal", (HX, 0, -0.15), 2.3, 0.3, M["pedestal"], verts=96, bevel=0.03)
bpy.ops.mesh.primitive_torus_add(major_radius=2.3, minor_radius=0.025, major_segments=128, minor_segments=8, location=(HX, 0, 0.0)); bpy.context.active_object.data.materials.append(M["aro"])
bpy.ops.mesh.primitive_plane_add(size=40, location=(HX, 8, 6), rotation=(math.pi / 2, 0, 0))
fondo = bpy.context.active_object; fondo.data.materials.append(M["fondo"])
bpy.ops.mesh.primitive_plane_add(size=60, location=(HX, 0, -0.3))
pisoh = bpy.context.active_object; pisoh.data.materials.append(mat("pisoh", (0.05, 0.16, 0.28), 0.3))
FAN_HERO = fan_instance("ventilador_heroe", (HX, 0, 0.0), 1.0)

# ══════════ LUCES ══════════
def area(name, loc, rot, size, energy, col):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = energy; ld.color = col
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def point(name, loc, energy, col, r=0.1):
    ld = bpy.data.lights.new(name, "POINT"); ld.energy = energy; ld.color = col; ld.shadow_soft_size = r
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc; return o

L_HOT = area("calor", (2.5, -0.5, 3.5), (math.radians(50), 0, math.radians(35)), 4, 900, (1.0, 0.35, 0.12))
L_HOT2 = area("calor2", (-2.5, 1.5, 3.0), (math.radians(40), 0, math.radians(-60)), 3, 300, (1.0, 0.18, 0.08))
L_MOON = area("sol", (-1.6, 3.6, 2.1), (math.radians(-90), 0, 0), 1.2, 0, (1.0, 0.82, 0.6))
L_COOL = area("fresco", (1.0, -0.5, 3.5), (math.radians(45), 0, math.radians(20)), 4, 0, (0.35, 0.6, 1.0))
L_FANGLOW = point("brillo_vent", (1.72, 3.2, 0.78), 0, (0.2, 0.85, 1.0), 0.05)
L_CLOCK = point("brillo_reloj", (1.3, 3.3, 0.72), 6, (1.0, 0.1, 0.04), 0.03)
H_KEY = area("h_key", (HX - 3, -4, 5), (math.radians(55), 0, math.radians(-35)), 3, 450, (0.9, 0.95, 1.0))
H_RIM = area("h_rim", (HX + 3.5, 3, 4), (math.radians(-50), 0, math.radians(140)), 3, 700, (0.2, 0.7, 1.0))
H_FILL = area("h_fill", (HX + 4, -3, 2), (math.radians(70), 0, math.radians(50)), 4, 120, (0.6, 0.8, 1.0))
H_GLOW = point("h_glow", (HX, -1.2, 0.72), 0, (0.15, 0.85, 1.0), 0.3)

# ══════════ CÁMARA ══════════
camd = bpy.data.cameras.new("cam"); camd.lens = 50; camd.sensor_width = 36
CAM = bpy.data.objects.new("cam", camd); sc.collection.objects.link(CAM); sc.camera = CAM
camd.clip_start = 0.01; camd.clip_end = 200
camd.dof.use_dof = True

def look(eye, target, lens, focus=None, fstop=4.0, roll=0.0):
    CAM.location = eye
    d = Vector(target) - Vector(eye)
    CAM.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    CAM.rotation_euler.rotate_axis("Z", roll)
    camd.lens = lens
    camd.dof.focus_distance = focus if focus else d.length
    camd.dof.aperture_fstop = fstop

def orbit(center, az, el, dist):
    c = Vector(center)
    return (c.x + dist * math.cos(el) * math.sin(az), c.y - dist * math.cos(el) * math.cos(az), c.z + dist * math.sin(el))

# ══════════ ANIMACIÓN ══════════
def mix3(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))

def update(f):
    t = f / FPS
    # ── calor → fresco en el cuarto ──
    cool = ease((t - (DROP + 0.25)) / 0.9)
    L_HOT.data.energy = lerp(900, 0, cool); L_HOT2.data.energy = lerp(300, 0, cool)
    L_MOON.data.energy = lerp(260, 200, cool); L_MOON.data.color = mix3((1.0, 0.78, 0.5), (0.95, 0.97, 1.0), cool)
    L_COOL.data.energy = lerp(0, 520, cool); L_COOL.data.color = (0.75, 0.88, 1.0)
    WBG.inputs[0].default_value = (*mix3((0.08, 0.025, 0.008), (0.04, 0.07, 0.1), cool), 1)
    M["pared"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.55, 0.4, 0.32), (0.62, 0.7, 0.8), cool), 1)
    # parpadeo del reloj en el gancho
    blink = 1.0 if (t > 1.6 or int(t * 4) % 2 == 0) else 0.25
    M["digitos"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 12.0 * blink if t < S5 else 4.0
    L_CLOCK.data.energy = (6 * blink if t < S3 else 2.5)
    txt.data.body = "2:17" if t < S5 else "2:48"
    # ── ventilador del cuarto: cae al decir «esto» ──
    fall = clamp((t - DROP) / 0.35)
    bounce = math.sin(clamp((t - DROP - 0.35) / 0.3) * math.pi) * 0.03 * (1 if t > DROP + 0.35 else 0)
    z = 0.64 + (1 - fall * fall) * 1.4 + bounce
    FAN_ROOM.location = (1.72, 3.5, z if t >= DROP else 30.0)
    FAN_ROOM.rotation_euler = (0, 0, math.radians(-25))
    on = ease((t - (DROP + 0.35)) / 0.5)
    L_FANGLOW.data.energy = 25 * on
    # aspas
    spin_on = ease((t - (DROP + 0.3)) / 0.8) if t < S4 else 1.0
    BL.rotation_euler = (0, -(t * 2 * math.pi * 2.2) * (spin_on if t < S4 else 1.0), 0)
    # ── LED / agua en el héroe ──
    if t >= S4:
        luz = 0.35 + 0.65 * ease((t - LUZ) / 0.5)
        agua = ease((t - AGUA) / 0.4)
    else:
        luz, agua = on * 0.6, on * 0.3
    M["led"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 9.0 * luz
    M["ledpunto"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0 * max(luz, on)
    M["agua"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.4 + 2.2 * agua * (1 if t < S5 or t > S6 else 0.4)
    H_GLOW.data.energy = 30 * luz
    # ── persona: vueltas con calor, quieta y ojos cerrados al dormir ──
    if t < S5:
        toss = math.sin(t * 2.6) * 0.55 + math.sin(t * 5.3) * 0.12
        if t > S3 + 0.6: toss *= max(0.0, 1 - (t - S3 - 0.6) / 0.8)
        HEAD.rotation_euler = (0, toss, 0)
        lump.rotation_euler = (0, toss * 0.25, 0)
        closed = 0.0
    else:
        HEAD.rotation_euler = (0.5, 0.3, 0); lump.rotation_euler = (0, 0.08, 0)
        closed = 1.0
        lump.scale = (0.42, 1.05, 0.16 * (1 + 0.04 * math.sin(t * 2.2)))   # respiración
    for e, wb, pu, ce, sx in EYES:
        e.scale = (1, 1, 1) if closed < 0.5 else (1.0, 0.15, 0.45)
        pu.hide_render = closed >= 0.5
        wb.data.materials[0] = M["ojoblanco"] if closed < 0.5 else M["piel"]
        # cejas preocupadas con calor, relajadas al dormir
        ce.rotation_euler = (0, 0, sx * (0.35 if closed < 0.5 else -0.05))
    # sudor (desde «sudas»)
    for i, s in enumerate(SWEAT):
        if SUDA - 0.1 < t < S3 + 0.5:
            ph = ((t - SUDA) * 0.7 + i * 0.27) % 1.0
            sx = (-0.09, 0.07, -0.03, 0.1)[i]
            s.location = (sx * 1.2, 0.07 - ph * 0.1, 0.135 - ph * 0.03)
            s.hide_render = False
        else:
            s.hide_render = True
    # ── cámara por tomas (corte seco) ──
    if t < S2:                                   # gancho: reloj en primer plano, empuje rápido + temblor
        k = ease(t / S2)
        sh = 0.004 * math.sin(t * 47) if t < 1.6 else 0
        tgt = (1.3, 3.44, 0.715)
        look((1.3 + sh, lerp(2.55, 2.9, k), 0.74 + sh), tgt, 50, fstop=1.4)
    elif t < S3:                                 # cama desde arriba, la persona da vueltas
        k = (t - S2) / (S3 - S2)
        if t < SUDA:
            look(orbit((0.15, 2.7, 0.75), math.radians(lerp(-18, -12, k)), math.radians(48), lerp(3.6, 3.3, k)), (0.15, 2.75, 0.7), 35, fstop=5.6)
        else:                                    # primer plano de la cara sudando
            k2 = (t - SUDA) / (S3 - SUDA)
            look(orbit((0, 3.1, 0.86), math.radians(lerp(-10, -4, k2)), math.radians(62), lerp(1.15, 0.95, k2)), (0, 3.08, 0.86), 50, fstop=2.8)
    elif t < S4:                                 # mesa de noche: cae el ventilador
        k = (t - S3) / (S4 - S3)
        look(orbit((1.55, 3.47, 0.76), math.radians(lerp(-28, -22, k)), math.radians(16), lerp(1.75, 1.5, k)), (1.55, 3.47, 0.78), 40, fstop=4.0)
    elif t < S5:                                 # héroe: órbita lenta
        k = (t - S4) / (S5 - S4)
        if t < BRUMA:
            look(orbit((HX, 0, 1.2), math.radians(lerp(-30, -18, ease((t - S4) / (BRUMA - S4)))), math.radians(12), 6.2), (HX, 0, 1.15), 45, fstop=4.0)
        elif t < LUZ:
            look(orbit((HX, 0, 1.6), math.radians(lerp(15, 8, (t - BRUMA) / (LUZ - BRUMA))), math.radians(18), 6.2), (HX, 0, 1.2), 45, fstop=4.0)
        else:
            look(orbit((HX, 0, 1.5), math.radians(lerp(-62, -48, (t - LUZ) / (S5 - LUZ))), math.radians(14), lerp(5.6, 5.1, (t - LUZ) / (S5 - LUZ))), (HX - 0.3, 0, 1.35), 45, fstop=4.0)
    elif t < S6:                                 # duerme tranquila, luz azul
        k = (t - S5) / (S6 - S5)
        look((0.75, lerp(1.0, 1.2, k), 2.3), (0.72, 3.3, 0.8), 21, fstop=8)
    else:                                        # CTA: héroe de frente, abajo del centro
        k = (t - S6) / (FIN - S6)
        az = math.radians(lerp(-14, 14, k))
        look(orbit((HX, 0, 1.0), az, math.radians(8), 6.3), (HX, 0, 2.05), 45, fstop=5.6)
    # visibilidad por set (rendimiento)
    hero = S4 <= t < S5 or t >= S6
    for o in (FAN_HERO,):
        o.hide_render = not hero
    FAN_ROOM.hide_render = hero or FAN_ROOM.location.z > 20
    return hero

os.makedirs(OUT, exist_ok=True)
for f in parse_frames(FR):
    sc.frame_set(f)
    hero = update(f)
    bpy.context.view_layer.update()
    p = os.path.join(OUT, f"f{f:05d}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    # posición del ventilador en pantalla (para la bruma 2D)
    base = FAN_HERO if hero else FAN_ROOM
    s = base.scale.x
    pts = {}
    for k, v in {"boca": (0, -0.7, 0.72), "tapa": (0, -0.2, 2.1), "base": (0, 0, 0)}.items():
        w = base.matrix_world @ Vector(v)
        c = world_to_camera_view(sc, CAM, w)
        pts[k] = [c.x, 1 - c.y, c.z]
    json.dump({"f": f, "t": f / FPS, "hero": hero, "fan": pts, "fan_visible": not (FAN_ROOM.location.z > 20 and not hero)},
              open(p[:-4] + ".json", "w"))
    print("CUADRO", f, flush=True)
