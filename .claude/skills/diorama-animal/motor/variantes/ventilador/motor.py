#!/usr/bin/env python
"""Diorama animal low-poly: compone las capas de Blender (escena_<nombre>.py) con el término amarillo arriba, una palabra blanca a la vez
a media altura, tarjetas de dato con borde blanco al centro y checklist final. Todo se ancla a guion.json (ver linea.py y SKILL.md).

  $PY motor.py <proyecto> capas [--escala .5] [--samples 6] [--frames a-b] [--bloque 25]   → Blender (uno a la vez) → <proyecto>/capas/fNNNNN.png
  $PY motor.py <proyecto> choques                       → chequeo BVH de la escena (tiene que dar 0 antes del render final)
  $PY motor.py <proyecto> camara                        → cámara dentro de algún objeto (tiene que dar 0)
  $PY motor.py <proyecto> chequeo                       → textos encimados o fuera de zona
  $PY motor.py <proyecto> prueba 0.5 3.2 …  |  secuencia 7.9 12  |  render  |  demo t0 t1 salida.mp4  |  qa
"""
import json, math, os, re, subprocess, sys, time
from pathlib import Path

import cv2
import numpy as np
import skia

AQUI = Path(__file__).resolve().parent
import os as _os


def _motor_dir():
    """Dónde está motor/ de la skill: variable KIT_MOTOR, la carpeta de la skill (si este archivo vive ahí) o la skill instalada."""
    _aqui = Path(__file__).resolve().parent
    for d in (_os.environ.get("KIT_MOTOR"), _aqui.parents[1] if len(_aqui.parents) > 1 else None, Path.home() / ".claude" / "skills" / "diorama-animal" / "motor"):
        if d and (Path(d) / "nucleo" / "__init__.py").exists(): return Path(d)
    raise SystemExit("No encuentro motor/ de la skill: define KIT_MOTOR con su ruta (<skill>/motor).")


sys.path.insert(0, str(_motor_dir())); sys.path.insert(0, str(AQUI))
from nucleo.rutas import perfil as _perfil   # noqa: E402
from nucleo.rutas import leer_texto   # noqa: E402   (UTF-8 siempre: en Windows read_text() sin encoding es cp1252)
USUARIO = (_perfil().get("usuario") or "").strip()
from nucleo import *      # noqa: F401,F403
from nucleo import texto as _tx
from nucleo.rutas import perfil
from linea import Linea

AMA, BCO, NEG, VER, ROJ = "#FFD21F", "#FFFFFF", "#0F0F12", "#3DDC6A", "#EF3B3B"
REG = None


def blender():
    """Blender: variable BLENDER, perfil.json → blender, el PATH o donde lo deja su instalador. Mac: /Applications o ~/Applications.
    Windows: «Program Files/Blender Foundation/Blender X.Y» (winget o el instalador; de varias versiones, la más nueva) o Steam.
    Acepta la ruta entre comillas («Copiar como ruta» de Windows), con ~ o la carpeta de Blender en vez del ejecutable."""
    import re as _re, shutil as _sh
    from nucleo.rutas import perfil

    def _ver(q):
        m = _re.search(r"(\d+)\.(\d+)", q.parent.name); return (int(m[1]), int(m[2])) if m else (0, 0)
    pf = [Path(d) for d in dict.fromkeys(os.environ.get(v) for v in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")) if d] + [Path("C:/Program Files")]
    win = sorted({q for d in pf for q in (d / "Blender Foundation").glob("Blender*/blender.exe")}, key=_ver, reverse=True)
    win += [d / "Steam" / "steamapps" / "common" / "Blender" / "blender.exe" for d in pf]
    for p in (os.environ.get("BLENDER"), perfil().get("blender"), _sh.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender",
              Path.home() / "Applications" / "Blender.app" / "Contents" / "MacOS" / "Blender", *win):
        if not p: continue
        q = Path(os.path.expanduser(str(p).strip().strip('"').strip("'")))
        if q.is_dir(): q = next((x for x in (q / "blender.exe", q / "Contents" / "MacOS" / "Blender", q / "blender") if x.is_file()), q)
        if q.name.lower() == "blender-launcher.exe": q = q.with_name("blender.exe")     # el lanzador de Windows no devuelve la salida de Blender
        if q.is_file(): return str(q)
    raise SystemExit("No encuentro Blender (4.2 o superior). Instálalo (INSTALAR.md) o pon la ruta de blender.exe / Blender.app en la variable "
                     "BLENDER o en perfil.json → \"blender\" (en Windows con «/»: C:/Program Files/Blender Foundation/Blender 5.2/blender.exe).")


def blender_ocupado():
    try:
        if os.name == "nt": return b"blender.exe" in subprocess.run(["tasklist"], capture_output=True).stdout.lower()
        return any(subprocess.run(["pgrep", "-x", n], capture_output=True).stdout.strip() for n in ("Blender", "blender"))
    except Exception: return False


def no_dormir():
    """Windows: que la PC no se suspenda mientras este proceso manda cuadros a Blender (en Mac se usa `caffeinate -dims`). Se quita solo al terminar."""
    if os.name == "nt":
        try:
            import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)     # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        except Exception: pass


def leer_img(p, modo=None):
    """cv2.imread sin pasarle la ruta a OpenCV: en Windows cv2.imread no abre rutas con acentos o ñ (devuelve None sin avisar).
    Mismos píxeles en Mac. None si no existe o no se puede leer (como imread)."""
    import cv2
    try: return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR if modo is None else modo)
    except Exception: return None


def F(px): return fuente("Montserrat", 800, px)


def rtexto(c, s, x, y, px, col=BCO, grosor=None, alfa=1.0, alinear="c", fn=None):
    """Texto con contorno negro redondeado."""
    fn = fn or F(px); g = grosor or px * .16
    if REG is not None and s.strip() and alfa > .6:
        w = ancho(s, fn); bx = x - (w / 2 if alinear == "c" else w if alinear == "d" else 0)
        REG.append(("t", s, c.getTotalMatrix().mapRect(skia.Rect.MakeXYWH(bx, y - fn.cap / 2, w, fn.cap))))
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=g, Color=color(NEG, alfa), StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap)
    _tx(c, s, x, y, fn, NEG, alinear=alinear, alfa=alfa, paint=p); _tx(c, s, x, y, fn, col, alinear=alinear, alfa=alfa)


def ajusta(t, px, maxw, minpx=30):
    while ancho(t, F(px)) > maxw and px > minpx: px -= 2
    return F(px)


# El núcleo solo trae estos efectos (nucleo/audio.py): los demás nombres se traducen aquí.
SFX_EQUIV = dict(click="tecla", error="sello", thump="golpe", shimmer="destello", tick="tic", riser="destello", chispa="destello")
SFX_OK = {"pop", "ding", "palomita", "tecla", "whoosh", "sello", "golpe", "tic", "destello"}
# Efectos por defecto de la escena «burro» (evento → efecto, volumen, corrimiento en cuadros). guion.json → sfx los reemplaza.
SFX_BURRO = (("corre", "whoosh", .55, 0), ("algo", "tecla", .5, 0), ("cambiaron", "golpe", .5, 6), ("espanta", "whoosh", .55, 2), ("rebuzno", "destello", .5, 0), ("gracias", "ding", .45, 0))


class Diorama(Estilo):
    NOMBRE = "diorama-animal"
    COLA = .5
    ZONAS = dict(arriba=200, ignorar_arriba=True, ignorar_abajo=True, derecha=1080)    # el mundo 3D llena el cuadro: la zona solo vigila el texto

    def sfx(self, f, nombre, vol=1.0):
        n = SFX_EQUIV.get(nombre, nombre)
        if n not in SFX_OK: raise SystemExit(f"efecto «{nombre}» no existe en el núcleo (usa: {sorted(SFX_OK)})")
        super().sfx(f, n, vol)

    def preparar(self):
        self.lin = Linea(self.proy); self.capas = self.proy / "capas"; w = self.lin.w
        self.pal = [(w(i), re.sub(r"[¿?¡!,.:;]", "", p["w"]).capitalize()) for i, p in enumerate(self.lin.p)]
        self.rot = self.lin.textos(); self.tar = self.lin.tarjetas(); self.chk, self.fin_chk = self.lin.checklist()
        u = perfil().get("usuario", ""); self.firma = u if u and u != "@tu_cuenta" else ""
        for f, t in self.rot:
            if t: self.sfx(f + 1, "pop", .45)
        for f, _, _ in self.tar: self.sfx(f + 1, "pop", .6)
        for f, _, ok in self.chk: self.sfx(f + 2, "palomita" if ok else "sello", .55)
        if self.guion.get("sfx"):
            for f, s, v in self.lin.sfx(): self.sfx(f, s, v)
        elif self.lin.escena == "burro":
            E = self.lin.eventos()
            for kk, s, v, d in SFX_BURRO:
                if kk in E: self.sfx(E[kk] + d, s, v)

    def capa(self, f):
        p = self.capas / f"f{f:05d}.png"
        im = leer_img(p) if p.exists() else None
        if im is None:
            for d in range(1, 4):
                q = self.capas / f"f{max(0, f - d):05d}.png"
                if q.exists(): im = leer_img(q); break
        if im is None: return np.full((H, W, 3), 200, np.uint8)
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        return im[..., ::-1]

    # ------------------------------------------------------------ término amarillo arriba
    def rotulo(self, c, f):
        for j, (f0, t) in enumerate(self.rot):
            f1 = self.rot[j + 1][0] if j + 1 < len(self.rot) else self.nf + 30
            if not t or not (f0 <= f < f1): continue
            fn = ajusta(t, 92, 880, 44); px = fn.px
            e = back_out(clamp((f - f0) / 8)); a = clamp((f - f0) / 3) * (1 - clamp((f - (f1 - 3)) / 3))
            with transf(c, 540, 330, escala=.8 + .2 * e): rtexto(c, t, 0, 0, px, AMA, alfa=a, fn=fn)

    # ------------------------------------------------------------ una palabra blanca a la vez
    def sub(self, c, f):
        for j, (f0, t) in enumerate(self.pal):
            f1 = self.pal[j + 1][0] if j + 1 < len(self.pal) else self.nf + 30
            if not (f0 <= f < f1): continue
            fn = ajusta(t, 88, 860, 40); e = clamp((f - f0) / 4); s = .9 + .1 * cubic_out(e)
            with transf(c, 540, 1240, escala=s): rtexto(c, t, 0, 0, fn.px, BCO, alfa=clamp((f - f0) / 2 + .2), fn=fn)

    # ------------------------------------------------------------ tarjetas
    def caja(self, c, w, h, a=1.0):
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 32, 32)
        c.drawRRect(r, skia.Paint(AntiAlias=True, Color=color("#141A2B", a * .93)))
        c.drawRRect(r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8, Color=color(BCO, a)))

    def marca(self, c, x, y, ok, a, r=30):
        col = VER if ok else ROJ; p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=11, Color=color(col, a), StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        if ok:
            pa = skia.Path(); pa.moveTo(x - r, y); pa.lineTo(x - r * .25, y + r * .75); pa.lineTo(x + r, y - r * .75); c.drawPath(pa, p)
        else:
            c.drawLine(x - r * .8, y - r * .8, x + r * .8, y + r * .8, p); c.drawLine(x + r * .8, y - r * .8, x - r * .8, y + r * .8, p)

    def icono(self, c, ic, x, y, a, f, f0):
        if ic == "ojo":
            p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=10, Color=color(AMA, a))
            o = skia.Path(); o.moveTo(x - 130, y); o.quadTo(x, y - 90, x + 130, y); o.quadTo(x, y + 90, x - 130, y); c.drawPath(o, p)
            c.drawCircle(x + 34 * math.sin(f * .16), y, 34, skia.Paint(AntiAlias=True, Color=color(AMA, a)))
        elif ic == "gota":
            g = skia.Path(); g.moveTo(x, y - 105); g.cubicTo(x - 60, y - 20, x - 80, y + 30, x, y + 70); g.cubicTo(x + 80, y + 30, x + 60, y - 20, x, y - 105)
            c.drawPath(g, skia.Paint(AntiAlias=True, Color=color("#58B3E8", a)))
        elif ic == "regalo":
            ro = skia.Paint(AntiAlias=True, Color=color(ROJ, a)); am = skia.Paint(AntiAlias=True, Color=color(AMA, a))
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 85, y - 30, 170, 120), 12, 12, ro); c.drawRoundRect(skia.Rect.MakeXYWH(x - 100, y - 70, 200, 48), 12, 12, ro)
            c.drawRect(skia.Rect.MakeXYWH(x - 14, y - 70, 28, 160), am)
            lz = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=12, Color=color(AMA, a))
            sw = 6 * math.sin(f * .3)
            c.drawOval(skia.Rect.MakeXYWH(x - 62, y - 112 + sw, 58, 40), lz); c.drawOval(skia.Rect.MakeXYWH(x + 4, y - 112 - sw, 58, 40), lz)
        elif ic == "toque":
            for j in range(3):
                t = ((f - f0) / 24 + j / 3) % 1
                c.drawCircle(x, y - 40, 30 + 80 * t, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8, Color=color(AMA, a * (1 - t))))
            pr = 1 - .12 * max(0, math.sin((f - f0) * 2 * math.pi / 24))
            with transf(c, x, y - 40, escala=pr):
                bl = skia.Paint(AntiAlias=True, Color=color(BCO, a)); ol = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6, Color=color(NEG, a))
                for pp in (ol, bl):
                    c.drawRoundRect(skia.Rect.MakeXYWH(-17, -12, 34, 92), 17, 17, pp)
                    c.drawRoundRect(skia.Rect.MakeXYWH(-30, 40, 92, 86), 30, 30, pp)
                    c.drawRoundRect(skia.Rect.MakeXYWH(14, 34, 30, 50), 15, 15, pp); c.drawRoundRect(skia.Rect.MakeXYWH(40, 42, 28, 46), 14, 14, pp)
        elif ic == "termometro":
            pt = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=10, Color=color(BCO, a))
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 22, y - 105, 44, 150), 22, 22, pt); c.drawCircle(x, y + 72, 40, skia.Paint(AntiAlias=True, Color=color(ROJ, a)))
            c.drawRect(skia.Rect.MakeXYWH(x - 10, y - 30 + 30 * clamp((f - f0) / 30), 20, 100), skia.Paint(Color=color(ROJ, a)))

    def tarjeta(self, c, f):
        for f0, f1, d in self.tar:
            if not (f0 <= f < f1 + 5): continue
            e = back_out(clamp((f - f0) / 9)); a = clamp((f - f0) / 3) * (1 - clamp((f - f1) / 4))
            ti, gr, ch, ic, fi = d.get("titulo", ""), d.get("grande", ""), d.get("chico", ""), d.get("icono", ""), d.get("filas") or []
            with transf(c, 540, 640, escala=.7 + .3 * e):
                if fi:                                         # tabla: título + filas con palomita / tacha
                    h = 190 + 98 * len(fi); self.caja(c, 760, h, a); y0 = -h / 2 + 70
                    if ti: _tx(c, ti, 0, y0, ajusta(ti, 64, 680), AMA, alfa=a)
                    for i, (n, det, ok) in enumerate(fi):
                        y = y0 + 98 + i * 98; dd = clamp((f - f0 - 8 - i * 10) / 6)
                        if dd > 0:
                            _tx(c, n, -335, y, ajusta(n, 44, 250), BCO, alinear="i", alfa=a * dd); _tx(c, det, 110, y, ajusta(det, 32, 300), "#C6CBD8", alfa=a * dd)
                            self.marca(c, 310, y, int(ok), a * dd, 26)
                elif ic == "ojo":                              # ícono arriba, texto abajo
                    self.caja(c, 620, 300, a); self.icono(c, ic, 0, -40, a, f, f0)
                    if ti or gr: _tx(c, ti or gr, 0, 90, ajusta(ti or gr, 54, 560), BCO, alfa=a)
                elif ic:                                       # ícono a la izquierda, dato a la derecha
                    self.caja(c, 660, 340, a); self.icono(c, ic, -220, -10 if ic in ("gota", "regalo") else -16, a, f, f0)
                    if gr: _tx(c, gr, 100, -30 if ch else 0, ajusta(gr, 104, 420), AMA, alfa=a)
                    if ch: _tx(c, ch, 100, 72, ajusta(ch, 40, 440), BCO, alfa=a)
                else:                                          # número grande solo (+ texto chico)
                    self.caja(c, 560, 300 if ch else 280, a)
                    if gr: _tx(c, gr, 0, -24 if ch else 0, ajusta(gr, 150, 480), AMA, alfa=a)
                    if ch or ti: _tx(c, ch or ti, 0, 96, ajusta(ch or ti, 40, 480), BCO, alfa=a)

    def checklist(self, c, f):
        if not self.chk: return
        fin = self.fin_chk if self.fin_chk is not None else self.nf
        if not (self.chk[0][0] <= f < fin + 6): return
        a = clamp((f - self.chk[0][0]) / 4) * (1 - clamp((f - fin) / 5)); n = len(self.chk); h = 100 + 110 * n
        with transf(c, 540, 690):
            r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-310, -h / 2, 620, h), 32, 32)
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color=color("#F6F1E4", a * .96))); c.drawRRect(r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8, Color=color(VER, a)))
            for i, (f0, t, ok) in enumerate(self.chk):
                y = -h / 2 + 105 + i * 110; d = clamp((f - f0) / 4)
                _tx(c, t, -255, y, ajusta(t, 66, 420), "#1B1B20" if d > 0 else "#B9B4A6", alinear="i", alfa=a)
                if d > 0: self.marca(c, 230, y, ok, a * d, 38)

    def dibujar(self, L, f):
        L.fondo(self.capa(f)); c = L.canvas
        self.rotulo(c, f); self.tarjeta(c, f); self.checklist(c, f); self.sub(c, f)
        if self.firma: _tx(c, self.firma, 540, 1345, fuente("Montserrat", 600, 28), BCO, alfa=.6)

    def chequeo(self, paso=3):
        global REG
        hall = {}
        for f in range(0, self.nf, paso):
            REG = []; self.rotulo(self.L.canvas, f); self.sub(self.L.canvas, f); it = REG; REG = None
            for i, a in enumerate(it):
                r = a[2]
                if r.left() < 60 or r.right() > W - 60: hall.setdefault(f"fuera de margen «{a[1]}»", []).append(f)
                if r.top() < 200: hall.setdefault(f"zona de arriba «{a[1]}»", []).append(f)
                for b in it[i + 1:]:
                    s = skia.Rect.MakeLTRB(max(r.left(), b[2].left()), max(r.top(), b[2].top()), min(r.right(), b[2].right()), min(r.bottom(), b[2].bottom()))
                    if s.width() > 3 and s.height() > 3: hall.setdefault(f"texto/texto «{a[1]}» «{b[1]}»", []).append(f)
        res = {k: dict(n=len(v), de_s=round(v[0] / 30, 2), a_s=round(v[-1] / 30, 2)) for k, v in hall.items()}
        (self.proy / "encimados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8"); print("ENCIMADOS:", len(res)); [print(" ", k, v) for k, v in res.items()]


def _opts(extra):
    return {extra[i][2:]: extra[i + 1] for i in range(0, len(extra) - 1, 2) if extra[i].startswith("--")}


def correr_capas(proy, extra, modo=None):
    """Renderiza por bloques (proceso nuevo cada bloque: Eevee se alenta en corridas largas). No pisa cuadros ya hechos.
    modo = None (render) | "chequeo" (choques BVH) | "camcheck" (cámara dentro de un objeto)."""
    P = Path(proy).resolve(); ln = Linea(P); esc = AQUI / f"escena_{ln.escena}.py"
    if not esc.exists(): raise SystemExit(f"No existe {esc.name}: escribe la escena de este animal (SKILL.md § Animal nuevo) o usa \"escena\": \"burro\".")
    o = _opts(extra); bloque = int(o.pop("bloque", 25))
    base = ["--samples", o.pop("samples", "12")] + (["--escala", o.pop("escala")] if "escala" in o else [])
    if modo:
        bloques = [None]; base += [f"--{modo}", "1"] + (["--muestras", o.pop("muestras")] if "muestras" in o else [])
    else:
        fr = o.pop("frames", f"0-{ln.nf - 1}"); fs = []
        for p in fr.split(","):
            paso = 1
            if ":" in p: p, paso = p.split(":"); paso = int(paso)
            if "-" in p: a, b = p.split("-"); fs += list(range(int(a), int(b) + 1, paso))
            else: fs.append(int(p))
        fs = [x for x in fs if 0 <= x < ln.nf and not (P / "capas" / f"f{x:05d}.png").exists()]
        bloques = [",".join(str(x) for x in fs[i:i + bloque]) for i in range(0, len(fs), bloque)]
        if not bloques: print("capas: no falta ningún cuadro (borra capas/ si cambiaste la voz o los eventos)"); return 0
    no_dormir(); t0 = time.time(); cam = 0
    for i, b in enumerate(bloques):
        while blender_ocupado(): print("Otro Blender corriendo: espero…", flush=True); time.sleep(20)
        cmd = [blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(esc), "--", str(P), str(P / "capas")] + base + (["--frames", b] if b else [])
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for l in p.stdout:
            if l.startswith(("RENDER", "LISTO", "Traceback", "CHOQUES", "ZFIGHT", "CAMARA", "  ")) or "Error" in l or "SystemExit" in l: print(l.rstrip(), flush=True)
            if l.startswith("CAMARA DENTRO:"): cam = int(l.split(":")[1])
        if p.wait(): return p.returncode
        if b: print(f"bloque {i + 1}/{len(bloques)} · {time.time() - t0:.0f} s", flush=True)
    if modo == "chequeo" and (P / "choques.json").exists():
        r = json.loads(leer_texto(P / "choques.json")); n = len(r.get("choques", {}))
        print("CHOQUES:", n, "(0 = listo para renderizar)"); return 1 if n else 0
    if modo == "camcheck": return 1 if cam else 0
    return 0


if __name__ == "__main__":
    cmd = sys.argv[2] if len(sys.argv) > 2 else ""
    if cmd == "capas": sys.exit(correr_capas(sys.argv[1], sys.argv[3:]))
    elif cmd == "choques": sys.exit(correr_capas(sys.argv[1], sys.argv[3:], "chequeo"))
    elif cmd == "camara": sys.exit(correr_capas(sys.argv[1], sys.argv[3:], "camcheck"))
    elif cmd == "chequeo": Diorama(sys.argv[1]).chequeo()
    else: principal(Diorama, __file__)
