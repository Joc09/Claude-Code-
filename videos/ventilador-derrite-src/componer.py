"""Compone el anuncio: capas 3D + textos + CTA + audio → final/anuncio-derritiendo.mp4
Uso: PY componer.py <proyecto> [prueba s1 s2 …]"""
import json, math, os, subprocess, sys
import numpy as np, cv2, skia

P = sys.argv[1]
A = json.load(open(os.path.join(P, "src/anclas.json")))
PAL = json.load(open(os.path.join(P, "audio/palabras.json")))
FPS = 30; W, H = 1080, 1920
FIN = A["fin"]; NFR = int(math.floor((FIN + 0.5) * FPS)) + 1          # termina ~0.5 s tras la última palabra
FUENTES = os.path.expanduser("~/.claude/skills/diorama-animal/motor/nucleo/fuentes")
TF_BLACK = skia.Typeface.MakeFromFile(f"{FUENTES}/BarlowCondensed/BarlowCondensed-Black.ttf")
TF_BOLD = skia.Typeface.MakeFromFile(f"{FUENTES}/BarlowCondensed/BarlowCondensed-ExtraBold.ttf")
AMARILLO = skia.Color(255, 214, 0); BLANCO = skia.ColorWHITE; NEGRO = skia.Color(0, 0, 0)
ROJO = skia.Color(232, 30, 45); AZUL = skia.Color(40, 170, 255)

def t(n): return A[n]
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x):
    x = cl(x); c = 1.6
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ramp(s, a, b): return ease((s - a) / max(1e-6, b - a))

def texto(c, s, x, y, size, color, tf=TF_BLACK, borde=10, escala=1.0, alpha=1.0, rot=0.0, sombra=True):
    if escala <= 0.01 or alpha <= 0.01: return
    f = skia.Font(tf, size)
    w = f.measureText(s)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(escala, escala)
    blob = skia.TextBlob.MakeFromString(s, f)
    a = int(255 * alpha)
    if sombra:
        p = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, int(a * 0.45)),
                       MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9))
        c.drawTextBlob(blob, -w / 2 + 4, size * 0.36 + 8, p)
    if borde:
        p = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, a), Style=skia.Paint.kStroke_Style, StrokeWidth=borde,
                       StrokeJoin=skia.Paint.kRound_Join)
        c.drawTextBlob(blob, -w / 2, size * 0.36, p)
    p = skia.Paint(AntiAlias=True, Color=color); p.setAlpha(a)
    c.drawTextBlob(blob, -w / 2, size * 0.36, p)
    c.restore()
    return w

def pildora(c, x, y, w, h, color, alpha=1.0, escala=1.0, borde=None):
    if escala <= 0.01: return
    c.save(); c.translate(x, y); c.scale(escala, escala)
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), h / 2, h / 2)
    p = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, int(110 * alpha)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    c.save(); c.translate(0, 10); c.drawRRect(r, p); c.restore()
    p = skia.Paint(AntiAlias=True, Color=color); p.setAlpha(int(255 * alpha)); c.drawRRect(r, p)
    if borde is not None:
        p = skia.Paint(AntiAlias=True, Color=borde, Style=skia.Paint.kStroke_Style, StrokeWidth=5); p.setAlpha(int(255 * alpha)); c.drawRRect(r, p)
    c.restore()

def palomita(c, x, y, s, color):
    p = skia.Paint(AntiAlias=True, Color=color, Style=skia.Paint.kStroke_Style, StrokeWidth=s * 0.22, StrokeCap=skia.Paint.kRound_Cap,
                   StrokeJoin=skia.Paint.kRound_Join)
    path = skia.Path(); path.moveTo(x - s * 0.45, y); path.lineTo(x - s * 0.1, y + s * 0.35); path.lineTo(x + s * 0.5, y - s * 0.4)
    c.drawPath(path, p)

def dedo(c, x, y, s, alpha):
    """mano que toca: dedo índice + nudillos (formas simples)."""
    a = int(255 * alpha)
    blanco = skia.Paint(AntiAlias=True, Color=BLANCO); blanco.setAlpha(a)
    negro = skia.Paint(AntiAlias=True, Color=NEGRO, Style=skia.Paint.kStroke_Style, StrokeWidth=s * 0.07, StrokeJoin=skia.Paint.kRound_Join); negro.setAlpha(a)
    c.save(); c.translate(x, y); c.rotate(-18)
    formas = [skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-s * 0.13, -s * 0.05, s * 0.26, s * 0.75), s * 0.13, s * 0.13),
              skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-s * 0.18, s * 0.38, s * 0.72, s * 0.62), s * 0.2, s * 0.2)]
    for k in (s * 0.13, s * 0.35):
        formas.append(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(k, s * 0.3, s * 0.22, s * 0.38), s * 0.11, s * 0.11))
    for r in formas: c.drawRRect(r, negro)
    for r in formas: c.drawRRect(r, blanco)
    c.restore()

# ── subtítulos por frases (sin las del CTA)
FRASES = [(0, 8), (8, 16), (16, 22), (22, 31), (31, 40), (40, 47), (47, 53)]
def grupos():
    """cortes de ≤ 4 palabras dentro de cada frase."""
    out = []; i = 0
    cortes = [3, 2, 3, 3, 3, 4, 2, 4, 4, 3, 3, 4, 3, 3]
    while i < len(PAL):
        n = 4
        # respeta puntos: corta en palabra que termina en . , ? ! …
        j = i
        while j < len(PAL) and j - i < 4:
            j += 1
            if PAL[j - 1]["w"][-1] in ".,?!…": break
        out.append((i, j)); i = j
    return out
GR = grupos()

def subtitulo(c, s):
    if s >= t("si") - 0.05: return
    for a, b in GR:
        ini = PAL[a]["s"] - 0.05; fin = PAL[b - 1]["e"] + 0.12
        sig = PAL[b]["s"] - 0.05 if b < len(PAL) else 99
        if ini <= s < min(sig, fin + 0.4):
            pal = PAL[a:b]
            f = skia.Font(TF_BLACK, 96)
            ws = [f.measureText(p["w"].upper()) for p in pal]; esp = 24
            total = sum(ws) + esp * (len(ws) - 1)
            x = 520 - total / 2; y = 1300
            k = back((s - ini) / 0.18)
            for p, w in zip(pal, ws):
                activa = p["s"] - 0.04 <= s
                col = AMARILLO if (p["s"] - 0.04 <= s < p["e"] + 0.08) else BLANCO
                if activa:
                    texto(c, p["w"].upper(), x + w / 2, y, 96, col, escala=k if p is pal[0] else min(1, back((s - p["s"] + 0.04) / 0.15)), borde=14)
                x += w + esp
            return

def titulares(c, s):
    # GANCHO
    if s < t("otra") - 0.05:
        k = back((s + 0.12) / 0.22); late = 1 + 0.04 * math.sin(s * 14)
        texto(c, "¡ME ESTOY", 520, 330, 140, BLANCO, escala=k * late, borde=18, rot=-3)
        texto(c, "DERRITIENDO!", 520, 470, 150, AMARILLO, escala=back((s + 0.04) / 0.22) * late, borde=18, rot=-3)
    elif s < t("sudando") - 0.05:
        k = back((s - t("otra") + 0.05) / 0.22)
        texto(c, "¿OTRA NOCHE", 520, 330, 140, BLANCO, escala=k, borde=18, rot=-3)
        texto(c, "SIN DORMIR?", 520, 470, 160, AMARILLO, escala=back((s - t("otra") + 0.12) / 0.22), borde=18, rot=-3)
    elif t("pon") - 0.05 <= s < t("echas") - 0.05:
        k = back((s - t("este")) / 0.25)
        pildora(c, 520, 340, 640, 120, skia.Color(20, 130, 230), escala=k, borde=BLANCO)
        texto(c, "MINI ENFRIADOR", 520, 340, 96, BLANCO, escala=k, borde=0, sombra=False)
    elif t("echas") - 0.05 <= s < t("tiene") - 0.05:
        k = back((s - t("echas")) / 0.25)
        texto(c, "AGUA + HIELO", 520, 320, 120, BLANCO, escala=k, borde=16)
        k2 = back((s - t("brisa")) / 0.25)
        texto(c, "= BRISA FRESCA", 520, 450, 120, skia.Color(120, 215, 255), escala=k2, borde=16)
    elif t("tiene") - 0.05 <= s < t("si") - 0.05:
        items = [("luz", "LUZ DE NOCHE"), ("temporizador", "TEMPORIZADOR"), ("llevas", "LO LLEVAS A DONDE SEA")]
        for i, (anc, txt) in enumerate(items):
            k = back((s - t(anc) + 0.05) / 0.25)
            if k <= 0.01: continue
            y = 300 + i * 125
            f = skia.Font(TF_BLACK, 72); w = f.measureText(txt) + 150
            pildora(c, 520, y, w, 100, skia.Color(255, 255, 255), escala=k)
            c.save(); c.translate(520, y); c.scale(k, k)
            pc = skia.Paint(AntiAlias=True, Color=skia.Color(20, 170, 90)); c.drawCircle(-w / 2 + 52, 0, 30, pc)
            palomita(c, -w / 2 + 52, 0, 34, BLANCO)
            c.restore()
            texto(c, txt, 520 + 32 * k, y, 72, skia.Color(15, 30, 60), escala=k, borde=0, sombra=False)

def cta(c, s):
    if s < t("si") - 0.05: return
    k = back((s - t("si") + 0.05) / 0.25)
    texto(c, "¿PRIMER PEDIDO?", 520, 285, 116, BLANCO, escala=k, borde=16)
    k2 = back((s - t("descuento") + 0.05) / 0.25)
    if k2 > 0.01:
        late = 1 + 0.035 * math.sin((s - t("descuento")) * 9)
        pildora(c, 520, 420, 800, 140, AMARILLO, escala=k2 * late, borde=NEGRO)
        texto(c, "DESCUENTO ESPECIAL", 520, 420, 90, skia.Color(20, 20, 20), escala=k2 * late, borde=0, sombra=False)
    # toca la pantalla
    k3 = back((s - t("toca") + 0.05) / 0.25)
    if k3 > 0.01:
        cx, cy = 520, 1390
        for i in range(3):
            ph = ((s - t("toca")) * 1.2 + i / 3) % 1.0
            p = skia.Paint(AntiAlias=True, Color=BLANCO, Style=skia.Paint.kStroke_Style, StrokeWidth=8 * (1 - ph) + 2)
            p.setAlpha(int(220 * (1 - ph) * k3)); c.drawCircle(cx - 30, cy - 120, 30 + 110 * ph, p)
        toque = 0.5 + 0.5 * math.cos((s - t("toca")) * 1.2 * 2 * math.pi)
        dedo(c, cx - 22, cy - 120 + 18 * toque, 150 * k3, min(1, k3))
        pildora(c, 520, 1425, 700, 110, skia.Color(20, 130, 230), escala=k3, borde=BLANCO)
        texto(c, "TOCA LA PANTALLA", 520, 1425, 88, BLANCO, escala=k3, borde=0, sombra=False)
    # sello: solo hasta hoy
    k4 = ramp(s, t("solo") - 0.08, t("solo") + 0.12)
    if k4 > 0.01:
        esc = 1.0 + 1.2 * (1 - k4)
        c.save(); c.translate(520, 580); c.rotate(-6); c.scale(esc, esc)
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-290, -62, 580, 124), 20, 20)
        p = skia.Paint(AntiAlias=True, Color=ROJO); p.setAlpha(int(255 * k4)); c.drawRRect(r, p)
        p = skia.Paint(AntiAlias=True, Color=BLANCO, Style=skia.Paint.kStroke_Style, StrokeWidth=8); p.setAlpha(int(255 * k4)); c.drawRRect(r, p)
        c.restore()
        texto(c, "¡SOLO HASTA HOY!", 520, 580, 90, BLANCO, escala=esc, borde=0, alpha=k4, rot=-6, sombra=False)

# ── efectos sobre la imagen
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def calor_haze(img, s, fuerza):
    if fuerza <= 0.01: return img
    dx = (np.sin(YY / 38.0 + s * 9) * 3.2 * fuerza).astype(np.float32)
    dy = (np.sin(XX / 55.0 + s * 7) * 2.0 * fuerza).astype(np.float32)
    return cv2.remap(img, XX + dx, YY + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

VIG = None
def vineta(color, fuerza):
    global VIG
    if VIG is None:
        d = np.sqrt(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2)
        VIG = np.clip((d - 0.55) / 0.75, 0, 1) ** 1.6
    return VIG[..., None] * np.array(color, np.float32)[None, None, :] * fuerza

def cuadro(f):
    s = f / FPS
    src = os.path.join(P, os.environ.get("CAPAS", "capas"), f"f{f:05d}.png")
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    calor = 1 - ramp(s, t("brisa"), t("brisa") + 1.4)
    if s < t("tiene"):
        img = calor_haze(img, s, calor * (1.0 if s < t("pon") else 0.5))
    im = img.astype(np.float32)
    # viñeta roja que late (calor) / azul (fresco)
    lat = 0.75 + 0.25 * math.sin(s * 7)
    im += vineta((0, 20, 255), 0.5 * calor * lat)   # BGR
    im *= (1 - 0.35 * VIG[..., None] * (1 - calor))
    # golpe de frío: barrido blanco-azul de izquierda a derecha
    if t("brisa") - 0.05 <= s < t("brisa") + 0.6:
        k = (s - t("brisa") + 0.05) / 0.65
        frente = -200 + k * (W + 400)
        banda = np.clip(1 - np.abs(XX - frente - (YY - H / 2) * 0.25) / 260, 0, 1)
        im += banda[..., None] * np.array((255, 230, 170), np.float32) * 0.55 * (1 - k)
    # destello del gancho en el primer cuadro (ojo que se detiene)
    if s < 0.25:
        im = im * (0.8 + 0.2 * s / 0.25) + np.array((0, 30, 120), np.float32) * (1 - s / 0.25) * 0.5
    img = np.clip(im, 0, 255).astype(np.uint8)
    # golpe del cojín contra la cámara: sacudón
    golpe = t("derrite") + 0.75
    if golpe <= s < golpe + 0.3:
        amp = 40 * (1 - (s - golpe) / 0.3)
        M = np.float32([[1, 0, amp * math.sin(s * 90)], [0, 1, amp * math.cos(s * 70)]])
        img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    rgba = cv2.cvtColor(img, cv2.COLOR_BGR2RGBA)
    surf = skia.Surface(rgba, colorType=skia.kRGBA_8888_ColorType)
    with surf as c:
        titulares(c, s); cta(c, s); subtitulo(c, s)
    out = cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)
    return out

# ── audio
def audio():
    import soundfile as sf
    voz_wav = os.path.join(P, "audio/voz48.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(P, "audio/voz.mp3"), "-ar", "48000", "-ac", "2", voz_wav], check=True)
    v, sr = sf.read(voz_wav, dtype="float32")
    n = int(NFR / FPS * sr)
    mix = np.zeros((n, 2), np.float32); mix[:min(n, len(v))] += v[:n]
    # whoosh en el hueco antes de «Pon» (nunca encima de una palabra)
    hueco0 = PAL[29]["e"] + 0.05; hueco1 = PAL[30]["s"] - 0.03
    L = int((hueco1 - hueco0) * sr)
    if L > 0:
        rng = np.random.default_rng(3); ruido = rng.standard_normal(L).astype(np.float32)
        b = np.convolve(ruido, np.ones(24) / 24, mode="same")
        env = np.sin(np.linspace(0, math.pi, L)) ** 2
        w = (b * env * 0.18)[:, None]
        i0 = int(hueco0 * sr); mix[i0:i0 + L] += w
    sf.write(os.path.join(P, "audio/mezcla.wav"), mix, sr)
    # master: −14 LUFS, pico ≤ −1 dBTP (dos pasadas)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(P, "audio/mezcla.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
          f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(P, "audio/mezcla.wav"), "-af", af, "-ar", "48000",
                    os.path.join(P, "audio/master.wav")], check=True)
    return os.path.join(P, "audio/master.wav")

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "prueba":
        os.makedirs(os.path.join(P, "revision"), exist_ok=True)
        ims = [cv2.resize(cuadro(int(float(x) * FPS)), (360, 640)) for x in sys.argv[3:]]
        filas = [np.hstack(ims[i:i + 6] + [np.zeros_like(ims[0])] * (6 - len(ims[i:i + 6]))) for i in range(0, len(ims), 6)]
        cv2.imwrite(os.path.join(P, "revision/prueba.jpg"), np.vstack(filas), [cv2.IMWRITE_JPEG_QUALITY, 85])
        sys.exit()
    os.makedirs(os.path.join(P, "final"), exist_ok=True)
    au = audio()
    out = os.path.join(P, "final/anuncio-derritiendo.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", au, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(NFR):
        ff.stdin.write(cuadro(f).tobytes())
        if f % 60 == 0: print("compuesto", f, "/", NFR, flush=True)
    ff.stdin.close(); ff.wait()
    print("LISTO", out, NFR, "cuadros")
