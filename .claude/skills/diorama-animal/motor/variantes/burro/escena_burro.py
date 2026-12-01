"""Escena «burro»: diorama low-poly en bloques de terreno flotante con estratos, animales facetados SIN contorno, cámara por tomas con corte seco.
Todo se ancla a guion.json → eventos (ver linea.py). Kit: toon3d.py (Freestyle apagado, material difuso facetado).

Tres bloques (uno por idea): D0 el rancho de día (gancho, «terco», agua, orejas, cierre) · D1 el experimento de la barrera con hueco ·
D2 de noche cuidando ovejas (zorro que llega y sale corriendo). Especies listas en ESP: burro, caballo, perro, zorro, oveja.

  Blender -b --factory-startup -P escena_burro.py -- <proyecto> <salida_dir> [--frames a-b] [--escala .5] [--samples 12] [--chequeo 1] [--camcheck 1]
"""
import math, random, sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from toon3d import Kit, clamp, seno, cub, back, rampa, lerp, pop   # noqa: E402
from linea import Linea  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PROY, SAL = Path(argv[0]), Path(argv[1])
OPT = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
REQ = ['terco0', 'tonto0', 'flojo0', 'orejon0', 'casi', 'terco', 'algo', 'asusta', 'corre', 'quieto', 'revisa', 'por_eso', 'no_se', 'tonto', 'pusieron', 'luego', 'cambiaron', 'atorados', 'al_burro', 'los_inv', 'flojo', 'cuidar', 'espanta', 'agua0', 'orejon', 'orejas', 'rebuzno', 'cierre', 'asi']
LN = Linea(PROY); E = LN.eventos(REQ); NF = LN.nf
k = Kit(OPT, cielo="#9CCBEA", sol_dir=(-.5, -.75, 1.0))
sc = k.sc; sc.render.use_freestyle = False
sc.eevee.taa_render_samples = int(OPT.get("samples", 12))
SOL = bpy.data.lights["sol"]; SOL.energy = 2.3; SOL.angle = math.radians(5)
WORLD = sc.world.node_tree.nodes["Background"]; WORLD.inputs[1].default_value = .95
R = random.Random(23)
DX = {"D0": 0.0, "D1": 220.0, "D2": 440.0}


# ------------------------------------------------------------ material facetado (difuso real: las facetas dan el look)
def low(nombre, hexc):
    if nombre in k.MATS: return k.MATS[nombre]
    from toon3d import lin
    m = bpy.data.materials.new(nombre); m.use_nodes = True; n = m.node_tree.nodes; n.clear()
    out = n.new("ShaderNodeOutputMaterial"); dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs[0].default_value = (*lin(hexc), 1)
    m.node_tree.links.new(dif.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(hexc), 1); k.MATS[nombre] = m; return m


def obj(nombre, me, mat):
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o


def loft(nombre, anillos, mat, lados=8, jit=.02, parent=None):
    """anillos = [(x, y, z, ry, rz)]: secciones elípticas a lo largo de un camino. Sin suavizado: caras planas."""
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); filas = []; pts = [Vector(a[:3]) for a in anillos]; rj = random.Random(hash(nombre) & 0xffff)
    for i, a in enumerate(anillos):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))
        v = t.cross(u).normalized(); u = v.cross(t).normalized(); ry, rz = a[3], a[4]; fila = []
        for j in range(lados):
            an = 2 * math.pi * (j + .5 * (i % 2)) / lados; jj = 1 + rj.uniform(-jit, jit) * (0 < i < len(anillos) - 1)
            fila.append(bm.verts.new(pts[i] + u * (ry * jj * math.cos(an)) + v * (rz * jj * math.sin(an))))
        filas.append(fila)
    for A, B in zip(filas, filas[1:]):
        for j in range(lados):
            j2 = (j + 1) % lados
            try: bm.faces.new((A[j], A[j2], B[j2], B[j]))
            except ValueError: pass
    bm.faces.new(list(reversed(filas[0]))); bm.faces.new(filas[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.parent = parent; return o


def bola(nombre, r, mat, esc=(1, 1, 1), sub=1, loc=(0, 0, 0), parent=None, jit=.08):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); rj = random.Random(hash(nombre) & 0xffff)
    for v in bm.verts: v.co *= 1 + rj.uniform(-jit, jit)
    bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.scale = esc; o.location = loc; o.parent = parent; return o


def cono(nombre, r1, r2, h, lados, mat, loc=(0, 0, 0)):
    """Base en z=0 del objeto."""
    me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts); bm.to_mesh(me); bm.free(); o = obj(nombre, me, mat); o.location = loc; return o


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, bisel=True):
    return k.caja(nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=bisel)


def vacio(nombre, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(nombre, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; e.rotation_mode = 'XYZ'; return e


# ------------------------------------------------------------ cuadrúpedo por partes (+X = frente)
ESP = dict(
    burro=dict(c="#8A847E", b="#E4DED2", o="#2E2926", hip=.6, oreja=.66, ow=.095, cuello=.85, cabeza=1.22, cola="burro", largo=1.0, panza=1.0),
    caballo=dict(c="#8A5730", b="#E9D9C1", o="#2A1A12", hip=1.0, oreja=.24, ow=.07, cuello=1.25, cabeza=1.05, cola="caballo", largo=1.1, panza=.92),
    perro=dict(c="#C98F4E", b="#F2E2C7", o="#3A2616", hip=.74, oreja=.3, ow=.09, cuello=.7, cabeza=1.05, cola="perro", largo=.92, panza=.82),
    zorro=dict(c="#D96B22", b="#F7EBDD", o="#241A14", hip=.7, oreja=.36, ow=.1, cuello=.65, cabeza=1.05, cola="zorro", largo=.95, panza=.72),
    oveja=dict(c="#F2EEE3", b="#34302C", o="#2A2622", hip=.56, oreja=.2, ow=.08, cuello=.6, cabeza=.9, cola="oveja", largo=.95, panza=1.12),
)


def animal(nm, esp, s=1.0):
    P = ESP[esp]; mc, mb, mo = low(f"{esp}_c", P["c"]), low(f"{esp}_b", P["b"]), low(f"{esp}_o", P["o"])
    root = vacio(nm); root.scale = (s, s, s); h = P["hip"]; dz = h - .74; l = P["largo"]; pz = P["panza"]
    if esp == "oveja":
        cuerpo = bola(f"{nm}_tronco", .55, mc, (1.25, .92, .85), 1, (0, 0, .84 + dz), root, .1)
        for j, (x, y, z, r) in enumerate(((-.48, .18, 1.24, .25), (.2, -.32, 1.25, .24), (.36, .28, 1.2, .22), (-.2, -.1, 1.34, .24))): bola(f"{nm}_lana{j}", r, mc, (1, 1, .85), 1, (x, y, z + dz), root, .1)
    else:
        loft(f"{nm}_tronco", [(x * l, 0, z + dz, ry * pz, rz * pz) for x, z, ry, rz in ((-.98, 1.02, .08, .1), (-.82, 1.0, .25, .27), (-.42, 1.02, .34, .36), (.2, 1.02, .33, .36), (.66, 1.04, .26, .33), (.9, 1.1, .1, .18))], mc, 9, .03, root)
        loft(f"{nm}_panza", [(x * l, 0, z + dz, ry * pz, rz * pz) for x, z, ry, rz in ((-.55, .76, .1, .06), (-.3, .69, .25, .08), (.25, .69, .24, .08), (.5, .76, .1, .06))], mb, 8, .02, root)
    cn = vacio(f"{nm}_cn", (.76 * l, 0, 1.22 + dz), root); ck = P["cuello"]; cb = P["cabeza"]
    loft(f"{nm}_cuello", [(-.14, 0, -.12, .22, .28), (.12 * ck, 0, .2 * ck, .17, .2), (.27 * ck, 0, .46 * ck, .13, .15)], mc, 7, .03, cn)
    if esp in ("burro", "caballo"): loft(f"{nm}_crin", [(-.22, 0, .1, .04, .05), (.03 * ck, 0, .46 * ck, .04, .06), (.18 * ck, 0, .68 * ck, .03, .03)], mo, 5, .02, cn)
    cz = vacio(f"{nm}_cz", (.33 * ck, 0, .56 * ck), cn)
    loft(f"{nm}_cabeza", [(-.14 * cb, 0, .02, .1, .12), (.06 * cb, 0, 0, .13, .14), (.3 * cb, 0, -.1, .1, .1), (.42 * cb, 0, -.16, .085, .08)], mc, 7, .03, cz)
    loft(f"{nm}_hocico", [(.4 * cb, 0, -.15, .085, .08), (.56 * cb, 0, -.21, .085, .07), (.64 * cb, 0, -.24, .05, .045)], mb, 7, .02, cz)
    mo2 = low("ojo", "#141210")
    for sg in (1, -1):
        bola(f"{nm}_ojo{sg}", .03, mo2, (1, 1, 1), 1, (.1 * cb, sg * .12, .05), cz, 0)
        p = vacio(f"{nm}_or{sg}", (-.07 * cb, sg * .08, .11), cz)
        loft(f"{nm}_oreja{sg}", [(0, 0, 0, P["ow"] * .55, .04), (0, 0, P["oreja"] * .5, P["ow"], .05), (0, 0, P["oreja"], .008, .008)], mo if esp == "oveja" else mc, 5, .01, p)
        if esp == "burro": loft(f"{nm}_orin{sg}", [(.035, 0, .1, .025, .012), (.05, 0, P["oreja"] * .52, .045, .012), (.035, 0, P["oreja"] * .86, .01, .008)], low("oreja_in", "#D9AFA3"), 4, .01, p)
    # patas: cadera → rodilla → casco
    PT = {}
    for nx, x, y in (("fd", .55, -.2), ("fi", .55, .2), ("td", -.6, -.2), ("ti", -.6, .2)):
        hip = vacio(f"{nm}_p{nx}", (x * l, y, h), root); ls = h / 2
        loft(f"{nm}_su{nx}", [(0, 0, 0.06, .12, .12), (0, 0, -ls, .075, .075)], mc, 6, .02, hip)
        kn = vacio(f"{nm}_k{nx}", (0, 0, -ls), hip)
        loft(f"{nm}_in{nx}", [(0, 0, .03, .07, .07), (0, 0, -ls + .09, .058, .058)], mc, 6, .02, kn)
        loft(f"{nm}_ca{nx}", [(0, 0, -ls + .1, .07, .07), (.012, 0, -ls + .025, .085, .085)], mo, 6, .01, kn)
        PT[nx] = (hip, kn)
    if P["cola"] != "oveja":
        cl = vacio(f"{nm}_cl", (-.95 * l, 0, 1.14 + dz), root); cp = P["cola"]
        if cp == "burro": loft(f"{nm}_cola", [(0, 0, 0, .03, .03), (-.1, 0, -.42, .025, .025)], mc, 5, .01, cl); loft(f"{nm}_cop", [(-.1, 0, -.4, .03, .03), (-.13, 0, -.62, .07, .07), (-.13, 0, -.76, .01, .01)], mo, 5, .03, cl)
        elif cp == "caballo": loft(f"{nm}_cola", [(0, 0, 0, .05, .05), (-.16, 0, -.4, .09, .09), (-.17, 0, -.86, .02, .02)], mo, 6, .03, cl)
        elif cp == "perro": loft(f"{nm}_cola", [(0, 0, 0, .05, .05), (-.25, 0, .25, .04, .04), (-.3, 0, .4, .01, .01)], mc, 5, .02, cl)
        else: loft(f"{nm}_cola", [(0, 0, 0, .06, .06), (-.42, 0, .1, .18, .18), (-.82, 0, .14, .12, .12), (-.98, 0, .16, .01, .01)], mc, 6, .03, cl); loft(f"{nm}_pun", [(-.82, 0, .14, .12, .12), (-.94, 0, .15, .07, .07), (-1.02, 0, .16, .005, .005)], mb, 6, .02, cl)
    else: cl = None
    return dict(root=root, nm=nm, cn=cn, cz=cz, pt=PT, cl=cl, or1=bpy.data.objects[f"{nm}_or1"], or2=bpy.data.objects[f"{nm}_or-1"], hip=h, s=s, esp=esp)


def pose(A, x, y, rumbo, fase=0, amp=0, cuello=0, yaw=0, cz=0, oreja=0, oreja2=None, echado=False, z=0, ol=None):
    A["root"].location = (x, y, z); A["root"].rotation_mode = 'XYZ'; A["root"].rotation_euler = (0, 0, rumbo)
    A["cn"].rotation_euler = (0, cuello, yaw); A["cz"].rotation_euler = (0, cz, 0)
    A["or1"].rotation_euler = (oreja, 0, 0); A["or2"].rotation_euler = (-(oreja if oreja2 is None else oreja2), 0, 0)
    for j, (nx, (hip, kn)) in enumerate(A["pt"].items()):
        ph = fase + (0, math.pi, math.pi, 0)[j]; s = math.sin(ph); hip.rotation_euler = (0, -amp * s, 0); kn.rotation_euler = (0, max(0, amp * 1.2 * math.sin(ph + 1.3)), 0)
        hide = echado; hip.hide_render = hide; hip.hide_viewport = hide
        for ch in hip.children_recursive: ch.hide_render = hide; ch.hide_viewport = hide
    if A["cl"] is not None: A["cl"].rotation_euler = (0, amp * .35 * math.sin(fase * 2), 0)
    if echado:
        A["root"].location = (x, y, z - .6 - (A["hip"] - .74) + .03)
        if A["cl"] is not None: A["cl"].rotation_euler = (0, 1.25, 0)


def ocultar(A, v):
    for o in [A["root"]] + list(A["root"].children_recursive): o.hide_render = v; o.hide_viewport = v


def ruta(pts, f0, f1, f):
    """Camina por una polilínea entre f0 y f1. → (x, y, rumbo, u_camina)."""
    u = seno(rampa(f, f0, f1 - f0)); L = [(Vector(a) - Vector(b)).length for a, b in zip(pts[1:], pts)]; tot = sum(L); d = u * tot; ac = 0; i = 0
    while i < len(L) - 1 and ac + L[i] < d: ac += L[i]; i += 1
    a, b = Vector(pts[i]), Vector(pts[i + 1]); t = (d - ac) / L[i] if L[i] else 0; p = a.lerp(b, t); r = math.atan2(b.y - a.y, b.x - a.x); return p.x, p.y, r, (f0 <= f < f1)


# ------------------------------------------------------------ escenario: terreno, pasto, dunas
def excluir(x, y, zonas):
    for z in zonas:
        if not isinstance(z[0], tuple):
            if (x - z[0]) ** 2 + (y - z[1]) ** 2 < z[2] ** 2: return True
        else:
            a, b, r = Vector(z[0]), Vector(z[1]), z[2]; p = Vector((x, y)); ab = b - a; t = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-6)); c = a + ab * t
            if (p - c).length < r: return True
    return False


def terreno(nm, ox, zonas, n=1000, S=7.0):
    from toon3d import lin
    M = (("#D8BE8D", 0, -.25), ("#C49C63", -.25, -.8), ("#8E6A45", -.8, -1.35), ("#6E6256", -1.35, -1.9))
    for i, (c, z1, z0) in enumerate(M): caja(f"sl_{nm}{i}", ox - S, -S, z0, ox + S, S, z1, low(f"tierra{i}", c), bisel=False)
    for col, nmc, cuantos in (("#BFA268", "c", n), ("#A58A52", "o", n // 2)):
        me = bpy.data.meshes.new(f"pasto_{nm}{nmc}"); bm = bmesh.new(); hechos = 0; tries = 0
        while hechos < cuantos and tries < cuantos * 30:
            tries += 1; x, y = R.uniform(-S + .2, S - .2), R.uniform(-S + .2, S - .2)
            if excluir(x, y, zonas): continue
            r = R.uniform(.05, .1); h = R.uniform(.22, .5); g = bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=r, radius2=.002, depth=h)["verts"]
            bmesh.ops.translate(bm, vec=(ox + x, y, h / 2 + .002), verts=g); hechos += 1
        bm.to_mesh(me); bm.free(); obj(f"pasto_{nm}{nmc}", me, low(f"pasto{nmc}", col))


def dunas(nm, ox):
    mat = low("duna", "#C8A06A"); mat2 = low("duna2", "#D6B27E"); r_ = random.Random(hash(nm) & 0xffff)
    for j in range(26):
        a = 2 * math.pi * j / 26 + r_.uniform(-.1, .1); d = r_.uniform(78, 110); x = ox + d * math.sin(a); y = d * math.cos(a)
        bola(f"duna_{nm}{j}", 1, mat if j % 2 else mat2, (r_.uniform(22, 36), r_.uniform(10, 18), (zz := r_.uniform(13, 17))), 2, (x, y, r_.uniform(-5.5, -2.5) - zz), None, .05)
    mn = low("nube_b", "#FFFFFF")
    for j, (dx, z, s) in enumerate(((-18, 21, 1), (14, 26, .8), (34, 18, 1.2), (-44, 26, .9))):
        for q, (u, v, r) in enumerate(((0, 0, 4), (4, .6, 3), (-3.6, .4, 2.6))): bola(f"nube_{nm}{j}{q}", r * s, mn, (1, .6, .55), 1, (ox + dx + u * s, 74, z + v * s), None, .05)


def palapa(ox, x, y, w=3.0):
    ma, mt, mr = low("poste", "#6E4B2C"), low("techo", "#C9A66B"), low("techo2", "#B48F55"); x += ox
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k.caja(f"pr_palapa_p{sx}{sy}", x + sx * w / 2 - .09, y + sy * w / 2 - .09, 0, x + sx * w / 2 + .09, y + sy * w / 2 + .09, 2.4, ma)
    o = cono("pr_palapa_t", w * 1.05, .08, 1.5, 8, mt, (x, y, 2.4)); o.rotation_euler = (0, 0, .3)
    o2 = cono("pr_palapa_b", w * 1.2, w * 1.05, .08, 8, mr, (x, y, 2.32)); o2.rotation_euler = (0, 0, .3)


def cerca(ox, x0, y0, x1, y1, nm, n=5):
    ma = low("cerca", "#7A5534"); a, b = Vector((ox + x0, y0)), Vector((ox + x1, y1))
    for i in range(n + 1):
        c = a.lerp(b, i / n); k.caja(f"pr_{nm}_p{i}", c.x - .08, c.y - .08, 0, c.x + .08, c.y + .08, 1.25, ma)
    d = (b - a); L = d.length; mid = (a + b) / 2; an = math.atan2(d.y, d.x)
    for z in (.55, 1.0):
        o = k.caja(f"pr_{nm}_r{z}", -L / 2 - .02, -.04, -.05, L / 2 + .02, .04, .05, ma); o.location = (mid.x, mid.y, z); o.rotation_euler = (0, 0, an)


def tambo(ox, x, y):
    t = k.cil("pr_tambo", ox + x, y, .55, .42, 1.1, low("tambo", "#3F88C5"), seg=12)
    for f_ in t.data.polygons: f_.use_smooth = False
    for z in (.35, .75):
        a = k.cil(f"pr_tambo_a{z}", ox + x, y, z, .44, .06, low("tambo_a", "#2A5F8F"), seg=12)
        for f_ in a.data.polygons: f_.use_smooth = False


def acacia(ox, x, y, nm, s=1.0):
    mt, mc, mc2 = low("tronco", "#5C4128"), low("copa", "#7F9B3E"), low("copa2", "#6B8732")
    loft(f"pr_acacia_{nm}t", [(ox + x, y, 0, .2 * s, .2 * s), (ox + x + .12 * s, y, 1.6 * s, .13 * s, .13 * s), (ox + x + .36 * s, y, 2.8 * s, .1 * s, .1 * s)], mt, 7, .02)
    for j, (dx, dy, dz, rx, ry, rz) in enumerate(((0.3, 0, 3.05, 1.9, 1.6, .42), (-.7, .3, 3.0, 1.2, 1.1, .36), (1.2, -.2, 2.95, 1.2, 1.0, .34))):
        bola(f"pr_acacia_{nm}c{j}", 1, mc if j % 2 == 0 else mc2, (rx * s, ry * s, rz * s), 2, (ox + x + dx * s, y + dy * s, dz * s), None, .06)


def heno(ox, x, y, nm):
    mh, mh2 = low("heno", "#E3C658"), low("heno2", "#CFAE3F")
    for j, (dx, dy, r) in enumerate(((0, 0, .55), (.5, .2, .36), (-.5, .1, .4), (.1, -.4, .36))):
        bola(f"pr_heno_{nm}{j}", r, mh if j % 2 == 0 else mh2, (1, 1, .55), 1, (ox + x + dx, y + dy, r * .34), None, .06)


# ------------------------------------------------------------ construir
OX0, OX1, OX2 = DX["D0"], DX["D1"], DX["D2"]
Z0 = [(0, 0, 2.3), (-4.6, 3.2, 2.2), (-2.3, 4.7, 1.2), ((2.5, -.5), (5.1, 4.8), 1.15), (-.3, -3.1, 1.2), (-2.4, 3.3, 1.6), (4.9, -3.2, 1.0), (3.6, -2.2, 1.0), (-3.8, -2.7, 1.0), (-1.1, 2.6, 1.3), (.2, 5.5, 1.5), (.6, 2.6, 1.6), (-2.3, -2.6, 1.4), (1.0, -3.1, 1.2), ((-.3, 5.8), (5.8, 5.8), .35), ((5.8, 5.8), (5.8, 1.0), .35)]
terreno("D0", OX0, Z0); dunas("D0", OX0)
palapa(OX0, -4.6, 3.2); tambo(OX0, -2.3, 4.7); cerca(OX0, -.3, 5.8, 5.8, 5.8, "c0"); cerca(OX0, 5.8, 5.8, 5.8, 1.0, "c1", 4); acacia(OX0, 5.2, -3.6, "a0", 1.0)
caja("pr_abrev", OX0 - 2.7, 2.5, 0, OX0 - 1.2, 3.25, .42, low("poste", "#6E4B2C"))
caja("pr_abrev_ag", OX0 - 2.55, 2.63, .42, OX0 - 1.35, 3.12, .44, low("agua", "#58B3E8"), bisel=False)
BUR0 = animal("B0", "burro"); CAB0 = animal("H0", "caballo"); OVE0 = animal("S0", "oveja", .62); PER0 = animal("G0", "perro", .55); ZOR0 = animal("Z0", "zorro", .5)
# víbora
SERP = loft("SN0_cuerpo", [(OX0 - .3 + .55 * math.sin(i * .9) * (1 - i / 16), -3.6 + i * .09, .06 + .01 * i, .06, .06) for i in range(14)], low("vibora", "#6E8B2E"), 6, .02)
S_HEAD = bola("SN0_cab", .13, low("vibora", "#6E8B2E"), (1.3, 1, .75), 1, (OX0 - .3, -2.42, .26)); S_ENT = (OX0 - .3, -3.0)
ANI_RINGS = [bpy.data.objects.new(f"ring{j}", None) for j in range(0)]
RINGS = []
for j in range(4):
    me = bpy.data.meshes.new(f"anillo{j}"); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1, radius2=.93, depth=.0001); bm.to_mesh(me); bm.free()
    o = obj(f"anillo{j}", me, k.plano("onda", "#F7D21F", 1.0)); o.location = (OX0, 0, .9); RINGS.append(o)

# D1 · el experimento
Z1 = [((-6, -4.7), (6, -4.7), 1.9), ((-3.4, -4.7), (-3.4, 2.5), 1.8), ((3.4, -4.7), (3.4, 2.5), 1.4), ((-4.8, -5.3), (3.4, -1.4), 1.5), ((0, -4.1), (-2.7, -1.6), 1.2), ((-1.4, -4.6), (-3.95, -1.95), 1.5), ((-3, 2.5), (.6, 4.2), 1.4), ((3, 2.5), (.6, 4.2), 1.4), (.6, 4.8, 1.4), ((-6.5, -.1), (6.5, -.1), .7), ((-3, -1), (3, -1), 1.3)]
terreno("D1", OX1, Z1, 800); dunas("D1", OX1)
PANEL_W, PX0 = 1.36, -6.8
PANELES = []
for i in range(10):
    x = PX0 + PANEL_W * i + PANEL_W / 2
    b = vacio(f"pr_pan{i}", (OX1 + x, 0, 0))
    objs = [caja(f"pr_panel{i}p", OX1 + x - PANEL_W / 2 + .1, -.08, 0, OX1 + x - PANEL_W / 2 + .26, .08, 1.3, low("cerca", "#7A5534")),
            caja(f"pr_panel{i}q", OX1 + x + PANEL_W / 2 - .26, -.08, 0, OX1 + x + PANEL_W / 2 - .1, .08, 1.3, low("cerca", "#7A5534")),
            caja(f"pr_panel{i}r", OX1 + x - PANEL_W / 2 + .26, -.05, .56, OX1 + x + PANEL_W / 2 - .26, .05, .66, low("cerca", "#7A5534")),
            caja(f"pr_panel{i}s", OX1 + x - PANEL_W / 2 + .26, -.05, 1.0, OX1 + x + PANEL_W / 2 - .26, .05, 1.1, low("cerca", "#7A5534"))]
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = b; o.matrix_parent_inverse = b.matrix_world.inverted(); o.matrix_world = mw
    PANELES.append(b)
heno(OX1, .6, 4.8, "h1")
BUR1 = animal("B1", "burro", 1.3); CAB1 = animal("H1", "caballo", 1.25); PER1 = animal("G1", "perro", .72)
G1 = 2; G2 = 7        # paneles donde está el hueco: primero el 2 (x≈-3), luego el 7 (x≈3.4)
XG = lambda i: PX0 + PANEL_W * i + PANEL_W / 2

# D2 · de noche, cuidando ovejas
Z2 = [(-.5, -.5, 3.4), ((.5, -1), (7, -1), 1.3), (4.5, 3, 1.0), (-5.2, -3.8, .6), ((-6.2, 4.8), (1.2, 4.8), .35)]
terreno("D2", OX2, Z2, 900); dunas("D2", OX2)
cerca(OX2, -6.2, 4.8, 1.2, 4.8, "c2"); acacia(OX2, -5.2, -3.8, "a2", 1.0)
BUR2 = animal("B2", "burro"); ZOR2 = animal("Z2", "zorro", .5)
OVEJAS = []
for j, (x, y, r) in enumerate(((-1.2, -.2, 2.4), (-.1, .5, 1.9), (-2.5, 1.1, 2.9), (-1.1, 1.1, 2.0), (-.4, -.9, 1.5), (-1.9, -.9, 2.8), (-2.8, -.2, 3.3))):
    a = animal(f"S2{j}", "oveja", .62); pose(a, OX2 + x, y, r, cuello=.25, cz=.1); OVEJAS.append((a, x, y, r))
ME = low("ojo_noche", "#101010")
OJOS_Z = []
for sg in (1, -1):
    bpy.data.objects[f"Z2_ojo{sg}"].data.materials[0] = k.plano("ojo_brilla", "#FFE066", 6.0)
ME2 = k.plano("estrella", "#F4F1DE", 2.0)
for j in range(90): bola(f"est_{j}", R.uniform(.08, .2), ME2, (1, 1, 1), 0, (OX2 + R.uniform(-55, 55), R.uniform(58, 70), R.uniform(8, 50)), None, 0)
bola("luna", 5.2, k.plano("luna", "#F2EBD3", 1.4), (1, 1, 1), 2, (OX2 + 14, 70, 34), None, 0)


# ------------------------------------------------------------ cámara por tomas (corte seco entre tomas)
def W(n): return E[n]
TOMAS = []
def toma(f0, f1, mira, az, el, d30, lente=60, mira2=None, az2=None, el2=None, d2=None): TOMAS.append(dict(f0=int(f0), f1=int(f1), m=Vector(mira), az=az, el=el, d=d30, l=lente, m2=Vector(mira2 or mira), az2=az if az2 is None else az2, el2=el if el2 is None else el2, d2=d30 if d2 is None else d2))

B = Vector((OX0, 0, 1.1)); H = Vector((OX0, -1.3, 1.62)); O = Vector((OX0, 0, 1.0))
toma(0, W("terco0"), (OX0, 0, 1.35), -15, 12, 11, mira2=(OX0, 0, 1.45), d2=8.5)
toma(W("terco0"), W("tonto0"), H, 0, 8, 3.1, mira2=H, d2=2.7)
toma(W("tonto0"), W("flojo0"), H, 70, 6, 3.4, mira2=H, az2=76)
toma(W("flojo0"), W("orejon0"), (OX0, 0, .55), -55, 18, 8, mira2=(OX0, 0, .6), d2=7)
toma(W("orejon0"), W("casi"), (OX0, -.95, 2.2), 16, 4, 3.0, mira2=(OX0, -.95, 2.28), d2=2.5)
toma(W("casi"), W("terco"), O, 24, 22, 27, az2=30, d2=25)
toma(W("terco"), W("corre"), (OX0 + 1.0, -.6, 1.05), -12, 12, 13, d2=12)
toma(W("corre"), W("quieto"), (OX0 + 2.0, 1.4, 1.0), -14, 22, 21, d2=20)
toma(W("quieto"), W("por_eso"), (OX0 - .1, -1.4, 1.85), -32, 10, 7.5, d2=6.8)
toma(W("por_eso"), W("no_se"), (OX0 + 2.0, 1.6, 1.0), 12, 24, 23, d2=21.5)
toma(W("no_se"), W("tonto"), H, -4, 8, 3.6, mira2=H, d2=2.9)
M1 = Vector((OX1, .6, .5))
toma(W("tonto"), W("luego"), M1, 8, 46, 29, az2=12, d2=27)
toma(W("luego"), W("atorados"), M1, -6, 50, 29, az2=-9, d2=28)
toma(W("atorados"), W("al_burro"), (OX1 - 3.1, -.6, .9), 2, 26, 12.5, d2=11.5)
toma(W("al_burro"), W("los_inv"), (OX1 + .5, .8, .6), 16, 46, 24, az2=20, d2=22)
toma(W("los_inv"), W("flojo"), (OX1 + .6, 3.6, 2.2), 34, 16, 8, az2=30, d2=7)
M2 = Vector((OX2 - .5, -.2, .9))
toma(W("flojo"), W("cuidar"), M2, 18, 16, 15, az2=14, d2=14)
toma(W("cuidar"), W("espanta"), (OX2 + 2.0, -.6, .9), -12, 14, 15.5, d2=14.8)
toma(W("espanta"), W("agua0"), (OX2 + 3.4, -.8, .85), -6, 11, 13.5, d2=12.8)
toma(W("agua0"), W("orejon"), (OX0 - .9, 2.5, 1.85), 24, 18, 11, az2=30, d2=9)
toma(W("orejon"), W("orejas"), (OX0, -1.0, 2.05), 8, 6, 3.4, d2=2.8)
toma(W("orejas"), W("rebuzno"), (OX0, -1.0, 2.1), -36, 12, 3.3, az2=-44, d2=2.9)
toma(W("rebuzno"), W("cierre"), (OX0, 0, .8), 16, 56, 30, az2=22, d2=33)
toma(W("cierre"), W("asi"), O, -26, 22, 30, az2=-14, d2=28)
toma(W("asi"), NF + 1, H, -2, 8, 3.8, mira2=H, d2=2.9)


def camara(f):
    t = next((q for q in TOMAS if q["f0"] <= f < q["f1"]), TOMAS[-1]); u = seno(rampa(f, t["f0"], t["f1"] - t["f0"]))
    m = t["m"].lerp(t["m2"], u); az = lerp(t["az"], t["az2"], u); el = lerp(t["el"], t["el2"], u); d30 = lerp(t["d"], t["d2"], u); lente = t["l"]
    d = d30 * lente / 30; a, e = math.radians(az), math.radians(el)
    k.cam.location = m + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    k.cam.rotation_euler = (m - k.cam.location).to_track_quat('-Z', 'Y').to_euler(); k.cam_d.lens = lente


# ------------------------------------------------------------ actualizar
def noche(u):
    from toon3d import lin
    WORLD.inputs[0].default_value = (*(lerp(a, b, u) for a, b in zip(lin("#9CCBEA"), lin("#101C3B"))), 1)
    WORLD.inputs[1].default_value = lerp(.95, 1.5, u); SOL.energy = lerp(2.3, 1.1, u)
    SOL.color = tuple(lerp(a, b, u) for a, b in zip((1, 1, 1), (.55, .68, 1.0)))


FR = lambda f: f * .42    # fase de caminata


def update(f):
    camara(f)
    noche(1.0 if W("flojo") <= f < W("agua0") else 0.0)
    # ---- D0: gancho + terco + agua + orejas + cierre
    tiempo = math.sin(f * .06); oreja_viva = .03 * math.sin(f * .19) + (.42 * math.exp(-((f - W("orejon0")) / 4) ** 2) if abs(f - W("orejon0")) < 12 else 0)
    # el burro de D0
    if f < W("flojo0") or (W("orejon0") <= f < W("terco")):
        pose(BUR0, OX0, 0, -math.pi / 2, cuello=.02 + .02 * tiempo, oreja=oreja_viva)
    elif f < W("orejon0"):
        pose(BUR0, OX0, 0, -2.2, cuello=-.05, cz=.1, oreja=.32, oreja2=.34, echado=True)
    elif W("terco") <= f < W("tonto"):
        dd = seno(rampa(f, W("revisa"), 14)); yaw = .55 * dd * math.sin((f - W("revisa")) * .12) if f > W("revisa") + 10 else 0
        cue = .55 * dd; pensar = seno(rampa(f, W("no_se"), 10))
        pose(BUR0, OX0, 0, -math.pi / 2, cuello=lerp(cue, .05, pensar), yaw=yaw * (1 - pensar), cz=lerp(.25 * dd, 0, pensar), oreja=-.35 * dd + .22 * pensar * math.sin(f * .3))
    elif W("agua0") <= f < W("orejon"):
        d_ = seno(rampa(f, W("agua0") + 4, 14)); sorb = .03 * math.sin(f * .4)
        pose(BUR0, OX0 - .15, 2.6, 3.05, cuello=lerp(.1, .6, d_) + sorb, cz=lerp(0, .3, d_), oreja=.1)
    elif W("orejon") <= f < W("rebuzno"):
        cal = rampa(f, W("orejas"), 12)
        pose(BUR0, OX0, 0, -math.pi / 2, cuello=.0, oreja=.25 * math.sin(f * .3) * (1 - cal) + .32 * cal + .06 * math.sin(f * .55), oreja2=.25 * math.sin(f * .3 + 1) * (1 - cal) + .32 * cal - .06 * math.sin(f * .55))
    elif W("rebuzno") <= f < W("cierre"):
        rb = seno(rampa(f, W("rebuzno"), 8)) * (1 - seno(rampa(f, W("cierre") - 8, 8)))
        pose(BUR0, OX0, 0, -math.pi / 2, cuello=-.35 * rb, cz=-.42 * rb, oreja=-.25 * rb)
    else:
        pose(BUR0, OX0, 0, -math.pi / 2, cuello=.03 * tiempo, oreja=.08 * math.sin(f * .17))
    # caballo de D0: solo terco y cierre
    ve_cab = W("terco") <= f < W("tonto") or f >= W("cierre")
    ocultar(CAB0, not ve_cab)
    if ve_cab:
        if f < W("terco") + 1 or f >= W("cierre"):
            pose(CAB0, OX0 + 2.5, -.4, -math.pi / 2 + .2, cuello=.05)
        else:
            rx, ry, rr, cam = ruta([(2.5, -.4), (5.1, 4.8)], W("corre"), W("corre") + 28, f)
            sus = seno(rampa(f, W("asusta"), 6))
            pose(CAB0, OX0 + rx, ry, (-math.pi / 2 + .2) if f < W("corre") else rr, FR(f) * 2, .85 if cam else 0, cuello=-.35 * sus if f < W("corre") + 28 else .05, oreja=-.5 * sus)
    # víbora
    vis = W("algo") <= f < W("no_se")
    p_s = pop(f, W("algo"), 10) if vis else 0
    SERP.hide_render = not vis; SERP.hide_viewport = not vis; S_HEAD.hide_render = not vis; S_HEAD.hide_viewport = not vis
    SERP.scale = (max(p_s, .001), max(p_s, .001), max(p_s, .001)); S_HEAD.location = (OX0 - .3, -2.42, .26 + .04 * math.sin(f * .25)); S_HEAD.scale = (1.3 * max(p_s, .001), max(p_s, .001), .75 * max(p_s, .001))
    # reparto del cierre
    cast = f >= W("cierre") and f < W("asi")
    for a, x, y, r, sc_ in ((OVE0, -2.3, -2.6, 1.1, .62), (PER0, 1.0, -3.1, 2.4, .55), (ZOR0, 3.3, -2.3, 2.7, .5)):
        ocultar(a, not cast)
        if cast:
            p = pop(f, W("cierre") + 4, 12); a["root"].scale = (sc_ * max(p, .001),) * 3; pose(a, OX0 + x, y, r, cuello=.1 * math.sin(f * .08))
    # anillos del rebuzno
    for j, o in enumerate(RINGS):
        t = ((f - W("rebuzno") - j * 9) % 36) / 36; v = W("rebuzno") + j * 9 <= f < W("cierre")
        o.hide_render = not v; o.hide_viewport = not v
        if v: s_ = 1.8 + 15 * t; o.scale = (s_, s_, 1)

    # ---- D1: barrera con hueco
    # panel del hueco 1 regresa; panel del hueco 2 se quita
    drop = rampa(f, W("cambiaron"), 8); quit_ = rampa(f, W("cambiaron") + 8, 8)
    for i, b in enumerate(PANELES):
        z = 0
        if i == G1: z = 9.0 if drop == 0 else 9 * (1 - cub(drop))
        if i == G2: z = 9.0 * cub(quit_)
        b.location.z = z; vis_ = z < 8.9
        for ch in b.children: ch.hide_render = not vis_; ch.hide_viewport = not vis_
    # burro: 1ª pasada por el hueco 1 (hasta «luego»), reseteo en «luego», atorados, 2ª pasada por el hueco 2
    gx1, gx2 = XG(G1), XG(G2); ini = (gx1 - 1.4, -5.3)
    if f < W("luego"):
        x, y, r, c = ruta([ini, (gx1, -1.2), (gx1, 1.2), (.6, 3.3)], W("pusieron"), W("luego") - 8, f)
        comer = f >= W("luego") - 6
        pose(BUR1, OX1 + x, y, r, FR(f), .5 if c else 0, cuello=.8 if comer else .05, cz=.4 if comer else 0)
    elif f < W("al_burro"):
        p_ = seno(rampa(f, W("luego"), 12)); x, y = ini
        pose(BUR1, OX1 + x, y, .9, cuello=.05, cz=.05 * math.sin(f * .2))
    else:
        x, y, r, c = ruta([ini, (gx2, -1.4), (gx2, 1.3), (.9, 3.3)], W("al_burro"), W("los_inv") - 3, f)
        lleg = rampa(f, W("los_inv") - 3, 10)
        pose(BUR1, OX1 + x, y, r if c else math.atan2(4.8 - 3.3, .6 - .9), FR(f), .5 if c else 0, cuello=lerp(.05, .8, lleg), cz=lerp(0, .42, lleg) + .03 * math.sin(f * .4) * lleg, oreja=.08 * math.sin(f * .2))
    # caballo y perro
    if f < W("cambiaron"):
        pose(CAB1, OX1 + gx1 + 2.0, -4.6, 1.5, cuello=.05); pose(PER1, OX1 + gx1 + 3.4, -4.1, 1.7)
    else:
        for an, ini_, fin_, f0_ in ((CAB1, (gx1 + 2.0, -4.6), (gx1 - .55, -1.95), W("atorados") - 34), (PER1, (gx1 + 3.4, -4.1), (gx1 + .7, -1.6), W("atorados") - 22)):
            x, y, r, c = ruta([ini_, fin_], f0_, W("atorados") + 2, f); sh = math.sin((f - W("atorados")) * .45) * .22 if f > W("atorados") + 2 else 0
            pose(an, OX1 + x, y, r if c else 1.57, FR(f), .5 if c else 0, cuello=.08, yaw=sh)

    # ---- D2: noche, ovejas y zorro
    # burro patrulla; al «espanta» carga
    fx0 = W("cuidar") + 8
    zx, zy, zr, zc = ruta([(7.6, -1.2), (4.7, -1.0)], fx0, W("espanta") - 2, f)
    if f >= W("espanta"):
        u = seno(rampa(f, W("espanta"), 16)); zx = 4.7 + 7 * u; zy = -1.0 - .1 * u; zr = .05; zc = True
    pose(ZOR2, OX2 + zx, zy, zr if f >= W("espanta") else (3.14 if zc else 3.0), FR(f) * 1.6, .8 if zc else 0, cuello=.1, oreja=-.25 if f >= W("espanta") else 0)
    if f < W("espanta"):
        xx = lerp(1.3, 1.8, seno(rampa(f, W("cuidar"), 16)))
        pose(BUR2, OX2 + xx, -.8, 0, cuello=.05 + .25 * seno(rampa(f, fx0 + 10, 12)), oreja=.25 * math.sin(f * .24) if f > fx0 else 0)
    else:
        xx = 1.8 + 1.5 * seno(rampa(f, W("espanta"), 13))
        pose(BUR2, OX2 + xx, -.8, 0, FR(f) * 1.6, .7 if f < W("espanta") + 13 else 0, cuello=-.05, oreja=-.32)
    # ovejas: balanceo mínimo de la cabeza
    for (a, x, y, r), jj in zip(OVEJAS, range(len(OVEJAS))):
        a["cn"].rotation_euler = (0, .25 + .06 * math.sin(f * .07 + jj), 0)


# ============================================================ chequeo / camcheck / render
if OPT.get("chequeo") == "1":
    aa = lambda p: (lambda o: o.name.startswith(p))
    grupos = dict(B0=aa("B0_"), H0=aa("H0_"), S0=aa("S0_"), G0=aa("G0_"), Z0=aa("Z0_"), B1=aa("B1_"), H1=aa("H1_"), G1=aa("G1_"), B2=aa("B2_"), Z2=aa("Z2_"),
                  **{f"S2{j}": aa(f"S2{j}_") for j in range(7)}, pr=aa("pr_"), sn=aa("SN0_"), sl=aa("sl_"), pasto=aa("pasto_"))
    an = ["B0", "H0", "S0", "G0", "Z0", "B1", "H1", "G1", "B2", "Z2"]
    pares = [(a, "pr") for a in an] + [(a, "sl") for a in an] + [(a, "pasto") for a in an] + [("B0", "H0"), ("B0", "sn"), ("B1", "H1"), ("B1", "G1"), ("H1", "G1"), ("B2", "Z2"), ("S0", "pasto"), ("pr", "pasto")] + [(a, b) for j in range(7) for a, b in ((f"S2{j}", "B2"), (f"S2{j}", "Z2"), (f"S2{j}", "pasto"), (f"S2{j}", "sl"))] + [(f"S2{i}", f"S2{j}") for i in range(7) for j in range(i + 1, 7)]
    k.chequeo(NF, update, grupos, pares, int(OPT.get("muestras", 40)), PROY / "choques.json", [])
elif OPT.get("camcheck"):
    malos = {}
    for f in range(0, NF, 2):
        sc.frame_set(f); update(f); bpy.context.view_layer.update(); c = k.cam.matrix_world.translation
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE') and not o.hide_render and not o.name.startswith(("anillo", "duna", "nube", "est_", "luna", "pasto")):
                bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
                if all(min(v[i] for v in bb) - .15 <= c[i] <= max(v[i] for v in bb) + .15 for i in range(3)): malos.setdefault(o.name, []).append(f)
    print("CAMARA DENTRO:", len(malos)); [print(" ", n, v[:8]) for n, v in malos.items()]
else:
    k.render(NF, SAL, update)
