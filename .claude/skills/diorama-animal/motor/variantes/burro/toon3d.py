"""Kit común del estilo casa-3d-problema (Blender 5.2, Eevee + Freestyle). Lo importan las escenas (escena_obra.py, …).
Aprendido en el reel 20 v2: contorno Freestyle de grosor fijo; toon = Diffuse→ShaderToRGB→rampa constante (umbral .78)→emisión;
cámara = spline Hermite con tangentes acotadas (no se pasa de los puntos); todo con origen en su centro para poder hacer pop con overshoot."""
import math, sys, time
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

if bpy.app.version < (4, 2, 0):     # el kit usa EEVEE nuevo (4.2+): con un Blender viejo, aviso claro en vez de un error a media escena
    print(f"Error: este kit necesita Blender 4.2 o superior y este es {bpy.app.version_string}. Instala uno nuevo (INSTALAR.md).", flush=True); sys.exit(1)


def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def seno(u): u = clamp(u); return -(math.cos(math.pi * u) - 1) / 2
def cub(u): u = clamp(u); return 1 - (1 - u) ** 3
def back(u, s=1.6): u = clamp(u) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2
def rampa(f, f0, dur): return clamp((f - f0) / max(dur, 1))
def lerp(a, b, u): return a + (b - a) * u
def pop(f, f0, dur=14, s=1.7): return back(rampa(f, f0, dur), s) if f >= f0 else 0.0


def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


class Kit:
    def __init__(self, opt, cielo="#A9D3F2", sol_dir=(-.45, -.85, 1.0)):
        self.opt = opt; sc = self.sc = bpy.context.scene
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        try: sc.render.engine = 'BLENDER_EEVEE'
        except TypeError: sc.render.engine = 'BLENDER_EEVEE_NEXT'      # Blender 4.2–4.5 lo llama así
        esc = float(opt.get("escala", 1))
        sc.render.resolution_x, sc.render.resolution_y = int(1080 * esc), int(1920 * esc)
        sc.eevee.taa_render_samples = int(opt.get("samples", 12))
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
        try: sc.eevee.use_shadows = True; sc.eevee.use_raytracing = False; sc.eevee.use_fast_gi = False
        except Exception: pass
        sc.render.use_persistent_data = True
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 15
        sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.6 * esc
        fs = sc.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(140); fs.use_culling = True
        ls = fs.linesets[0]; ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
        ls.linestyle.color = lin("#1d1d22"); ls.linestyle.thickness = 1.0
        self.SIN = bpy.data.collections.new("SinLinea"); sc.collection.children.link(self.SIN)
        ls.select_by_collection = True; ls.collection = self.SIN; ls.collection_negation = 'EXCLUSIVE'
        w = bpy.data.worlds.new("cielo"); sc.world = w; w.use_nodes = True
        bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*lin(cielo), 1); bg.inputs[1].default_value = 1.0
        sol = bpy.data.lights.new("sol", 'SUN'); sol.energy = 3.2; sol.angle = math.radians(1.0)
        so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so); so.rotation_euler = (-Vector(sol_dir).normalized()).to_track_quat('-Z', 'Y').to_euler()
        self.cam_d = bpy.data.cameras.new("cam"); self.cam_d.lens = 30; self.cam_d.sensor_fit = 'VERTICAL'; self.cam_d.sensor_height = 24
        self.cam_d.clip_start = .05; self.cam_d.clip_end = 400
        self.cam = bpy.data.objects.new("cam", self.cam_d); sc.collection.objects.link(self.cam); sc.camera = self.cam
        self.MATS = {}; self.C = []

    # ---------------------------------------------------------------- materiales
    def toon(self, nombre, hexc, sombra=.78, tinte="#6a7fa8"):
        if nombre in self.MATS: return self.MATS[nombre]
        m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear()
        out = n.new("ShaderNodeOutputMaterial"); dif = n.new("ShaderNodeBsdfDiffuse"); s2r = n.new("ShaderNodeShaderToRGB")
        bw = n.new("ShaderNodeRGBToBW"); rp = n.new("ShaderNodeValToRGB"); em = n.new("ShaderNodeEmission")
        base = lin(hexc); t = lin(tinte); sh = [b * sombra * .82 + tt * .06 for b, tt in zip(base, t)]
        rp.color_ramp.interpolation = 'CONSTANT'
        rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (*sh, 1)
        rp.color_ramp.elements[1].position = .78; rp.color_ramp.elements[1].color = (*base, 1)
        nt.links.new(dif.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], rp.inputs[0])
        nt.links.new(rp.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
        m.diffuse_color = (*base, 1); self.MATS[nombre] = m; return m

    def plano(self, nombre, hexc, fuerza=1.0, alfa=1.0):
        if nombre in self.MATS: return self.MATS[nombre]
        m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear()
        out = n.new("ShaderNodeOutputMaterial"); em = n.new("ShaderNodeEmission"); em.inputs[0].default_value = (*lin(hexc), 1); em.inputs[1].default_value = fuerza
        if alfa < 1:
            tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alfa
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
            try: m.surface_render_method = 'BLENDED'
            except Exception: m.blend_method = 'BLEND'
        else:
            nt.links.new(em.outputs[0], out.inputs[0])
        self.MATS[nombre] = m; return m

    def ladrillo(self, nombre, c1, c2, junta, alto_hilada, largo=.27, sombra=.78):
        """Tabique estilizado: ShaderNodeTexBrick en coordenadas de mundo (u = a lo largo del muro según la normal, v = z) multiplicado por la luz toon."""
        m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; n.clear(); L = nt.links.new
        out = n.new("ShaderNodeOutputMaterial"); geo = n.new("ShaderNodeNewGeometry"); sp = n.new("ShaderNodeSeparateXYZ"); sn = n.new("ShaderNodeSeparateXYZ")
        ax = n.new("ShaderNodeMath"); ax.operation = 'ABSOLUTE'; ay = n.new("ShaderNodeMath"); ay.operation = 'ABSOLUTE'
        m1 = n.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; m2 = n.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; su = n.new("ShaderNodeMath"); su.operation = 'ADD'
        cb = n.new("ShaderNodeCombineXYZ"); br = n.new("ShaderNodeTexBrick")
        L(geo.outputs["Position"], sp.inputs[0]); L(geo.outputs["Normal"], sn.inputs[0]); L(sn.outputs[0], ax.inputs[0]); L(sn.outputs[1], ay.inputs[0])
        L(sp.outputs[0], m1.inputs[0]); L(ay.outputs[0], m1.inputs[1]); L(sp.outputs[1], m2.inputs[0]); L(ax.outputs[0], m2.inputs[1])
        L(m1.outputs[0], su.inputs[0]); L(m2.outputs[0], su.inputs[1]); L(su.outputs[0], cb.inputs[0]); L(sp.outputs[2], cb.inputs[1])
        L(cb.outputs[0], br.inputs["Vector"])
        br.offset = .5; br.offset_frequency = 2; br.squash = 1.0; br.squash_frequency = 2
        br.inputs["Color1"].default_value = (*lin(c1), 1); br.inputs["Color2"].default_value = (*lin(c2), 1); br.inputs["Mortar"].default_value = (*lin(junta), 1)
        br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = .014; br.inputs["Mortar Smooth"].default_value = 0.0; br.inputs["Bias"].default_value = 0.0
        br.inputs["Brick Width"].default_value = largo; br.inputs["Row Height"].default_value = alto_hilada
        dif = n.new("ShaderNodeBsdfDiffuse"); s2r = n.new("ShaderNodeShaderToRGB"); bw = n.new("ShaderNodeRGBToBW"); rp = n.new("ShaderNodeValToRGB")
        rp.color_ramp.interpolation = 'CONSTANT'; g = sombra * .82
        rp.color_ramp.elements[0].position = 0; rp.color_ramp.elements[0].color = (g, g, g * 1.04, 1); rp.color_ramp.elements[1].position = .78; rp.color_ramp.elements[1].color = (1, 1, 1, 1)
        mix = n.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        em = n.new("ShaderNodeEmission")
        L(dif.outputs[0], s2r.inputs[0]); L(s2r.outputs[0], bw.inputs[0]); L(bw.outputs[0], rp.inputs[0])
        L(br.outputs["Color"], mix.inputs[6]); L(rp.outputs[0], mix.inputs[7]); L(mix.outputs[2], em.inputs[0]); L(em.outputs[0], out.inputs[0])
        m.diffuse_color = (*lin(c1), 1); self.MATS[nombre] = m; return m

    def alfa(self, mat, a):
        """Cambia la opacidad de un material plano con mezcla (para rayos X)."""
        n = mat.node_tree.nodes.get("Mix Shader")
        if n: n.inputs[0].default_value = a

    # ---------------------------------------------------------------- geometría
    def _obj(self, nombre, me, mat, linea=True):
        o = bpy.data.objects.new(nombre, me); (self.sc.collection if linea else self.SIN).objects.link(o)
        if mat: o.data.materials.append(mat)
        return o

    def caja(self, nombre, x0, y0, z0, x1, y1, z1, mat, linea=True, bisel=True):
        me = bpy.data.meshes.new(nombre); bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
        bm.to_mesh(me); bm.free(); o = self._obj(nombre, me, mat, linea); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        if bisel: self.bisel(o, min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))
        return o

    @staticmethod
    def bisel(o, menor, ancho=.02):
        """Regla del estilo: biseles siempre (las aristas agarran luz). 3 segmentos → ningún pliegue baja de 140°: Freestyle no dibuja líneas de más."""
        w = min(ancho, menor * .28)
        if w < .002: return
        m = o.modifiers.new("bisel", 'BEVEL'); m.width = w; m.segments = 3; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)

    def cil(self, nombre, cx, cy, cz, r, h, mat, seg=40, linea=True, eje="z", tapa=True):
        me = bpy.data.meshes.new(nombre); bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=tapa, segments=seg, radius1=r, radius2=r, depth=h)
        if eje == "x": bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((0, math.pi / 2, 0)).to_matrix())
        if eje == "y": bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((math.pi / 2, 0, 0)).to_matrix())
        for f_ in bm.faces: f_.smooth = True
        bm.to_mesh(me); bm.free(); o = self._obj(nombre, me, mat, linea); o.location = (cx, cy, cz); return o

    def esfera(self, nombre, r, mat, linea=False, seg=16):
        me = bpy.data.meshes.new(nombre); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=r)
        for f_ in bm.faces: f_.smooth = True
        bm.to_mesh(me); bm.free(); return self._obj(nombre, me, mat, linea)

    def revolver(self, nombre, perfil, mat, a0=0.0, a1=2 * math.pi, seg=48, linea=True):
        me = bpy.data.meshes.new(nombre); bm = bmesh.new(); full = abs(a1 - a0 - 2 * math.pi) < 1e-6; vueltas = seg if full else seg + 1; filas = []
        for k in range(vueltas):
            a = a0 + (a1 - a0) * k / seg; c, s = math.cos(a), math.sin(a)
            filas.append([bm.verts.new((r * c, r * s, z)) for r, z in perfil])
        for k in range(seg):
            A = filas[k]; B = filas[(k + 1) % vueltas]
            for j in range(len(perfil) - 1):
                try: bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
                except ValueError: pass
        for f_ in bm.faces: f_.smooth = True
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free(); return self._obj(nombre, me, mat, linea)

    def tubo(self, nombre, pts, r, mat, linea=True, res=3):
        cu = bpy.data.curves.new(nombre, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        o = bpy.data.objects.new(nombre, cu); (self.sc.collection if linea else self.SIN).objects.link(o); cu.materials.append(mat); return o

    def puntos(self, o, pts):
        sp = o.data.splines[0]
        if len(sp.points) != len(pts):
            o.data.splines.remove(sp); sp = o.data.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1)

    def grupo(self, nombre, pivote, objs):
        e = bpy.data.objects.new(nombre, None); self.sc.collection.objects.link(e); e.location = pivote
        bpy.context.view_layer.update()
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_world = mw
        return e

    def dinamica(self, nombre, mat, linea=False):
        me = bpy.data.meshes.new(nombre); return self._obj(nombre, me, mat, linea)

    @staticmethod
    def catenaria(a, b, caida, n=18):
        a, b = Vector(a), Vector(b); return [tuple(a.lerp(b, k / n) - Vector((0, 0, caida * 4 * (k / n) * (1 - k / n)))) for k in range(n + 1)]

    # ---------------------------------------------------------------- mundo de barrio (calle, banqueta, poste, árboles, vecinos, nubes)
    def arbol(self, nm, x, y, s=1.0):
        M = self.M
        self.cil(nm + "_t", x, y, 1.1 * s, .14 * s, 2.2 * s, M["tronco"], seg=12)
        for k, (dx, dy, dz, r) in enumerate(((0, 0, 2.6, .95), (.6, .2, 2.3, .7), (-.55, -.1, 2.35, .72), (.1, .45, 3.1, .7), (-.2, -.4, 3.0, .65))):
            o = self.esfera(f"{nm}_c{k}", r * s, M["copa" if k % 2 == 0 else "copa2"], True, 14); o.location = (x + dx * s, y + dy * s, dz * s)

    def tinaco_simple(self, nm, x, y, z, s=.8):
        p = [(0, 0), (.55 * s, 0), (.6 * s, .08), (.6 * s, 1.15 * s), (.5 * s, 1.35 * s), (.25 * s, 1.42 * s), (.25 * s, 1.5 * s), (0, 1.5 * s)]
        o = self.revolver(nm, p, self.M["tinaco"], seg=32); o.location = (x, y, z); return o

    def nubes(self):
        mat = self.plano("nube", "#FFFFFF"); self.NUBES = []
        for k, (x, z, s) in enumerate(((-30, 34, 1.0), (8, 40, .8), (40, 30, 1.2), (-6, 26, .6), (-60, 31, .9))):
            partes = []
            for j, (dx, dz, r) in enumerate(((0, 0, 4), (4, .8, 3.2), (-3.8, .4, 2.8), (1.5, 2.2, 3))):
                o = self.esfera(f"nube{k}{j}", r * s, mat, False, 20); o.location = (x + dx * s, 95, z + dz * s); o.scale = (1, .3, .55); partes.append((o, o.location.copy()))
            self.NUBES.append(partes)

    def mover_nubes(self, f):
        for k, partes in enumerate(self.NUBES):
            for o, l0 in partes: o.location = (l0.x + f * .012 * (1 + .3 * k), l0.y, l0.z)

    def ventana(self, nm, x, y, z, wv, hv):
        M = self.M
        for a in ((x - wv / 2 - .08, y - .06, z - .08, x - wv / 2, y, z + hv + .08), (x + wv / 2, y - .06, z - .08, x + wv / 2 + .08, y, z + hv + .08),
                  (x - wv / 2, y - .06, z - .08, x + wv / 2, y, z), (x - wv / 2, y - .06, z + hv, x + wv / 2, y, z + hv + .08)):
            self.caja(nm + "m" + f"{a[0]:.2f}{a[2]:.2f}", *a, M["marco"])
        self.caja(nm + "v", x - wv / 2, y - .05, z, x + wv / 2, y - .02, z + hv, M["vidrio"]); self.caja(nm + "c", x - .03, y - .08, z, x + .03, y - .04, z + hv, M["marco"])

    # ---------------------------------------------------------------- cámara
    def K(self, f, pos, mira, lente=30): self.C.append((int(f), Vector(pos), Vector(mira), lente))

    def KA(self, f, mira, az, el, d30, lente=60):
        """Cámara por ángulos: az = grados desde el frente (−y) hacia +x, el = elevación, d30 = distancia que tendría con 30 mm (se escala con la lente
        para conservar el encuadre). Regla del estilo: lente ≥ 55 (casi ortográfica, sin verticales que converjan); primeros planos ≥ 50."""
        d = d30 * lente / 30; a, e = math.radians(az), math.radians(el); m = Vector(mira)
        self.C.append((int(f), m + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))), m, lente))

    @staticmethod
    def _tan(pa, pb, pc, ten):
        d = pc - pa
        if d.length < 1e-6: return Vector((0, 0, 0))
        return d.normalized() * min((pc - pb).length, (pb - pa).length) * ten

    def _herm(self, p0, p1, p2, p3, u, ten=.9):
        m1 = self._tan(p0, p1, p2, ten); m2 = self._tan(p1, p2, p3, ten); u2, u3 = u * u, u * u * u
        return p1 * (2 * u3 - 3 * u2 + 1) + m1 * (u3 - 2 * u2 + u) + p2 * (-2 * u3 + 3 * u2) + m2 * (u3 - u2)

    def camara(self, f, sacudida=0.0):
        C = sorted(self.C, key=lambda q: q[0]); n = len(C); pos, mira, lente = C[-1][1], C[-1][2], C[-1][3]
        for k in range(n - 1):
            if C[k][0] <= f < C[k + 1][0]:
                a, b = C[max(k - 1, 0)], C[k]; c_, d = C[k + 1], C[min(k + 2, n - 1)]
                u = (f - b[0]) / max(c_[0] - b[0], 1); u = .5 * u + .5 * seno(u)
                pos = self._herm(a[1], b[1], c_[1], d[1], u); mira = self._herm(a[2], b[2], c_[2], d[2], u); lente = lerp(b[3], c_[3], seno(u)); break
        drift = Vector((.05 * math.sin(f * .011), .04 * math.cos(f * .009), .03 * math.sin(f * .013)))
        sh = Vector((math.sin(f * 2.1), math.cos(f * 2.7), math.sin(f * 3.3) * .5)) * sacudida
        self.cam.location = pos + drift + sh
        self.cam.rotation_euler = (mira + sh * .5 - self.cam.location).to_track_quat('-Z', 'Y').to_euler(); self.cam_d.lens = lente

    # ---------------------------------------------------------------- chequeo de interpenetración (regla: nada se mete en nada)
    def bvh(self, o, encoge=.004):
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
        if me is None or not len(me.polygons): 
            if me is not None: ev.to_mesh_clear()
            return None
        mw = ev.matrix_world; vs = [mw @ (v.co - v.normal * encoge) for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear(); return BVHTree.FromPolygons(vs, ps)

    def booleano(self, base, cortes):
        """Resta las cajas `cortes` de `base` (booleano EXACT aplicado): malla limpia, sin caras internas ni aristas de más para Freestyle."""
        vl = bpy.context.view_layer
        for c in cortes:
            m = base.modifiers.new("corte", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c
        for o in list(self.sc.objects):
            if o is not None:
                try: o.select_set(False)
                except Exception: pass
        vl.objects.active = base; base.select_set(True)
        for m in [m for m in base.modifiers if m.type == 'BOOLEAN']: bpy.ops.object.modifier_apply(modifier=m.name)
        for c in cortes: bpy.data.objects.remove(c)
        return base

    def zfight(self, a, b, tol=.005):
        """z-fighting real: una cara de `a` a < tol de una cara de `b` con la MISMA orientación (las dos se ven y se pelean el pixel).
        Las caras que se tocan de frente (normales opuestas: un muro sobre su cimiento) no cuentan."""
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get()
        def datos(o):
            ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world; nm = mw.to_3x3().inverted().transposed()
            vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
            cs = [(mw @ p.center, (nm @ p.normal).normalized(), p.area) for p in me.polygons]; ev.to_mesh_clear(); return vs, ps, cs
        va, pa, ca = datos(a); vb, pb, cb = datos(b)
        if not pa or not pb: return False
        tb = BVHTree.FromPolygons(vb, pb)
        for c, n, ar in ca:
            if ar < 1e-4: continue
            hit = tb.find_nearest(c, tol)
            if hit[0] is not None and n.dot(hit[1]) > .95: return True
        return False

    def chequeo(self, nf, update, grupos, pares, muestras=40, salida=None, pares_z=()):
        """pares_z: además de interpenetración, z-fighting = caras de dos objetos visibles a menos de ~5 mm (se inflan 2.5 mm cada uno)."""
        """En `muestras` cuadros repartidos: para cada par de grupos que no deben tocarse, BVHTree.overlap entre sus objetos visibles.
        grupos = {nombre: función(obj) → bool}; pares = [(g1, g2), …] (g1 == g2: entre objetos distintos del mismo grupo con distinto prefijo de muro)."""
        import json
        fs_ = sorted(set(int(nf * (i + .5) / muestras) for i in range(muestras)))
        if self.opt.get("frames"): fs_ = [int(x) for x in self.opt["frames"].split(",")]
        hall = {}
        for f in fs_:
            self.sc.frame_set(f); update(f); bpy.context.view_layer.update()
            vis = [o for o in self.sc.objects if o.type in ('MESH', 'CURVE') and not o.hide_render]
            G = {g: [o for o in vis if fn(o)] for g, fn in grupos.items()}; cache = {}
            def arbol(o):
                if o.name not in cache: cache[o.name] = self.bvh(o)
                return cache[o.name]
            for g1, g2, modo in [(a, b, "choque") for a, b in pares] + [(a, b, "z-fighting") for a, b in pares_z]:
                for a in G[g1]:
                    for b in G[g2]:
                        clave = lambda n: n.split("_")[1][:1] if "_" in n else n
                        if a is b or (g1 == g2 and a.name >= b.name) or (g1 == g2 and clave(a.name) == clave(b.name)): continue
                        if modo == "choque":
                            ta, tb = arbol(a), arbol(b)
                            if ta and tb and ta.overlap(tb): hall.setdefault(f"{modo} {g1}↔{g2}: {a.name} × {b.name}", []).append(f)
                        elif self.zfight(a, b): hall.setdefault(f"{modo} {g1}↔{g2}: {a.name} × {b.name}", []).append(f)
        res = {k: dict(n=len(v), cuadros=v[:6]) for k, v in sorted(hall.items())}
        print("CHOQUES:", len(res))
        for k, v in res.items(): print(" ", k, v)
        if salida: Path(salida).write_text(json.dumps(dict(cuadros=fs_, choques=res), ensure_ascii=False, indent=1), encoding="utf-8")
        return res

    # ---------------------------------------------------------------- render
    def render(self, nf, sal, update):
        s = self.opt.get("frames"); fs_ = list(range(nf))
        if s:
            fs_ = []
            for p in s.split(","):
                if "-" in p: a, b = p.split("-"); fs_ += list(range(int(a), int(b) + 1))
                else: fs_.append(int(p))
            fs_ = [x for x in fs_ if 0 <= x < nf]
        t0 = time.time(); np_ = self.opt.get("no-pisar") == "1"; sal = Path(sal); sal.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(fs_):
            ruta = sal / f"f{f:05d}.png"
            if np_ and ruta.exists(): continue
            self.sc.frame_set(f); update(f); self.sc.render.filepath = str(ruta); bpy.ops.render.render(write_still=True)
            if i % 20 == 0: print(f"RENDER {f} ({i + 1}/{len(fs_)}) {time.time() - t0:.0f}s", flush=True)
        print("LISTO", len(fs_), f"{time.time() - t0:.0f}s", flush=True)
