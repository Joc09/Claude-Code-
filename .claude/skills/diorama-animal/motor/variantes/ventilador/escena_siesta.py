"""Escena «siesta»: anuncio 3D del mini enfriador a la 1 de la tarde (ángulo: el calor no te deja tomar la siesta).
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
REQ = ["siesta", "abanicas", "sudas", "horno", "agua", "hielo", "mini", "brisa", "sofa2", "vel", "luz", "cabe", "cta", "toca", "hoy"]
LN = Linea(PROY); E = LN.eventos(REQ); NF = LN.nf
k = Kit(OPT, cielo="#F2B062", sol_dir=(-.35, -.8, 1.0))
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


# ------------------------------------------------------------ D0: sala flotante a la 1 de la tarde
S = 3.6
for i, (c, z1, z0) in enumerate((("#B98256", 0, -.14), ("#8E6A45", -.14, -.55), ("#6E5848", -.55, -1.0), ("#584C44", -1.0, -1.45))):
    caja(f"sl_D0{i}", OX0 - S, -S, z0, OX0 + S, S, z1, low(f"suelo{i}", c), bisel=False)
for j in range(9):
    x = OX0 - S + .8 * j
    caja(f"sl_tabla{j}", x + .01, -S + .01, -.002, x + .79, S - .01, .004, low("tabla" + str(j % 3), ("#C08A5C", "#B37D51", "#C99566")[j % 3]), bisel=False)
mpared = low("pared", "#EFD9B8"); mpared2 = low("pared2", "#E2C9A4"); mzoc = low("zocalo", "#FFF6EA")
caja("mu_pared_f", OX0 - S, S - .2, 0, OX0 + S, S, 3.2, mpared, bisel=False)
caja("mu_pared_i", OX0 - S, -S, 0, OX0 - S + .2, S, 3.2, mpared2, bisel=False)
caja("mu_zoc_f", OX0 - S + .2, S - .23, 0, OX0 + S, S - .2, .12, mzoc, bisel=False)
# ventana con sol de mediodía (sobre el sofá)
VX0, VX1, VZ0, VZ1 = OX0 - 2.0, OX0 - .3, 1.3, 2.7
caja("mu_vent_m", VX0 - .1, S - .24, VZ0 - .1, VX1 + .1, S - .2, VZ1 + .1, low("marco_v", "#FFFFFF"), ancho=.03)
CIELO_V = luzmat("cielo_dia", "#9FD6F5", 1.4)
caja("mu_vent_v", VX0, S - .245, VZ0, VX1, S - .235, VZ1, CIELO_V, bisel=False)
caja("mu_vent_c", (VX0 + VX1) / 2 - .03, S - .26, VZ0, (VX0 + VX1) / 2 + .03, S - .24, VZ1, low("marco_v", "#FFFFFF"), bisel=False)
SOLV = bola("mu_sol", .2, luzmat("sol_disco", "#FFF1A8", 4.0), (1, .2, 1), 2, (VX1 - .35, S - .25, VZ1 - .35), jit=0)
CORT_M = low("cortina", "#F4C24F")
for sx, x in ((-1, VX0 - .3), (1, VX1 + .3)):
    loft(f"mu_cortina{sx}", [(x, S - .32, 2.95, .14, .05), (x, S - .32, 1.9, .17, .06), (x, S - .32, 1.15, .2, .06)], CORT_M, 8, .1)
caja("mu_barra", VX0 - .55, S - .34, 2.93, VX1 + .55, S - .3, 2.98, low("barra", "#6A4630"), ancho=.01)
RAYO_M = luzmat("rayo", "#FFE08A", 1.2, .16)
# planta en la esquina
caja("mu_maceta", OX0 + 2.7, S - .9, 0, OX0 + 3.2, S - .4, .45, low("maceta", "#C8643B"), ancho=.04)
for j in range(7):
    a = 2 * math.pi * j / 7
    loft(f"mu_hoja{j}", [(OX0 + 2.95, S - .65, .42, .04, .02), (OX0 + 2.95 + .35 * math.cos(a), S - .65 + .3 * math.sin(a), .95 + .1 * (j % 3), .13, .03), (OX0 + 2.95 + .55 * math.cos(a), S - .65 + .45 * math.sin(a), 1.25 + .12 * (j % 2), .02, .01)], low("hoja" + str(j % 2), ("#4E9A4A", "#3E8040")[j % 2]), 6, .05)
# cuadro y tapete
caja("mu_cuadro", OX0 + .9, S - .24, 1.6, OX0 + 2.1, S - .2, 2.4, low("cuadro_m", "#6A4630"), ancho=.03)
caja("mu_cuadro_l", OX0 + .98, S - .245, 1.68, OX0 + 2.02, S - .235, 2.32, low("cuadro_l", "#E98B5A"), bisel=False)
bola("mu_cuadro_s", .14, low("cuadro_s", "#FFE28A"), (1, .2, 1), 1, (OX0 + 1.65, S - .25, 2.1), jit=0)
caja("mu_tapete", OX0 - 2.4, .2, .004, OX0 + .6, 2.35, .03, low("tapete", "#6FB3A8"), ancho=.01)
# sofá contra el fondo
tela = low("tela", "#D9774A"); tela2 = low("tela2", "#C4663D"); patas = low("patas", "#5A3B26")
SF0, SF1 = OX0 - 2.85, OX0 + .55
caja("so_base", SF0 + .22, 2.55, .12, SF1 - .22, S - .22, .46, tela2, ancho=.05)
caja("so_resp", SF0 + .22, S - .5, .46, SF1 - .22, S - .22, 1.05, tela2, ancho=.08)
for sx, x0 in ((-1, SF0), (1, SF1 - .25)):
    caja(f"so_brazo{sx}", x0, 2.5, .12, x0 + .25, S - .22, .76, tela, ancho=.08)
for sx in (SF0 + .3, SF1 - .3):
    for sy in (2.62, S - .3): caja(f"so_pata{sx:.1f}{sy:.1f}", sx - .05, sy - .05, 0, sx + .05, sy + .05, .12, patas, ancho=.01)
COJ = []
for j in range(3):
    x0 = SF0 + .25 + j * (SF1 - SF0 - .5) / 3
    COJ.append(caja(f"so_coj{j}", x0 + .01, 2.58, .46, x0 + (SF1 - SF0 - .5) / 3 - .01, S - .52, .58, tela, ancho=.05))
HORNO_M = luzmat("sofa_calor", "#FF5A1F", 1.6, .0)
HORNO = caja("so_horno", SF0 + .24, 2.56, .45, SF1 - .24, S - .5, .6, HORNO_M, ancho=.05)
caja("so_almo", SF0 + .26, 2.66, .58, SF0 + .72, S - .6, .7, low("cojin", "#F3E3C6"), ancho=.06)
# ------------------------------------------------------------ persona sentada y recostada en el sofá (de frente a la cámara: cara hacia −y)
PX, PY, PZ = OX0 - .85, 2.93, .69
piel = low("piel", "#B9785A"); piel2 = low("piel2", "#A86A4E"); camisa = low("camisa", "#2F8F9D"); camisa2 = low("camisa2", "#287C88")
short = low("short", "#3B5B8C"); pelo = low("pelo", "#2A1B14"); blanco_o = low("ojo_b", "#FBF7F2"); negro = low("ojo_n", "#1C1310")
CADERA = vacio("pe_cadera_r", (PX, PY, PZ))
loft("pe_cadera", [(0, .02, -.08, .19, .11), (0, .02, .02, .2, .12), (0, .02, .1, .19, .11)], short, 10, .02, CADERA)
PER = vacio("pe_root", (0, .02, .05), CADERA)          # tronco (se recuesta hacia atrás con rotación en x)
loft("pe_torso", [(0, 0, 0, .18, .11), (0, 0, .2, .19, .115), (0, 0, .4, .21, .12), (0, 0, .52, .2, .11), (0, 0, .57, .13, .08)], camisa, 10, .02, PER)
loft("pe_cuello_c", [(0, -.01, .55, .085, .065), (0, -.01, .59, .075, .06)], camisa2, 8, .0, PER)
loft("pe_cuello", [(0, 0, .56, .05, .05), (0, 0, .66, .046, .046)], piel, 8, .0, PER)
# piernas (no se recuestan): muslo hacia adelante, pantorrilla hacia abajo
PIERNAS = []
for sx in (-1, 1):
    h = vacio(f"pe_cad{sx}", (sx * .1, 0, 0), CADERA)
    loft(f"pe_muslo{sx}", [(0, .0, 0, .088, .085), (0, -.2, 0, .083, .08), (0, -.24, 0, .078, .075)], short, 8, .02, h)
    loft(f"pe_muslo_p{sx}", [(0, -.23, 0, .07, .068), (0, -.42, 0, .06, .058)], piel, 8, .02, h)
    r = vacio(f"pe_rod{sx}", (0, -.43, 0), h)
    loft(f"pe_pierna{sx}", [(0, 0, 0, .058, .056), (0, .01, -.25, .05, .048), (0, 0, -.52, .036, .034)], piel, 8, .02, r)
    t = vacio(f"pe_tob{sx}", (0, 0, -.53), r)
    loft(f"pe_pie{sx}", [(0, .04, -.02, .045, .035), (0, -.06, -.04, .05, .03), (0, -.16, -.045, .045, .022)], piel2, 7, .02, t)
    PIERNAS.append((h, r, t))
# brazos: hombro → codo → mano (colgando hacia −z). El derecho (+x, lado del enfriador) se abanica.
BRAZOS = {}
for sx in (-1, 1):
    hm = vacio(f"pe_hom{sx}", (sx * .25, 0, .49), PER)
    loft(f"pe_manga{sx}", [(0, 0, .03, .07, .068), (0, 0, -.11, .066, .062)], camisa, 8, .02, hm)
    loft(f"pe_brazo{sx}", [(0, 0, -.09, .05, .048), (0, 0, -.27, .043, .041)], piel, 8, .02, hm)
    cd = vacio(f"pe_codo{sx}", (0, 0, -.27), hm)
    loft(f"pe_ante{sx}", [(0, 0, 0, .043, .041), (0, 0, -.24, .034, .032)], piel, 8, .02, cd)
    mn = vacio(f"pe_mano{sx}", (0, 0, -.26), cd)
    bola(f"pe_palma{sx}", .046, piel, (.6, 1, 1.25), 1, (0, 0, -.03), mn, .05)
    bola(f"pe_pulgar{sx}", .018, piel, (1, 1, 1.6), 1, (-sx * .03, -.03, -.01), mn, .0)
    BRAZOS[sx] = (hm, cd, mn)
# abanico de papel en la mano derecha (abre en el plano xz de la mano)
AB_M = low("abanico", "#E2463C"); AB_M2 = low("abanico2", "#FFD45A")
AB = vacio("pe_abanico", (0, 0, -.06), BRAZOS[1][2])
from mathutils import Matrix
for j in range(7):
    a = -.75 + .25 * j
    o = caja(f"pe_ab{j}", -.03, -.002, -.0, .03, .002, .22, AB_M if j % 2 else AB_M2, bisel=False, parent=AB)
    o.data.transform(Matrix.Translation((0, 0, -.11))); o.location = (0, 0, 0); o.rotation_euler = (0, math.pi + a, 0)
# cabeza (cara hacia −y)
CAB = vacio("pe_cab", (0, -.01, .76), PER)
bola("pe_cara", .118, piel, (.95, 1.0, 1.12), 2, (0, 0, 0), CAB, .02)
bola("pe_menton", .068, piel, (1.05, .85, .9), 2, (0, -.03, -.085), CAB, .02)
bola("pe_pelo", .13, pelo, (1.02, 1.04, 1.05), 2, (0, .035, .045), CAB, .03)
bola("pe_fleco", .075, pelo, (1.5, .6, .55), 2, (0, -.07, .095), CAB, .03)
for sx in (-1, 1): bola(f"pe_oreja{sx}", .03, piel2, (.6, 1, 1.3), 1, (sx * .112, 0, 0), CAB, .0)
bola("pe_nariz", .024, piel2, (1, 1.2, 1.4), 1, (0, -.118, -.01), CAB, .0)
OJOS_A, OJOS_C = [], []
for sx in (-1, 1):
    OJOS_A.append(bola(f"pe_ojob{sx}", .021, blanco_o, (1.2, .55, 1), 1, (sx * .045, -.1, .025), CAB, .0))
    OJOS_A.append(bola(f"pe_ojon{sx}", .011, negro, (1, .55, 1), 1, (sx * .045, -.111, .023), CAB, .0))
    OJOS_C.append(caja(f"pe_ojoc{sx}", sx * .045 - .022, -.115, .02, sx * .045 + .022, -.1, .028, negro, bisel=False, parent=CAB))
    c_ = caja(f"pe_ceja{sx}", sx * .045 - .026, -.113, .057, sx * .045 + .026, -.098, .066, pelo, bisel=False, parent=CAB)
    c_.rotation_euler = (0, sx * .28, 0)
BOCA_A = bola("pe_bocaa", .02, low("boca", "#6B2A22"), (1.2, .5, 1.1), 1, (0, -.1, -.055), CAB, .0)
BOCA_S = caja("pe_bocas", -.03, -.11, -.058, .03, -.095, -.05, low("boca", "#6B2A22"), bisel=False, parent=CAB)

# mesa lateral y reloj
NX, NY = OX0 + 1.05, S - .65
caja("mu_mesita", NX - .32, NY - .32, 0, NX + .32, NY + .32, .62, low("mesita", "#8A5B3A"), ancho=.03)
caja("mu_cajon", NX - .26, NY - .33, .3, NX + .26, NY - .315, .5, low("cajon", "#9C6A47"), ancho=.01)
cil("mu_jalador", NX, NY - .34, .4, .03, .03, low("jalador", "#E0C27A"), seg=10, eje="y")
RELOJ = vacio("rl_root", (NX + .19, NY + .14, .62))
caja("rl_caja", -.13, -.07, 0, .13, .07, .15, low("reloj", "#25272E"), parent=RELOJ, ancho=.02)
caja("rl_pant", -.11, -.075, .025, .11, -.07, .125, luzmat("reloj_p", "#120708", 1.0), bisel=False, parent=RELOJ)
DIG_M = luzmat("digitos", "#FF2A1A", 5.0)
DIG = texto3d("rl_dig", "1:00", DIG_M, .085, .002, RELOJ, (-.012, -.078, .076))
PM = texto3d("rl_pm", "PM", DIG_M, .032, .001, RELOJ, (.085, -.078, .055))
# calor que sube del sofá y gotas de sudor
CAL_M = luzmat("calor_onda", "#FF7A2E", 1.8, .55)
ONDAS = [k.tubo(f"fx_onda{j}", [(0, 0, 0), (0, 0, 1)], .012, CAL_M, linea=False) for j in range(6)]
GOTA_M = plastico("gota", "#7FD0FF", .05)
GOTAS = [bola(f"fx_gota{j}", .011, GOTA_M, (1, 1, 1.5), 1, (0, 0, -30), jit=0, liso=True) for j in range(6)]
Z_M = luzmat("zzz", "#FFFFFF", 2.0)
ZZ = [texto3d(f"fx_z{j}", "Z", Z_M, .2 - .04 * j, .02) for j in range(3)]
for o in ZZ: o.data.bevel_depth = .006; o.data.offset = .005; o.location = (0, 0, -30)
# luces
CALOR = bpy.data.lights.new("calor", 'POINT'); CALOR.energy = 0; CALOR.color = (1, .55, .25); CALOR.shadow_soft_size = 1.5
LC = bpy.data.objects.new("calor", CALOR); sc.collection.objects.link(LC); LC.location = (OX0 - 1.2, 1.6, 2.4)
FRESCA = bpy.data.lights.new("fresca", 'POINT'); FRESCA.energy = 0; FRESCA.color = (.55, .85, 1); FRESCA.shadow_soft_size = .4
LF = bpy.data.objects.new("fresca", FRESCA); sc.collection.objects.link(LF)
RELLENO = bpy.data.lights.new("relleno", 'AREA'); RELLENO.energy = 220; RELLENO.size = 5; RELLENO.color = (1, .95, .85)
LR = bpy.data.objects.new("relleno", RELLENO); sc.collection.objects.link(LR); LR.location = (OX0 + 1.0, -4.5, 4.5); LR.rotation_euler = (math.radians(55), 0, math.radians(14))
# el enfriador de la mesa lateral (mira hacia la cara)
FAN = enfriador("fan", .2); FAN_POS = Vector((NX - .1, NY - .08, .627)); FAN_RUMBO = -.85
HIELOS = [caja(f"fx_hielo{j}", -.05, -.05, -30.05, .05, .05, -29.95, plastico("hielo", "#D8F3FF", .05), ancho=.02) for j in range(3)]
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


RL = Vector((NX + .19, NY + .14, .7)); HEADW = Vector((PX, PY + .24, PZ + .78)); FANC = FAN_POS + Vector((0, 0, .2))
WIDE = Vector((OX0 + .05, 2.7, .95))
toma(0, W("siesta"), RL, 8, 6, .62, d2=.5)
toma(W("siesta"), W("abanicas"), WIDE, 8, 18, 6.8, az2=11, d2=6.4)
toma(W("abanicas"), W("horno"), HEADW + Vector((.05, -.1, -.12)), 10, 12, 1.5, az2=6, d2=1.32)
toma(W("horno"), W("agua"), Vector((PX + .1, 2.85, .75)), 10, 24, 3.6, az2=14, d2=3.3)
toma(W("agua"), W("mini"), FANC + Vector((0, 0, .1)), -40, 32, 1.35, d2=1.2)
toma(W("mini"), W("brisa"), FANC + Vector((0, 0, .08)), -46, 9, 1.15, az2=-42, d2=1.05)
toma(W("brisa"), W("vel"), WIDE, 9, 18, 6.8, az2=12, d2=6.5)
toma(W("vel"), W("luz"), FAN_POS + Vector((0, 0, .44)), -46, 14, .62, d2=.56)
toma(W("luz"), W("cabe"), WIDE, -5, 20, 6.8, az2=-2, d2=6.5)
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
    """u = 0 calor de mediodía · 1 fresco."""
    c = [lerp(a, b, u) for a, b in zip(lin("#F2B062"), lin("#A9D8F2"))]
    WORLD.inputs[0].default_value = (*c, 1); WORLD.inputs[1].default_value = lerp(1.0, .9, u)
    SOL.color = tuple(lerp(a, b, u) for a, b in zip((1, .78, .5), (.86, .93, 1.0))); SOL.energy = lerp(3.0, 2.0, u)
    RELLENO.color = tuple(lerp(a, b, u) for a, b in zip((1, .86, .65), (.8, .9, 1.0)))
    CALOR.energy = lerp(240, 0, u); RELLENO.energy = lerp(220, 150, u)
    set_emision(CIELO_V, "#FFE6A8" if u < .5 else "#9FD6F5", lerp(2.2, 1.4, u))
    k.alfa(RAYO_M, lerp(.22, .08, u))


def hsv(h):
    import colorsys; r, g, b = colorsys.hsv_to_rgb(h % 1, .65, 1); return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))


def pon_fan(F, f, pos, rumbo, vel, glow_col, glow_f):
    F["root"].location = pos; F["root"].rotation_euler = (0, 0, rumbo)
    F["aspas"].rotation_euler = (0, vel, 0)
    set_emision(F["glow"], glow_col, glow_f)


def angulo_aspas(f, encendido, nivel):
    a = 0.0
    for q in range(int(f)):
        if q >= encendido: a += (.35, .5, .75, 1.05)[nivel(q)]
    return a


def nivel(q):
    if q < W("vel") + 8: return 1
    if q < W("vel") + 16: return 2
    return 3


def persona(f):
    """Calor: se abanica rápido, se mueve, ojos y boca abiertos. Con la brisa: baja el brazo, cierra los ojos, ladea la cabeza y sonríe."""
    calma = seno(rampa(f, W("sofa2"), 16)); inquieto = 1 - calma
    PER.rotation_euler = (lerp(-.3, -.42, calma) + .03 * inquieto * math.sin(f * .13), 0, .04 * inquieto * math.sin(f * .09))
    CAB.rotation_euler = (lerp(.05, .28, calma) + .05 * inquieto * math.sin(f * .17), lerp(0, .28, calma), .22 * inquieto * math.sin(f * .08))
    # brazo derecho: se abanica frente a la cara
    hm, cd, mn = BRAZOS[1]
    sube = seno(rampa(f, 4, 10)) * inquieto
    osc = math.sin(f * .95)
    hm.rotation_euler = (lerp(-.35, -.85, sube), lerp(0, .25, sube), 0)
    cd.rotation_euler = (lerp(-1.0, -2.05, sube) + .12 * sube * osc, 0, 0)
    mn.rotation_euler = (0, lerp(0, .5 * osc, sube), lerp(0, .6, sube))
    # brazo izquierdo: en la pierna
    hm2, cd2, mn2 = BRAZOS[-1]
    hm2.rotation_euler = (-.4, -.12, 0); cd2.rotation_euler = (-1.0, 0, 0); mn2.rotation_euler = (0, 0, 0)
    # piernas: un pie se mueve con calor
    for sx, (h, r, t) in zip((-1, 1), PIERNAS):
        h.rotation_euler = (0, 0, sx * -.08); r.rotation_euler = (lerp(.1, .25, calma) if sx == 1 else .05, 0, 0)
        t.rotation_euler = (.25 * inquieto * max(0, math.sin(f * .3 + sx)), 0, 0)
    duerme = f >= W("sofa2") + 8
    for o in OJOS_A: o.hide_render = duerme; o.hide_viewport = duerme
    for o in OJOS_C: o.hide_render = not duerme; o.hide_viewport = not duerme
    BOCA_A.hide_render = duerme; BOCA_A.hide_viewport = duerme; BOCA_S.hide_render = not duerme; BOCA_S.hide_viewport = not duerme



def update(f):
    camara(f)
    u = seno(rampa(f, W("brisa") - 2, 22)) if f < W("cta") else 1.0
    clima(u)
    if f >= W("cta"): WORLD.inputs[0].default_value = (*lin("#0E1D3D"), 1); WORLD.inputs[1].default_value = 1.0
    lat = .5 + .5 * math.sin(f * .35)
    set_emision(DIG_M, "#FF2A1A", 4 + 3 * lat if f < W("brisa") else 3.5)
    persona(f); bpy.context.view_layer.update()
    # el sofá «horno»
    q = seno(rampa(f, W("horno"), 6)) * (1 - seno(rampa(f, W("brisa"), 12)))
    k.alfa(HORNO_M, .5 * q * (.75 + .25 * math.sin(f * .5)))
    # ondas de calor del sofá
    vis_on = f < W("brisa") + 14
    a_ = 1 - seno(rampa(f, W("brisa"), 14))
    for j, o in enumerate(ONDAS):
        o.hide_render = not vis_on; o.hide_viewport = not vis_on
        if vis_on:
            x0 = (OX0 - 2.55, OX0 - 2.15, OX0 - 1.75, OX0 - 1.35, OX0 - .2, OX0 + .25)[j]; y0 = S - .4; sube = ((f * .02 + j * .21) % 1)
            pts = [(x0 + .06 * math.sin(f * .2 + i * 1.3 + j), y0, 1.12 + sube * .3 + i * .09 * a_) for i in range(8)]
            k.puntos(o, pts)
    # sudor en la frente
    vis_g = W("sudas") <= f < W("brisa")
    cm = CAB.matrix_world
    for j, o in enumerate(GOTAS):
        o.hide_render = not vis_g; o.hide_viewport = not vis_g
        if vis_g:
            t = ((f - W("sudas")) / 18 + j / 6) % 1
            o.location = cm @ Vector(((j - 2.5) * .03, -.1 - .01 * (j % 2), .07 + .015 * (j % 3))) + Vector((0, -.02 * t, -.16 * t * t))
    # Zzz
    for j, o in enumerate(ZZ):
        v = W("sofa2") + 10 + j * 5 <= f < W("vel")
        o.hide_render = not v; o.hide_viewport = not v
        if v:
            t = ((f - W("sofa2") - j * 5) / 40) % 1; c = cm @ Vector((0, 0, 0))
            o.location = (c.x + .15 + .2 * t + .1 * j, c.y - .2, c.z + .25 + .4 * t + .15 * j); o.rotation_euler = (math.pi / 2, 0, math.radians(-20))
    # el enfriador cae a la mesa en «ponle»
    hay = f >= W("agua") - 6
    ver(FAN["root"], hay)
    on = W("mini")
    if hay:
        cae = rampa(f, W("agua") - 6, 12); z = .627 + 2.4 * (1 - cae) ** 2
        sq = 1 + .12 * math.sin(clamp((f - W("agua") - 6) / 6) * math.pi) * (f >= W("agua") + 6)
        FAN["root"].scale = (.2 * (1 + (sq - 1) * .5), .2 * (1 + (sq - 1) * .5), .2 / sq)
        ang = angulo_aspas(f, on, nivel)
        if f < W("luz"): col, gf = "#7FD8FF", (1.6 * seno(rampa(f, on, 8)) if f >= on else 0)
        else: col, gf = hsv((f - W("luz")) / 36), 4.0
        pon_fan(FAN, f, FAN_POS + Vector((0, 0, z - .627)), FAN_RUMBO, ang, col, gf)
        FRESCA.energy = (25 if f >= on else 0) + (45 if f >= W("luz") else 0)
        if f >= W("luz"):
            import colorsys; r_, g_, b_ = colorsys.hsv_to_rgb(((f - W("luz")) / 36) % 1, .6, 1); FRESCA.color = (r_, g_, b_)
        else: FRESCA.color = (.55, .85, 1)
        LF.location = a_mundo(FAN, (0, -5.5, 3.5))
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
    for j, o in enumerate(HIELOS):
        f0 = W("hielo") - 2 + j * 4; v = f0 <= f < f0 + 9
        o.hide_render = not v; o.hide_viewport = not v
        if v:
            t = (f - f0) / 9; top = a_mundo(FAN, ((j - 1) * .15, 0, 2.08))
            o.location = top + Vector((0, 0, .7 * (1 - t) ** 1.6)) - Vector((0, 0, -30)) * 0; o.rotation_euler = (t * 3 + j, t * 2, j)
            o.location = top + Vector((0, 0, .7 * (1 - t) ** 1.6))
    # brisa hacia la cara
    vis_n = hay and on <= f < W("cta")
    origen = a_mundo(FAN, (0, -.75, .74)) if hay else Vector((0, 0, -50)); dest = cm @ Vector((0, -.2, 0))
    fuerza_n = seno(rampa(f, on, 10)) * (.55 + .45 * seno(rampa(f, W("brisa"), 10)))
    for j, o in enumerate(NIEBLA):
        if not vis_n: o.scale = (.001,) * 3; continue
        t = ((f - on) * (.018 + .006 * (j % 4)) + j / len(NIEBLA)) % 1
        alcance = .35 + .65 * seno(rampa(f, W("brisa"), 16))
        tt = t * alcance; ctrl = origen.lerp(dest, .5) + Vector((0, -.3, .35))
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
