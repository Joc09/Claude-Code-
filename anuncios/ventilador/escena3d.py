"""Escena 3D del anuncio del ventilador humidificador (Blender / bpy).
Uso: python escena3d.py <salida_dir> [--escala 1] [--samples 16] [--frames a-b]
Tomas: 0-27 gancho termómetro · 28-95 cama de noche con calor · 96-185 ventilador se enciende (cambia a frío) · 186-299 héroe (CTA)."""
import bpy, math, sys, json, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = A[0]; OPT = {}
for i, x in enumerate(A):
    if x.startswith("--"): OPT[x[2:]] = A[i + 1]
ESC = float(OPT.get("escala", 1)); SMP = int(OPT.get("samples", 16))
FR = OPT.get("frames", "0-329")
if "," in FR: FRAMES = [int(v) for v in FR.split(",")]
else:
    a, b = FR.split("-"); paso = 1
    if ":" in b: b, paso = b.split(":"); paso = int(paso)
    FRAMES = list(range(int(a), int(b) + 1, paso))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = int(1080 * ESC); sc.render.resolution_y = int(1920 * ESC)
sc.render.fps = 30
sc.eevee.taa_render_samples = SMP
try:
    sc.eevee.use_shadows = True
except Exception: pass
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True
bg = W.node_tree.nodes["Background"]

def mat(nombre, color, rough=0.5, emis=None, fuerza=0, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emis:
        p.inputs["Emission Color"].default_value = (*emis, 1)
        p.inputs["Emission Strength"].default_value = fuerza
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
    return m

def caja(nombre, loc, dim, m, bisel=0.0, seg=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = nombre; o.scale = (dim[0] / 2, dim[1] / 2, dim[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bisel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bisel; md.segments = seg
        bpy.ops.object.shade_smooth()
    o.data.materials.append(m); return o

def cil(nombre, loc, r, h, m, rot=(0, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = nombre; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

def esfera(nombre, loc, r, m, esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.name = nombre; o.scale = esc; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

# ── materiales ──
BLANCO = mat("blanco", (0.86, 0.87, 0.88), 0.35)
BLANCO2 = mat("blanco2", (0.75, 0.76, 0.78), 0.4)
GRIS = mat("gris", (0.18, 0.19, 0.21), 0.6)
TANQUE = mat("tanque", (0.62, 0.68, 0.72), 0.15, emis=(0.2, 0.75, 0.95), fuerza=0.0)
CUERO = mat("cuero", (0.45, 0.30, 0.18), 0.7)
LED = mat("led", (0.1, 0.3, 0.4), 0.3, emis=(0.25, 0.85, 1.0), fuerza=0.0)
MADERA = mat("madera", (0.30, 0.17, 0.09), 0.55)
MADERA2 = mat("madera2", (0.20, 0.11, 0.06), 0.6)
PARED = mat("pared", (0.20, 0.22, 0.30), 0.9)
PISO = mat("piso", (0.22, 0.14, 0.09), 0.5)
SABANA = mat("sabana", (0.70, 0.72, 0.78), 0.8)
COBIJA = mat("cobija", (0.12, 0.25, 0.45), 0.85)
ALMOH = mat("almoh", (0.85, 0.85, 0.88), 0.8)
LUNA = mat("luna", (1, 1, 1), 0.5, emis=(0.75, 0.85, 1.0), fuerza=6)
VIDRIO = mat("vidrio", (0.85, 0.9, 1.0), 0.05, alpha=0.25)
MERC = mat("merc", (0.9, 0.05, 0.02), 0.2, emis=(1.0, 0.12, 0.02), fuerza=8)

# ── habitación ──
caja("piso", (0, 0, -0.01), (8, 8, 0.02), PISO)
caja("pared", (0, 1.6, 1.5), (8, 0.05, 3), PARED)
caja("pared2", (-2.2, 0, 1.5), (0.05, 8, 3), PARED)
# ventana con luna
caja("marco", (0.9, 1.57, 1.55), (1.0, 0.04, 1.1), MADERA2, 0.01)
caja("cielo", (0.9, 1.55, 1.55), (0.9, 0.01, 1.0), mat("cielo", (0.02, 0.03, 0.08), 0.9, emis=(0.03, 0.05, 0.15), fuerza=1))
cil("luna", (1.15, 1.53, 1.8), 0.12, 0.01, LUNA, rot=(math.pi / 2, 0, 0))
caja("cruz1", (0.9, 1.545, 1.55), (0.03, 0.02, 1.0), MADERA2)
caja("cruz2", (0.9, 1.545, 1.55), (0.9, 0.02, 0.03), MADERA2)
# cama
caja("base", (-0.4, 0.4, 0.2), (1.6, 2.2, 0.32), MADERA, 0.02)
caja("cabecera", (-0.4, 1.5, 0.65), (1.7, 0.08, 1.0), MADERA, 0.03)
caja("colchon", (-0.4, 0.4, 0.46), (1.5, 2.1, 0.22), SABANA, 0.05)
for i, x in enumerate((-0.75, -0.05)):
    o = caja(f"almohada{i}", (x, 1.2, 0.635), (0.6, 0.36, 0.13), ALMOH, 0.06, 4)
# cobija revuelta (plano subdividido con ruido)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.4, 0.15, 0.6))
cob = bpy.context.object; cob.scale = (1.65, 1.6, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
md = cob.modifiers.new("s", "SUBSURF"); md.levels = 4; md.render_levels = 4; md.subdivision_type = "SIMPLE"
tx = bpy.data.textures.new("t", "CLOUDS"); tx.noise_scale = 0.35
md2 = cob.modifiers.new("d", "DISPLACE"); md2.texture = tx; md2.strength = 0.12
md3 = cob.modifiers.new("so", "SOLIDIFY"); md3.thickness = 0.02
cob.data.materials.append(COBIJA); bpy.ops.object.shade_smooth()
# mesa de noche
MX, MY = 0.75, 1.05
caja("mesa", (MX, MY, 0.28), (0.55, 0.45, 0.56), MADERA, 0.015)
caja("cajon", (MX, MY - 0.228, 0.38), (0.45, 0.01, 0.16), MADERA2, 0.005)
cil("tirador", (MX, MY - 0.24, 0.38), 0.015, 0.02, GRIS, rot=(math.pi / 2, 0, 0))
TOP = 0.56

# ── ventilador (≈17 × 13 × 22 cm, frente hacia -Y) ──
FX, FY = MX + 0.05, MY - 0.02
w, d, h = 0.17, 0.13, 0.22
z0 = TOP
caja("cuerpo", (FX, FY, z0 + 0.075), (w, d, 0.15), BLANCO, 0.012)
caja("tanque", (FX, FY, z0 + 0.175), (w * 0.99, d * 0.99, 0.05), TANQUE, 0.01)
caja("tapa", (FX, FY, z0 + 0.207), (w, d, 0.016), BLANCO, 0.006)
caja("panel", (FX, FY - d / 2 - 0.001, z0 + 0.135), (w * 0.8, 0.006, 0.045), BLANCO2, 0.004)
for i in range(5):
    x = FX + (i - 2) * 0.026
    cil(f"boton{i}", (x, FY - d / 2 - 0.006, z0 + 0.126), 0.0075, 0.006, BLANCO, rot=(math.pi / 2, 0, 0))
    for k in range(3 if i % 2 == 0 else 0):
        esfera(f"led{i}{k}", (x - 0.006 + k * 0.006, FY - d / 2 - 0.0045, z0 + 0.149), 0.0018, LED)
# hueco y rejilla
caja("hueco", (FX, FY - d / 2 + 0.004, z0 + 0.058), (0.135, 0.01, 0.105), GRIS, 0.01)
frente = FY - d / 2 - 0.006
for nombre, loc, dim in (("rs", (0, 0.0505), (0.13, 0.007)), ("ri", (0, -0.0505), (0.13, 0.007)),
                         ("rl", (-0.0615, 0), (0.007, 0.108)), ("rd", (0.0615, 0), (0.007, 0.108))):
    caja(nombre, (FX + loc[0], frente, z0 + 0.058 + loc[1]), (dim[0], 0.008, dim[1]), BLANCO, 0.003)
GC = Vector((FX, frente, z0 + 0.058))
for r in (0.018, 0.033, 0.047):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.0013, location=GC, rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(BLANCO); bpy.ops.object.shade_smooth()
for i in range(28):
    a = i / 28 * 2 * math.pi
    L = 0.037
    o = caja(f"rad{i}", GC + Vector((math.cos(a) * (0.012 + L / 2), 0, math.sin(a) * (0.012 + L / 2))), (L, 0.0022, 0.0022), BLANCO)
    o.rotation_euler = (0, -a, 0)
cil("centro", GC + Vector((0, -0.002, 0)), 0.013, 0.006, BLANCO, rot=(math.pi / 2, 0, 0))
# aspas
bpy.ops.object.empty_add(location=GC + Vector((0, 0.012, 0))); ROTOR = bpy.context.object
for i in range(5):
    a = i / 5 * 2 * math.pi
    o = caja(f"aspa{i}", GC + Vector((0, 0.012, 0)) + Vector((math.cos(a) * 0.028, 0, math.sin(a) * 0.028)), (0.04, 0.002, 0.022), BLANCO2, 0.002)
    o.rotation_euler = (0.35, -a, 0)
    o.parent = ROTOR; o.matrix_parent_inverse = ROTOR.matrix_world.inverted()
# agarradera de cuero (lado izquierdo)
bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.005, location=(FX - w / 2 - 0.004, FY, z0 + 0.16),
                                 rotation=(0, math.pi / 2, 0))
ag = bpy.context.object; ag.scale = (1, 1, 0.55); ag.data.materials.append(CUERO); bpy.ops.object.shade_smooth()

# termómetro (gancho) sobre la mesa
TX, TY = MX - 0.17, MY - 0.08
caja("base_t", (TX, TY, TOP + 0.01), (0.05, 0.035, 0.02), MADERA2, 0.004)
cil("tubo", (TX, TY, TOP + 0.13), 0.011, 0.22, VIDRIO)
esfera("bulbo", (TX, TY, TOP + 0.035), 0.018, MERC)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.006, depth=1, location=(TX, TY, TOP + 0.035))
MERCURIO = bpy.context.object; MERCURIO.data.materials.append(MERC)
for k in range(9):
    caja(f"marca{k}", (TX + 0.013, TY - 0.004, TOP + 0.07 + k * 0.02), (0.008, 0.002, 0.002), BLANCO)
MERCURIO.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.5)))   # crece desde abajo


# ── persona acostada sufriendo de calor ──
PIEL = mat("piel", (0.60, 0.38, 0.26), 0.45)
PELO = mat("pelo", (0.04, 0.03, 0.03), 0.6)
CAMISA = mat("camisa", (0.85, 0.85, 0.87), 0.8)
SHORT = mat("short", (0.15, 0.22, 0.35), 0.8)
OSCURO = mat("oscuro", (0.02, 0.01, 0.01), 0.5)
SUDOR = mat("sudor", (0.75, 0.9, 1.0), 0.02, emis=(0.6, 0.85, 1.0), fuerza=2)
BOCA = mat("boca", (0.2, 0.03, 0.03), 0.5)
MANCHA = mat("manchaM", (0.55, 0.56, 0.62), 0.9)
PX = -0.75
HZ = 0.79
HEAD = Vector((PX, 1.17, HZ))
def hueso(n, p1, p2, r, m):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d.length, location=(p1 + p2) / 2)
    o = bpy.context.object; o.name = n; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    e1 = esfera(n + "_a", p1, r, m); e2 = esfera(n + "_b", p2, r, m)
    return [o, e1, e2]
esfera("cabeza", HEAD, 0.1, PIEL, esc=(0.88, 1.05, 0.92))
esfera("pelo", HEAD + Vector((0, 0.03, -0.02)), 0.102, PELO, esc=(0.92, 1.02, 0.85))
def cara(off, r, m, esc=(1, 1, 1), rot=(0, 0, 0)):
    o = esfera("c", HEAD + Vector(off), r, m, esc); o.rotation_euler = rot; return o
for sx in (-1, 1):
    cara((sx * 0.033, 0.0, 0.084), 0.012, OSCURO, (1.5, 0.45, 0.4), (0, 0, sx * -0.25))       # ojos cerrados apretados
    cara((sx * 0.036, 0.03, 0.08), 0.011, PELO, (1.9, 0.5, 0.5), (0, 0, sx * 0.5))            # cejas de sufrimiento
cara((0, -0.075, 0.06), 0.02, BOCA, (1.2, 0.8, 0.7))                                          # boca abierta jadeando
cara((0, -0.035, 0.095), 0.014, PIEL, (0.9, 1.3, 0.9))                                        # nariz
for sx in (-1, 1): cara((sx * 0.088, 0.0, 0.0), 0.022, PIEL, (0.45, 1, 1))                    # orejas
hueso("cuello", HEAD + Vector((0, -0.08, -0.04)), HEAD + Vector((0, -0.16, -0.08)), 0.045, PIEL)
t = esfera("tronco", (PX, 0.78, 0.69), 0.2, CAMISA, esc=(0.95, 1.6, 0.55))
esfera("mancha", (PX, 0.8, 0.79), 0.12, MANCHA, esc=(0.9, 1.3, 0.05))
esfera("cadera", (PX, 0.45, 0.68), 0.17, SHORT, esc=(1.0, 0.85, 0.55))
for sx in (-1, 1):
    hueso("pierna%d" % sx, (PX + sx * 0.08, 0.4, 0.67), (PX + sx * 0.1, -0.05, 0.66), 0.065, PIEL)
    hueso("pantorrilla%d" % sx, (PX + sx * 0.1, -0.05, 0.66), (PX + sx * 0.11, -0.42, 0.64), 0.05, PIEL)
    esfera("pie%d" % sx, (PX + sx * 0.11, -0.47, 0.7), 0.05, PIEL, esc=(0.75, 0.6, 1.4))
SHL = Vector((PX - 0.2, 0.98, 0.7)); SHR = Vector((PX + 0.2, 0.98, 0.7))
hueso("brazoI", SHL, SHL + Vector((-0.06, -0.28, -0.03)), 0.045, PIEL)
hueso("antebrazoI", SHL + Vector((-0.06, -0.28, -0.03)), SHL + Vector((-0.05, -0.55, -0.04)), 0.04, PIEL)
# brazo derecho sobre la frente (se mueve: se seca el sudor)
bpy.ops.object.empty_add(location=SHR); HOMBRO = bpy.context.object
codo = HEAD + Vector((0.2, 0.05, 0.12))
brazo = hueso("brazoD", SHR, codo, 0.045, PIEL) + hueso("antebrazoD", codo, HEAD + Vector((-0.04, 0.045, 0.12)), 0.04, PIEL)
brazo.append(esfera("mano", HEAD + Vector((-0.07, 0.045, 0.115)), 0.045, PIEL, esc=(1.3, 1.0, 0.6)))
for o in brazo:
    o.parent = HOMBRO; o.matrix_parent_inverse = HOMBRO.matrix_world.inverted()
GOTAS = []
for i, off in enumerate([(0.05, -0.02, 0.08), (-0.06, -0.01, 0.075), (0.085, -0.04, 0.03), (-0.08, -0.05, 0.03),
                         (0.03, -0.1, 0.02), (-0.04, -0.09, 0.03), (0.07, 0.01, 0.05)]):
    g = esfera(f"gota{i}", HEAD + Vector(off), 0.008, SUDOR, esc=(0.8, 1.3, 0.8)); GOTAS.append((g, Vector(g.location), i))

# ── abanico viejo de pie que bota fogaje ──
BEIGE = mat("beige", (0.62, 0.56, 0.45), 0.5)
METAL = mat("metal", (0.5, 0.5, 0.52), 0.3, metal=0.8)
ROJO = mat("rojo", (0.9, 0.25, 0.05), 0.4, emis=(1.0, 0.3, 0.05), fuerza=0)
OX, OY = 0.5, 0.0
cil("ab_base", (OX, OY, 0.02), 0.18, 0.04, BEIGE)
cil("ab_poste", (OX, OY, 0.5), 0.018, 0.95, METAL)
bpy.ops.object.empty_add(location=(OX, OY, 1.0)); CABEZAV = bpy.context.object
partes = []
partes.append(cil("ab_motor", (OX, OY - 0.08, 1.0), 0.07, 0.14, BEIGE, rot=(math.pi / 2, 0, 0)))
OC = Vector((OX, OY + 0.03, 1.0))
for r in (0.08, 0.15, 0.2):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.004, location=OC, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.data.materials.append(METAL); partes.append(o)
for i in range(20):
    a = i / 20 * 2 * math.pi
    o = caja(f"ab_rad{i}", OC + Vector((math.cos(a) * 0.11, 0, math.sin(a) * 0.11)), (0.2, 0.004, 0.004), METAL)
    o.rotation_euler = (0, -a, 0); partes.append(o)
partes.append(cil("ab_tapa", OC + Vector((0, 0.005, 0)), 0.035, 0.02, ROJO, rot=(math.pi / 2, 0, 0)))
bpy.ops.object.empty_add(location=OC - Vector((0, 0.03, 0))); ROTORV = bpy.context.object; partes.append(ROTORV)
for i in range(3):
    a = i / 3 * 2 * math.pi
    o = esfera(f"ab_aspa{i}", OC - Vector((0, 0.03, 0)) + Vector((math.cos(a) * 0.09, 0, math.sin(a) * 0.09)), 0.075, ROJO, esc=(1, 0.08, 0.55))
    o.rotation_euler = (0.3, -a, 0); o.parent = ROTORV; o.matrix_parent_inverse = ROTORV.matrix_world.inverted()
for o in partes:
    o.parent = CABEZAV; o.matrix_parent_inverse = CABEZAV.matrix_world.inverted()
# la cabeza apunta a la cara de la persona
dirv = (HEAD - Vector((OX, OY, 1.0))); CABEZAV.rotation_euler = dirv.to_track_quat("Y", "Z").to_euler()
OVIEJO = OC

# cobija pateada a los pies
bpy.data.objects.remove(cob)
caja("cobija_doblada", (-0.4, -0.5, 0.62), (1.45, 0.4, 0.09), COBIJA, 0.03, 3)

# ── luces ──
bpy.ops.object.light_add(type="AREA", location=(0.9, 1.3, 1.6)); LV = bpy.context.object; LV.data.size = 1.0
LV.rotation_euler = (math.radians(-60), 0, math.radians(180))
bpy.ops.object.light_add(type="AREA", location=(1.2, -1.8, 2.2)); LR = bpy.context.object; LR.data.size = 2.0
LR.rotation_euler = (math.radians(45), 0, math.radians(35))
bpy.ops.object.light_add(type="POINT", location=(FX, FY - 0.35, z0 + 0.15)); LF = bpy.context.object; LF.data.shadow_soft_size = 0.2
bpy.ops.object.light_add(type="POINT", location=(TX, TY - 0.12, TOP + 0.12)); LT = bpy.context.object; LT.data.shadow_soft_size = 0.05
bpy.ops.object.light_add(type="POINT", location=(PX + 0.1, 0.5, 1.2)); LP = bpy.context.object; LP.data.shadow_soft_size = 0.3

def mezcla(c1, c2, t): return tuple(c1[i] + (c2[i] - c1[i]) * t for i in range(3))
def suave(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
CAL = (1.0, 0.45, 0.18); FRI = (0.45, 0.7, 1.0)

# ── cámara ──
bpy.ops.object.camera_add(); CAM = bpy.context.object; sc.camera = CAM
CAM.data.sensor_fit = "VERTICAL"; CAM.data.sensor_height = 36
CAM.data.clip_start = 0.01
CAM.data.dof.use_dof = True

def mirar(pos, obj):
    CAM.location = Vector(pos)
    CAM.rotation_euler = (Vector(obj) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()

def lerpv(a, b, t): return Vector(a).lerp(Vector(b), t)

T_ON = 126       # se enciende el ventilador
def update(f):
    sube = suave(f / 20)
    MERCURIO.scale = (1, 1, 0.03 + 0.19 * sube * (0.45 + 0.55 * (1 - suave((f - T_ON - 4) / 40))))
    calor = 1 - suave((f - T_ON - 4) / 26)
    enc = suave((f - T_ON) / 10)
    ang = 0
    if f > T_ON:
        t = (f - T_ON) / 30
        ang = (0.5 * t * t * 30 if t < 1 else 15 + (t - 1) * 30) * 1.6
    ROTOR.rotation_euler = (0, ang, 0)
    # abanico viejo: gira mientras hay calor y se detiene al llegar el fresco
    ROTORV.rotation_euler = (0, f * 0.9 * (1 - suave((f - T_ON) / 20)) + (0 if f < T_ON else 0), 0)
    ROJO.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.5 * calor
    TANQUE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.2 * enc
    LED.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25 * enc
    MERC.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2 + 6 * sube * calor
    # mano en la frente se mueve (se seca el sudor) y descansa cuando llega el fresco
    HOMBRO.rotation_euler = (0.06 * math.sin(f * 0.25) * calor, 0, 0.05 * math.sin(f * 0.18) * calor)
    for g, base, i in GOTAS:
        if calor > 0.05:
            ciclo = ((f * 0.02 + i * 0.17) % 1.0)
            g.location = base + Vector((0, -0.01, -0.06 * ciclo)); g.scale = (0.8, 0.8, 1.3) if ciclo < 0.9 else (0, 0, 0)
        else:
            g.scale = (0, 0, 0)
    LV.data.color = mezcla((1.0, 0.6, 0.35), (0.5, 0.65, 1.0), 1 - calor); LV.data.energy = 35
    LR.data.color = mezcla(CAL, FRI, 1 - calor); LR.data.energy = 70
    LF.data.color = (0.4, 0.85, 1.0); LF.data.energy = 6 * enc
    LT.data.color = (1, 0.2, 0.05); LT.data.energy = 2 * sube * calor
    LP.data.color = mezcla((1.0, 0.5, 0.2), (0.5, 0.75, 1.0), 1 - calor); LP.data.energy = 25
    bg.inputs[0].default_value = (*mezcla((0.05, 0.015, 0.005), (0.005, 0.012, 0.03), 1 - calor), 1)
    tc = Vector((TX, TY, TOP + 0.12)); fc = Vector((FX, FY, z0 + 0.1))
    CAM.data.shift_y = 0
    if f < 28:
        t = f / 27; sh = 0.003 * math.sin(f * 2.7)
        mirar(lerpv((TX + 0.04, TY - 0.42, TOP + 0.14), (TX + 0.03, TY - 0.33, TOP + 0.13), t) + Vector((sh, 0, sh * 0.6)), tc)
        CAM.data.lens = 50; CAM.data.dof.focus_distance = 0.37; CAM.data.dof.aperture_fstop = 2.8
    elif f < 81:        # persona sudando + abanico viejo
        t = (f - 28) / 53
        mirar(lerpv((0.0, -1.8, 1.75), (-0.03, -1.6, 1.68), t), (-0.2, 0.45, 0.8))
        CAM.data.lens = 24; CAM.data.dof.focus_distance = 2.5; CAM.data.dof.aperture_fstop = 11
    elif f < T_ON:      # primer plano de la cara sudando con el fogaje encima
        t = (f - 81) / (T_ON - 81)
        mirar(lerpv((PX + 0.3, HEAD.y - 0.85, HZ + 0.6), (PX + 0.26, HEAD.y - 0.74, HZ + 0.53), t), HEAD + Vector((0, -0.1, 0.0)))
        CAM.data.lens = 40; CAM.data.dof.focus_distance = 0.95; CAM.data.dof.aperture_fstop = 4
    elif f < 216:       # el ventilador se enciende, la persona descansa detrás
        t = (f - T_ON) / (216 - T_ON)
        mirar(lerpv((FX + 0.18, FY - 0.68, z0 + 0.2), (FX + 0.15, FY - 0.6, z0 + 0.18), t), fc + Vector((-0.02, 0, 0)))
        CAM.data.lens = 45; CAM.data.shift_y = 0.07; CAM.data.dof.focus_distance = 0.64; CAM.data.dof.aperture_fstop = 2.8
    else:               # héroe arriba, espacio abajo para el llamado
        t = (f - 216) / 113; a = math.radians(-22 + 26 * t); r = 0.8
        mirar((FX + math.sin(a) * r, FY - math.cos(a) * r, z0 + 0.12), fc + Vector((0, 0, 0)))
        CAM.data.lens = 50; CAM.data.shift_y = -0.1
        CAM.data.dof.focus_distance = r; CAM.data.dof.aperture_fstop = 2.8

def proy(p):
    v = world_to_camera_view(sc, CAM, Vector(p)); return [v.x, 1 - v.y, v.z]

os.makedirs(OUT, exist_ok=True)
meta = {}
mp = os.path.join(OUT, "meta.json")
if os.path.exists(mp): meta = json.load(open(mp))
for f in FRAMES:
    sc.frame_set(f); update(f)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f"f{f:04d}.png")
    meta[str(f)] = {"fan": proy(GC + Vector((0, -0.01, 0))), "viejo": proy(OVIEJO), "cara": proy(HEAD + Vector((0, -0.05, 0.05)))}
    bpy.ops.render.render(write_still=True)
    print("CUADRO", f, flush=True)
json.dump(meta, open(mp, "w"))
