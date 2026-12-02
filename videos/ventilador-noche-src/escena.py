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
M_PARED = mat("pared", (0.55, 0.52, 0.5), 0.9)
M_PISO = mat("piso", (0.32, 0.2, 0.13), 0.55)
M_MADERA = mat("madera", (0.42, 0.26, 0.15), 0.5)
M_COLCHON = mat("colchon", (0.9, 0.9, 0.88), 0.8)
M_SABANA = mat("sabana", (0.75, 0.42, 0.32), 0.85)
M_ALMOHADA = mat("almohada", (0.92, 0.9, 0.86), 0.85)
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
M_BRISA = mat("brisa", (0.7, 0.9, 1), 0.2, emis=(0.55, 0.85, 1), emis_f=3, alpha=0.5)
M_VENTANA = mat("ventana", (0.1, 0.15, 0.3), 0.3, emis=(0.15, 0.25, 0.6), emis_f=0.8)
M_LUNA = mat("luna", (1, 0.95, 0.8), 0.5, emis=(1, 0.95, 0.8), emis_f=6)
M_CORTINA = mat("cortina", (0.3, 0.35, 0.55), 0.9)
M_PEDESTAL = mat("pedestal", (0.9, 0.92, 0.95), 0.25)
M_REGALO = mat("regalo", (0.85, 0.08, 0.15), 0.4)
M_MOÑO = mat("moño", (1, 0.78, 0.1), 0.3, metal=0.3)
M_SIGNO = mat("signo", (1, 0.9, 0.3), 0.4, emis=(1, 0.8, 0.2), emis_f=6)
M_LAMPARA = mat("lampara", (1, 0.85, 0.6), 0.5, emis=(1, 0.6, 0.3), emis_f=0.0)

# ───────────────────────────────── cuarto
caja("piso", (6, 6, 0.1), (0, 0, -0.05), M_PISO)
caja("pared_fondo", (6, 0.1, 3.2), (0, 1.2, 1.6), M_PARED)
caja("pared_izq", (0.1, 6, 3.2), (-1.75, 0, 1.6), M_PARED)
# zócalo
caja("zocalo", (6, 0.03, 0.1), (0, 1.14, 0.05), M_MADERA)
# ventana con luna (fondo, a la derecha de la cabecera)
caja("marco_ventana", (0.9, 0.06, 1.0), (1.05, 1.16, 1.75), M_MADERA)
caja("vidrio", (0.8, 0.02, 0.9), (1.05, 1.13, 1.75), M_VENTANA)
esfera("luna", 0.09, (1.22, 1.115, 1.98), M_LUNA, sub=2, esc=(1, 0.2, 1))
caja("cortina_a", (0.22, 0.05, 1.3), (0.55, 1.1, 1.7), M_CORTINA, bevel=0.03)
caja("cortina_b", (0.22, 0.05, 1.3), (1.55, 1.1, 1.7), M_CORTINA, bevel=0.03)
# cuadro en la pared
caja("cuadro", (0.55, 0.03, 0.4), (-0.55, 1.15, 1.55), M_MADERA, bevel=0.01)
caja("cuadro_lienzo", (0.47, 0.02, 0.32), (-0.55, 1.135, 1.55), mat("lienzo", (0.25, 0.4, 0.45), 0.8))

# cama
caja("cama_base", (1.5, 2.1, 0.3), (0, 0.05, 0.2), M_MADERA, bevel=0.03)
caja("cabecera", (1.6, 0.08, 0.9), (0, 1.1, 0.75), M_MADERA, bevel=0.03)
caja("colchon", (1.4, 2.0, 0.22), (0, 0.05, 0.46), M_COLCHON, bevel=0.06, seg=3)
almohada = caja("almohada", (0.6, 0.35, 0.14), (0.0, 0.82, 0.64), M_ALMOHADA, bevel=0.06, seg=3)

# persona (pivote = eje de giro a lo largo del cuerpo)
PIV = vacio("persona", (0.0, 0.2, 0.62))
cabeza = esfera("cabeza", 0.12, (0, 0.6, 0.08), M_PIEL, sub=2, esc=(1, 1.08, 1)); cabeza.parent = PIV
pelo = esfera("pelo", 0.125, (0, 0.65, 0.12), M_PELO, sub=2, esc=(1.02, 1.0, 0.8)); pelo.parent = PIV
nariz = esfera("nariz", 0.025, (0, 0.52, 0.17), M_PIEL, sub=1); nariz.parent = PIV
# ojos cerrados (líneas) / abiertos
M_OJO = mat("ojo", (0.03, 0.03, 0.03), 0.5)
ojo_i = caja("ojo_i", (0.035, 0.01, 0.008), (-0.045, 0.56, 0.175), M_OJO); ojo_i.parent = PIV
ojo_d = caja("ojo_d", (0.035, 0.01, 0.008), (0.045, 0.56, 0.175), M_OJO); ojo_d.parent = PIV
# cuerpo bajo la sábana
cuerpo = caja("cuerpo", (0.5, 1.25, 0.2), (0, -0.25, -0.02), M_SABANA, bevel=0.09, seg=3); cuerpo.parent = PIV
hombros = caja("hombros", (0.55, 0.3, 0.22), (0, 0.33, -0.01), M_SABANA, bevel=0.1, seg=3); hombros.parent = PIV
pies = caja("pies", (0.42, 0.25, 0.26), (0, -0.85, 0.01), M_SABANA, bevel=0.1, seg=3); pies.parent = PIV
# sábana extendida sobre el colchón (pierna destapada)
sabana = caja("sabana", (1.42, 1.25, 0.04), (0, -0.4, 0.58), M_SABANA, bevel=0.02)

# mesa de noche (izquierda)
NS = Vector((-1.1, 0.75, 0))
caja("mesa", (0.5, 0.45, 0.55), (NS.x, NS.y, 0.275), M_MADERA, bevel=0.02)
caja("mesa_tapa", (0.54, 0.49, 0.04), (NS.x, NS.y, 0.57), M_MADERA, bevel=0.01)
caja("cajon", (0.42, 0.02, 0.18), (NS.x, NS.y - 0.23, 0.4), mat("cajon", (0.36, 0.22, 0.12), 0.5), bevel=0.01)
cil("jalador", 0.015, 0.03, (NS.x, NS.y - 0.25, 0.4), M_MOÑO, rot=(math.pi / 2, 0, 0))
TOPE = 0.59
# reloj despertador digital
RELOJ = vacio("reloj", (NS.x - 0.14, NS.y + 0.1, TOPE), (0, 0, math.radians(18)))
r1 = caja("reloj_caja", (0.2, 0.08, 0.1), (0, 0, 0.05), M_RELOJ, bevel=0.015, seg=3); r1.parent = RELOJ
dig = texto("reloj_dig", "3:17", (0, -0.042, 0.052), M_DIG, size=0.075); dig.parent = RELOJ
dig2 = texto("reloj_dig2", "3:18", (0, -0.042, 0.052), M_DIG, size=0.075); dig2.parent = RELOJ
# vaso de agua (utilería mínima)
# ───────────────────────────────── el mini enfriador
FAN = vacio("enfriador")
def pieza(o):
    o.parent = FAN; return o
# medidas (m): ancho 0.17 · fondo 0.12 · alto 0.23
w, d, h = 0.17, 0.12, 0.23
pieza(caja("f_cuerpo", (w, d, h * 0.72), (0, 0, h * 0.36), M_BLANCO, bevel=0.012, seg=3))
pieza(caja("f_tanque", (w + 0.004, d + 0.004, h * 0.26), (0, 0, h * 0.72 + h * 0.13), M_TANQUE, bevel=0.012, seg=3))
agua = pieza(caja("f_agua", (w - 0.012, d - 0.012, h * 0.16), (0, 0, h * 0.72 + h * 0.08), M_AGUA, bevel=0.006))
pieza(caja("f_tapa", (w + 0.008, d + 0.008, 0.012), (0, 0, h + 0.004), M_BLANCO, bevel=0.005, seg=2))
# panel de control al frente (cara -y)
pieza(caja("f_panel", (w * 0.66, 0.004, h * 0.17), (0.0, -d / 2 - 0.003, h * 0.83), M_GRIS, bevel=0.004))
BOTONES = []
for i in range(5):
    x = (i - 2) * 0.021
    b = pieza(cil(f"f_boton{i}", 0.0072, 0.006, (x, -d / 2 - 0.006, h * 0.805), M_BOTON_ON if i == 4 else M_BOTON, n=20, rot=(math.pi / 2, 0, 0)))
    BOTONES.append(b)
    for k in range(3 if i in (0, 2, 4) else 0):
        pieza(esfera(f"f_punto{i}{k}", 0.0016, (x - 0.004 + k * 0.004, -d / 2 - 0.006, h * 0.875), M_BOTON_ON, sub=1))
# hueco frontal + rejilla
pieza(caja("f_hueco", (w * 0.86, 0.01, h * 0.6), (0, -d / 2 + 0.003, h * 0.34), M_FONDO, bevel=0.01))
pieza(caja("f_marco_s", (w * 0.86, 0.012, 0.01), (0, -d / 2 - 0.003, h * 0.64), M_BLANCO, bevel=0.003))
pieza(caja("f_marco_i", (w * 0.86, 0.012, 0.01), (0, -d / 2 - 0.003, h * 0.04), M_BLANCO, bevel=0.003))
GC = Vector((0, -d / 2 - 0.006, h * 0.34))
led = pieza(toro("f_led", 0.062, 0.004, GC + Vector((0, 0.004, 0)), M_LED, rot=(math.pi / 2, 0, 0)))
for R in (0.064, 0.046, 0.028):
    pieza(toro(f"f_anillo{R}", R, 0.0018, GC, M_REJILLA, rot=(math.pi / 2, 0, 0)))
for i in range(36):
    a = 2 * math.pi * i / 36
    rr = 0.038
    o = pieza(caja(f"f_radio{i}", (0.0016, 0.004, 0.052), (GC.x + rr * math.cos(a), GC.y, GC.z + rr * math.sin(a)), M_REJILLA,
                   rot=(0, -a + math.pi / 2, 0)))
# marco cuadrado redondeado de la rejilla
pieza(caja("f_rej_marco", (w * 0.8, 0.006, h * 0.56), (0, -d / 2 - 0.002, h * 0.34), mat("aro", (0.9, 0.92, 0.94), 0.35), bevel=0.02, seg=4))
pieza(cil("f_hub", 0.017, 0.012, GC + Vector((0, -0.003, 0)), M_REJILLA, n=28, rot=(math.pi / 2, 0, 0), smooth=True))
pieza(caja("f_hub_barra", (0.05, 0.004, 0.006), GC + Vector((0, -0.01, 0)), M_REJILLA, bevel=0.002))
# aspas (detrás de la rejilla)
ASPAS = vacio("aspas", GC + Vector((0, 0.01, 0)), (math.pi / 2, 0, 0)); ASPAS.parent = FAN
for i in range(5):
    a = 2 * math.pi * i / 5
    bl = caja(f"aspa{i}", (0.028, 0.055, 0.003), (0.032 * math.cos(a), 0.032 * math.sin(a), 0), M_ASPA, bevel=0.008, seg=2,
              rot=(0.35, 0, a - math.pi / 2))
    bl.parent = ASPAS
# correa de cuero (lado izquierdo, -x)
for k in range(9):
    a = math.pi * (k / 8)
    s = pieza(caja(f"f_correa{k}", (0.008, 0.016, 0.014), (-w / 2 - 0.004 - 0.022 * math.sin(a), 0, h * 0.78 + 0.03 * math.cos(a)), M_CUERO,
                   rot=(0, a - math.pi / 2, 0)))
pieza(cil("f_remache", 0.006, 0.004, (-w / 2 - 0.002, 0, h * 0.78), M_GRIS, n=16, rot=(0, math.pi / 2, 0)))
# hielos (caen al tanque)
HIELOS = [esfera(f"hielo{i}", 0.016, (0, 0, -5), M_HIELO, sub=1, esc=(1, 1, 0.9)) for i in range(4)]
for hi in HIELOS: hi.parent = FAN
# brisa: partículas que salen del enfriador hacia la cara
random.seed(7)
BRISA = []
for i in range(70):
    p = esfera(f"brisa{i}", 0.009, (0, 0, -5), M_BRISA, sub=1)
    BRISA.append((p, random.random(), random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.7, 1.3)))
# estela: anillos de aire
ONDAS = [toro(f"onda{i}", 0.06, 0.004, (0, 0, -5), M_BRISA, n=32) for i in range(4)]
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

def update(f):
    s = f / FPS
    # ── calor → fresco
    frio = ramp(s, t("brisa"), t("brisa") + 1.4)
    calor = 1 - frio
    BG.inputs[0].default_value = (*mix3((0.04, 0.05, 0.12), (0.12, 0.02, 0.01), calor), 1)
    BG.inputs[1].default_value = 1.0
    L_KEY.color = mix3((0.45, 0.6, 1.0), (1, 0.35, 0.12), calor); L_KEY.energy = lerp(90, 150, calor)
    L_FILL.color = mix3((0.3, 0.45, 1.0), (1, 0.2, 0.08), calor); L_FILL.energy = lerp(30, 45, calor)
    M_PARED.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.22, 0.3, 0.5), (0.6, 0.2, 0.1), calor), 1)
    M_SABANA.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix3((0.25, 0.45, 0.8), (0.75, 0.22, 0.12), calor), 1)
    M_VENTANA.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = lerp(1.2, 0.4, calor)
    # reloj: 3:17 → 3:18 en «y nada»
    cambio = s >= t("reloj") + 0.75
    dig.hide_render = cambio; dig2.hide_render = not cambio
    L_RELOJ.energy = 3 + 1.5 * math.sin(s * 6) * calor
    # ── persona: vueltas antes de la brisa, quieta y dormida después
    inq = cl(1 - frio) * (1 if s < t("brisa") + 0.6 else 0.0)
    giro = 0.0
    if t("vueltas") - 0.4 <= s < t("nada") + 0.5 or s < t("vueltas"):
        giro = 0.32 * math.sin((s - 0.0) * 3.2) * inq
    if t("nada") <= s < t("nada") + 0.6:          # se deja caer
        giro *= 1 - ramp(s, t("nada"), t("nada") + 0.5)
    PIV.rotation_euler = (0, giro, 0)
    PIV.location = (0.06 * math.sin(s * 3.2) * inq, 0.2, 0.62)
    # sábana destapada con el calor
    sabana.location = (0.0, lerp(-0.4, -0.55, calor), 0.58)
    # ojos: abiertos (bolitas) con calor, cerrados (líneas) dormido
    abiertos = s < t("brisa") + 1.0
    for o in (ojo_i, ojo_d): o.scale = (0.035, 0.01, 0.022 if abiertos else 0.006)
    # gotas de sudor
    for i, g in enumerate(GOTAS):
        ini = t("sudas") - 0.3 + i * 0.25 - (0 if s > 2 else 1.8)
        k = (s - ini) % 1.6 / 1.0
        visible = calor > 0.5 and s < t("brisa") + 0.5 and k < 1
        if visible:
            ang = i * 1.3
            base = PIV.matrix_world @ Vector((0.11 * math.cos(ang), 0.6 + 0.04 * math.sin(ang), 0.14))
            g.location = base + Vector((0.06 * math.cos(ang) * k, 0, -0.18 * k * k))
            g.scale = (1, 1, 1.4)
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
    # aspas
    vel = ramp(s, t("brisa") - 0.4, t("brisa") + 0.3)
    ASPAS.rotation_euler = (math.pi / 2, 0, -(s * 22 * vel + 0.4) if s >= t("brisa") - 0.4 else 0.4)
    # hielos: caen en «hielo»
    for i, hi in enumerate(HIELOS):
        k = ramp(s, t("hielo") - 0.35 + i * 0.1, t("hielo") + 0.15 + i * 0.1)
        if t("echas") - 0.2 <= s < t("tiene"):
            hi.location = Vector(((i - 1.5) * 0.03, (i % 2 - 0.5) * 0.03, lerp(0.55, h * 0.82, k)))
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
        sz = (0.6 + 1.4 * k) * apar * (1 - ramp(k, 0.8, 1.0))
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
    if s < t("vueltas") - 0.06:                 # GANCHO: del reloj rojo a la cama en llamas
        k = eout(ramp(s, 0.35, 2.0))
        tem = 0.004 * math.sin(s * 37) * (1 - k)
        pos = vlerp(reloj_c + Vector((0.05, -0.2, 0.015)), Vector((0.55, -1.9, 1.45)), k) + Vector((tem, 0, tem))
        obj = vlerp(reloj_c, Vector((-0.25, 0.45, 0.6)), k)
        CAM.lens = lerp(35, 30, k)
        mira(pos, obj)
    elif s < t("miras") - 0.1:                   # vueltas y sudor: plano medio alto
        k = ramp(s, t("vueltas"), t("miras"))
        mira(vlerp((0.35, -0.55, 1.65), (0.3, -0.45, 1.55), k), (0.0, 0.62, 0.62)); CAM.lens = 32
    elif s < t("nada") - 0.06:                   # mira el reloj: primer plano
        k = ramp(s, t("miras"), t("nada"))
        mira(reloj_c + vlerp((0.05, -0.32, 0.06), (0.04, -0.26, 0.05), k), reloj_c); CAM.lens = 40
    elif s < t("pon") - 0.06:                    # y nada: cara
        k = ramp(s, t("nada"), t("pon"))
        mira(vlerp((0.25, 0.05, 1.05), (0.22, 0.1, 1.0), k), (0.0, 0.8, 0.68)); CAM.lens = 35
    elif s < t("echas") - 0.06:                  # aparece el enfriador junto a la cama
        k = ramp(s, t("pon"), t("echas"))
        mira(vlerp((-0.75, -0.45, 1.0), (-0.78, -0.35, 0.95), k), FAN_MESA + Vector((0.0, 0.0, 0.2))); CAM.lens = 35
    elif s < t("brisa") - 0.06:                  # hielo al tanque: primer plano arriba
        k = ramp(s, t("echas"), t("brisa"))
        tope_fan = FAN_MESA + Vector((0, 0, h * 0.85 * 1.35))
        mira(tope_fan + vlerp((0.25, -0.62, 0.42), (0.22, -0.55, 0.38), k), tope_fan + Vector((0, 0, -0.06))); CAM.lens = 40
    elif s < t("tiene") - 0.06:                  # brisa hacia la cara, el cuarto se enfría
        k = ramp(s, t("brisa"), t("tiene"))
        mira(vlerp((-0.62, -0.85, 1.2), (-0.58, -0.72, 1.15), k), (-0.62, 0.7, 0.72)); CAM.lens = 26
    elif s < t("si") - 0.06:                     # toma de producto en estudio
        k = ramp(s, t("tiene"), t("si"))
        c0 = STU + Vector((0, 0, 0.25))
        mira(c0 + vlerp((0.1, -0.95, 0.16), (0.08, -0.85, 0.14), k), c0 + Vector((0, 0, 0.02))); CAM.lens = 40
    else:                                        # CTA: duerme fresco, regalo en la mesa
        k = ramp(s, t("si"), A["dur"])
        mira(vlerp((-0.75, -0.55, 1.05), (-0.75, -0.48, 1.0), k), (-0.98, 0.62, 0.72)); CAM.lens = 30

os.makedirs(SALIDA, exist_ok=True)
for f in FRAMES:
    sc.frame_set(f)
    update(f)
    sc.render.filepath = os.path.join(SALIDA, f"f{f:05d}.png")
    bpy.ops.render.render(write_still=True)
    print("CUADRO", f, flush=True)
