"""Escena «ventilador»: anuncio 3D de un mini enfriador de aire (ángulo: no poder dormir por el calor).
Mismo kit que el diorama animal: bloque flotante con estratos, piezas low-poly facetadas, cámara por tomas con corte seco, lente 60.

Dos bloques: D0 la habitación de noche (reloj 3:00, alguien que da vueltas, el enfriador llega a la mesita y la brisa calma la cama)
· D1 pedestal del producto para el llamado a la acción.

  Blender -b --factory-startup -P escena_ventilador.py -- <proyecto> <salida_dir> [--frames a-b] [--escala .5] [--samples 12] [--chequeo 1] [--camcheck 1]
"""
import math, random, sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from toon3d import Kit, clamp, seno, cub, back, rampa, lerp, pop, lin   # noqa: E402
from linea import Linea  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PROY, SAL = Path(argv[0]), Path(argv[1])
OPT = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
REQ = ["calor", "volteas", "sudas", "almohada", "agua", "hielo", "mini", "brisa", "cama", "vel", "luz", "cabe", "cta", "toca", "hoy"]
LN = Linea(PROY); E = LN.eventos(REQ); NF = LN.nf
k = Kit(OPT, cielo="#101C3B", sol_dir=(-.35, -.8, 1.0))
sc = k.sc; sc.render.use_freestyle = False
sc.eevee.taa_render_samples = int(OPT.get("samples", 12))
SOL = bpy.data.lights["sol"]; SOL.energy = 1.6; SOL.angle = math.radians(6)
WORLD = sc.world.node_tree.nodes["Background"]; WORLD.inputs[1].default_value = 1.0
R = random.Random(7)
OX0, OX1 = 0.0, 200.0


def W(n): return E[n]


# ------------------------------------------------------------ materiales
def low(nombre, hexc):
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; n = m.node_tree.nodes; n.clear()
    out = n.new("ShaderNodeOutputMaterial"); dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs[0].default_value = (*lin(hexc), 1)
    m.node_tree.links.new(dif.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(hexc), 1); k.MATS[nombre] = m; return m


def plastico(nombre, hexc, rough=.32, emis=None):
    """Plástico del producto: Principled con reflejo especular suave."""
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*lin(hexc), 1); p.inputs["Roughness"].default_value = rough
    try: p.inputs["Specular IOR Level"].default_value = .45
    except Exception: pass
    if emis:
        p.inputs["Emission Color"].default_value = (*lin(emis), 1); p.inputs["Emission Strength"].default_value = 0.0
    m.diffuse_color = (*lin(hexc), 1); k.MATS[nombre] = m; return m


def luzmat(nombre, hexc, fuerza=3.0, alfa=1.0):
    return k.plano(nombre, hexc, fuerza, alfa)


def set_emision(m, hexc, fuerza):
    n = m.node_tree.nodes.get("Emission")
    if n: n.inputs[0].default_value = (*lin(hexc), 1); n.inputs[1].default_value = fuerza


def obj(nombre, me, mat):
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o


def vacio(nombre, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(nombre, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; e.rotation_mode = 'XYZ'; return e


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, bisel=True, parent=None, ancho=.02):
    o = k.caja(nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=False)
    if bisel:
        w = min(ancho, min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) * .45)
        if w > .002:
            m = o.modifiers.new("bisel", 'BEVEL'); m.width = w; m.segments = 3; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)
    if parent is not None:
        o.parent = parent
    return o


def bola(nombre, r, mat, esc=(1, 1, 1), sub=1, loc=(0, 0, 0), parent=None, jit=.08, liso=False):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); rj = random.Random(hash(nombre) & 0xffff)
    for v in bm.verts: v.co *= 1 + rj.uniform(-jit, jit)
    if liso:
        for f_ in bm.faces: f_.smooth = True
    bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.scale = esc; o.location = loc; o.parent = parent; return o


def loft(nombre, anillos, mat, lados=8, jit=.02, parent=None):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); filas = []; pts = [Vector(a[:3]) for a in anillos]; rj = random.Random(hash(nombre) & 0xffff)
    for i, a in enumerate(anillos):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        v = t.cross(u).normalized(); u = v.cross(t).normalized(); ry, rz = a[3], a[4]; fila = []
        for j in range(lados):
            an = 2 * math.pi * (j + .5 * (i % 2)) / lados; jj = 1 + rj.uniform(-jit, jit) * (0 < i < len(anillos) - 1)
            fila.append(bm.verts.new(pts[i] + v * (ry * jj * math.cos(an)) + u * (rz * jj * math.sin(an))))
        filas.append(fila)
    for A, B in zip(filas, filas[1:]):
        for j in range(lados):
            j2 = (j + 1) % lados
            try: bm.faces.new((A[j], A[j2], B[j2], B[j]))
            except ValueError: pass
    bm.faces.new(list(reversed(filas[0]))); bm.faces.new(filas[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.parent = parent; return o


def cil(nombre, x, y, z, r, h, mat, seg=24, eje="z", liso=True, parent=None):
    o = k.cil(nombre, x, y, z, r, h, mat, seg=seg, eje=eje)
    if not liso:
        for f_ in o.data.polygons: f_.use_smooth = False
    if parent is not None: o.parent = parent
    return o


def anillo(nombre, r0, r1, grosor, mat, seg=48, parent=None, loc=(0, 0, 0)):
    """Aro plano en el plano XZ (eje = y)."""
    pf = [(r0, 0), (r1, 0), (r1, grosor), (r0, grosor), (r0, 0)]
    o = k.revolver(nombre, pf, mat, seg=seg); o.rotation_euler = (math.pi / 2, 0, 0); o.location = loc; o.parent = parent; return o


def texto3d(nombre, s, mat, tam=.2, ext=.01, parent=None, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new(nombre, 'FONT'); cu.body = s; cu.size = tam; cu.extrude = ext; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(nombre, cu); sc.collection.objects.link(o); cu.materials.append(mat); o.location = loc; o.rotation_euler = rot; o.parent = parent; return o


def ver(o, v):
    o.hide_render = not v; o.hide_viewport = not v
    for ch in o.children_recursive: ch.hide_render = not v; ch.hide_viewport = not v


# ------------------------------------------------------------ el producto (unidad: alto ≈ 2.05; frente = −y; origen abajo al centro)
def enfriador(nm, s=1.0):
    root = vacio(nm); root.scale = (s, s, s)
    blanco = plastico("pl_blanco", "#F3F5F8", .3); gris = plastico("pl_gris", "#DCE2E8", .18); panel = plastico("pl_panel", "#E9EDF1", .25)
    rejilla = plastico("pl_rejilla", "#FAFBFC", .35); aspa = plastico("pl_aspa", "#C9D2DB", .3); cuero = low("cuero", "#A8743F")
    caja(f"{nm}_cuerpo", -.8, -.52, 0, .8, .52, 1.45, blanco, parent=root, ancho=.12)
    caja(f"{nm}_tanque", -.77, -.49, 1.42, .77, .49, 1.93, gris, parent=root, ancho=.06)
    caja(f"{nm}_tapa", -.8, -.52, 1.9, .8, .52, 2.06, blanco, parent=root, ancho=.06)
    caja(f"{nm}_boca", -.32, -.22, 2.05, .32, .22, 2.075, plastico("pl_boca", "#C3CCD6", .3), parent=root, ancho=.01)
    caja(f"{nm}_panel", -.56, -.515, 1.5, .56, -.49, 1.86, panel, parent=root, ancho=.04)
    botones, leds = [], []
    for j in range(5):
        x = -.4 + .2 * j
        b = cil(f"{nm}_bot{j}", x, -.53, 1.6, .065, .04, blanco, seg=20, eje="y", parent=root); botones.append(b)
        cil(f"{nm}_ico{j}", x, -.552, 1.6, .025, .006, plastico("pl_ico", "#8D99A6", .4), seg=12, eje="y", parent=root)
    for j in range(3):
        m = luzmat(f"led_{nm}{j}", "#9AA6B2", 0.0)
        l = cil(f"{nm}_led{j}", -.3 + .3 * j, -.52, 1.78, .02, .01, m, seg=10, eje="y", parent=root); leds.append((l, m))
    # rejilla frontal
    caja(f"{nm}_marco", -.66, -.545, .14, .66, -.5, 1.34, plastico("pl_marco", "#E7EBEF", .3), parent=root, ancho=.1)
    glow = luzmat(f"glow_{nm}", "#7FD8FF", 0.0)
    disco = cil(f"{nm}_glow", 0, -.552, .74, .54, .004, glow, seg=40, eje="y", parent=root)
    aspas = vacio(f"{nm}_aspas", (0, -.58, .74), root)
    for j in range(5):
        a = vacio(f"{nm}_ap{j}", (0, 0, 0), aspas); a.rotation_euler = (0, 2 * math.pi * j / 5, 0)
        o = caja(f"{nm}_aspa{j}", -.11, -.012, .1, .11, .012, .47, aspa, parent=a, ancho=.01); o.rotation_euler = (0, .0, 0)
        o.rotation_mode = 'XYZ'; o.rotation_euler = (0, .25, .5)
    cil(f"{nm}_eje", 0, -.6, .74, .1, .06, blanco, seg=20, eje="y", parent=root)
    anillo(f"{nm}_aro", .5, .56, .05, rejilla, parent=root, loc=(0, -.61, .74))
    anillo(f"{nm}_aro2", .3, .33, .04, rejilla, parent=root, loc=(0, -.62, .74))
    for j in range(28):
        a = 2 * math.pi * j / 28; c, s_ = math.cos(a), math.sin(a)
        pv = vacio(f"{nm}_bp{j}", (0, -.65, .74), root); pv.rotation_euler = (0, a, 0)
        caja(f"{nm}_bar{j}", -.009, -.02, .12, .009, .02, .52, rejilla, parent=pv, bisel=False)
    cil(f"{nm}_tapon", 0, -.66, .74, .13, .03, rejilla, seg=24, eje="y", parent=root)
    # asa de cuero a la izquierda
    pts = [(-.8 - .02, 0, 1.52), (-.86, 0, 1.62), (-.92, 0, 1.75), (-.86, 0, 1.88), (-.8 - .02, 0, 1.92)]
    asa = k.tubo(f"{nm}_asa", pts, .045, cuero); asa.parent = root; asa.data.bevel_resolution = 1
    for p in asa.data.splines[0].points: pass
    # patitas
    for sx in (-1, 1):
        for sy in (-1, 1): caja(f"{nm}_pata{sx}{sy}", sx * .62 - .06, sy * .34 - .06, -.03, sx * .62 + .06, sy * .34 + .06, .01, plastico("pl_pata", "#B9C2CC", .5), parent=root, ancho=.01)
    return dict(root=root, aspas=aspas, glow=glow, disco=disco, botones=botones, leds=leds, s=s)


def a_mundo(F, local):
    bpy.context.view_layer.update(); return F["root"].matrix_world @ Vector(local)


# ------------------------------------------------------------ D0: habitación flotante
S = 3.6
for i, (c, z1, z0) in enumerate((("#A8714A", 0, -.14), ("#8E6A45", -.14, -.55), ("#6E5848", -.55, -1.0), ("#584C44", -1.0, -1.45))):
    caja(f"sl_D0{i}", OX0 - S, -S, z0, OX0 + S, S, z1, low(f"suelo{i}", c), bisel=False)
for j in range(9):                                 # tablas del piso
    x = OX0 - S + .8 * j
    caja(f"sl_tabla{j}", x + .01, -S + .01, -.002, x + .79, S - .01, .004, low("tabla" + str(j % 3), ("#AE774E", "#A26C45", "#B47F55")[j % 3]), bisel=False)
mpared = low("pared", "#D9C3B0"); mpared2 = low("pared2", "#CDB39E"); mzoc = low("zocalo", "#F0E6DA")
caja("mu_pared_f", OX0 - S, S - .2, 0, OX0 + S, S, 3.2, mpared, bisel=False)
caja("mu_pared_i", OX0 - S, -S, 0, OX0 - S + .2, S, 3.2, mpared2, bisel=False)
caja("mu_zoc_f", OX0 - S + .2, S - .23, 0, OX0 + S, S - .2, .12, mzoc, bisel=False)
# ventana con luna (pared del fondo)
caja("mu_vent_m", OX0 + 1.3, S - .24, 1.35, OX0 + 3.0, S - .2, 2.75, low("marco_v", "#F4EEE6"), ancho=.03)
VID = luzmat("vidrio_noche", "#1A2A55", 1.0)
caja("mu_vent_v", OX0 + 1.4, S - .245, 1.45, OX0 + 2.9, S - .235, 2.65, VID, bisel=False)
caja("mu_vent_c", OX0 + 2.12, S - .26, 1.45, OX0 + 2.18, S - .24, 2.65, low("marco_v", "#F4EEE6"), bisel=False)
LUNA = bola("mu_luna", .17, luzmat("luna", "#FFF4C8", 2.2), (1, .2, 1), 2, (OX0 + 2.55, S - .25, 2.32), jit=0)
for j in range(7):
    bola(f"mu_estrella{j}", .025, luzmat("estrella", "#FFFFFF", 3.0), (1, .2, 1), 1, (OX0 + 1.5 + R.uniform(0, 1.3), S - .25, 1.6 + R.uniform(0, .95)), jit=0)
# cuadro y tapete
caja("mu_cuadro", OX0 - 1.4, S - .24, 1.75, OX0 - .2, S - .2, 2.45, low("cuadro_m", "#7A5236"), ancho=.03)
caja("mu_cuadro_l", OX0 - 1.32, S - .245, 1.83, OX0 - .28, S - .235, 2.37, low("cuadro_l", "#5E8FA3"), bisel=False)
bola("mu_cuadro_s", .12, low("cuadro_s", "#F1C35A"), (1, .2, 1), 1, (OX0 - .55, S - .25, 2.2), jit=0)
caja("mu_tapete", OX0 - 2.0, -1.1, .004, OX0 + 1.2, .9, .03, low("tapete", "#D98F5B"), ancho=.01)
# cama (cabecera contra el fondo, a lo largo de y)
BX, BW = -0.9, 1.7         # centro x, ancho
madera = low("madera", "#7A5236"); madera2 = low("madera2", "#6A4630")
caja("mu_cab", OX0 + BX - BW / 2 - .08, S - .34, 0, OX0 + BX + BW / 2 + .08, S - .2, 1.25, madera, ancho=.04)
caja("mu_base", OX0 + BX - BW / 2 - .05, .9, .12, OX0 + BX + BW / 2 + .05, S - .34, .42, madera2, ancho=.04)
for sx in (-1, 1):
    caja(f"mu_patacama{sx}", OX0 + BX + sx * (BW / 2 - .05) - .07, .92, 0, OX0 + BX + sx * (BW / 2 - .05) + .07, 1.06, .12, madera2, ancho=.01)
caja("mu_pie", OX0 + BX - BW / 2 - .08, .82, 0, OX0 + BX + BW / 2 + .08, .96, .72, madera, ancho=.04)
caja("cm_colchon", OX0 + BX - BW / 2 + .02, .97, .42, OX0 + BX + BW / 2 - .02, S - .36, .64, low("colchon", "#F1EEE8"), ancho=.06)
ALM = caja("cm_almohada", OX0 + BX - .55, S - 1.0, .64, OX0 + BX + .55, S - .45, .82, low("almohada", "#F7F4EE"), ancho=.09)
ALM_H = caja("cm_almohada_h", OX0 + BX - .57, S - 1.02, .63, OX0 + BX + .57, S - .43, .84, luzmat("almohada_calor", "#FF5A1F", 1.6, .0), ancho=.09)
# persona bajo la cobija (grupo que rueda sobre el eje y)
PER = vacio("pe_root", (OX0 + BX, 2.0, .64))
cob = low("cobija", "#4F8FB0"); cob2 = low("cobija2", "#3F7896")
loft("pe_cuerpo", [(0, 1.05, .02, .3, .12), (0, .7, .17, .34, .22), (0, .1, .2, .36, .23), (0, -.5, .16, .3, .2), (0, -.95, .07, .24, .12)], cob, 9, .04, PER)
caja("cm_cobija", OX0 + BX - BW / 2 + .03, .98, .64, OX0 + BX + BW / 2 - .03, 2.75, .7, cob2, ancho=.03)
CAB = vacio("pe_cab", (0, 1.15, .22), PER)
piel = low("piel", "#C98E6A"); pelo = low("pelo", "#2B1D16")
bola("pe_cara", .19, piel, (1, 1.05, .95), 2, (0, 0, 0), CAB, .03)
bola("pe_pelo", .2, pelo, (1.05, .95, .9), 2, (0, .09, .07), CAB, .04)
bola("pe_nariz", .04, piel, (1, 1, 1), 1, (0, -.06, -.19), CAB, .0)
for sx in (-1, 1):
    caja(f"pe_ojo{sx}", sx * .075 - .035, -.11, -.17, sx * .075 + .035, -.05, -.155, low("ojo", "#2A1A14"), bisel=False, parent=CAB)
# mesita de noche y reloj
NX, NY = OX0 + .55, S - .62
caja("mu_mesita", NX - .38, NY - .34, 0, NX + .38, NY + .34, .62, low("mesita", "#8A5B3A"), ancho=.03)
caja("mu_cajon", NX - .3, NY - .35, .3, NX + .3, NY - .335, .5, low("cajon", "#9C6A47"), ancho=.01)
cil("mu_jalador", NX, NY - .36, .4, .03, .03, low("jalador", "#E0C27A"), seg=10, eje="y")
RELOJ = vacio("rl_root", (NX + .2, NY - .02, .62))
caja("rl_caja", -.13, -.07, 0, .13, .07, .15, low("reloj", "#25272E"), parent=RELOJ, ancho=.02)
caja("rl_pant", -.11, -.075, .025, .11, -.07, .125, luzmat("reloj_p", "#120708", 1.0), bisel=False, parent=RELOJ)
DIG_M = luzmat("digitos", "#FF2A1A", 5.0)
DIG = texto3d("rl_dig", "3:00", DIG_M, .085, .002, RELOJ, (0, -.078, .076))
# calor: ondas que suben de la cama
CAL_M = luzmat("calor_onda", "#FF7A2E", 1.8, .55)
ONDAS = [k.tubo(f"fx_onda{j}", [(0, 0, 0), (0, 0, 1)], .012, CAL_M, linea=False) for j in range(5)]
GOTA_M = plastico("gota", "#7FD0FF", .05)
GOTAS = [bola(f"fx_gota{j}", .035, GOTA_M, (1, 1, 1.5), 1, (0, 0, 0), jit=0, liso=True) for j in range(6)]
# Zzz
Z_M = luzmat("zzz", "#FFFFFF", 2.0)
ZZ = [texto3d(f"fx_z{j}", "Z", Z_M, .3 - .06 * j, .03) for j in range(3)]
for o in ZZ: o.data.bevel_depth = .008; o.data.offset = .006
# luces
CALOR = bpy.data.lights.new("calor", 'POINT'); CALOR.energy = 0; CALOR.color = (1, .45, .2); CALOR.shadow_soft_size = 1.5
LC = bpy.data.objects.new("calor", CALOR); sc.collection.objects.link(LC); LC.location = (OX0 + BX, 2.2, 2.2)
FRESCA = bpy.data.lights.new("fresca", 'POINT'); FRESCA.energy = 0; FRESCA.color = (.55, .85, 1); FRESCA.shadow_soft_size = .4
LF = bpy.data.objects.new("fresca", FRESCA); sc.collection.objects.link(LF)
RELLENO = bpy.data.lights.new("relleno", 'AREA'); RELLENO.energy = 180; RELLENO.size = 5; RELLENO.color = (.75, .82, 1)
LR = bpy.data.objects.new("relleno", RELLENO); sc.collection.objects.link(LR); LR.location = (OX0 + 1.5, -4.5, 4.5); LR.rotation_euler = (math.radians(55), 0, math.radians(18))
# el enfriador de la mesita
FAN = enfriador("fan", .2); FAN_POS = Vector((NX - .12, NY - .02, .627)); FAN_RUMBO = -.45
HIELOS = [caja(f"fx_hielo{j}", -.05, -.05, -.05, .05, .05, .05, plastico("hielo", "#D8F3FF", .05), ancho=.02) for j in range(3)]
# brisa (bolitas de niebla)
NIE_M = luzmat("niebla", "#E8F7FF", 1.2, .45)
NIEBLA = [bola(f"fx_nie{j}", 1, NIE_M, (1, 1, 1), 1, (0, 0, -30), jit=.1) for j in range(46)]
for o in NIEBLA: o.scale = (.001,) * 3

# ------------------------------------------------------------ D1: pedestal del producto (llamado a la acción)
caja("d1_ped1", OX1 - 2.6, -2.6, -.6, OX1 + 2.6, 2.6, 0, low("ped1", "#E9EEF4"), ancho=.25)
caja("d1_ped2", OX1 - 2.45, -2.45, -1.2, OX1 + 2.45, 2.45, -.6, low("ped2", "#9DB7D0"), ancho=.2)
caja("d1_ped3", OX1 - 2.3, -2.3, -1.6, OX1 + 2.3, 2.3, -1.2, low("ped3", "#6F8EAD"), ancho=.15)
ARO_M = luzmat("aro_cta", "#6FE0FF", 2.5)
cil("d1_aro", OX1, 0, .01, 1.75, .02, ARO_M, seg=64)
cil("d1_aro_in", OX1, 0, .015, 1.68, .02, low("ped1", "#E9EEF4"), seg=64)
HERO = enfriador("hero", 1.0); HERO["root"].location = (OX1, 0, .05)
BOK = []
for j in range(16):
    a = R.uniform(0, 2 * math.pi); BOK.append(bola(f"d1_bok{j}", R.uniform(.25, .6), luzmat(f"bok{j % 3}", ("#3FA9F5", "#7FE3FF", "#C6F1FF")[j % 3], 2.0, .5), (1, 1, 1), 2,
                                                  (OX1 + R.uniform(-9, 9), R.uniform(12, 22), R.uniform(-4, 9)), jit=0))
HIELOS1 = [caja(f"d1_hielo{j}", OX1 - .22, -.22, -30.22, OX1 + .22, .22, -29.78, plastico("hielo", "#D8F3FF", .05), ancho=.06) for j in range(4)]
NIEBLA1 = [bola(f"d1_nie{j}", 1, NIE_M, (1, 1, 1), 1, (OX1, 0, -30), jit=.1) for j in range(30)]
for o in NIEBLA1: o.scale = (.001,) * 3
KEY1 = bpy.data.lights.new("key1", 'AREA'); KEY1.energy = 0; KEY1.size = 4; KEY1.color = (.85, .93, 1)
LK1 = bpy.data.objects.new("key1", KEY1); sc.collection.objects.link(LK1); LK1.location = (OX1 - 3, -6, 5); LK1.rotation_euler = (math.radians(50), 0, math.radians(-28))
RIM1 = bpy.data.lights.new("rim1", 'AREA'); RIM1.energy = 0; RIM1.size = 3; RIM1.color = (.4, .8, 1)
LR1 = bpy.data.objects.new("rim1", RIM1); sc.collection.objects.link(LR1); LR1.location = (OX1 + 3.5, 4, 4); LR1.rotation_euler = (math.radians(-50), 0, math.radians(140))

# ------------------------------------------------------------ cámara por tomas (corte seco)
TOMAS = []
def toma(f0, f1, mira, az, el, d30, lente=60, mira2=None, az2=None, el2=None, d2=None):
    TOMAS.append(dict(f0=int(f0), f1=int(f1), m=Vector(mira), az=az, el=el, d=d30, l=lente, m2=Vector(mira2 or mira),
                      az2=az if az2 is None else az2, el2=el if el2 is None else el2, d2=d30 if d2 is None else d2))


RL = Vector((NX + .2, NY - .02, .7)); HEAD = Vector((OX0 + BX, 3.15, .9)); FANC = FAN_POS + Vector((0, 0, .2))
toma(0, W("calor"), RL + Vector((0, 0, .0)), 8, 6, .62, d2=.5)
toma(W("calor"), W("volteas"), Vector((OX0 - .2, 1.6, .9)), 22, 30, 6.4, az2=26, d2=5.9)
toma(W("volteas"), W("agua"), HEAD + Vector((0, -.35, -.05)), -14, 46, 1.9, az2=-8, d2=1.65)
toma(W("agua"), W("mini"), FANC + Vector((0, 0, .1)), -14, 34, 1.35, d2=1.2)
toma(W("mini"), W("brisa"), FANC + Vector((0, 0, .1)), -26, 9, 1.15, az2=-22, d2=1.05)
toma(W("brisa"), W("vel"), Vector((OX0 - .35, 2.35, .85)), 30, 26, 4.2, az2=34, d2=3.9)
toma(W("vel"), W("luz"), FAN_POS + Vector((0, 0, .44)), -24, 14, .62, d2=.56)
toma(W("luz"), W("cabe"), Vector((OX0 - .1, 2.6, 1.0)), -8, 22, 3.6, az2=-4, d2=3.3)
toma(W("cabe"), W("cta"), Vector((NX, NY, .62)), 4, 18, 1.75, az2=8, d2=1.6)
toma(W("cta"), NF + 1, Vector((OX1, 0, 2.1)), -18, 12, 7.4, az2=-10, d2=6.9)


def camara(f):
    t = next((q for q in TOMAS if q["f0"] <= f < q["f1"]), TOMAS[-1]); u = seno(rampa(f, t["f0"], t["f1"] - t["f0"]))
    m = t["m"].lerp(t["m2"], u); az = lerp(t["az"], t["az2"], u); el = lerp(t["el"], t["el2"], u); d30 = lerp(t["d"], t["d2"], u); lente = t["l"]
    d = d30 * lente / 30; a, e = math.radians(az), math.radians(el)
    k.cam.location = m + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    k.cam.rotation_euler = (m - k.cam.location).to_track_quat('-Z', 'Y').to_euler(); k.cam_d.lens = lente; k.cam_d.clip_start = .02


# ------------------------------------------------------------ actualizar
def clima(u):
    """u = 0 calor (noche roja) · 1 fresco (noche azul)."""
    c = [lerp(a, b, u) for a, b in zip(lin("#3A1424"), lin("#0E1D3D"))]
    WORLD.inputs[0].default_value = (*c, 1)
    SOL.color = tuple(lerp(a, b, u) for a, b in zip((1, .62, .45), (.62, .76, 1.0))); SOL.energy = lerp(1.5, 1.7, u)
    RELLENO.color = tuple(lerp(a, b, u) for a, b in zip((1, .7, .55), (.72, .82, 1.0)))
    CALOR.energy = lerp(260, 0, u)


def hsv(h):
    import colorsys; r, g, b = colorsys.hsv_to_rgb(h % 1, .65, 1); return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))


def pon_fan(F, f, pos, rumbo, vel, glow_col, glow_f):
    F["root"].location = pos; F["root"].rotation_euler = (0, 0, rumbo)
    F["aspas"].rotation_euler = (0, vel, 0)
    set_emision(F["glow"], glow_col, glow_f)


ANG = {"a": 0.0, "f": -1}


def angulo_aspas(f, encendido, nivel):
    """Ángulo acumulado (función pura del cuadro: se integra desde 0)."""
    a = 0.0
    for q in range(int(f)):
        if q >= encendido: a += (.35, .5, .75, 1.05)[nivel(q)]
    return a


def nivel(q):
    if q < W("vel"): return 1
    if q < W("vel") + 8: return 1
    if q < W("vel") + 16: return 2
    return 3


def update(f):
    camara(f)
    # clima: calor hasta «siente», luego fresco
    u = seno(rampa(f, W("brisa") - 2, 22)) if f < W("cta") else 1.0
    clima(u)
    # reloj: el dígito late
    lat = .5 + .5 * math.sin(f * .35)
    set_emision(DIG_M, "#FF2A1A", 4 + 3 * lat if f < W("brisa") else 3.5)
    # persona: da vueltas con calor, quieta y en paz con la brisa
    calma = seno(rampa(f, W("cama"), 14))
    fuerza = (.16 + .2 * seno(rampa(f, W("volteas"), 6))) * (1 - calma) if f < W("cama") + 14 else 0
    giro = fuerza * math.sin(f * .21) + .25 * (1 - calma) * math.sin(f * .07) * (f >= W("volteas"))
    PER.rotation_euler = (0, giro, 0); CAB.rotation_euler = (-math.pi / 2 + .25, 0, -giro * 1.4 + .3 * (1 - calma) * math.sin(f * .13))
    # almohada que «quema»
    q = seno(rampa(f, W("almohada"), 6)) * (1 - seno(rampa(f, W("brisa"), 12)))
    k.alfa(ALM_H.data.materials[0], .55 * q * (.75 + .25 * math.sin(f * .5)))
    # ondas de calor
    vis_on = f < W("brisa") + 14
    for j, o in enumerate(ONDAS):
        o.hide_render = not vis_on; o.hide_viewport = not vis_on
        if vis_on:
            x0 = OX0 + BX - .7 + .35 * j; y0 = 3.05 + .08 * (j % 2); sube = ((f * .02 + j * .21) % 1)
            a_ = 1 - seno(rampa(f, W("brisa"), 14))
            pts = [(x0 + .06 * math.sin(f * .2 + i * 1.3 + j), y0, 1.05 + sube * .4 + i * .1 * a_) for i in range(8)]
            k.puntos(o, pts)
    # gotas de sudor
    vis_g = W("sudas") <= f < W("brisa")
    for j, o in enumerate(GOTAS):
        o.hide_render = not vis_g; o.hide_viewport = not vis_g
        if vis_g:
            t = ((f - W("sudas")) / 16 + j / 6) % 1; c = CAB.matrix_world.translation
            o.location = (c.x + (j - 2.5) * .07, c.y - .05 + .03 * (j % 2), c.z + .2 - .35 * t * t); s_ = .7 + .3 * math.sin(j)
            o.scale = (s_, s_, s_ * 1.4)
    # Zzz
    for j, o in enumerate(ZZ):
        v = W("cama") + 6 + j * 5 <= f < W("vel")
        o.hide_render = not v; o.hide_viewport = not v
        if v:
            t = ((f - W("cama") - j * 5) / 40) % 1; c = HEAD
            o.location = (c.x + .25 + .25 * t + .12 * j, c.y - .25, c.z + .35 + .5 * t + .18 * j); o.rotation_euler = (math.pi / 2, 0, math.radians(-30))
    # el enfriador: cae a la mesita en «ponle»
    hay = f >= W("agua") - 6
    ver(FAN["root"], hay)
    if hay:
        cae = rampa(f, W("agua") - 6, 12); z = .627 + 2.4 * (1 - cae) ** 2
        sq = 1 + .12 * math.sin(clamp((f - W("agua") - 6) / 6) * math.pi) * (f >= W("agua") + 6)
        FAN["root"].scale = (.2 * (1 + (sq - 1) * .5), .2 * (1 + (sq - 1) * .5), .2 / sq)
        on = W("mini")
        ang = angulo_aspas(f, on, nivel)
        if f < W("luz"): col, gf = "#7FD8FF", (1.6 * seno(rampa(f, on, 8)) if f >= on else 0)
        else: col, gf = hsv((f - W("luz")) / 36), 4.0
        pon_fan(FAN, f, FAN_POS + Vector((0, 0, z - .62)), FAN_RUMBO, ang, col, gf)
        FRESCA.energy = (25 if f >= on else 0) + (45 if f >= W("luz") else 0)
        if f >= W("luz"):
            import colorsys; r_, g_, b_ = colorsys.hsv_to_rgb(((f - W("luz")) / 36) % 1, .6, 1); FRESCA.color = (r_, g_, b_)
        else: FRESCA.color = (.55, .85, 1)
        LF.location = a_mundo(FAN, (0, -5.5, 3.5))
        # botones: se hunden uno por velocidad
        for j, b in enumerate(FAN["botones"]):
            pres = 0
            if j < 3:
                fp = W("vel") + 8 * j; pres = math.exp(-((f - fp - 2) / 2.2) ** 2) if f >= fp - 2 else 0
            b.location.y = -.53 + .025 * pres
        for j, (l, m) in enumerate(FAN["leds"]):
            on_ = f >= W("vel") + 8 * j if f >= W("vel") else (f >= on and j == 0)
            set_emision(m, "#5FE3FF" if on_ else "#9AA6B2", 5 if on_ else 0)
    else:
        FRESCA.energy = 0
    # hielos que caen al tanque
    for j, o in enumerate(HIELOS):
        f0 = W("hielo") - 2 + j * 4; v = f0 <= f < f0 + 9
        o.hide_render = not v; o.hide_viewport = not v
        if v:
            t = (f - f0) / 9; top = a_mundo(FAN, ((j - 1) * .15, 0, 2.08))
            o.location = top + Vector((0, 0, .7 * (1 - t) ** 1.6)); o.rotation_euler = (t * 3 + j, t * 2, j)
    # niebla hacia la cama
    on = W("mini"); vis_n = f >= on and f < W("cta")
    origen = a_mundo(FAN, (0, -.75, .74)) if hay else Vector((0, 0, -50)); dest = HEAD + Vector((.15, -.45, -.1))
    fuerza_n = seno(rampa(f, on, 10)) * (.55 + .45 * seno(rampa(f, W("brisa"), 10)))
    for j, o in enumerate(NIEBLA):
        if not vis_n or not hay: o.scale = (.001,) * 3; continue
        t = ((f - on) * (.018 + .006 * (j % 4)) + j / len(NIEBLA)) % 1
        alcance = .35 + .65 * seno(rampa(f, W("brisa"), 16))
        tt = t * alcance; ctrl = origen.lerp(dest, .5) + Vector((0, 0, .35))
        p = (1 - tt) ** 2 * origen + 2 * (1 - tt) * tt * ctrl + tt ** 2 * dest
        p += Vector((.06 * math.sin(j * 3.1 + f * .1), .06 * math.cos(j * 1.7 + f * .08), .05 * math.sin(j + f * .12))) * (.3 + tt)
        r_ = (.025 + .07 * tt) * fuerza_n * math.sin(math.pi * clamp(t * 1.05))
        o.location = p; o.scale = (max(r_, .001),) * 3
    # ---- D1: héroe del llamado a la acción
    KEY1.energy = 0; RIM1.energy = 0
    if f >= W("cta"):
        g = (f - W("cta")); KEY1.energy = 900; RIM1.energy = 600
        HERO["root"].rotation_euler = (0, 0, math.radians(-14 + 18 * math.sin(g * .035)))
        HERO["root"].location = (OX1, 0, .05 + .03 * math.sin(g * .09))
        HERO["aspas"].rotation_euler = (0, g * .9, 0)
        set_emision(HERO["glow"], hsv(g / 50) if f >= W("toca") else "#7FD8FF", 3.5)
        for j, (l, m) in enumerate(HERO["leds"]): set_emision(m, "#5FE3FF", 5)
        set_emision(ARO_M, "#6FE0FF", 2.2 + 1.2 * math.sin(g * .3))
        for j, o in enumerate(HIELOS1):
            a = g * .03 + j * math.pi / 2; o.location = (OX1 + 2.0 * math.cos(a), 1.2 + 1.0 * abs(math.sin(a)), 1.3 + .35 * math.sin(a * 2 + j))
            o.rotation_euler = (g * .02 + j, g * .03, j)
        org = a_mundo(HERO, (0, -.75, .74))
        for j, o in enumerate(NIEBLA1):
            t = (g * .02 + j / len(NIEBLA1)) % 1
            o.location = org + Vector((.7 * math.sin(j * 2.3) * t, -3.2 * t, .5 * math.cos(j * 1.3) * t)); r_ = (.05 + .18 * t) * math.sin(math.pi * t); o.scale = (max(r_, .001),) * 3


# ============================================================ chequeo / camcheck / render
if OPT.get("chequeo") == "1":
    aa = lambda p: (lambda o: o.name.startswith(p))
    grupos = dict(fan=aa("fan_"), reloj=aa("rl_"), mesa=lambda o: o.name in ("mu_mesita",), hero=aa("hero_"), ped=aa("d1_ped1"), hielo=aa("d1_hielo"))
    pares = [("fan", "reloj"), ("hero", "hielo"), ("fan", "mesa")]
    k.chequeo(NF, update, grupos, pares, int(OPT.get("muestras", 30)), PROY / "choques.json", [])
elif OPT.get("camcheck"):
    malos = {}
    for f in range(0, NF, 2):
        sc.frame_set(f); update(f); bpy.context.view_layer.update(); c = k.cam.matrix_world.translation
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render and not o.name.startswith(("fx_", "d1_bok", "d1_nie", "mu_estrella")):
                bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
                if all(min(v[i] for v in bb) - .02 <= c[i] <= max(v[i] for v in bb) + .02 for i in range(3)): malos.setdefault(o.name, []).append(f)
    print("CAMARA DENTRO:", len(malos)); [print(" ", n, v[:8]) for n, v in malos.items()]
else:
    k.render(NF, SAL, update)
