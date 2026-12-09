"""Anuncio 3D · mini enfriador · «no poder dormir». Blender (bpy) — update(f) es función pura del cuadro.
Uso: blender -b --factory-startup -P escena.py -- <salida_dir> --frames a-b[:paso] [--escala 1] [--samples 16]
"""
import bpy, bmesh, math, json, os, sys, random
from mathutils import Vector, Euler

AQUI = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(AQUI, "anclas.json")))
FPS = 30
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = args[0] if args else "/tmp/capas"
def opt(n, d):
    return args[args.index(n) + 1] if n in args else d
ESC = float(opt("--escala", "1")); SAMPLES = int(opt("--samples", "16"))
TOTAL = int(round(A["dur"] * FPS))
def parse_frames(s):
    out = []
    for parte in s.split(","):
        paso = 1
        if ":" in parte: parte, paso = parte.split(":"); paso = int(paso)
        if "-" in parte:
            a, b = map(int, parte.split("-")); out += list(range(a, b + 1, paso))
        else: out.append(int(parte))
    return out
FRAMES = parse_frames(opt("--frames", f"0-{TOTAL-1}"))

def t(n): return A[n]
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = cl(x); return x * x * (3 - 2 * x)
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k
def vlerp(a, b, k): return Vector(a).lerp(Vector(b), k)
def mix3(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))
def ramp(s, a, b): return ease((s - a) / max(1e-6, b - a))
def bounce(x):
    """caída con un rebote suave (0→1)."""
    x = cl(x)
    if x < 0.6: return (x / 0.6) ** 2
    y = (x - 0.6) / 0.4
    return 1 - 0.12 * math.sin(math.pi * y) * (1 - y)

# ───────────────────────────────── escena base
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = int(1080 * ESC); sc.render.resolution_y = int(1920 * ESC); sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'
try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.6
except Exception: pass
ee = sc.eevee
for k, v in (("taa_render_samples", SAMPLES), ("use_shadows", True), ("use_raytracing", False), ("shadow_ray_count", 1), ("shadow_step_count", 4)):
    try: setattr(ee, k, v)
    except Exception: pass
try: sc.render.film_transparent = False
except Exception: pass
W = bpy.data.worlds.new("mundo"); sc.world = W; W.use_nodes = True
BG = W.node_tree.nodes["Background"]

COL = bpy.data.collections.new("todo"); sc.collection.children.link(COL)

def mat(nombre, color, rough=0.5, emis=None, emis_f=0.0, alpha=1.0, metal=0.0, trans=0.0, ior=1.45):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = emis_f
    if trans: b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

def link(o):
    COL.objects.link(o); return o

def caja(nombre, tam, pos, m, bevel=0.0, seg=2, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nombre, me)); o.scale = tam; o.location = pos; o.rotation_euler = rot
    o.data.materials.append(m)
    if bevel:
        bpy.context.view_layer.objects.active = o
        md = o.modifiers.new("bev", 'BEVEL'); md.width = bevel; md.segments = seg; md.affect = 'EDGES'
        md.use_clamp_overlap = True
        # el bisel debe medirse en metros, no en unidades escaladas: aplico escala primero
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.select_set(False)
    return o

def cil(nombre, r, h, pos, m, n=24, rot=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=h)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nombre, me)); o.location = pos; o.rotation_euler = rot
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def esfera(nombre, r, pos, m, sub=2, esc=(1, 1, 1), smooth=False):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nombre, me)); o.location = pos; o.scale = esc
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def toro(nombre, R, r, pos, m, rot=(0, 0, 0), n=48):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    verts = []
    k = 8
    for i in range(n):
        a = 2 * math.pi * i / n
        fila = []
        for j in range(k):
            b = 2 * math.pi * j / k
            fila.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        verts.append(fila)
    for i in range(n):
        for j in range(k):
            bm.faces.new((verts[i][j], verts[(i + 1) % n][j], verts[(i + 1) % n][(j + 1) % k], verts[i][(j + 1) % k]))
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nombre, me)); o.location = pos; o.rotation_euler = rot
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def texto(nombre, s, pos, m, size=0.1, rot=(math.pi / 2, 0, 0), ext=0.002):
    cu = bpy.data.curves.new(nombre, 'FONT'); cu.body = s; cu.size = size; cu.extrude = ext
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = link(bpy.data.objects.new(nombre, cu)); o.location = pos; o.rotation_euler = rot
    o.data.materials.append(m)
    return o

def vacio(nombre, pos=(0, 0, 0), rot=(0, 0, 0)):
    o = link(bpy.data.objects.new(nombre, None)); o.location = pos; o.rotation_euler = rot; return o

# ───────────────────────────────── materiales
M_PIEL = mat("piel", (0.78, 0.55, 0.4), 0.55)
M_PELO = mat("pelo", (0.08, 0.05, 0.04), 0.6)
M_RELOJ = mat("reloj", (0.05, 0.05, 0.06), 0.35)
M_DIG = mat("digitos", (1, 0.05, 0.02), 0.4, emis=(1, 0.03, 0.01), emis_f=1.1)
M_GOTA = mat("gota", (0.7, 0.85, 1.0), 0.05, emis=(0.6, 0.85, 1), emis_f=1.5, alpha=0.85)
M_BLANCO = mat("plastico", (0.93, 0.94, 0.95), 0.32)
M_GRIS = mat("panel", (0.83, 0.85, 0.87), 0.3)
M_TANQUE = mat("tanque", (0.86, 0.9, 0.94), 0.15, alpha=0.94)
M_AGUA = mat("agua", (0.35, 0.7, 0.95), 0.05, emis=(0.3, 0.65, 1), emis_f=0.4, alpha=0.6)
M_HIELO = mat("hielo", (0.85, 0.95, 1.0), 0.05, emis=(0.7, 0.9, 1), emis_f=0.6, alpha=0.7)
M_REJILLA = mat("rejilla", (0.96, 0.97, 0.98), 0.3)
M_ASPA = mat("aspa", (0.82, 0.86, 0.9), 0.35)
M_FONDO = mat("fondo", (0.12, 0.13, 0.15), 0.8)
M_CUERO = mat("cuero", (0.62, 0.45, 0.3), 0.6)
M_LED = mat("led", (0.3, 0.8, 1), 0.3, emis=(0.3, 0.8, 1), emis_f=0.0)
M_BOTON = mat("boton", (0.9, 0.91, 0.93), 0.25)
M_BOTON_ON = mat("boton_on", (0.9, 0.91, 0.93), 0.25, emis=(0.25, 0.75, 1), emis_f=0)
M_BRISA = mat("brisa", (0.95, 0.97, 1), 0.6, emis=(0.8, 0.88, 1), emis_f=0.5, alpha=0.22)
M_PEDESTAL = mat("pedestal", (0.9, 0.92, 0.95), 0.25)
M_REGALO = mat("regalo", (0.85, 0.08, 0.15), 0.4)
M_MOÑO = mat("moño", (1, 0.78, 0.1), 0.3, metal=0.3)
M_SIGNO = mat("signo", (1, 0.9, 0.3), 0.4, emis=(1, 0.8, 0.2), emis_f=6)
M_LAMPARA = mat("lampara", (1, 0.85, 0.6), 0.5, emis=(1, 0.6, 0.3), emis_f=0.0)

# ───────────────────────────────── cuarto (apartamento: ladrillo, baldosa, cama de hierro, ventana con reja)
def mat_ladrillo():
    m = bpy.data.materials.new("ladrillo"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    br = nt.nodes.new("ShaderNodeTexBrick"); tc = nt.nodes.new("ShaderNodeTexCoord")
    br.inputs["Color1"].default_value = (0.42, 0.13, 0.07, 1); br.inputs["Color2"].default_value = (0.55, 0.2, 0.1, 1)
    br.inputs["Mortar"].default_value = (0.62, 0.58, 0.52, 1); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Brick Width"].default_value = 0.24; br.inputs["Row Height"].default_value = 0.08
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); cb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sp.inputs[0]); nt.links.new(sp.outputs["X"], cb.inputs["X"]); nt.links.new(sp.outputs["Z"], cb.inputs["Y"])
    nt.links.new(cb.outputs[0], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m
def mat_baldosa():
    m = bpy.data.materials.new("baldosa"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.3
    ck = nt.nodes.new("ShaderNodeTexChecker"); tc = nt.nodes.new("ShaderNodeTexCoord")
    ck.inputs["Color1"].default_value = (0.85, 0.83, 0.78, 1); ck.inputs["Color2"].default_value = (0.08, 0.08, 0.09, 1)
    ck.inputs["Scale"].default_value = 15.0
    nt.links.new(tc.outputs["Generated"], ck.inputs["Vector"]); nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
    return m
M_LADRILLO = mat_ladrillo(); M_PISO = mat_baldosa()
M_PARED = mat("pared", (0.2, 0.55, 0.5), 0.9)               # pared lateral pintada (turquesa)
M_MADERA = mat("blanco_pint", (0.88, 0.86, 0.8), 0.45)        # muebles y marcos pintados de blanco
M_HIERRO = mat("hierro", (0.03, 0.03, 0.035), 0.35, metal=0.6)
M_VENTANA = mat("ventana", (0.03, 0.05, 0.15), 0.3, emis=(0.05, 0.1, 0.3), emis_f=0.8)
M_EDIF = mat("edificios", (0.02, 0.02, 0.04), 0.8)
M_VENT_LUZ = mat("vent_luz", (1, 0.8, 0.4), 0.5, emis=(1, 0.75, 0.35), emis_f=3)
M_CORTINA = mat("cortina", (0.85, 0.65, 0.15), 0.9)
M_FOCO = mat("bombillo", (1, 0.85, 0.5), 0.4, emis=(1, 0.7, 0.3), emis_f=5)
M_MATERA = mat("matera", (0.55, 0.25, 0.12), 0.7)
M_HOJA = mat("hoja", (0.1, 0.35, 0.12), 0.6)
M_LUNA = mat("luna", (1, 0.95, 0.8), 0.5, emis=(1, 0.95, 0.8), emis_f=6)
M_COLCHON = mat("colchon", (0.9, 0.9, 0.88), 0.8)
M_SABANA = mat("sabana", (0.75, 0.42, 0.32), 0.85)
M_ALMOHADA = mat("almohada", (0.92, 0.9, 0.86), 0.85)

caja("piso", (6, 6, 0.1), (0, 0, -0.05), M_PISO)
caja("pared_fondo", (6, 0.1, 3.2), (0, 1.2, 1.6), M_LADRILLO, bevel=0.001, seg=1)
caja("pared_izq", (0.1, 6, 3.2), (-1.75, 0, 1.6), M_PARED)
caja("zocalo", (6, 0.03, 0.1), (0, 1.14, 0.05), M_MADERA)
# ventana grande con ciudad de noche y reja de hierro
caja("marco_ventana", (0.95, 0.06, 1.05), (1.05, 1.16, 1.7), M_MADERA)
caja("vidrio", (0.85, 0.02, 0.95), (1.05, 1.13, 1.7), M_VENTANA)
esfera("luna", 0.07, (1.3, 1.115, 2.02), M_LUNA, sub=2, esc=(1, 0.2, 1))
rnd_c = random.Random(11)
x = 0.66
while x < 1.44:
    bw = rnd_c.uniform(0.08, 0.16); bh = rnd_c.uniform(0.2, 0.62)
    caja(f"edif{x:.2f}", (bw, 0.006, bh), (x + bw / 2, 1.118, 1.225 + bh / 2), M_EDIF)
    for fy in range(int(bh / 0.06)):
        for fx in range(int(bw / 0.04)):
            if rnd_c.random() < 0.4:
                caja(f"vl{x:.2f}_{fx}_{fy}", (0.014, 0.004, 0.02), (x + 0.02 + fx * 0.04, 1.113, 1.26 + fy * 0.06), M_VENT_LUZ)
    x += bw + 0.005
for i in range(7):
    cil(f"reja_v{i}", 0.006, 0.95, (0.69 + i * 0.12, 1.1, 1.7), M_HIERRO, n=8)
for zz in (1.35, 1.7, 2.05):
    caja(f"reja_h{zz}", (0.85, 0.012, 0.012), (1.05, 1.1, zz), M_HIERRO)
for i in range(6):
    toro(f"reja_rizo{i}", 0.035, 0.005, (0.75 + i * 0.12, 1.1, 1.525), M_HIERRO, rot=(math.pi / 2, 0, 0), n=16)
caja("cortina_a", (0.2, 0.05, 1.3), (0.5, 1.08, 1.7), M_CORTINA, bevel=0.03)
caja("cortina_b", (0.2, 0.05, 1.3), (1.6, 1.08, 1.7), M_CORTINA, bevel=0.03)
# guirnalda de bombillitos sobre el ladrillo
for i in range(16):
    xx = -1.55 + i * 0.105
    zz = 1.95 - 0.12 * math.sin(math.pi * (i / 15))
    esfera(f"bombillito{i}", 0.017, (xx, 1.13, zz), M_FOCO, sub=1)
    if i < 15:
        xn = xx + 0.105; zn = 1.95 - 0.12 * math.sin(math.pi * ((i + 1) / 15))
        o = cil(f"cable{i}", 0.002, math.hypot(0.105, zn - zz), ((xx + xn) / 2, 1.135, (zz + zn) / 2 + 0.02), M_HIERRO, n=4,
                rot=(0, math.atan2(0.105, zn - zz), 0))
# matera con palma en la esquina
cil("matera", 0.13, 0.3, (1.55, 0.85, 0.15), M_MATERA, n=16)
for i in range(9):
    a = i * 2 * math.pi / 9
    caja(f"hoja{i}", (0.06, 0.4, 0.008), (1.55 + 0.17 * math.cos(a), 0.85 + 0.17 * math.sin(a), 0.62), M_HOJA,
         rot=(0.9 * math.sin(a) * -1 + 0.0, 0.9 * math.cos(a) * 0, a - math.pi / 2))
for i in range(5):
    caja(f"tallo{i}", (0.015, 0.015, 0.35), (1.55 + 0.03 * math.cos(i), 0.85 + 0.03 * math.sin(i), 0.45), M_HOJA, rot=(0.25 * math.sin(i * 2), 0.25 * math.cos(i * 2), 0))

# cama de hierro
caja("cama_base", (1.5, 2.1, 0.3), (0, 0.05, 0.2), M_MADERA, bevel=0.03)
for xx in (-0.76, 0.76):
    cil(f"cab_poste{xx}", 0.025, 1.25, (xx, 1.1, 0.62), M_HIERRO, n=12)
    esfera(f"cab_bola{xx}", 0.04, (xx, 1.1, 1.27), M_HIERRO, sub=2, smooth=True)
for zz in (0.62, 1.12):
    cil(f"cab_trav{zz}", 0.018, 1.52, (0, 1.1, zz), M_HIERRO, n=10, rot=(0, math.pi / 2, 0))
for i in range(9):
    cil(f"cab_barra{i}", 0.009, 0.5, (-0.6 + i * 0.15, 1.1, 0.87), M_HIERRO, n=8)
toro("cab_arco", 0.25, 0.012, (0, 1.1, 1.12), M_HIERRO, rot=(math.pi / 2, 0, 0), n=32)
caja("colchon", (1.4, 2.0, 0.22), (0, 0.05, 0.46), M_COLCHON, bevel=0.06, seg=3)
almohada = caja("almohada", (0.6, 0.35, 0.14), (0.0, 0.82, 0.64), M_ALMOHADA, bevel=0.06, seg=3)

# ───────────────────────────────── la mujer
M_PIEL = mat("piel_m", (0.8, 0.55, 0.42), 0.55)
M_PELO = mat("pelo_m", (0.06, 0.035, 0.025), 0.55)
M_OJO = mat("ojo", (0.03, 0.03, 0.03), 0.4)
M_BLANCO_OJO = mat("blanco_ojo", (0.95, 0.95, 0.93), 0.3)
M_BOCA = mat("boca", (0.35, 0.05, 0.06), 0.5)
M_LABIO = mat("labio", (0.75, 0.25, 0.28), 0.45)
M_RUBOR = mat("rubor", (0.95, 0.2, 0.15), 0.6, alpha=0.0)
M_OJERA = mat("ojera", (0.3, 0.15, 0.22), 0.7, alpha=0.65)
M_PIJAMA = mat("pijama", (0.85, 0.45, 0.6), 0.7)
M_VAPOR = mat("vapor", (1, 1, 1), 0.5, emis=(1, 0.9, 0.85), emis_f=0.6, alpha=0.5)

def cara(nombre, padre):
    """cabeza con rostro hacia −y, coronilla +z. Devuelve sus piezas animables."""
    d = {}
    def hijo(o): o.parent = padre; return o
    d["cabeza"] = hijo(esfera(nombre + "cabeza", 0.1, (0, 0, 0), M_PIEL, sub=3, esc=(0.95, 1.0, 1.18)))
    d["pelo"] = hijo(esfera(nombre + "pelo", 0.106, (0, 0.018, 0.03), M_PELO, sub=3, esc=(1.0, 1.02, 1.15)))
    # flequillo de lado
    d["largo"] = hijo(caja(nombre + "largo", (0.21, 0.07, 0.3), (0, 0.06, -0.12), M_PELO, bevel=0.03, seg=2))
    d["mech_i"] = hijo(caja(nombre + "mech_i", (0.04, 0.06, 0.22), (-0.088, -0.01, -0.07), M_PELO, bevel=0.015, seg=2))
    d["mech_d"] = hijo(caja(nombre + "mech_d", (0.04, 0.06, 0.22), (0.088, -0.01, -0.07), M_PELO, bevel=0.015, seg=2))
    d["greñas"] = []
    rnd = random.Random(5)
    for k in range(6):
        a = -1.1 + k * 0.44 + rnd.uniform(-0.15, 0.15)
        g = hijo(cil(nombre + f"greña{k}", 0.007, 0.07, (0.085 * math.sin(a), 0.03 + rnd.uniform(-0.03, 0.03), 0.1 + 0.025 * math.cos(a)), M_PELO, n=5,
                      rot=(rnd.uniform(-0.5, 0.6), a * 1.1 + rnd.uniform(-0.3, 0.3), rnd.uniform(-0.5, 0.5))))
        d["greñas"].append((g, a))
    d["oreja_i"] = hijo(esfera(nombre + "oreja_i", 0.022, (-0.094, 0.0, 0.0), M_PIEL, sub=1, esc=(0.5, 1, 1.3)))
    d["oreja_d"] = hijo(esfera(nombre + "oreja_d", 0.022, (0.094, 0.0, 0.0), M_PIEL, sub=1, esc=(0.5, 1, 1.3)))
    d["nariz"] = hijo(esfera(nombre + "nariz", 0.016, (0, -0.1, -0.01), M_PIEL, sub=1, esc=(0.9, 1, 1.2)))
    for lado, x in (("i", -0.036), ("d", 0.036)):
        d["ojob_" + lado] = hijo(esfera(nombre + "ojob" + lado, 0.021, (x, -0.083, 0.025), M_BLANCO_OJO, sub=2, esc=(1.1, 0.5, 0.75)))
        d["pupila_" + lado] = hijo(esfera(nombre + "pup" + lado, 0.011, (x, -0.094, 0.024), M_OJO, sub=2, esc=(1, 0.5, 1)))
        d["parpado_" + lado] = hijo(caja(nombre + "parp" + lado, (0.048, 0.012, 0.006), (x, -0.094, 0.025), M_OJO))
        d["ceja_" + lado] = hijo(caja(nombre + "ceja" + lado, (0.042, 0.01, 0.009), (x, -0.092, 0.058), M_PELO, bevel=0.003))
        d["rubor_" + lado] = hijo(esfera(nombre + "rub" + lado, 0.022, (x * 1.55, -0.078, -0.022), M_RUBOR, sub=2, esc=(1.2, 0.4, 0.8)))
        d["ojera_" + lado] = hijo(esfera(nombre + "ojera" + lado, 0.018, (x, -0.085, 0.004), M_OJERA, sub=2, esc=(1.2, 0.4, 0.45)))
    d["boca"] = hijo(esfera(nombre + "boca", 0.022, (0, -0.093, -0.052), M_BOCA, sub=2, esc=(1.2, 0.35, 1.0)))
    d["labio"] = hijo(caja(nombre + "labio", (0.045, 0.01, 0.007), (0, -0.095, -0.05), M_LABIO, bevel=0.003))
    d["sonrisa"] = hijo(vacio(nombre + "sonrisa", (0, -0.092, -0.042)))
    for k in range(9):
        a = math.pi * (1.15 + 0.7 * k / 8)
        hijo(esfera(nombre + f"son{k}", 0.0055, (0.026 * math.cos(a), 0, 0.016 * math.sin(a)), M_LABIO, sub=1)).parent = d["sonrisa"]
    return d

def gesto(d, enojo=0.0, dormida=0.0, sonrisa=0.0, ojeras=0.0, grito=0.0, despeinada=0.0):
    """expresión: enojo 0–1 (cejas en V), dormida (ojos cerrados), sonrisa, ojeras, grito (boca abierta)."""
    for lado, sg in (("i", 1), ("d", -1)):
        d["ceja_" + lado].rotation_euler = (0, sg * 0.45 * enojo - sg * 0.12 * ojeras, 0)
        d["ceja_" + lado].location.z = 0.058 - 0.008 * enojo
        cerr = max(dormida, 0.55 * ojeras, 0.35 * enojo)
        d["ojob_" + lado].scale = (1.1, 0.5, 0.75 * (1 - cerr) + 0.02)
        d["pupila_" + lado].scale = (1, 0.5, (1 - cerr) + 0.01)
        d["parpado_" + lado].scale = (0.048, 0.012, 0.006) if cerr > 0.85 else (0.001, 0.001, 0.001)
        d["parpado_" + lado].location.z = 0.025 if cerr > 0.85 else -0.2
        d["ojera_" + lado].scale = (1.2, 0.4, 0.45) if ojeras > 0.1 else (0.01, 0.01, 0.01)
    abierta = grito
    d["boca"].scale = (1.2 - 0.3 * abierta, 0.35, 0.15 + 1.1 * abierta) if sonrisa < 0.5 else (0.01, 0.01, 0.01)
    d["labio"].scale = (1, 1, 1) if (abierta < 0.2 and sonrisa < 0.5) else (0.01, 0.01, 0.01)
    d["sonrisa"].scale = (1, 1, 1) if sonrisa >= 0.5 else (0.01, 0.01, 0.01)
    for g, a in d["greñas"]:
        g.scale = (1.6, 1.6, 0.2 + 0.5 * despeinada)

# —— mujer acostada (pivote = eje a lo largo del cuerpo)
PIV = vacio("persona", (0.0, 0.2, 0.62))
CAB_L = vacio("cab_l", (0, 0.6, 0.1), (-math.pi / 2, 0, 0)); CAB_L.parent = PIV
CARA_L = cara("L_", CAB_L)
cuerpo = caja("cuerpo", (0.46, 1.25, 0.2), (0, -0.25, -0.02), M_SABANA, bevel=0.09, seg=3); cuerpo.parent = PIV
hombros = caja("hombros", (0.5, 0.3, 0.2), (0, 0.33, -0.01), M_SABANA, bevel=0.1, seg=3); hombros.parent = PIV
pies = caja("pies", (0.4, 0.25, 0.26), (0, -0.85, 0.01), M_SABANA, bevel=0.1, seg=3); pies.parent = PIV
# pelo largo regado en la almohada
for k in range(5):
    o = caja(f"pelo_alm{k}", (0.07, 0.24, 0.02), (-0.12 + k * 0.06, 0.78, 0.03), M_PELO, bevel=0.01, rot=(0, 0, (k - 2) * 0.25))
    o.parent = PIV

# —— mujer sentada (gancho y madrugada)
SENT = vacio("sentada", (0.0, 0.35, 0.57))
torso = esfera("torso", 1.0, (0, 0, 0.2), M_PIJAMA, sub=3, esc=(0.16, 0.1, 0.25)); torso.parent = SENT
esfera("pecho_alto", 1.0, (0, 0, 0.36), M_PIJAMA, sub=3, esc=(0.17, 0.095, 0.07)).parent = SENT
cil("cuello", 0.038, 0.09, (0, 0, 0.45), M_PIEL, n=12).parent = SENT
caja("piernas_sab", (0.5, 0.95, 0.16), (0, -0.48, 0.06), M_SABANA, bevel=0.07, seg=3).parent = SENT
CAB_S = vacio("cab_s", (0, 0, 0.58)); CAB_S.parent = SENT
CARA_S = cara("S_", CAB_S)
# brazos: hombro → codo → mano (cilindros que se estiran entre puntos)
def segmento(nombre, r, m):
    o = cil(nombre, r, 1.0, (0, 0, -5), m, n=10)
    return o
BRAZOS = {}
for lado in ("i", "d"):
    BRAZOS[lado] = dict(sup=segmento("brazo_sup" + lado, 0.035, M_PIEL), inf=segmento("brazo_inf" + lado, 0.03, M_PIEL),
                        codo=esfera("codo" + lado, 0.034, (0, 0, -5), M_PIEL, sub=1),
                        hombro=esfera("hombro" + lado, 0.05, (0, 0, -5), M_PIJAMA, sub=2),
                        mano=esfera("mano" + lado, 0.042, (0, 0, -5), M_PIEL, sub=2, esc=(1, 0.7, 1.15)),
                        dedos=[caja(f"dedo{lado}{k}", (0.014, 0.014, 0.05), (0, 0, -5), M_PIEL, bevel=0.006) for k in range(4)])
def coloca_seg(o, p, q):
    p = Vector(p); q = Vector(q); v = q - p
    o.location = (p + q) / 2
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    o.scale = (1, 1, max(0.001, v.length))
def coloca_brazo(lado, hombro, codo, mano, hacia):
    b = BRAZOS[lado]
    coloca_seg(b["sup"], hombro, codo); coloca_seg(b["inf"], codo, mano)
    b["codo"].location = codo; b["hombro"].location = hombro; b["mano"].location = mano
    dirv = (Vector(hacia) - Vector(mano)).normalized()
    b["mano"].rotation_euler = dirv.to_track_quat('Z', 'Y').to_euler()
    for k, dd in enumerate(b["dedos"]):
        off = Vector(((k - 1.5) * 0.017, 0, 0))
        off.rotate(b["mano"].rotation_euler)
        dd.location = Vector(mano) + dirv * 0.045 + off
        dd.rotation_euler = b["mano"].rotation_euler
def esconde_brazos():
    for b in BRAZOS.values():
        for k in ("sup", "inf", "codo", "hombro", "mano"): b[k].location = (0, 0, -5)
        for dd in b["dedos"]: dd.location = (0, 0, -5)
COJIN = caja("cojin", (0.4, 0.13, 0.28), (0, 0, -5), M_ALMOHADA, bevel=0.06, seg=3)
VAPOR = [esfera(f"vapor{i}", 0.03, (0, 0, -5), M_VAPOR, sub=2, smooth=True) for i in range(8)]

def visible(raiz, si):
    for o in [raiz] + list(raiz.children_recursive):
        o.hide_render = not si

# sábana extendida sobre el colchón (pierna destapada)
sabana = caja("sabana", (1.42, 1.25, 0.04), (0, -0.4, 0.58), M_SABANA, bevel=0.02)

# mesa de noche (izquierda)
NS = Vector((-1.1, 0.75, 0))
caja("mesa", (0.5, 0.45, 0.55), (NS.x, NS.y, 0.275), M_MADERA, bevel=0.02)
caja("mesa_tapa", (0.54, 0.49, 0.04), (NS.x, NS.y, 0.57), M_MADERA, bevel=0.01)
caja("cajon", (0.42, 0.02, 0.18), (NS.x, NS.y - 0.23, 0.4), mat("cajon", (0.45, 0.75, 0.62), 0.5), bevel=0.01)
cil("jalador", 0.015, 0.03, (NS.x, NS.y - 0.25, 0.4), M_MOÑO, rot=(math.pi / 2, 0, 0))
TOPE = 0.59
# reloj despertador digital
RELOJ = vacio("reloj", (NS.x - 0.14, NS.y + 0.1, TOPE), (0, 0, math.radians(18)))
r1 = caja("reloj_caja", (0.2, 0.08, 0.1), (0, 0, 0.05), M_RELOJ, bevel=0.015, seg=3); r1.parent = RELOJ
dig = texto("reloj_dig", "2:47", (0, -0.042, 0.052), M_DIG, size=0.075); dig.parent = RELOJ
dig2 = texto("reloj_dig2", "5:00", (0, -0.042, 0.052), M_DIG, size=0.075); dig2.parent = RELOJ
dig3 = texto("reloj_dig3", "11:15", (0, -0.042, 0.052), M_DIG, size=0.068); dig3.parent = RELOJ
# vaso de agua (utilería mínima)
# ───────────────────────────────── el mini enfriador
FAN = vacio("enfriador")
def pieza(o):
    o.parent = FAN; return o
# medidas (m) del enfriador real: ancho 0.17 · fondo 0.115 · alto 0.215; esquinas verticales muy redondeadas
w, d, h = 0.17, 0.115, 0.215
ZT = 0.122                                   # donde empieza el tanque translúcido
M_TANQUE = mat("tanque_v", (0.93, 0.95, 0.97), 0.35, alpha=0.72)
M_AGUA = mat("agua_v", (0.55, 0.78, 0.95), 0.1, emis=(0.4, 0.7, 1), emis_f=0.25, alpha=0.55)
M_CUERO = mat("correa", (0.62, 0.28, 0.14), 0.55)
M_LEDAZ = mat("led_azul", (0.2, 0.45, 1), 0.3, emis=(0.25, 0.5, 1), emis_f=6)
M_REJ = mat("rejilla_v", (0.9, 0.91, 0.92), 0.4)
pieza(caja("f_cuerpo", (w, d, ZT), (0, 0, ZT / 2), M_BLANCO, bevel=0.03, seg=5))
pieza(caja("f_tanque", (w + 0.002, d + 0.002, h - ZT - 0.012), (0, 0, ZT + (h - ZT - 0.012) / 2), M_TANQUE, bevel=0.03, seg=5))
agua = pieza(caja("f_agua", (w - 0.016, d - 0.016, 0.05), (0, 0.004, ZT + 0.03), M_AGUA, bevel=0.022, seg=3))
TAPA_F = vacio("tapa_f", (0, 0, h - 0.006)); TAPA_F.parent = FAN
caja("f_tapa", (w + 0.004, d + 0.004, 0.012), (0, 0, 0), M_BLANCO, bevel=0.012, seg=4).parent = TAPA_F
# panel frontal (sobre el tanque)
pieza(caja("f_panel", (w * 0.72, 0.006, 0.058), (0, -d / 2 - 0.002, ZT + 0.042), M_BLANCO, bevel=0.008, seg=3))
BOTONES = []
for i in range(5):
    x = (i - 2) * 0.022
    pieza(toro(f"f_aro{i}", 0.0075, 0.0018, (x, -d / 2 - 0.006, ZT + 0.03), M_GRIS, rot=(math.pi / 2, 0, 0), n=20))
    b = pieza(cil(f"f_boton{i}", 0.0062, 0.004, (x, -d / 2 - 0.005, ZT + 0.03), M_BOTON_ON if i == 4 else M_BOTON, n=20, rot=(math.pi / 2, 0, 0)))
    BOTONES.append(b)
for g, x0 in enumerate((-0.044, -0.006, 0.038)):
    for k in range(2 if g == 1 else 1):
        pieza(esfera(f"f_ledaz{g}{k}", 0.0022, (x0 + k * 0.009, -d / 2 - 0.006, ZT + 0.054), M_LEDAZ, sub=1))
# rejilla: marco cuadrado redondeado + aletas radiales + aro + centro redondo con barra
GC = Vector((0, -d / 2 - 0.004, 0.064))
pieza(caja("f_hueco", (0.136, 0.01, 0.104), (0, -d / 2 + 0.003, GC.z), M_FONDO, bevel=0.02, seg=4))
for nombre, tam, pos in (("f_borde_s", (0.14, 0.006, 0.006), (0, 0, 0.054)), ("f_borde_i", (0.14, 0.006, 0.006), (0, 0, -0.054)),
                         ("f_borde_l", (0.006, 0.006, 0.108), (-0.07, 0, 0)), ("f_borde_r", (0.006, 0.006, 0.108), (0.07, 0, 0))):
    pieza(caja(nombre, tam, GC + Vector((pos[0], 0.0015, pos[2])), M_REJ, bevel=0.0025))
for i in range(48):
    a = 2 * math.pi * i / 48
    rmax = min(0.066 / max(1e-3, abs(math.cos(a))), 0.051 / max(1e-3, abs(math.sin(a))))
    L = rmax - 0.02
    rc = 0.02 + L / 2
    pieza(caja(f"f_aleta{i}", (0.0013, 0.004, L), (GC.x + rc * math.cos(a), GC.y + 0.002, GC.z + rc * math.sin(a)), M_REJ,
               rot=(0, -a + math.pi / 2, 0)))
pieza(toro("f_aro_rej", 0.04, 0.0015, GC, M_REJ, rot=(math.pi / 2, 0, 0), n=40))
led = pieza(toro("f_led", 0.05, 0.0012, GC + Vector((0, 0.003, 0)), M_LED, rot=(math.pi / 2, 0, 0), n=40))
pieza(cil("f_hub", 0.019, 0.01, GC + Vector((0, -0.002, 0)), M_BLANCO, n=32, rot=(math.pi / 2, 0, 0), smooth=True))
pieza(caja("f_hub_barra", (0.03, 0.004, 0.004), GC + Vector((0, -0.008, 0.0)), M_REJ, bevel=0.0015))
pieza(caja("f_ranura_s", (0.03, 0.006, 0.006), (0, -d / 2 - 0.002, GC.z + 0.054), M_FONDO, bevel=0.002))
# aspas
ASPAS = vacio("aspas", GC + Vector((0, 0.012, 0)), (math.pi / 2, 0, 0)); ASPAS.parent = FAN
for i in range(5):
    a = 2 * math.pi * i / 5
    bl = caja(f"aspa{i}", (0.024, 0.045, 0.003), (0.028 * math.cos(a), 0.028 * math.sin(a), 0), M_ASPA, bevel=0.008, seg=2,
              rot=(0.35, 0, a - math.pi / 2))
    bl.parent = ASPAS
# correa café rojiza en el lado izquierdo (−x), arriba
for k in range(11):
    a = math.pi * (k / 10)
    pieza(caja(f"f_correa{k}", (0.006, 0.014, 0.011), (-w / 2 - 0.003 - 0.016 * math.sin(a), 0.0, 0.165 + 0.022 * math.cos(a)), M_CUERO,
               rot=(0, a - math.pi / 2, 0)))
# hielos (caen al tanque)
HIELOS = [esfera(f"hielo{i}", 0.016, (0, 0, -5), M_HIELO, sub=1, esc=(1, 1, 0.9)) for i in range(4)]
for hi in HIELOS: hi.parent = FAN
# brisa: partículas que salen del enfriador hacia la cara
random.seed(7)
BRISA = []
for i in range(70):
    p = esfera(f"brisa{i}", 0.02, (0, 0, -5), M_BRISA, sub=2, smooth=True)
    BRISA.append((p, random.random(), random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.7, 1.3)))
# estela: anillos de aire
ONDAS = []
# gotas de sudor
GOTAS = [esfera(f"gota{i}", 0.012, (0, 0, -5), M_GOTA, sub=2, esc=(1, 1, 1.4), smooth=True) for i in range(6)]
# pedestal de estudio (toma de producto, lejos del cuarto)
STU = Vector((20, 0, 0))
cil("pedestal", 0.32, 0.08, STU + Vector((0, 0, 0.04)), M_PEDESTAL, n=64, smooth=True)
cil("pedestal_aro", 0.33, 0.012, STU + Vector((0, 0, 0.082)), mat("aro_ped", (0.3, 0.75, 1), 0.3, emis=(0.3, 0.75, 1), emis_f=4), n=64)
caja("estudio_fondo", (8, 0.1, 8), STU + Vector((0, 2.0, 2)), mat("est_fondo", (0.04, 0.12, 0.3), 0.8, emis=(0.03, 0.12, 0.35), emis_f=0.6))
caja("estudio_piso", (8, 8, 0.1), STU + Vector((0, 0, -0.05)), mat("est_piso", (0.05, 0.1, 0.22), 0.3))
# regalo (CTA)
REG = vacio("regalo", (0, 0, -5))
caja("reg_caja", (0.16, 0.16, 0.13), (0, 0, 0.065), M_REGALO, bevel=0.006).parent = REG
caja("reg_cinta_a", (0.035, 0.165, 0.132), (0, 0, 0.065), M_MOÑO).parent = REG
caja("reg_cinta_b", (0.165, 0.035, 0.132), (0, 0, 0.065), M_MOÑO).parent = REG
TAPA = vacio("tapa", (0, 0, 0.13)); TAPA.parent = REG
caja("reg_tapa", (0.175, 0.175, 0.035), (0, 0, 0.017), M_REGALO, bevel=0.006).parent = TAPA
caja("reg_tapa_c", (0.037, 0.178, 0.037), (0, 0, 0.017), M_MOÑO).parent = TAPA
caja("reg_tapa_c2", (0.178, 0.037, 0.037), (0, 0, 0.017), M_MOÑO).parent = TAPA
for s in (-1, 1):
    toro(f"moño{s}", 0.025, 0.007, (s * 0.024, 0, 0.045), M_MOÑO, rot=(math.pi / 2, 0.5 * s, 0)).parent = TAPA
signo = texto("signo", "?", (0, 0, 0.12), M_SIGNO, size=0.13, ext=0.01); signo.parent = REG
brillo_reg = bpy.data.lights.new("brillo_reg", 'POINT'); brillo_reg.energy = 0; brillo_reg.color = (1, 0.8, 0.3)
o_br = link(bpy.data.objects.new("brillo_reg", brillo_reg)); o_br.parent = REG; o_br.location = (0, 0, 0.18)

# ───────────────────────────────── luces
def luz(nombre, tipo, pos, energia, color, size=1.0, rot=(0, 0, 0)):
    L = bpy.data.lights.new(nombre, tipo); L.energy = energia; L.color = color
    if tipo == 'AREA': L.size = size
    if tipo in ('POINT', 'SPOT'): L.shadow_soft_size = size
    o = link(bpy.data.objects.new(nombre, L)); o.location = pos; o.rotation_euler = rot
    return L, o
L_KEY, o_key = luz("key", 'AREA', (0.8, -1.8, 2.6), 300, (1, 0.5, 0.25), size=2.5)
o_key.rotation_euler = Euler((math.radians(50), 0, math.radians(20)))
L_FILL, o_fill = luz("fill", 'AREA', (-1.2, -1.5, 1.8), 80, (1, 0.35, 0.2), size=2)
o_fill.rotation_euler = Euler((math.radians(55), 0, math.radians(-35)))
L_LUNA, o_luna = luz("luna_l", 'SUN', (0, 0, 5), 0.6, (0.6, 0.7, 1), size=0.05)
o_luna.rotation_euler = Euler((math.radians(55), 0, math.radians(160)))
L_RELOJ, o_reloj = luz("reloj_l", 'POINT', (NS.x - 0.14, NS.y - 0.05, TOPE + 0.08), 3, (1, 0.1, 0.05), size=0.05)
L_FAN, o_fanl = luz("fan_l", 'POINT', (0, 0, 0), 0, (0.4, 0.8, 1), size=0.1)
L_STU, o_stu = luz("stu_key", 'AREA', STU + Vector((0.8, -1.2, 1.4)), 55, (1, 1, 1), size=1.5)
o_stu.rotation_euler = Euler((math.radians(55), 0, math.radians(35)))
L_STU2, o_stu2 = luz("stu_rim", 'AREA', STU + Vector((-0.8, 0.8, 1.0)), 150, (0.3, 0.7, 1), size=1.0)
o_stu2.rotation_euler = Euler((math.radians(-55), 0, math.radians(-135)))

# cámara
CAM = bpy.data.cameras.new("cam"); CAM.lens = 40; CAM.sensor_width = 36; CAM.clip_start = 0.01
oc = link(bpy.data.objects.new("cam", CAM)); sc.camera = oc
try:
    CAM.dof.use_dof = True; CAM.dof.aperture_fstop = 2.8
except Exception: pass
FOCO = vacio("foco"); CAM.dof.focus_object = FOCO

def mira(pos, obj):
    oc.location = Vector(pos)
    dirv = Vector(obj) - Vector(pos)
    oc.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler()
    FOCO.location = Vector(obj)

# ───────────────────────────────── posición del enfriador por toma
FAN_MESA = Vector((NS.x + 0.12, NS.y - 0.04, TOPE))
FAN.scale = (1.35, 1.35, 1.35)
FAN_ROT_MESA = math.radians(35)          # mira hacia la cama y un poco a cámara
CABEZA_W = Vector((0, 0.8, 0.7))

def frente_fan():
    return FAN.matrix_world @ (GC + Vector((0, -0.01, 0)))

LANZA = None
def cam_gancho(s):
    cab_s = SENT.matrix_world @ Vector((0, 0, 0.6))
    tem = 0.005 * math.sin(s * 31)
    return Vector((0.04, 0.35 - 1.05, 0.57 + 0.6 - 0.04)) + Vector((tem, 0, tem * 0.6))
def cojin_pos(s):
    """posición y giro del cojín: abrazado → arriba de la cabeza → vuela a la cámara → resbala del lente."""
    base = Vector((0, 0.35, 0.57))
    abrazo = base + Vector((0, -0.17, 0.25 + 0.015 * math.sin(s * 12)))
    arriba = base + Vector((0, 0.02, 0.86))
    alza = ramp(s, t("derrite") - 0.3, LANZA)
    p = abrazo.lerp(arriba, alza)
    r = Euler((-0.5 * alza, 0, 0.1 * math.sin(s * 8) * (1 - alza)))
    if s >= LANZA:
        cam = cam_gancho(s)
        k = cl((s - LANZA) / 0.3)
        k2 = k * k
        objetivo = cam + Vector((0, 0.09, -0.01))
        p = arriba.lerp(objetivo, k2) + Vector((0, 0, 0.12 * math.sin(math.pi * k)))
        r = Euler((-0.5 + (math.pi * 2 + 0.5) * k2, 0.25 * k, 0.15 * k))
        if s >= LANZA + 0.3:                      # pegado al lente, resbala hacia abajo
            q = ramp(s, LANZA + 0.4, t("otra") - 0.06)
            p = objetivo + Vector((0, 0.02 * q, -0.34 * q))
            r = Euler((0.2 * q, 0.25, 0.15))
    return p, r

def update(f):
    global LANZA
    s = f / FPS
    LANZA = t("derrite") + 0.45
    # ── calor → fresco
    frio = ramp(s, t("brisa"), t("brisa") + 1.4)
    calor = 1 - frio
    BG.inputs[0].default_value = (*mix3((0.04, 0.05, 0.12), (0.12, 0.02, 0.01), calor), 1)
    BG.inputs[1].default_value = 1.0
    L_KEY.color = mix3((0.45, 0.6, 1.0), (1, 0.35, 0.12), calor); L_KEY.energy = lerp(90, 150, calor)
    L_FILL.color = mix3((0.3, 0.45, 1.0), (1, 0.2, 0.08), calor); L_FILL.energy = lerp(30, 45, calor)
    if s < t("otra") - 0.06:                     # GANCHO: luz roja
        late = 0.85 + 0.15 * math.sin(s * 9)
        BG.inputs[0].default_value = (0.12, 0.0, 0.0, 1)
        L_KEY.color = (1, 0.04, 0.03); L_KEY.energy = 230 * late
        L_FILL.color = (1, 0.02, 0.05); L_FILL.energy = 90 * late
    M_PARED.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.12, 0.35, 0.45), (0.45, 0.4, 0.25), calor), 1)
    M_SABANA.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.2, 0.5, 0.75), (0.85, 0.6, 0.12), calor), 1)
    M_VENTANA.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = lerp(1.2, 0.5, calor)
    # reloj: 2:47 de noche · 5:00 en «mañana» · 11:15 la noche siguiente
    fase = 0 if s < t("manana") - 0.06 else (1 if s < t("pon") - 0.06 else 2)
    dig.hide_render = fase != 0; dig2.hide_render = fase != 1; dig3.hide_render = fase != 2
    L_RELOJ.energy = 3 + 1.5 * math.sin(s * 6) * calor
    alarma = t("manana") - 0.06 <= s < t("camellar") - 0.1
    RELOJ.rotation_euler = (0, 0.05 * math.sin(s * 60) if alarma else 0, math.radians(18) + (0.06 * math.sin(s * 47) if alarma else 0))
    RELOJ.location = (NS.x - 0.14, NS.y + 0.1, TOPE + (0.006 * abs(math.sin(s * 50)) if alarma else 0))
    # piel roja con la rabia / el calor
    rojo = cl(calor * (1.0 if s < t("otra") + 0.3 else 0.55))
    M_PIEL.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.8, 0.55, 0.42), (0.92, 0.3, 0.22), rojo), 1)
    M_RUBOR.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.85 * rojo
    # ── quién se ve: sentada (gancho, «otra noche…», madrugada) o acostada
    sentada = s < t("sudando") - 0.06 or (t("camellar") - 0.1 <= s < t("pon") - 0.06)
    visible(SENT, sentada); visible(PIV, not sentada)
    SENT.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    if sentada:
        madrugada = s >= t("manana")
        if not madrugada and s < t("otra") - 0.06:          # GANCHO: «¡me estoy derritiendo!» y tira el cojín a la cámara
            alza = ramp(s, t("derrite") - 0.3, t("derrite") + 0.3)
            sacude = math.sin(s * 15) * 0.25 * (1 - alza)
            CAB_S.rotation_euler = (0.08 * math.sin(s * 9) - 0.15 * alza, 0.04 * math.sin(s * 11), sacude)
            SENT.rotation_euler = (-0.12 * alza + 0.2 * ramp(s, LANZA, LANZA + 0.25), 0, 0)
            bpy.context.view_layer.update()
            gesto(CARA_S, enojo=1.0, grito=0.55 + 0.45 * abs(math.sin(s * 6)), despeinada=1.0)
            cab = SENT.matrix_world @ Vector((0, 0, 0.58))
            cp, cr = cojin_pos(s)
            for lado, sg in (("i", -1), ("d", 1)):
                hombro = SENT.matrix_world @ Vector((sg * 0.17, 0, 0.38))
                if s < LANZA + 0.05:
                    lateral = Vector((sg * 0.21, 0, 0)); lateral.rotate(cr)
                    mano = cp + lateral
                else:                                        # brazos estirados hacia la cámara
                    mano = hombro + Vector((sg * 0.03, -0.42, 0.12 - 0.25 * ramp(s, LANZA + 0.3, LANZA + 0.7)))
                codo = (hombro + mano) / 2 + Vector((sg * 0.09, 0.03, -0.06))
                coloca_brazo(lado, hombro, codo, mano, mano + (mano - hombro))
        elif not madrugada:
            pass                                  # «otra noche…»: se abanica, sigue brava
            CAB_S.rotation_euler = (0.05, 0, 0.12 * math.sin(s * 2.2))
            gesto(CARA_S, enojo=0.75, grito=0.25 * abs(math.sin(s * 7)), despeinada=0.7)
            cab = SENT.matrix_world @ Vector((0, 0, 0.58))
            hd = SENT.matrix_world @ Vector((0.17, 0, 0.38)); hi = SENT.matrix_world @ Vector((-0.17, 0, 0.38))
            abanico = math.sin(s * 14)
            coloca_brazo("d", hd, hd + Vector((0.12, -0.08, 0.02)), cab + Vector((0.12 + 0.04 * abanico, -0.12, -0.02)), cab + Vector((0, -0.3, 0.1)))
            coloca_brazo("i", hi, hi + Vector((-0.06, -0.12, -0.12)), hi + Vector((0.05, -0.28, -0.2)), hi + Vector((0.2, -0.4, -0.2)))
        else:                                                # madrugada: trasnochada, ojeras, bosteza
            CAB_S.rotation_euler = (0.18 + 0.05 * math.sin(s * 1.5), 0, -0.1)
            bost = ramp(s, t("camellar") + 0.1, t("camellar") + 0.5) * (1 - ramp(s, t("camellar") + 1.1, t("camellar") + 1.4))
            gesto(CARA_S, enojo=0.0, ojeras=1.0, grito=0.7 * bost, despeinada=1.0)
            cab = SENT.matrix_world @ Vector((0, 0, 0.58))
            hd = SENT.matrix_world @ Vector((0.17, 0, 0.38)); hi = SENT.matrix_world @ Vector((-0.17, 0, 0.38))
            coloca_brazo("d", hd, hd + Vector((0.08, -0.1, -0.14)), hd + Vector((-0.02, -0.3, -0.2)), hd + Vector((-0.2, -0.4, -0.2)))
            coloca_brazo("i", hi, hi + Vector((-0.08, -0.1, -0.14)), hi + Vector((0.02, -0.3, -0.2)), hi + Vector((0.2, -0.4, -0.2)))
    else:
        esconde_brazos()
    if s < t("otra") - 0.06:
        COJIN.location, COJIN.rotation_euler = cojin_pos(s)
    else:
        COJIN.location = (0, 0, -5)
    # vapor de rabia saliendo de la cabeza
    for i, v in enumerate(VAPOR):
        if sentada and s < t("sudando"):
            k = ((s * 0.9) + i / len(VAPOR)) % 1.0
            cab = SENT.matrix_world @ Vector((0, 0, 0.58))
            v.location = cab + Vector(((i % 2 * 2 - 1) * (0.06 + 0.05 * k), 0.02, 0.12 + 0.22 * k))
            sz = (0.4 + 1.3 * k) * (1 - k); v.scale = (sz, sz, sz)
        else:
            v.location = (0, 0, -5)
    # ── acostada: da vueltas hasta la brisa, luego se calma, sonríe y duerme
    inq = cl(1 - frio) if s < t("brisa") + 0.6 else 0.0
    giro = 0.32 * math.sin(s * 3.2) * inq if s < t("brisa") + 0.6 else 0.0
    PIV.rotation_euler = (0, giro, 0)
    PIV.location = (0.06 * math.sin(s * 3.2) * inq, 0.2, 0.62)
    if s < t("brisa") + 0.8:
        gesto(CARA_L, enojo=0.6 * calor, grito=0.15, despeinada=0.5)
    else:
        son = ramp(s, t("directo") - 0.3, t("directo") + 0.1)
        gesto(CARA_L, dormida=1.0 if s >= t("toda") else 0.0, sonrisa=son if s < t("si") else 1.0)
    sabana.location = (0.0, lerp(-0.4, -0.55, calor), 0.58)
    # gotas de sudor
    for i, g in enumerate(GOTAS):
        k = ((s - t("sudando") + 0.3 + i * 0.27) % 1.6) / 1.0
        vis = (not sentada) and t("sudando") - 0.3 <= s < t("brisa") + 0.3 and k < 1
        if vis or (sentada and s < t("sudando") and k < 1):
            ang = i * 1.3
            cabw = (CAB_L if not sentada else CAB_S).matrix_world
            base = cabw @ Vector((0.1 * math.cos(ang), -0.04, 0.06 * math.sin(ang)))
            g.location = base + Vector((0.04 * math.cos(ang) * k, 0, -0.14 * k * k))
        else:
            g.location = (0, 0, -5)
    # ── enfriador
    if s < t("pon") - 0.1:
        FAN.location = (0, 0, -10)
    elif s < t("tiene") - 0.06:
        caida = bounce(ramp(s, t("este") - 0.25, t("este") + 0.45))
        FAN.location = FAN_MESA + Vector((0, 0, lerp(1.2, 0, caida)))
        FAN.rotation_euler = (0, 0, FAN_ROT_MESA + lerp(0.9, 0, eout((s - t("este") + 0.25) / 0.8)))
    elif s < t("si") - 0.06:
        FAN.location = STU + Vector((0, 0, 0.088))
        sube = ramp(s, t("llevas") - 0.1, t("llevas") + 0.5) * (1 - ramp(s, t("cuarto") + 0.2, t("cuarto") + 0.7))
        FAN.location = STU + Vector((0, 0, 0.088 + 0.05 * sube))
        FAN.rotation_euler = (0, 0, math.radians(-20) + 0.35 * math.sin((s - t("tiene")) * 1.4) + 2 * math.pi * ramp(s, t("llevas"), t("cuarto") + 0.6))
    else:
        FAN.location = FAN_MESA; FAN.rotation_euler = (0, 0, FAN_ROT_MESA)
    # tapa: se quita para echar el agua con hielo
    quita = ramp(s, t("echas") - 0.3, t("echas") + 0.1) * (1 - ramp(s, t("brisa") - 0.5, t("brisa") - 0.15))
    TAPA_F.location = (0.12 * quita, 0.02 * quita, h - 0.006 + 0.08 * math.sin(math.pi * min(1, quita)) * 0.5 + 0.02 * quita)
    TAPA_F.rotation_euler = (0, 0.3 * quita, 0)
    # aspas
    vel = ramp(s, t("brisa") - 0.4, t("brisa") + 0.3)
    ASPAS.rotation_euler = (math.pi / 2, 0, -(s * 22 * vel + 0.4) if s >= t("brisa") - 0.4 else 0.4)
    # hielos: caen en «hielo»
    for i, hi in enumerate(HIELOS):
        k = ramp(s, t("hielo") - 0.35 + i * 0.1, t("hielo") + 0.15 + i * 0.1)
        if t("echas") - 0.2 <= s < t("tiene"):
            hi.location = Vector(((i - 1.5) * 0.03, (i % 2 - 0.5) * 0.025, lerp(0.5, ZT + 0.05, k)))
            hi.rotation_euler = (i + s * 2 * (1 - k), i * 0.7, s * (1 - k))
        else:
            hi.location = (0, 0, -5)
    # nivel de agua
    agua.scale = (1, 1, 0.4 + 0.6 * ramp(s, t("echas") - 0.1, t("hielo") + 0.3) if s < t("tiene") else 1)
    # brisa
    activa = s >= t("brisa") - 0.1 and (s < t("tiene") or s >= t("si"))
    src = frente_fan() if activa else Vector((0, 0, -5))
    destino = CABEZA_W + Vector((0, -0.05, 0.05))
    eje = destino - src
    for p, fase, a, b, v in BRISA:
        if not activa:
            p.location = (0, 0, -5); continue
        k = ((s - t("brisa")) * 0.55 * v + fase) % 1.0
        apar = ramp(s, t("brisa") - 0.1 + fase * 0.6, t("brisa") + fase * 0.6)
        lado = eje.cross(Vector((0, 0, 1))).normalized()
        pos = src + eje * k + lado * a * 0.12 * k + Vector((0, 0, b * 0.08 * k + 0.05 * math.sin(k * 6 + fase * 9)))
        p.location = pos
        sz = (0.5 + 2.6 * k) * apar * (1 - ramp(k, 0.75, 1.0))
        p.scale = (sz, sz, sz)
    for i, o in enumerate(ONDAS):
        if not activa:
            o.location = (0, 0, -5); continue
        k = ((s - t("brisa")) * 0.5 + i / len(ONDAS)) % 1.0
        o.location = src + eje * k * 0.8
        o.rotation_euler = eje.to_track_quat('Z', 'Y').to_euler()
        sz = (0.6 + 2.5 * k) * (1 - ramp(k, 0.7, 1.0))
        o.scale = (sz, sz, sz)
    # luz del enfriador (LED + punto)
    o_fanl.location = frente_fan() + Vector((0.0, -0.08, 0.05))
    led_on = ramp(s, t("luz") - 0.1, t("luz") + 0.25) if s < t("si") else 1.0
    if s >= t("si"): led_on = 1.0
    hue = (s - t("luz")) * 0.35 if t("tiene") <= s < t("si") else 0.55
    import colorsys
    c = colorsys.hsv_to_rgb(hue % 1.0, 0.75, 1) if t("tiene") <= s < t("si") else (0.3, 0.75, 1)
    nb = M_LED.node_tree.nodes["Principled BSDF"]
    nb.inputs["Emission Color"].default_value = (*c, 1); nb.inputs["Emission Strength"].default_value = 12 * led_on
    L_FAN.color = c; L_FAN.energy = (3 * led_on + 6 * frio) if s >= t("brisa") else 0
    tb = ramp(s, t("temporizador") - 0.1, t("temporizador") + 0.15) * (1 - ramp(s, t("llevas") - 0.2, t("llevas")))
    M_BOTON_ON.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2 + 25 * tb
    BOTONES[4].scale = (1 + 0.5 * tb, 1 + 0.5 * tb, 1)
    # ── regalo (CTA)
    if s >= t("primer") - 0.2:
        k = bounce(ramp(s, t("primer") - 0.2, t("primer") + 0.5))
        REG.location = Vector((NS.x - 0.14, NS.y - 0.13, TOPE))
        REG.location.z = TOPE + lerp(0.9, 0.0, k)
        tiembla = 0.12 * math.sin(s * 30) * (ramp(s, t("descuento") - 0.1, t("descuento")) * (1 - ramp(s, t("especial") + 0.3, t("especial") + 0.5)))
        REG.rotation_euler = (0, tiembla, math.radians(25))
        abre = ramp(s, t("especial") + 0.4, t("especial") + 0.9)
        TAPA.location = (0, 0, 0.13 + 0.07 * abre); TAPA.rotation_euler = (0.25 * abre, 0, 0)
        signo.location = (0, 0, 0.12 + 0.12 * abre + 0.01 * math.sin(s * 4))
        signo.rotation_euler = (math.pi / 2, 0, math.radians(-25) + 0.3 * math.sin(s * 2))
        signo.scale = (abre, abre, abre)
        brillo_reg.energy = 4 * abre
    else:
        REG.location = (0, 0, -5); brillo_reg.energy = 0
    # ── cámara por tomas (corte seco)
    CAM.lens = 40
    CAM.dof.aperture_fstop = 11 if (t("echas") - 0.06 <= s < t("brisa") - 0.06 or t("tiene") - 0.06 <= s < t("si") - 0.06) else 2.8
    reloj_c = RELOJ.matrix_world @ Vector((0, -0.04, 0.05))
    cab_s = SENT.matrix_world @ Vector((0, 0, 0.6))
    cab_l = PIV.matrix_world @ Vector((0, 0.6, 0.1))
    if s < t("otra") - 0.06:                     # GANCHO: plano medio, el cojín vuela al lente
        mira(cam_gancho(s), Vector((0, 0.35, 0.57 + 0.5))); CAM.lens = 36
    elif s < t("sudando") - 0.06:                # «otra noche sin poder dormir…»: plano medio sentada
        k = ramp(s, t("otra"), t("sudando"))
        mira(vlerp((0.45, -1.0, 1.3), (0.4, -0.88, 1.27), k), (0.0, 0.3, 0.98)); CAM.lens = 35
    elif s < t("mire") - 0.06:                   # sudando, dando vueltas: plano medio alto
        k = ramp(s, t("sudando"), t("mire"))
        mira(vlerp((0.35, -0.55, 1.65), (0.3, -0.45, 1.55), k), (0.0, 0.6, 0.65)); CAM.lens = 32
    elif s < t("camellar") - 0.1:                # la hora (2:47) y el despertador (5:00)
        k = ramp(s, t("mire"), t("camellar"))
        mira(reloj_c + vlerp((0.05, -0.32, 0.06), (0.04, -0.26, 0.05), k), reloj_c); CAM.lens = 40
    elif s < t("pon") - 0.06:                    # trasnochada: cara con ojeras
        k = ramp(s, t("camellar"), t("pon"))
        mira(cab_s + vlerp((0.1, -0.7, 0.04), (0.08, -0.6, 0.03), k), cab_s + Vector((0, 0, -0.03))); CAM.lens = 45
    elif s < t("echas") - 0.06:                  # «por eso… me puse este mini enfriador al lado de la cama»
        k = ramp(s, t("pon"), t("echas"))
        mira(vlerp((-0.3, -0.8, 1.15), (-0.32, -0.7, 1.12), k), (-0.6, 0.72, 0.72)); CAM.lens = 30
    elif s < t("echas") - 0.06:                  # aparece el enfriador junto a la cama
        k = ramp(s, t("pon"), t("echas"))
        mira(vlerp((-0.75, -0.45, 1.0), (-0.78, -0.35, 0.95), k), FAN_MESA + Vector((0.0, 0.0, 0.2))); CAM.lens = 35
    elif s < t("brisa") - 0.06:                  # hielo al tanque: primer plano arriba
        k = ramp(s, t("echas"), t("brisa"))
        tope_fan = FAN_MESA + Vector((0, 0, h * 0.85 * 1.35))
        mira(tope_fan + vlerp((0.25, -0.62, 0.42), (0.22, -0.55, 0.38), k), tope_fan + Vector((0, 0, -0.06))); CAM.lens = 40
    elif s < t("directo") - 0.06:                # brisa hacia la cara, el cuarto se enfría
        k = ramp(s, t("brisa"), t("directo"))
        mira(vlerp((-0.62, -0.85, 1.2), (-0.58, -0.72, 1.15), k), (-0.62, 0.7, 0.72)); CAM.lens = 26
    elif s < t("tiene") - 0.06:                  # «directo a la cama»: su cara tranquila, sonríe
        k = ramp(s, t("directo"), t("tiene"))
        mira(cab_l + vlerp((0.0, -0.12, 0.62), (0.0, -0.1, 0.52), k), cab_l); CAM.lens = 40
    elif s < t("si") - 0.06:                     # toma de producto en estudio
        k = ramp(s, t("tiene"), t("si"))
        c0 = STU + Vector((0, 0, 0.25))
        mira(c0 + vlerp((0.1, -0.95, 0.16), (0.08, -0.85, 0.14), k), c0 + Vector((0, 0, 0.02))); CAM.lens = 40
    else:                                        # CTA: duerme fresco, regalo en la mesa
        k = ramp(s, t("si"), A["dur"])
        mira(vlerp((-0.75, -0.55, 1.05), (-0.75, -0.48, 1.0), k), (-0.98, 0.62, 0.72)); CAM.lens = 30

if os.environ.get("DEPURA"):
    update(int(os.environ["DEPURA"]))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        dx = max(v.x for v in bb) - min(v.x for v in bb); dy = max(v.y for v in bb) - min(v.y for v in bb); dz = max(v.z for v in bb) - min(v.z for v in bb)
        cz = sum(v.z for v in bb) / 8
        if max(dx, dy, dz) > 0.6 and cz > 0.3 and abs(sum(v.x for v in bb) / 8) < 0.8: print("GRANDE", o.name, round(dx, 2), round(dy, 2), round(dz, 2), round(cz, 2))
    sys.exit(0)
os.makedirs(SALIDA, exist_ok=True)
for f in FRAMES:
    sc.frame_set(f)
    update(f)
    sc.render.filepath = os.path.join(SALIDA, f"f{f:05d}.png")
    bpy.ops.render.render(write_still=True)
    print("CUADRO", f, flush=True)
