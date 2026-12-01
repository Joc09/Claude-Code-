"""Compone el anuncio: capas 3D + fogaje + bruma + textos + logo + llamado a la acción → video.
Uso: python3 componer.py [prueba f1 f2 ...]   |   python3 componer.py video"""
import sys, json, math, random, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPAS = os.path.join(AQUI, "capas")
W, H, FPS, N = 1080, 1920, 30, 330
CIAN = (91, 206, 238); NEGRO = (8, 10, 18); BLANCO = (255, 255, 255)
FN = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
EMO = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
fuente = lambda p, s: ImageFont.truetype(p, s)
META = {}
for d in (CAPAS, os.path.join(AQUI, "t")):
    mp = os.path.join(d, "meta.json")
    if os.path.exists(mp): META.update(json.load(open(mp)))

LOGO = Image.open(os.path.join(AQUI, "logo.png")).convert("RGBA")
# quita el fondo azul del recorte del logo (queda la estrella negra)
px = LOGO.load()
for y in range(LOGO.height):
    for x in range(LOGO.width):
        r, g, b, a = px[x, y]
        if b - r > 60 and g > 150: px[x, y] = (0, 0, 0, 0)
LOGO = LOGO.resize((150, 150), Image.LANCZOS)

def suave(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def salto(t):     # entrada con un pequeño sobrepaso
    t = max(0.0, min(1.0, t)); return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2 if t < 1 else 1.0

def texto_lineas(lineas, tam, ancho_max=980):
    """lineas: [[(texto, color), ...], ...] → imagen RGBA con contorno negro grueso y sombra."""
    f = fuente(FN, tam); esp = int(tam * 1.12)
    medidas = [sum(f.getlength(t) for t, _ in l) for l in lineas]
    w = int(max(medidas)) + 60; h = esp * len(lineas) + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lineas):
        x = (w - medidas[i]) / 2; y = 20 + i * esp
        for t, c in l:
            d.text((x, y), t, font=f, fill=c, stroke_width=max(6, tam // 9), stroke_fill=NEGRO)
            x += f.getlength(t)
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0)); sombra.putalpha(im.getchannel("A").point(lambda v: int(v * 0.6)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", (w, h + 12), (0, 0, 0, 0)); out.alpha_composite(sombra, (0, 10)); out.alpha_composite(im, (0, 0))
    if out.width > ancho_max:
        out = out.resize((ancho_max, int(out.height * ancho_max / out.width)), Image.LANCZOS)
    return out

TEXTOS = [  # (de, a, lineas, tamaño, y centro)
    (0, 80, [[("¿EL CALOR NO TE", BLANCO)], [("DEJA ", BLANCO), ("DORMIR?", CIAN)]], 92, 500),
    (81, 125, [[("¿Y EL ABANICO SOLO", BLANCO)], [("BOTA ", BLANCO), ("FOGAJE?", (255, 140, 40))]], 86, 470),
    (130, 175, [[("BRISA ", CIAN), ("FRESCA", CIAN)], [("CON BRUMA DE AGUA", BLANCO)]], 86, 470),
    (176, 215, [[("PARA DORMIR", BLANCO)], [("MÁS ", BLANCO), ("FRESCO", CIAN)]], 92, 470),
]
CACHE = {}
def img_texto(i):
    if i not in CACHE: CACHE[i] = texto_lineas(TEXTOS[i][2], TEXTOS[i][3])
    return CACHE[i]

def emoji(ch, tam):
    f = ImageFont.truetype(EMO, 109)
    im = Image.new("RGBA", (140, 140), (0, 0, 0, 0)); ImageDraw.Draw(im).text((5, 5), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((tam, int(im.height * tam / im.width)), Image.LANCZOS)
MANO = emoji("👆", 64)

def tarjeta_cta(f):
    """Llamado a la acción: primera compra → descuento especial solo hoy → toca la pantalla."""
    t = f - 216
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    x0, x1, y0, y1 = 70, W - 70, 1112, 1566
    a = suave(t / 8)
    caja = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(caja)
    dc.rounded_rectangle((x0, y0, x1, y1), 44, fill=(6, 12, 28, int(225 * a)), outline=(*CIAN, int(255 * a)), width=6)
    capa.alpha_composite(caja)
    def linea(txt, tam, y, color, fnt=FN, de=0):
        k = suave((t - de) / 6)
        if k <= 0: return
        ff = fuente(fnt, tam); w = ff.getlength(txt)
        cap = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cap)
        dd.text(((W - w) / 2, y + (1 - k) * 25), txt, font=ff, fill=(*color, 255), stroke_width=3, stroke_fill=NEGRO)
        cap.putalpha(cap.getchannel("A").point(lambda v: int(v * k)))
        capa.alpha_composite(cap)
    linea("¿ES TU PRIMERA COMPRA?", 54, y0 + 30, BLANCO, de=2)
    linea("TIENES UN DESCUENTO", 66, y0 + 100, CIAN, de=10)
    linea("ESPECIAL", 66, y0 + 172, CIAN, de=10)
    linea("Disponible solo hasta hoy", 42, y0 + 254, BLANCO, FB, de=18)
    # botón: toca la pantalla y descúbrelo (late)
    k = suave((t - 26) / 6)
    if k > 0:
        pul = 1 + 0.04 * math.sin((t - 26) * 0.35)
        ff = fuente(FN, 40); txt = "TOCA LA PANTALLA Y DESCÚBRELO"; tw = ff.getlength(txt)
        bw, bh = int((tw + 140) * pul), int(84 * pul)
        boton = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0)); db = ImageDraw.Draw(boton)
        db.rounded_rectangle((10, 10, 10 + bw, 10 + bh), bh // 2, fill=(*CIAN, 255))
        fs = fuente(FN, int(40 * pul))
        db.text((10 + 30 * pul + MANO.width * 0 + 60 * pul, 10 + (bh - fs.size * 1.2) / 2), txt, font=fs, fill=NEGRO)
        mano = MANO.resize((int(52 * pul), int(MANO.height * 52 / MANO.width * pul)))
        boton.alpha_composite(mano, (int(10 + 22 * pul), int(10 + (bh - mano.height) / 2)))
        boton.putalpha(boton.getchannel("A").point(lambda v: int(v * k)))
        bx, by = (W - boton.width) // 2, y1 - 22 - boton.height
        # onda de toque
        for j in range(2):
            fase = ((t - 26) / 24 + j * 0.5) % 1
            r = 30 + fase * 140; al = int(150 * (1 - fase) * k)
            d2 = ImageDraw.Draw(capa)
            cx, cy = bx + 10 + 48 * pul, by + boton.height / 2
            d2.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*CIAN, al), width=5)
        capa.alpha_composite(boton, (bx, by))
    return capa

random.seed(7)
GOTITAS = [(random.uniform(0, 1), random.uniform(-1, 1), random.uniform(0.4, 1.0), random.uniform(6, 18)) for _ in range(170)]

def bruma(f, fan):
    """Bruma fresca: gotitas y nubecitas que salen del ventilador en todas direcciones hacia la cámara."""
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); nube = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa); dn = ImageDraw.Draw(nube)
    if not fan: return capa
    cx, cy = fan[0] * W, fan[1] * H
    on = suave((f - 128) / 12); edad = (f - 126) / 30
    for i, (fase0, ang, vel, tam) in enumerate(GOTITAS):
        th = (fase0 * 7.3 + ang) * math.pi
        fase = (fase0 + edad * 0.45 * vel) % 1
        if edad * 0.45 * vel < fase - fase0 % 1 and edad < 1.5 and fase > edad * 0.6: continue
        r = 40 + fase * 560 * vel
        x = cx + math.cos(th) * r + math.sin(f * 0.07 + i) * 10
        y = cy + math.sin(th) * r * 0.75 + fase * 40
        s = tam * (0.35 + fase * 1.3)
        al = int(210 * on * math.sin(math.pi * fase))
        if i % 4 == 0:
            s2 = s * 4; dn.ellipse((x - s2, y - s2, x + s2, y + s2), fill=(220, 240, 255, al // 3))
        else:
            d.ellipse((x - s, y - s, x + s, y + s), fill=(230, 247, 255, al))
    out = nube.filter(ImageFilter.GaussianBlur(28)); out.alpha_composite(capa.filter(ImageFilter.GaussianBlur(2)))
    return out

def fogaje(f, src, dst, amp=1.0):
    """Ondas de aire caliente del abanico viejo hacia la cara."""
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    if not src or not dst: return capa
    sx, sy = src[0] * W, src[1] * H; ex, ey = dst[0] * W, dst[1] * H
    dx, dy = ex - sx, ey - sy; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
    for k in range(7):
        off = (k - 3) * 22
        pts = []
        for i in range(40):
            u = i / 39
            w = math.sin(u * (14 if amp == 1 else 8) - f * 0.45 + k) * (10 + 26 * u) * amp
            pts.append((sx + dx * u + nx * (off * (0.4 + u) + w), sy + dy * u + ny * (off * (0.4 + u) + w)))
        fase = ((f * 0.03 + k * 0.13) % 1)
        n0 = int(fase * 26); seg = pts[n0:n0 + 18]
        if len(seg) > 1:
            col = (255, 100 + k * 12, 20, 230)
            d.line(seg, fill=col, width=14, joint="curve")
    return capa.filter(ImageFilter.GaussianBlur(3))

def vineta(color, fuerza):
    m = Image.radial_gradient("L").resize((W, H)).point(lambda v: int(min(255, max(0, (v - 90) * 1.6)) * fuerza))
    c = Image.new("RGBA", (W, H), (*color, 255)); c.putalpha(m); return c

def cuadro(f, textos=True):
    p = os.path.join(CAPAS, f"f{f:04d}.png")
    for alt in ("prueba", "t"):
        if not os.path.exists(p): p = os.path.join(AQUI, alt, f"f{f:04d}.png")
    base = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    m = META.get(str(f), {})
    if f < 28:   # gancho visual: pulso rojo de calor + destello inicial
        base.alpha_composite(vineta((200, 30, 0), 0.55 + 0.35 * abs(math.sin(f * 0.35))))
    elif f < 126:
        base.alpha_composite(vineta((150, 40, 0), 0.45))
        base.alpha_composite(fogaje(f, m.get("viejo") if f < 81 else [-0.15, 0.2], m.get("cara"), 1.0 if f < 81 else 3.0))
    else:
        if f < 140:  # destello fresco al encender
            k = 1 - abs(f - 130) / 10
            if k > 0:
                fan = m.get("fan", [0.5, 0.5]); g = Image.radial_gradient("L").resize((W * 2, H * 2))
                g = g.point(lambda v: int(max(0, 255 - v * 1.4) * k))
                c = Image.new("RGBA", g.size, (190, 240, 255, 255)); c.putalpha(g)
                base.alpha_composite(c.crop((int(W - fan[0] * W), int(H - fan[1] * H), int(W - fan[0] * W) + W, int(H - fan[1] * H) + H)))
        base.alpha_composite(bruma(f, m.get("fan")))
    if not textos: return base.convert("RGB")
    # textos de arriba
    for i, (a, b, _, _, yc) in enumerate(TEXTOS):
        if a <= f <= b:
            im = img_texto(i); k = 1.0 if a == 0 else salto((f - a) / 7)
            esc = 0.6 + 0.4 * k
            ti = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.LANCZOS)
            sal = suave((b - f) / 3) if b < 215 or i < 3 else 1
            if f > b - 3 and b != 80: ti.putalpha(ti.getchannel("A").point(lambda v: int(v * sal)))
            base.alpha_composite(ti, ((W - ti.width) // 2, int(yc - ti.height / 2)))
    if f >= 216: base.alpha_composite(tarjeta_cta(f))
    pass  # sin logo (pedido del usuario)
    return base.convert("RGB")

if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "video"
    if modo == "prueba":
        fs = [int(x) for x in sys.argv[2:]]
        ims = [cuadro(f).resize((360, 640)) for f in fs]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, im in enumerate(ims): hoja.paste(im, (i * 360, 0))
        hoja.save(os.path.join(AQUI, "revision.jpg"), quality=90)
    else:
        sal = os.path.join(AQUI, "final"); os.makedirs(sal, exist_ok=True)
        def abre(nombre, w, h):
            return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
                                     "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                                     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.join(sal, nombre)], stdin=subprocess.PIPE)
        v916 = abre("CR01_calor-no-deja-dormir_9x16.mp4", W, H)
        v45 = abre("CR01_calor-no-deja-dormir_4x5.mp4", W, 1350)
        vb = abre("BASE_9x16.mp4", W, H)
        for f in range(N):
            im = cuadro(f)
            v916.stdin.write(im.tobytes())
            v45.stdin.write(im.crop((0, 230, W, 1580)).tobytes())     # reencuadre 4:5 (sin estirar)
            vb.stdin.write(cuadro(f, textos=False).tobytes())
        for p in (v916, v45, vb): p.stdin.close(); p.wait()
        print("VIDEOS LISTOS", sal)
