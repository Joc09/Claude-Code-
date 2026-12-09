"""Escena «almohada»: la pareja colombiana en una pieza de tierra caliente (paredes verde menta, reja blanca, cortina de flores, sábanas de rayas,
luna llena). Gancho: ella se medio sienta, voltea la almohada buscando el lado fresco y de ese lado también sale vapor. Él propone la ventana (no sirve); el ventilador ya está prendido y tira aire caliente; él saca el ventilador humidificador,
le vacía una cubeta de hielo y sale el aire fresco; se duermen y él susurra el cierre de compra.

Eventos (guion.json): l2 l3 l4 l5 ventilador l6 solucion agua hielo vientico l7 l8 l9 l10 clic
  Blender -b --factory-startup -P escena_colombiano.py -- <proyecto> <salida_dir> [--frames a-b] [--escala .5] [--samples 12] [--chequeo 1] [--camcheck 1]
"""
import math, random, sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from toon3d import Kit, clamp, seno, cub, rampa, lerp, pop, lin   # noqa: E402
from linea import Linea  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PROY, SAL = Path(argv[0]), Path(argv[1])
OPT = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
REQ = ["l2", "l3", "l4", "l5", "ventilador", "l6", "solucion", "agua", "hielo", "vientico", "l7", "l8", "l9", "l10", "clic"]
LN = Linea(PROY); E = LN.eventos(REQ); NF = LN.nf
k = Kit(OPT, cielo="#0B1226", sol_dir=(.35, -.6, .9))
sc = k.sc; sc.render.use_freestyle = False
sc.eevee.taa_render_samples = int(OPT.get("samples", 12))
try:
    sc.eevee.use_shadows = True; sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 4
except Exception: pass
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
SOL = bpy.data.lights["sol"]; SOL.energy = .55; SOL.angle = math.radians(8); SOL.color = (.62, .72, 1.0)   # luz de luna por la ventana
WORLD = sc.world.node_tree.nodes["Background"]; WORLD.inputs[1].default_value = .35
R = random.Random(7)
W = lambda n: E[n]


# ------------------------------------------------------------ materiales realistas (Principled, suaves)
def pbr(nombre, hexc, rough=.6, spec=.3, sss=0.0, ruido=0.0, escala_ruido=40.0, metal=0.0):
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear(); L = nt.links.new
    out = n.new("ShaderNodeOutputMaterial"); b = n.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*lin(hexc), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    try: b.inputs["Specular IOR Level"].default_value = spec
    except Exception: pass
    if sss:
        try:
            b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1.0, .35, .2); b.inputs["Subsurface Scale"].default_value = .02
        except Exception: pass
    if ruido:
        tx = n.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = escala_ruido; tx.inputs["Detail"].default_value = 6
        mx = n.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = ruido
        mx.inputs[6].default_value = (*lin(hexc), 1); L(tx.outputs["Color"], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])
        bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .15; L(tx.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    L(b.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(hexc), 1); k.MATS[nombre] = m; return m


def madera(nombre, c1, c2, escala=6.0, eje=0):
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear(); L = nt.links.new
    out = n.new("ShaderNodeOutputMaterial"); b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = .45
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1) if eje == 0 else (1, 1, 1)
    wv = n.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = escala; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 3
    wv.bands_direction = 'X' if eje == 0 else 'Y'
    rp = n.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*lin(c1), 1); rp.color_ramp.elements[1].color = (*lin(c2), 1)
    L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], wv.inputs[0]); L(wv.outputs["Fac"], rp.inputs[0]); L(rp.outputs[0], b.inputs["Base Color"])
    L(b.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(c1), 1); k.MATS[nombre] = m; return m


def emis(nombre, hexc, fuerza=1.0, alfa=1.0): return k.plano(nombre, hexc, fuerza, alfa)


def rayas(nombre, c1, c2, escala=8.0, rough=.85):
    """Tela de rayas a lo largo (varían en x)."""
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear(); L = nt.links.new
    out = n.new("ShaderNodeOutputMaterial"); b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord"); wv = n.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = escala; wv.inputs["Distortion"].default_value = 0; wv.bands_direction = 'X'
    rp = n.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'; rp.color_ramp.elements[0].color = (*lin(c1), 1); rp.color_ramp.elements[1].position = .62; rp.color_ramp.elements[1].color = (*lin(c2), 1)
    L(tc.outputs["Object"], wv.inputs[0]); L(wv.outputs["Fac"], rp.inputs[0]); L(rp.outputs[0], b.inputs["Base Color"]); L(b.outputs[0], out.inputs[0])
    m.diffuse_color = (*lin(c1), 1); k.MATS[nombre] = m; return m


def flores(nombre, base, escala=14.0):
    """Tela estampada: florecitas de colores (Voronoi) con centro amarillo sobre fondo claro."""
    if nombre in k.MATS: return k.MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear(); L = nt.links.new
    out = n.new("ShaderNodeOutputMaterial"); b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = .9
    tc = n.new("ShaderNodeTexCoord"); vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = escala
    col = n.new("ShaderNodeValToRGB"); col.color_ramp.interpolation = 'CONSTANT'; e = col.color_ramp.elements
    e[0].color = (*lin("#D9405A"), 1); e[1].position = .66; e[1].color = (*lin("#F08A3A"), 1); e3 = e.new(.33); e3.color = (*lin("#E86FA8"), 1)
    msk = n.new("ShaderNodeValToRGB"); msk.color_ramp.interpolation = 'CONSTANT'; mk = msk.color_ramp.elements
    mk[0].color = (0, 0, 0, 1); mk[1].position = .1; mk[1].color = (1, 1, 1, 1); m3 = mk.new(.3); m3.color = (0, 0, 0, 1); mk[0].position = 0
    m1 = n.new("ShaderNodeMix"); m1.data_type = 'RGBA'; m1.inputs[6].default_value = (*lin(base), 1)
    cen = n.new("ShaderNodeMath"); cen.operation = 'LESS_THAN'; cen.inputs[1].default_value = .09
    m2 = n.new("ShaderNodeMix"); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (*lin("#F6C933"), 1)
    pet = n.new("ShaderNodeMath"); pet.operation = 'LESS_THAN'; pet.inputs[1].default_value = .3
    L(tc.outputs["Object"], vo.inputs["Vector"]); L(vo.outputs["Color"], col.inputs[0]); L(vo.outputs["Distance"], pet.inputs[0]); L(pet.outputs[0], m1.inputs[0])
    L(col.outputs[0], m1.inputs[7]); L(vo.outputs["Distance"], cen.inputs[0]); L(cen.outputs[0], m2.inputs[0]); L(m1.outputs[2], m2.inputs[6]); L(m2.outputs[2], b.inputs["Base Color"])
    L(b.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(base), 1); k.MATS[nombre] = m; return m


# ------------------------------------------------------------ geometría suave
def obj(nombre, me, mat, parent=None):
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    o.parent = parent; return o


def suave(o, nivel=1):
    for p in o.data.polygons: p.use_smooth = True
    if nivel: m = o.modifiers.new("sub", 'SUBSURF'); m.levels = nivel; m.render_levels = nivel
    return o


def loft(nombre, anillos, mat, lados=16, parent=None, nivel=1):
    """anillos = [(x, y, z, rx, rz)] a lo largo de un camino; secciones elípticas; sombreado suave."""
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); filas = []; pts = [Vector(a[:3]) for a in anillos]
    for i, a in enumerate(anillos):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        v = t.cross(u).normalized(); u = v.cross(t).normalized(); fila = []
        for j in range(lados):
            an = 2 * math.pi * j / lados
            fila.append(bm.verts.new(pts[i] + v * (a[3] * math.cos(an)) + u * (a[4] * math.sin(an))))
        filas.append(fila)
    for A, B in zip(filas, filas[1:]):
        for j in range(lados):
            j2 = (j + 1) % lados
            try: bm.faces.new((A[j], A[j2], B[j2], B[j]))
            except ValueError: pass
    bm.faces.new(list(reversed(filas[0]))); bm.faces.new(filas[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return suave(obj(nombre, me, mat, parent), nivel)


def bola(nombre, r, mat, esc=(1, 1, 1), loc=(0, 0, 0), parent=None, seg=24):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bm.to_mesh(me); bm.free(); o = suave(obj(nombre, me, mat, parent), 0); o.scale = esc; o.location = loc; return o


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, bis=.015, nivel=0):
    o = k.caja(nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=False)
    for p in o.data.polygons: p.use_smooth = True
    if bis:
        m = o.modifiers.new("bisel", 'BEVEL'); m.width = min(bis, min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) * .3); m.segments = 3
    if nivel: suave(o, nivel)
    return o


def blanda(nombre, x0, y0, z0, x1, y1, z1, mat, nivel=2):
    """Caja acolchada (almohada, colchón): cubo subdividido."""
    o = k.caja(nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=False); m = o.modifiers.new("bisel", 'BEVEL'); m.width = min(.05, (z1 - z0) * .4); m.segments = 2
    return suave(o, nivel)


def cil(nombre, cx, cy, cz, r, h, mat, seg=32, eje="z", parent=None):
    o = k.cil(nombre, cx, cy, cz, r, h, mat, seg=seg, eje=eje); o.parent = parent; return o


def vacio(nombre, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(nombre, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; e.rotation_mode = 'XYZ'; return e


def mostrar(objs, v):
    for o in objs:
        o.hide_render = not v; o.hide_viewport = not v


# ------------------------------------------------------------ recámara
TOP = .62                                   # altura de la cara de arriba del colchón
XM, XH = -.36, .38                          # ella (lado de la mesa de noche) y él
M_PISO = madera("piso", "#6B4A32", "#8A6446", 18, 0)
M_PARED = pbr("pared", "#9FD3B6", .9, .2, ruido=.12, escala_ruido=25)       # verde menta de casa de tierra caliente
M_PARED2 = pbr("pared2", "#92C8AA", .9, .2, ruido=.12, escala_ruido=25)
M_CAMA = madera("cama", "#5A3A26", "#74503A", 10, 1)
M_COLCHON = pbr("colchon", "#EDEBE6", .8, .2)
M_SAB = rayas("sabana", "#F3F1EA", "#5E8FC9", 9.0)                                  # sábanas de rayas
M_ALM = pbr("almohada", "#F4F1EA", .85, .2, ruido=.06, escala_ruido=50)
M_TELA = pbr("cabecera", "#7E8C9E", .95, .15, ruido=.15, escala_ruido=90)

caja("pr_piso", -1.85, -3.6, -.1, 3.4, 1.3, 0, M_PISO, 0)
caja("pr_pared", -1.85, 1.2, 0, 3.4, 1.32, 2.8, M_PARED, 0)
caja("pr_pared_iz", -1.97, -3.6, 0, -1.85, 1.32, 2.8, M_PARED2, 0)
caja("pr_zoclo", -1.85, 1.16, 0, 3.4, 1.2, .1, pbr("zoclo", "#F2EEE8", .5))
# cama
caja("pr_base", -.9, -1.16, .16, .9, 1.12, .44, M_CAMA, .02)
for sx in (-1, 1):
    for sy in (-1, 1): caja(f"pr_pata{sx}{sy}", sx * .84 - .04, sy * 1.08 - .04, 0, sx * .84 + .04, sy * 1.08 + .04, .17, M_CAMA, .01)
blanda("pr_colchon", -.86, -1.13, .44, .86, 1.09, TOP, M_COLCHON, 2)
caja("pr_cabecera", -.95, 1.12, 0, .95, 1.2, 1.25, M_CAMA, .03)
blanda("pr_cabecera_t", -.86, 1.09, .62, .86, 1.13, 1.17, M_TELA, 2)
blanda("pr_almohada", -.8, .66, TOP - .02, -.04, 1.04, TOP + .12, M_ALM, 2)
blanda("pr_almohada2", .04, .66, TOP - .02, .8, 1.04, TOP + .12, pbr("almohada2", "#DDE4EC", .85, .2), 2)


def sabana():
    """Sábana sobre las piernas (dos bultos) y la cadera, que cuelga por los lados y al pie."""
    me = bpy.data.meshes.new("pr_sabana"); bm = bmesh.new(); NX, NY = 46, 50; X0, X1, Y0, Y1 = -1.0, 1.0, -1.32, .16; vs = []
    for j in range(NY + 1):
        fila = []
        for i in range(NX + 1):
            x = lerp(X0, X1, i / NX); y = lerp(Y0, Y1, j / NY)
            z = TOP + .035
            pier = sum(.075 * math.exp(-((x - c) / .085) ** 2) for c in (XM - .11, XM + .11, XH - .12, XH + .12)) * clamp((y + 1.0) / .25) * (1 - clamp((y - .05) / .1))
            cad = max(.2 * math.exp(-((x - XM) / .25) ** 2), .22 * math.exp(-((x - XH) / .27) ** 2)) * clamp((y + .25) / .3)
            z += max(pier, cad) + .006 * math.sin(x * 13 + y * 5) + .004 * math.sin(y * 9 + x * 3)
            ax = abs(x) - .87
            if ax > 0: z = TOP + .03 - ax * 1.6; x = math.copysign(.87 + ax * .25, x)
            if y < -1.14: z = min(z, TOP + .03 - (-1.14 - y) * 1.5); y = -1.14 - (-1.14 - y) * .25
            fila.append(bm.verts.new((x, y, z)))
        vs.append(fila)
    for j in range(NY):
        for i in range(NX): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.to_mesh(me); bm.free(); o = obj("pr_sabana", me, M_SAB); s = o.modifiers.new("grosor", 'SOLIDIFY'); s.thickness = .012; return suave(o, 1)


SAB = sabana()
# doblez de la sábana en la cintura (sobre los dos)
loft("pr_doblez", [(-.84, .17, TOP + .06, .03, .022), (XM, .18, TOP + .23, .032, .025), (0, .175, TOP + .12, .03, .025), (XH, .18, TOP + .25, .032, .025), (.84, .17, TOP + .06, .03, .022)], M_SAB, 12)

# mesa de noche + lámpara (izquierda)
M_MESA = madera("mesa", "#7A5A40", "#93704F", 12, 0)
caja("pr_mesa", -1.5, .55, 0, -.98, 1.1, .52, M_MESA, .015)
caja("pr_cajon", -1.47, .54, .3, -1.01, .56, .48, pbr("cajon", "#6E4F37", .5))
bola("pr_jalador", .018, pbr("metal", "#C9B48A", .3, .5, metal=.8), (1, .6, 1), (-1.24, .53, .39))
LAMP = [cil("pr_lamp_base", -1.36, 1.0, .545, .07, .05, pbr("lamp_base", "#E5DCCB", .4)), cil("pr_lamp_tallo", -1.36, 1.0, .7, .012, .3, pbr("metal", "#C9B48A", .3, .5, metal=.8))]
me = bpy.data.meshes.new("pr_pantalla"); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=.15, radius2=.1, depth=.2); bm.to_mesh(me); bm.free()
PANT = obj("pr_pantalla", me, emis("pantalla", "#FFD8A0", 1.2)); PANT.location = (-1.36, 1.0, .9)
for p in PANT.data.polygons: p.use_smooth = True
# reloj despertador (gancho visual: 3:07 de la madrugada)
RELOJ = caja("pr_reloj", -1.49, .6, .52, -1.33, .68, .615, pbr("reloj", "#1B1C20", .35, .5), .012)
_cu = bpy.data.curves.new("pr_hora", 'FONT'); _cu.body = "3:07"; _cu.align_x = 'CENTER'; _cu.align_y = 'CENTER'; _cu.size = .055; _cu.extrude = .001
for _fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if Path(_fp).exists(): _cu.font = bpy.data.fonts.load(_fp); break
HORA = bpy.data.objects.new("pr_hora", _cu); sc.collection.objects.link(HORA); _cu.materials.append(emis("hora", "#FF2A1F", 4.0))
HORA.location = (-1.41, .597, .568); HORA.rotation_euler = (math.pi / 2, 0, 0)
FOCO = bpy.data.lights.new("foco", 'POINT'); FOCO.energy = 60; FOCO.color = (1.0, .72, .45); FOCO.shadow_soft_size = .15
fo = bpy.data.objects.new("foco", FOCO); sc.collection.objects.link(fo); fo.location = (-1.36, .95, .88)

# ventana con luna (pared del fondo, a la derecha de la cama)
WX0, WX1, WZ0, WZ1 = 1.05, 1.95, 1.05, 2.15
cielo_n = emis("noche", "#16244A", 1.0)
caja("pr_vidrio", WX0, 1.185, WZ0, WX1, 1.195, WZ1, cielo_n, 0)
for j in range(40):
    bola(f"est_{j}", R.uniform(.003, .007), emis("estrella", "#F4F1DE", 3), (1, 1, 1), (R.uniform(WX0 + .03, WX1 - .03), 1.18, R.uniform(WZ0 + .03, WZ1 - .03)), seg=8)
bola("pr_luna", .14, emis("luna", "#F6F0DA", 2.6), (1, .2, 1), (1.58, 1.175, 1.8), seg=32)          # luna llena
MARCO = pbr("marco", "#F4F1EA", .45)
for a in ((WX0 - .05, 1.15, WZ0 - .05, WX0, 1.2, WZ1 + .05), (WX1, 1.15, WZ0 - .05, WX1 + .05, 1.2, WZ1 + .05), (WX0 - .05, 1.15, WZ0 - .07, WX1 + .05, 1.21, WZ0),
          (WX0 - .05, 1.15, WZ1, WX1 + .05, 1.2, WZ1 + .05), ((WX0 + WX1) / 2 - .02, 1.16, WZ0, (WX0 + WX1) / 2 + .02, 1.19, WZ1)):
    caja(f"pr_marco{a[0]:.2f}{a[2]:.2f}", *a, MARCO, .008)
M_CORT = flores("cortina", "#F4EAD2", 16.0)                                     # cortina de flores
for nm, x0 in (("i", WX0 - .32), ("d", WX1 + .04)):
    me = bpy.data.meshes.new(f"pr_cort{nm}"); bm = bmesh.new(); NX, NZ = 24, 12; vs = []
    for j in range(NZ + 1):
        vs.append([bm.verts.new((x0 + .28 * i / NX, 1.1 + .035 * math.sin(i / NX * math.pi * 5), .05 + 2.45 * j / NZ)) for i in range(NX + 1)])
    for j in range(NZ):
        for i in range(NX): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.to_mesh(me); bm.free(); o = obj(f"pr_cort{nm}", me, M_CORT); s = o.modifiers.new("g", 'SOLIDIFY'); s.thickness = .01; suave(o, 1)
cil("pr_barra", (WX0 + WX1) / 2, 1.12, 2.52, .012, 1.6, pbr("metal", "#C9B48A", .3, .5, metal=.8), eje="x")
# reja blanca de la ventana: barrotes, dos travesaños y arcos decorativos
M_REJA = pbr("reja", "#F7F7F2", .4, .4)
for j in range(1, 6): cil(f"pr_reja_v{j}", WX0 + (WX1 - WX0) * j / 6, 1.168, (WZ0 + WZ1) / 2, .008, WZ1 - WZ0, M_REJA, 10)
for j, z_ in enumerate((WZ0 + .3, WZ1 - .3)): cil(f"pr_reja_h{j}", (WX0 + WX1) / 2, 1.168, z_, .008, WX1 - WX0, M_REJA, 10, eje="x")
for j in range(6):
    t = bpy.data.objects.new(f"pr_reja_c{j}", bpy.data.curves.new(f"pr_reja_c{j}", 'CURVE')); t.data.dimensions = '3D'; t.data.bevel_depth = .006
    sp = t.data.splines.new('POLY'); sp.points.add(23); cx = WX0 + (WX1 - WX0) * (j + .5) / 6; cz = (WZ0 + WZ1) / 2
    [setattr(p, "co", (cx + .055 * math.cos(2 * math.pi * i / 23), 1.168, cz + .1 * math.sin(2 * math.pi * i / 23), 1)) for i, p in enumerate(sp.points)]
    sp.use_cyclic_u = True; t.data.materials.append(M_REJA); sc.collection.objects.link(t)



# ------------------------------------------------------------ personajes estilo película animada (cabeza grande, ojos grandes con brillo)
SUDOR = pbr("sudor", "#FFFFFF", .05, .8)
BLANCO_OJO = pbr("blanco_ojo", "#F6F3EE", .15, .6)
NEGRO = pbr("pupila", "#0B0806", .1, .7)
BRILLO = emis("brillo", "#FFFFFF", 3.0)
BOCA_IN = pbr("boca_in", "#4A1A1C", .5, .2)


class Persona:
    """Acostada boca arriba (cabeza hacia +y). Local de la cabeza: cara hacia +z, coronilla hacia +y."""
    def __init__(s, pref, x, ella):
        s.p = pref; s.ella = ella
        s.PIEL = pbr(f"{pref}piel", "#C98E6A" if ella else "#D6A07C", .45, .35, sss=.2)
        s.PELO = pbr(f"{pref}pelo", "#2B1A12" if ella else "#4A3020", .4, .45, ruido=.3, escala_ruido=140)
        s.ROPA = pbr(f"{pref}ropa", "#C9667A" if ella else "#ECECEA", .6, .3, ruido=.05, escala_ruido=80)
        s.IRIS = pbr(f"{pref}iris", "#6B4024" if ella else "#3E6E92", .25, .6)
        s.LAB = pbr(f"{pref}labio", "#B4605A" if ella else "#A8665A", .4, .35)
        s.HIP = Vector((x, .1, TOP + .005)); s.R = vacio(f"{pref}root", s.HIP); a = 1.0 if ella else 1.12
        R_ = s.R
        loft(f"{pref}torso", [(0, -.06, .07, .17 * a, .07), (0, .02, .09, .19 * a, .095), (0, .14, .095, .165 * a, .088), (0, .28, .1, .18 * a, .1), (0, .38, .1, .195 * a, .095), (0, .45, .098, .17 * a, .085), (0, .5, .1, .12 * a, .07)], s.ROPA, 20, R_)
        loft(f"{pref}cuello", [(0, .44, .1, .085, .085), (0, .53, .135, .075, .075), (0, .63, .19, .07, .07)], s.PIEL, 14, R_)
        bola(f"{pref}cuello2", .075, s.PIEL, (1.05, 1.5, .9), (0, .56, .14), R_, 24)
        s.CZ = CZ = vacio(f"{pref}cz", (0, .6, .17), R_)
        bola(f"{pref}cabeza", .115, s.PIEL, (.88, 1.04, .95), (0, .09, .05), CZ, 40)
        bola(f"{pref}mandibula", .08 if ella else .084, s.PIEL, (.92, 1.0, .85) if ella else (.96, 1.0, .86), (0, .035, .075), CZ, 32)
        bola(f"{pref}nariz", .02 if ella else .023, s.PIEL, (.85, 1.0, .9), (0, .072, .16), CZ, 20)
        for sg in (1, -1): bola(f"{pref}oreja{sg}", .024, s.PIEL, (.4, 1, 1.2), (sg * .1, .085, .05), CZ, 14)
        # ojos: blanco, iris, pupila y brillo en un pivote (mirada) + párpado de piel
        s.PIV, s.PAR, s.CEJ, s.PEST = [], [], [], []
        for sg in (1, -1):
            c = Vector((sg * .04, .105, .136))
            bola(f"{pref}ojo{sg}", .026, BLANCO_OJO, (1, 1, 1), c, CZ, 24)
            pv = vacio(f"{pref}piv{sg}", c, CZ); s.PIV.append(pv)
            bola(f"{pref}iris{sg}", .0165, s.IRIS, (1, 1, .5), (0, 0, .0185), pv, 20)
            bola(f"{pref}pupila{sg}", .0085, NEGRO, (1, 1, .4), (0, 0, .0228), pv, 14)
            bola(f"{pref}brillo{sg}", .0036, BRILLO, (1, 1, .5), (.006, .007, .0246), pv, 8)
            s.PAR.append((bola(f"{pref}parpado{sg}", .0288, s.PIEL, (1, 1, 1), c, CZ, 24), c))
            if ella: s.PEST.append((bola(f"{pref}pestana{sg}", .03, NEGRO, (1.05, .12, .5), c, CZ, 16), c, sg))
            s.CEJ.append((bola(f"{pref}ceja{sg}", .022 if ella else .025, s.PELO, (1.5, .28 if ella else .36, .3), (sg * .045, .152, .135), CZ, 14), sg))
        # boca: interior oscuro + labios que se separan al hablar
        s.BOCA = bola(f"{pref}boca", .018, BOCA_IN, (1.35, .2, .45), (0, .035, .142), CZ, 16)
        s.LS = bola(f"{pref}labio_s", .019, s.LAB, (1.45, .3, .38), (0, .039, .146), CZ, 16)
        s.LI = bola(f"{pref}labio_i", .019, s.LAB, (1.3, .36, .42), (0, .03, .145), CZ, 16)
        s.GOTAS = [bola(f"{pref}gota{j}", .0085, SUDOR, (1, 1.35, .7), (x_, y_, z_), CZ, 10) for j, (x_, y_, z_) in enumerate(((.05, .16, .118), (-.055, .15, .12), (.075, .06, .118), (-.08, .07, .112), (.02, .185, .1), (-.03, .0, .135)))] if ella else []
        # cabello
        bola(f"{pref}pelo", .125 if ella else .124, s.PELO, (.93, 1.08, .9) if ella else (.92, 1.06, .88), (0, .105, .028) if ella else (0, .11, .025), CZ, 40)
        if ella:
            bola(f"{pref}melena", .21, s.PELO, (1.3, .62, .14), (0, .17, -.05), CZ, 32)
            for sg in (1, -1):
                loft(f"{pref}mecha{sg}", [(sg * .098, .16, .07, .03, .028), (sg * .118, .07, .055, .038, .032), (sg * .13, -.03, .03, .036, .03), (sg * .14, -.12, .0, .03, .025)], s.PELO, 14, CZ)
                loft(f"{pref}cascada{sg}", [(sg * .1, .2, .0, .07, .03), (sg * .17, .12, -.02, .085, .028), (sg * .21, .0, -.035, .08, .024), (sg * .23, -.12, -.045, .06, .018)], s.PELO, 16, CZ)
        else:
            for j, (x_, y_, z_) in enumerate(((-.05, .2, .07), (.0, .215, .075), (.05, .2, .07), (-.03, .225, .04), (.035, .225, .04), (.075, .17, .07))):
                o = bola(f"{pref}mechon{j}", .042, s.PELO, (1, .75, .6), (x_, y_, z_), CZ, 16); o.rotation_euler = (.4, 0, .3 * (j - 2.5) / 2.5)
        s.BR = {sg: s.brazo(sg) for sg in (1, -1)}
        s.OBJS = [o for o in sc.objects if o.name.startswith(pref)]

    def brazo(s, sg):
        p = s.p; a = 1.0 if s.ella else 1.12
        hom = vacio(f"{p}hom{sg}", (sg * .2 * a, .42, .08), s.R)
        loft(f"{p}manga{sg}", [(0, .02, 0, .055 * a, .052 * a), (0, -.11, 0, .05 * a, .048 * a)], s.ROPA, 14, hom)
        loft(f"{p}brazo{sg}", [(0, -.1, 0, .04 * a, .038 * a), (0, -.25, 0, .034 * a, .032 * a)], s.PIEL, 12, hom)
        co = vacio(f"{p}codo{sg}", (0, -.25, 0), hom)
        loft(f"{p}antebrazo{sg}", [(0, 0, 0, .033 * a, .031 * a), (0, -.13, 0, .03 * a, .027 * a), (0, -.22, 0, .022 * a, .02 * a)], s.PIEL, 12, co)
        mano = vacio(f"{p}mano{sg}", (0, -.23, 0), co)
        bola(f"{p}palma{sg}", .045 * a, s.PIEL, (.75, 1.15, .35), (0, -.03, 0), mano, 16)
        loft(f"{p}pulgar{sg}", [(sg * .03, -.01, 0, .011, .01), (sg * .045, -.05, .005, .008, .008)], s.PIEL, 8, mano)
        return hom, co, mano

    def pose(s, yaw=0.0, abanico=0.0, fase=0.0, respira=0.0, parpado=.25, cejas=0.0, boca=0.0, sonrisa=0.0, mirar=0.0, sudor=0.0):
        """yaw: gira la cabeza (+ hacia +x) · parpado 0 abierto .. 1 cerrado · cejas: + preocupadas · boca 0..1 · mirar: iris a un lado."""
        s.CZ.rotation_euler = (.3, yaw, 0)
        bpy.data.objects[f"{s.p}torso"].scale = (1, 1, 1 + .035 * respira)
        h, c, m = s.BR[1]; a = seno(abanico); w = math.sin(fase) * .35 * a
        h.rotation_euler = (lerp(0, -.35, a), 0, lerp(-.08, .12, a)); c.rotation_euler = (lerp(0, -2.05, a) + .25 * w, 0, 0); m.rotation_euler = (lerp(0, -.2, a) + .5 * w, 0, 0)
        h, c, m = s.BR[-1]; h.rotation_euler = (0, 0, .08); c.rotation_euler = (0, 0, 0); m.rotation_euler = (0, 0, 0)
        for pv in s.PIV: pv.rotation_euler = (0, .42 * mirar, 0)
        k_ = clamp(parpado); r = .0288
        for o, c0 in s.PAR: o.location = c0 + Vector((0, r * (1 - k_), 0)); o.scale = (1.02, max(k_, .1), 1.02)
        for o, c0, sg in s.PEST:
            yb = r * (1 - 2 * k_); o.location = c0 + Vector((0, yb, math.sqrt(max(r * r - yb * yb, 0)) * .85)); o.rotation_euler = (0, 0, sg * .08)
        for o, sg in s.CEJ: o.rotation_euler = (0, 0, -sg * .4 * cejas); o.location.y = .152 + .006 * cejas
        b = clamp(boca); sm = clamp(sonrisa)
        s.BOCA.scale = (1.35 + .3 * sm, .2 + .9 * b, .45); s.LS.location.y = .039 + .011 * b; s.LI.location.y = .03 - .013 * b
        s.LS.scale = (1.45 + .25 * sm, .3, .38); s.LI.scale = (1.3 + .3 * sm, .36, .42)
        mostrar(s.GOTAS, sudor > .5)


ELLA = Persona("M_", XM, True)
EL = Persona("H_", XH, False)
# ------------------------------------------------------------ ventilador normal (de pedestal, a la derecha de la cama)
FAN_N = []
M_PL = pbr("plastico_gris", "#D8D8D4", .35, .5)
FX, FY = 1.25, -.35
FAN_N.append(cil("F_base", FX, FY, .02, .2, .04, M_PL))
FAN_N.append(cil("F_poste", FX, FY, .5, .022, .96, M_PL))
FAN_N.append(cil("F_motor", FX - .02, FY, 1.02, .07, .14, M_PL, eje="x"))
FAN_H = vacio("F_cabeza", (FX - .13, FY, 1.02))
me = bpy.data.meshes.new("F_reja"); bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=48, radius=.22); bm.to_mesh(me); bm.free()
for j, r in enumerate((.22, .15, .08)):
    t = bpy.data.objects.new(f"F_aro{j}", bpy.data.curves.new(f"F_aro{j}", 'CURVE')); t.data.dimensions = '3D'; t.data.bevel_depth = .005
    sp = t.data.splines.new('POLY'); sp.points.add(47); [setattr(p, "co", (0, r * math.cos(2 * math.pi * i / 47), r * math.sin(2 * math.pi * i / 47), 1)) for i, p in enumerate(sp.points)]
    sp.use_cyclic_u = True; t.data.materials.append(M_PL); sc.collection.objects.link(t); t.parent = FAN_H; t.location = (-.05 + .02 * j, 0, 0); FAN_N.append(t)
ASP = vacio("F_aspas", (0, 0, 0), FAN_H)
for j in range(3):
    b = bola(f"F_aspa{j}", .09, pbr("aspa", "#BFD3E6", .3, .5), (.12, 1, .45), (0, .1 * math.cos(2 * math.pi * j / 3), .1 * math.sin(2 * math.pi * j / 3)), ASP, 16)
    b.rotation_euler = (2 * math.pi * j / 3, .3, 0); FAN_N.append(b)
FAN_N += [FAN_H, ASP]


# ------------------------------------------------------------ el ventilador humidificador (en la mesa de noche)
PROD = vacio("P_root", (-1.2, .76, .52)); PROD.rotation_euler = (0, 0, -.55)      # el frente (−y local) mira hacia la cama y la cámara
M_BL = pbr("prod_blanco", "#F5F6F7", .3, .5)
M_GR = pbr("prod_gris", "#D9DDE2", .35, .5)
P_OBJS = []
def pc(nm, x0, y0, z0, x1, y1, z1, mat, b=.012):
    o = caja(nm, x0, y0, z0, x1, y1, z1, mat, b); o.parent = PROD; P_OBJS.append(o); return o
pc("P_cuerpo", -.11, -.075, 0, .11, .075, .215, M_BL, .02)
pc("P_tanque", -.115, -.08, .215, .115, .08, .3, pbr("prod_tanque", "#CFE9F7", .08, .6), .02)
pc("P_tapa", -.117, -.082, .3, .117, .082, .315, M_BL, .01)
pc("P_panel", -.075, -.084, .235, .075, -.079, .285, M_GR, .005)
for j in range(5):
    o = cil(f"P_boton{j}", -.056 + j * .028, -.086, .248, .007, .006, M_BL, 12, eje="y", parent=PROD); P_OBJS.append(o)
    l = bola(f"P_led{j}", .0028, emis("led", "#7FD7FF", 2.5), (1, 1, 1), (-.056 + j * .028, -.086, .272), PROD, 8); P_OBJS.append(l)
pc("P_hueco", -.085, -.08, .03, .085, -.072, .195, pbr("prod_hueco", "#3A4048", .6, .3), .01)
for j, r in enumerate((.075, .052, .03)):
    t = bpy.data.objects.new(f"P_aro{j}", bpy.data.curves.new(f"P_aro{j}", 'CURVE')); t.data.dimensions = '3D'; t.data.bevel_depth = .003
    sp = t.data.splines.new('POLY'); sp.points.add(39); [setattr(p, "co", (r * math.cos(2 * math.pi * i / 39), -.082, .112 + r * math.sin(2 * math.pi * i / 39), 1)) for i, p in enumerate(sp.points)]
    sp.use_cyclic_u = True; t.data.materials.append(M_BL); sc.collection.objects.link(t); t.parent = PROD; P_OBJS.append(t)
PASP = vacio("P_aspas", (0, -.078, .112), PROD); P_OBJS.append(PASP)
for j in range(5):
    b = bola(f"P_aspa{j}", .03, pbr("prod_aspa", "#E8ECF0", .3, .5), (.85, .12, .38), (.035 * math.cos(2 * math.pi * j / 5), 0, .035 * math.sin(2 * math.pi * j / 5)), PASP, 12)
    b.rotation_euler = (0, -2 * math.pi * j / 5, 0); P_OBJS.append(b)
o = cil("P_centro", 0, -.084, .112, .02, .01, M_BL, 20, eje="y", parent=PROD); P_OBJS.append(o)
asa = bpy.data.objects.new("P_asa", bpy.data.curves.new("P_asa", 'CURVE')); asa.data.dimensions = '3D'; asa.data.bevel_depth = .006
sp = asa.data.splines.new('POLY'); pts = [(-.118, .03 * math.cos(a), .24 + .07 * math.sin(a)) for a in [math.pi * i / 10 - math.pi / 2 for i in range(11)]]
sp.points.add(len(pts) - 1); [setattr(p, "co", (*q, 1)) for p, q in zip(sp.points, pts)]
asa.data.materials.append(pbr("prod_asa", "#B08A62", .7, .2)); sc.collection.objects.link(asa); asa.parent = PROD; asa.location = (-.012, 0, 0); P_OBJS.append(asa)
P_OBJS.append(PROD)
LUZ_FRIA = bpy.data.lights.new("luz_fria", 'POINT'); LUZ_FRIA.energy = 0; LUZ_FRIA.color = (.55, .8, 1.0); LUZ_FRIA.shadow_soft_size = .3
lf = bpy.data.objects.new("luz_fria", LUZ_FRIA); sc.collection.objects.link(lf); lf.location = (-.85, .55, .95)
LUZ_CAL = bpy.data.lights.new("luz_calor", 'POINT'); LUZ_CAL.energy = 0; LUZ_CAL.color = (1.0, .45, .25); LUZ_CAL.shadow_soft_size = .6
lc = bpy.data.objects.new("luz_calor", LUZ_CAL); sc.collection.objects.link(lc); lc.location = (.7, -.4, 1.5)

# aire: trazos que viajan (rojo = aire caliente del ventilador normal; celeste = aire fresco del humidificador) y bruma
M_AC = emis("aire_cal", "#FF7A3C", 1.6, .55); M_AF = emis("aire_fri", "#9FE0FF", 1.6, .55); M_BR = emis("bruma", "#F2FAFF", .8, .16)
TRAZOS_C = [bola(f"A_c{j}", .02, M_AC, (1, 1, 1), (0, 0, 0), None, 10) for j in range(18)]
TRAZOS_F = [bola(f"A_f{j}", .016, M_AF, (1, 1, 1), (0, 0, 0), None, 10) for j in range(18)]
BRUMA = [bola(f"A_b{j}", .022, M_BR, (1, 1, 1), (0, 0, 0), None, 12) for j in range(40)]
SEM = [(R.uniform(0, 1), R.uniform(-1, 1), R.uniform(-1, 1)) for _ in range(44)]


def aire(trazos, a, b, f, f0, f1, ancho=.12, vel=.035, curva=.15):
    vis = f0 <= f < f1; mostrar(trazos, vis)
    if not vis: return
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; t_ = d.normalized()
    for j, o in enumerate(trazos):
        u0, sy, sz = SEM[j]; u = (u0 + (f - f0) * vel) % 1.0
        p = a + d * u + Vector((0, sy * ancho, sz * ancho * .6)) * (.4 + u) + Vector((0, 0, curva * math.sin(u * math.pi)))
        o.location = p; s = .5 + .7 * math.sin(u * math.pi); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = t_.to_track_quat('Z', 'Y'); o.scale = (s * .3, s * .3, s * 3.2)


def bruma(f, f0, f1):
    vis = f0 <= f < f1; mostrar(BRUMA, vis)
    if not vis: return
    base = PROD.matrix_world @ Vector((0, -.09, .2)); meta = Vector((XM, .78, TOP + .32))
    for j, o in enumerate(BRUMA):
        u0, sy, sz = SEM[j]; u = (u0 + (f - f0) * .012) % 1.0
        p = base.lerp(meta, u * .85) + Vector((sy * .06, sz * .04, .08 * math.sin(u * 3))) * (1 + 3 * u)
        o.location = p; s = (.3 + 1.1 * u) * clamp((f - f0) / 15); o.scale = (s, s, s * .8)



# ------------------------------------------------------------ gancho: gota que cae a la almohada + vapor (como sartén)
M_VAPOR = emis("vapor", "#FFF6EC", .9, .22)
GOTA = bola("G_gota", .016, SUDOR, (1, 1, 1.4), (0, 0, 0), None, 14)
SALPI = [bola(f"G_salpi{j}", .005, SUDOR, (1, 1, 1), (0, 0, 0), None, 8) for j in range(6)]
MANCHA = bola("G_mancha", .03, pbr("mancha", "#C9CFD6", .3, .4), (1, 1, .06), (XM + .2, .8, TOP + .123), None, 16)
VAPOR = [bola(f"G_vapor{j}", .02, M_VAPOR, (1, 1, 1), (0, 0, 0), None, 12) for j in range(16)]
G0, G1 = 6, 20                                     # la gota se suelta en G0 y cae en la almohada en G1 (el «plic» va en "1:^+20f")
P_CAE = Vector((XM + .2, .8, TOP + .128))


def gota(f):
    vis = f < G1 + 2; mostrar([GOTA], vis and f >= 0)
    a = ELLA.CZ.matrix_world @ Vector((.085, .05, .1))
    u = clamp((f - G0) / (G1 - G0)); GOTA.location = a.lerp(P_CAE, u * u); GOTA.scale = (1, 1, 1.4 + .8 * u)
    for j, o in enumerate(SALPI):
        r_ = clamp((f - G1) / 10); vis = G1 <= f < G1 + 10; mostrar([o], vis)
        an = 2 * math.pi * j / len(SALPI); o.location = P_CAE + Vector((math.cos(an) * .05 * r_, math.sin(an) * .05 * r_, .04 * math.sin(math.pi * r_)))
    MANCHA.scale = (lerp(.2, 1, clamp((f - G1) / 6)),) * 2 + (.06,); mostrar([MANCHA], G1 <= f < W("vientico"))


def vapor(f, fuerza):
    mostrar(VAPOR, fuerza > .02)
    if fuerza <= .02: return
    for j, o in enumerate(VAPOR):
        u0, sy, sz = SEM[j]; u = (u0 + f * .02) % 1.0
        base = Vector((XM + .27 + .08 * sy, .78 + .14 * sz, TOP + .14)) if j % 2 else P_CAE + Vector((.04 * sy, .04 * sz, 0))
        o.location = base + Vector((.03 * math.sin(f * .1 + j), 0, .26 * u)); s_ = (.5 + 1.3 * u) * fuerza * math.sin(math.pi * u); o.scale = (s_, s_, s_ * 1.4)


ALM = bpy.data.objects["pr_almohada"]; ALM.rotation_mode = 'XYZ'; ALM0 = ALM.location.copy()
V0, V1 = 6, 16                                     # la almohada gira entre V0 y V1; el vapor y el chisporroteo arrancan en "1:^+14f"


def sienta(f):
    """0..1: ella se medio sienta para voltear la almohada y vuelve a acostarse."""
    return lerp(.45, 1, seno(clamp(f / 5))) if f < 18 else 1 - seno(clamp((f - 18) / 10))


def voltea(f):
    mostrar([GOTA, MANCHA] + SALPI, False)
    ELLA.R.rotation_euler = (.72 * sienta(f), 0, 0)
    u = seno(clamp((f - V0) / (V1 - V0))); ALM.rotation_euler = (math.pi * u, 0, 0); ALM.location = ALM0 + Vector((0, 0, .14 * math.sin(math.pi * u)))


TAPA0 = bpy.data.objects["P_tapa"].location.copy()
# cubeta de hielo (entra desde arriba, se inclina y los cubitos caen al tanque)
M_CUB = pbr("cubeta", "#4FA3D8", .25, .5)
M_HIELO = pbr("hielo", "#E6F6FF", .05, .9)
CUBETA = vacio("I_root", (0, 0, 0))
I_OBJS = [CUBETA]
for nm, a in (("I_fondo", (-.1, -.05, -.012, .1, .05, 0)), ("I_lado1", (-.1, -.05, 0, .1, -.044, .03)), ("I_lado2", (-.1, .044, 0, .1, .05, .03)), ("I_lado3", (-.1, -.05, 0, -.094, .05, .03)), ("I_lado4", (.094, -.05, 0, .1, .05, .03))):
    o = caja(nm, *a, M_CUB, .004); o.parent = CUBETA; I_OBJS.append(o)
CUBOS = []
for j in range(6):
    o = caja(f"I_cubo{j}", -.016, -.016, -.016, .016, .016, .016, M_HIELO, .006); CUBOS.append(o); I_OBJS.append(o)
CUB_POS = [Vector((-.065 + .065 * (j % 3), -.022 + .044 * (j // 3), .02)) for j in range(6)]


def cubeta(f):
    h = W("hielo"); vis = h - 16 <= f < h + 26; mostrar([o for o in I_OBJS if o.type != 'EMPTY'], vis)
    top = PROD.matrix_world @ Vector((0, 0, .33))
    entra = cub(clamp((f - (h - 16)) / 12)); sale = cub(clamp((f - (h + 14)) / 12)); incl = seno(clamp((f - (h - 4)) / 8))
    CUBETA.location = top + Vector((.02, .02, lerp(.45, .1, entra) + .5 * sale)); CUBETA.rotation_euler = (0, lerp(0, 1.25, incl), 0)
    CUBETA.matrix_world  # noqa
    bpy.context.view_layer.update()
    for j, o in enumerate(CUBOS):
        t0 = h - 2 + j * 1.2; u = clamp((f - t0) / 7)
        p0 = CUBETA.matrix_world @ CUB_POS[j]
        if u <= 0: o.location = p0; o.rotation_euler = CUBETA.rotation_euler.copy()
        else: o.location = p0.lerp(top + Vector((-.04 + .03 * (j % 3), -.02 + .03 * (j // 3), -.06)), u * u); o.rotation_euler = (j * .7 * u, u * 2, j * .3)
        mostrar([o], vis and u < 1)


# ------------------------------------------------------------ boca sincronizada con la voz de quien habla
import json as _json, wave as _wave
import numpy as _np
_G = _json.loads((PROY / "guion.json").read_text(encoding="utf-8")); _QUIEN = {i + 1: ln.get("who", "D") for i, ln in enumerate(_G["lineas"])}
_TR = {}
for q in LN.p: a_, b_ = _TR.get(q["linea"], (9e9, 0)); _TR[q["linea"]] = (min(a_, q["s"]), max(b_, q["e"]))
with _wave.open(str(PROY / "voz.wav")) as _w:
    _sr, _sw, _raw = _w.getframerate(), _w.getsampwidth(), _w.readframes(_w.getnframes())
if _sw == 3:
    _b = _np.frombuffer(_raw, _np.uint8).reshape(-1, 3); _v = (_b[:, 0].astype(_np.int32) | (_b[:, 1].astype(_np.int32) << 8) | (_b[:, 2].astype(_np.int32) << 16)); _v = _np.where(_v >= 1 << 23, _v - (1 << 24), _v) / float(1 << 23)
else: _v = _np.frombuffer(_raw, _np.int16) / 32768.0
_n = int(_sr / 30); _ENV = _np.array([_np.sqrt(_np.mean(_v[i * _n:(i + 1) * _n] ** 2)) if i * _n < len(_v) else 0 for i in range(NF + 2)]); _ENV = _ENV / (_np.percentile(_ENV[_ENV > 0], 95) + 1e-9)


def habla(f, who):
    """0..1: apertura de boca si en el cuadro f habla `who` (D = ella, C = él)."""
    t = f / 30
    for ln, (a_, b_) in _TR.items():
        if _QUIEN[ln] == who and a_ - .03 <= t <= b_ + .03: return clamp(_ENV[min(f, len(_ENV) - 1)] * 1.25) * (.55 + .45 * abs(math.sin(f * 1.7)))
    return 0.0


def parpadeo(f, fase):
    u = (f + fase) % 100; return 1.0 if u < 2 else .5 if u < 4 else 0.0


# ------------------------------------------------------------ cámara por tomas (corte seco), lente 60
TOMAS = []
def toma(f0, f1, mira, az, el, d30, mira2=None, az2=None, el2=None, d2=None, lente=60):
    TOMAS.append(dict(f0=int(f0), f1=int(f1), m=Vector(mira), m2=Vector(mira2 or mira), az=az, az2=az if az2 is None else az2, el=el, el2=el if el2 is None else el2, d=d30, d2=d30 if d2 is None else d2, l=lente))

GANCHO = W("l2")
CERCA_M = dict(mira=(XM + .04, .56, TOP + .17), az=12, el=40, d30=1.55)
CERCA_H = dict(mira=(XH - .04, .56, TOP + .17), az=-12, el=40, d30=1.55)
toma(0, W("l2"), (XM + .02, .78, TOP + .27), 38, 30, 1.95, d2=1.7)                             # GANCHO: ella voltea la almohada y sale vapor
toma(W("l2"), W("l3"), (0, .5, TOP + .14), -3, 38, 3.0, d2=2.8)                               # los dos: él medio dormido
toma(W("l3"), W("l4"), CERCA_M["mira"], 12, 40, 1.55, d2=1.4)                                 # ella: «sudando la gota gorda»
toma(W("l4"), W("l5"), (XH + .22, .72, TOP + .32), -34, 32, 1.85, d2=1.75)                        # él voltea a la ventana
toma(W("l5"), W("ventilador"), CERCA_M["mira"], 16, 40, 1.5, d2=1.38)                         # ella: «¿para qué? si igual no ventila»
toma(W("ventilador"), W("l6"), (.45, .28, .86), 20, 28, 3.4, d2=3.2)                          # el ventilador prendido tira aire caliente
toma(W("l6"), W("solucion") - 2, CERCA_H["mira"], -16, 38, 1.5, d2=1.42)                      # él: «espere, mi amor»
toma(W("solucion") - 2, W("vientico") + 20, (-1.2, .76, .72), 22, 18, .9, d2=.78)              # el humidificador: cubeta de hielo
toma(W("vientico") + 20, W("l8"), (XM - .02, .55, TOP + .18), -14, 38, 1.8, d2=1.6)            # aire fresco a su cara: «qué delicia»
toma(W("l8"), W("l9"), CERCA_H["mira"], -12, 40, 1.55, d2=1.45)                               # él: «¿sí ve?»
toma(W("l9"), NF + 1, (0, .5, TOP + .14), 0, 42, 2.9, d2=2.7)                                 # los dos se duermen; él susurra el cierre


def camara(f):
    t = next((q for q in TOMAS if q["f0"] <= f < q["f1"]), TOMAS[-1]); u = seno(rampa(f, t["f0"], t["f1"] - t["f0"]))
    m = t["m"].lerp(t["m2"], u); az = lerp(t["az"], t["az2"], u); el = lerp(t["el"], t["el2"], u); d30 = lerp(t["d"], t["d2"], u); lente = t["l"]
    d = d30 * lente / 30; a, e = math.radians(az), math.radians(el)
    k.cam.location = m + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    k.cam.rotation_euler = (m - k.cam.location).to_track_quat('-Z', 'Y').to_euler(); k.cam_d.lens = lente


# ------------------------------------------------------------ actualizar (función pura del cuadro)
def update(f):
    camara(f)
    fresco = seno(rampa(f, W("vientico"), 30))
    LUZ_CAL.energy = lerp(55, 0, fresco); LUZ_FRIA.energy = lerp(0, 35, seno(rampa(f, W("solucion") + 4, 20)))
    FOCO.energy = lerp(55, 28, fresco)
    WORLD.inputs[0].default_value = (*[lerp(a, b, fresco) for a, b in zip(lin("#1A1020"), lin("#0B1430"))], 1)
    alivio = seno(rampa(f, W("vientico") + 4, 18))
    dM = seno(rampa(f, W("l9") + 20, 16)); dH = seno(rampa(f, W("l10") - 6, 12))
    # ella
    if f < W("l2"): yawM, mirM = .25, .2
    elif f < W("l5"): yawM, mirM = .3, .5
    elif f < W("l6"): yawM, mirM = .55, .8                                                  # fastidiada, mira el ventilador
    elif f < W("vientico"): yawM, mirM = .4, .6
    else: yawM, mirM = lerp(.4, -.15, alivio), lerp(.3, -.3, alivio)                         # hacia el aire fresco
    ELLA.pose(yaw=lerp(yawM, .1, dM), abanico=(1 - alivio) * (1 if f >= GANCHO else seno(clamp(f / 10))), fase=f * .9, respira=math.sin(f * .1),
              parpado=max(lerp(lerp(.45, .2, alivio), 1, dM), parpadeo(f, 30)), cejas=lerp(.85 if W("l5") <= f < W("l6") or f < W("l2") else .6, -.1, alivio),
              boca=habla(f, "D"), sonrisa=alivio * (1 - dM * .5), mirar=mirM * (1 - dM), sudor=1 - alivio)
    # él: medio dormido; voltea a la ventana; saca la solución; se duerme y susurra
    if W("l4") <= f < W("l5"): yawH, mirH = .55, .8
    elif W("ventilador") - 4 <= f < W("l6"): yawH, mirH = .45, .7
    elif W("solucion") <= f < W("l8"): yawH, mirH = -.5, -.6
    else: yawH, mirH = -.45, -.7
    EL.pose(yaw=lerp(yawH, -.1, dH), respira=math.sin(f * .09 + 1), parpado=max(lerp(.4 if f < W("l3") else .22, .92, dH), parpadeo(f, 75)),
            cejas=.35 if f < W("l6") else .0, boca=habla(f, "C") * (1 - .45 * dH), sonrisa=.6 if W("l6") <= f else .15, mirar=mirH * (1 - dH))
    # ventilador normal: prendido todo el tiempo; el aire caliente se ve hasta que llega el fresco
    ASP.rotation_euler = (f * .9, 0, 0)
    aire(TRAZOS_C, (FX - .2, FY, 1.02), (0, .7, TOP + .3), f, W("l2"), W("vientico") + 10, .16, .03, .08)
    # gancho: gota y vapor
    voltea(f); vapor(f, (1 - fresco) * (1 if f < W("l4") or W("l5") <= f < W("ventilador") else .5) * seno(clamp((f - 14) / 6)))
    # humidificador: aparece en «solución»; cubeta de hielo en «hielo»; aire fresco en «vientico»
    vp = f >= W("solucion"); mostrar([o for o in P_OBJS if o.type != 'EMPTY'], vp)
    PROD.scale = (1, 1, 1) if not vp else (max(.001, pop(f, W("solucion"), 10)),) * 3
    PASP.rotation_euler = (0, f * .7, 0)
    tapa = bpy.data.objects["P_tapa"]; ab = seno(clamp((f - (W("hielo") - 14)) / 6)) * (1 - seno(clamp((f - (W("hielo") + 12)) / 6)))
    tapa.location = TAPA0 + Vector((lerp(0, .16, ab), 0, lerp(0, .05, ab)))
    cubeta(f)
    aire(TRAZOS_F, PROD.matrix_world @ Vector((0, -.12, .11)), (XM, .76, TOP + .3), f, W("vientico"), NF + 1, .06, .022, .05)
    bruma(f, W("vientico") - 2, NF + 1)


# ============================================================ chequeo / camcheck / render
if OPT.get("chequeo") == "1":
    aa = lambda p: (lambda o: o.name.startswith(p))
    blandos = ("pr_sabana", "pr_doblez", "pr_almohada", "pr_almohada2", "pr_colchon")
    grupos = dict(ella=aa("M_"), el=aa("H_"), mueble=lambda o: o.name.startswith("pr_") and o.name not in blandos,
                  fan=aa("F_"), prod=lambda o: o.name.startswith("P_") and o.name != "P_tapa", lamp=aa("pr_lamp"), cubeta=lambda o: o.name.startswith("I_") and "cubo" not in o.name)
    pares = [("ella", "el"), ("ella", "mueble"), ("el", "mueble"), ("ella", "prod"), ("el", "fan"), ("prod", "lamp"), ("fan", "mueble"), ("cubeta", "prod"), ("cubeta", "lamp"), ("cubeta", "mueble")]
    k.chequeo(NF, update, grupos, pares, int(OPT.get("muestras", 40)), PROY / "choques.json", [])
elif OPT.get("camcheck"):
    malos = {}
    for f in range(0, NF, 2):
        sc.frame_set(f); update(f); bpy.context.view_layer.update(); c = k.cam.matrix_world.translation
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE') and not o.hide_render and not o.name.startswith(("A_", "est_", "pr_piso", "G_")):
                bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
                if all(min(v[i] for v in bb) - .05 <= c[i] <= max(v[i] for v in bb) + .05 for i in range(3)): malos.setdefault(o.name, []).append(f)
    print("CAMARA DENTRO:", len(malos)); [print(" ", n, v[:8]) for n, v in malos.items()]
else:
    k.render(NF, SAL, update)
