"""Compone el anuncio: cuadros 3D + efectos 2D (calor, bruma, Zzz) + textos + audio.
python3 componer.py prueba 1.0 5.2 ...   → prueba/comp_*.png
python3 componer.py video                → final/*.mp4"""
import json, math, os, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(AQUI, "frames")
W, H, FPS = 1080, 1920, 30
S2, S3, S4, S5, S6, FIN = 3.40, 9.15, 11.95, 16.95, 19.20, 27.30
DROP, BRUMA = 10.15, 13.7
NF = int(round(FIN * FPS))
FONT = "/root/.claude/skills/diorama-animal/motor/nucleo/fuentes/Montserrat/Montserrat[wght].ttf"
CIAN = (54, 214, 255); AMARILLO = (255, 214, 64); BLANCO = (255, 255, 255); NARANJA = (255, 128, 40)

_fc = {}
def font(size, peso="Black"):
    k = (size, peso)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_name(peso); _fc[k] = f
    return _fc[k]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def back(x):  # entrada con leve rebote suave
    x = max(0.0, min(1.0, x)); c = 1.4; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ── palabras de la voz ──
PAL = json.load(open(os.path.join(AQUI, "audio", "palabras_linda.json"), encoding="utf-8"))

def bloques():
    """Subtítulos de 2–4 palabras, cortando en puntuación."""
    out, cur = [], []
    for w, a, b in PAL:
        cur.append((w, a, b))
        corte = w[-1] in ",.?…:" or len(cur) == 4
        if corte or (len(cur) >= 3 and False):
            out.append(cur); cur = []
    if cur: out.append(cur)
    # une bloques de 1 palabra con el siguiente
    res = []
    for bl in out:
        if res and len(res[-1]) == 1 and len(res[-1]) + len(bl) <= 4: res[-1] = res[-1] + bl
        else: res.append(bl)
    return res
BLOQ = bloques()
CLAVE = {"calor": NARANJA, "sudas,": NARANJA, "vueltas,": NARANJA, "agotado.": NARANJA, "dormir?": AMARILLO,
         "fresco": CIAN, "agua,": CIAN, "bruma": CIAN, "luz": CIAN, "duermes.": CIAN, "descansar.": CIAN, "esto": CIAN}

def limpio(w): return w.rstrip(".,:").upper()

def texto_contorno(d, xy, txt, f, fill, stroke=10, anchor="mm", sombra=True):
    x, y = xy
    if sombra: d.text((x + 4, y + 7), txt, font=f, fill=(0, 0, 0, 120), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, 120))
    d.text((x, y), txt, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))

def capa_subtitulo(t):
    if t >= S6 - 0.05 or t < 0: return None
    for bl in BLOQ:
        a, b = bl[0][1], bl[-1][2]
        nxt = BLOQ[BLOQ.index(bl) + 1][0][1] if bl is not BLOQ[-1] else b + 0.6
        if a - 0.05 <= t < min(nxt, b + 0.5):
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            f = font(70)
            palabras = [w for w, _, _ in bl]
            anchos = [d.textlength(limpio(w), font=f) for w in palabras]
            esp = 22; total = sum(anchos) + esp * (len(palabras) - 1)
            x = (W - total) / 2; y = 1490
            k = back((t - a) / 0.18); sc_y = y + (1 - k) * 30
            for (w, wa, wb), aw in zip(bl, anchos):
                col = CLAVE.get(w.lower(), BLANCO)
                visible = True
                if visible:
                    texto_contorno(d, (x, sc_y), limpio(w), f, col, 9, anchor="lm")
                x += aw + esp
            return im
    return None

def pill(d, cx, cy, txt, f, bg, fg, pad=(44, 26), radio=None, borde=None):
    tw = d.textlength(txt, font=f); bb = f.getbbox(txt); th = bb[3] - bb[1]
    x0, y0, x1, y1 = cx - tw / 2 - pad[0], cy - th / 2 - pad[1], cx + tw / 2 + pad[0], cy + th / 2 + pad[1]
    d.rounded_rectangle((x0 + 5, y0 + 9, x1 + 5, y1 + 9), radius=radio or (y1 - y0) / 2, fill=(0, 0, 0, 110))
    d.rounded_rectangle((x0, y0, x1, y1), radius=radio or (y1 - y0) / 2, fill=bg, outline=borde, width=5 if borde else 0)
    d.text((cx, cy), txt, font=f, fill=fg, anchor="mm")
    return (x0, y0, x1, y1)

def escala_capa(im, s, cx, cy):
    if abs(s - 1) < 1e-3: return im
    w2, h2 = int(W * s), int(H * s)
    r = im.resize((w2, h2), Image.BICUBIC); out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(r, (int(cx - cx * s), int(cy - cy * s)), r); return out

def capa_titulos(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    capas = []
    # gancho
    if t < S2:
        k = back(t / 0.22)
        sub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
        texto_contorno(sd, (W / 2, 350), "¿3 AM Y", font(118), BLANCO, 12)
        texto_contorno(sd, (W / 2, 485), "SIN DORMIR?", font(118), AMARILLO, 12)
        capas.append(escala_capa(sub, 0.6 + 0.4 * k, W / 2, 420))
    # beneficios en el héroe
    ben = [(11.95, 13.6, "AIRE FRESCO CON AGUA"), (13.6, 14.75, "BRUMA SUAVE"), (14.75, S5, "LUZ TRANQUILA DE NOCHE")]
    for a, b, txt in ben:
        if a <= t < b:
            k = back((t - a) / 0.25)
            sub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
            pill(sd, W / 2, 360, txt, font(64), (255, 255, 255, 245), (10, 30, 70))
            capas.append(escala_capa(sub, 0.7 + 0.3 * k, W / 2, 360))
    if S3 + 0.95 <= t < S4 and t >= DROP:
        k = back((t - DROP - 0.2) / 0.25)
        if t >= DROP + 0.2:
            sub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
            texto_contorno(sd, (W / 2, 360), "HASTA QUE LLEGÓ ESTO", font(76), CIAN, 10)
            capas.append(escala_capa(sub, 0.7 + 0.3 * k, W / 2, 360))
    if S5 <= t < S6:
        k = back((t - 18.1) / 0.3)
        if t >= 18.1:
            sub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
            texto_contorno(sd, (W / 2, 360), "POR FIN… DUERMES", font(88), BLANCO, 11)
            capas.append(escala_capa(sub, 0.7 + 0.3 * k, W / 2, 360))
    # CTA
    if t >= S6:
        sub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
        k1 = back((t - 19.35) / 0.28)
        if t >= 19.35:
            s1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d1 = ImageDraw.Draw(s1)
            texto_contorno(d1, (W / 2, 330), "¿ES TU PRIMER PEDIDO?", font(78), BLANCO, 10)
            capas.append(escala_capa(s1, 0.7 + 0.3 * k1, W / 2, 330))
        if t >= 20.65:
            k2 = back((t - 20.65) / 0.3)
            s2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(s2)
            texto_contorno(d2, (W / 2, 445), "TIENES UN", font(60, "ExtraBold"), BLANCO, 8)
            pill(d2, W / 2, 545, "DESCUENTO ESPECIAL", font(74), AMARILLO + (255,), (20, 20, 20), pad=(40, 24), radio=22)
            capas.append(escala_capa(s2, 0.6 + 0.4 * k2, W / 2, 500))
        if t >= 22.55:
            k3 = back((t - 22.55) / 0.3)
            pulso = 1 + 0.04 * math.sin((t - 22.55) * 2 * math.pi * 1.6)
            s3 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d3 = ImageDraw.Draw(s3)
            box = pill(d3, W / 2, 690, "TOCA LA PANTALLA Y DESCÚBRELO", font(50), CIAN + (255,), (5, 25, 55), pad=(40, 30))
            # flecha hacia abajo-izq (indica tocar)
            cx, cy = W / 2, box[3] + 50 + 10 * math.sin((t - 22.55) * 2 * math.pi * 1.6)
            d3.polygon([(cx - 26, cy - 14), (cx + 26, cy - 14), (cx, cy + 18)], fill=CIAN + (255,))
            capas.append(escala_capa(s3, (0.6 + 0.4 * k3) * pulso, W / 2, 690))
        if t >= 25.2:
            k4 = back((t - 25.2) / 0.3)
            s4 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d4 = ImageDraw.Draw(s4)
            # sello rojo «solo hasta hoy», girado
            fs = font(66); tw = int(fs.getlength("SOLO HASTA HOY")); sw = tw + 110
            sello = Image.new("RGBA", (sw, 170), (0, 0, 0, 0)); ds = ImageDraw.Draw(sello)
            ds.rounded_rectangle((8, 8, sw - 8, 162), radius=26, fill=(225, 30, 45, 255), outline=(255, 255, 255, 255), width=7)
            ds.text((sw // 2, 86), "SOLO HASTA HOY", font=fs, fill=BLANCO, anchor="mm")
            sello = sello.rotate(-5, resample=Image.BICUBIC, expand=True)
            s4.paste(sello, (int(W / 2 - sello.width / 2), int(1480 - sello.height / 2)), sello)
            capas.append(escala_capa(s4, 1.0 + 0.6 * (1 - k4), W / 2, 1480))
    for c in capas: im.alpha_composite(c)
    return im

# ── efectos 2D ──
rng = random.Random(7)
GOTAS = [(rng.random(), rng.random(), rng.uniform(0.6, 1.4), rng.uniform(-0.5, 0.5)) for _ in range(70)]

def bruma(img, t, info):
    """Partículas de bruma suave que salen de la boca del ventilador."""
    if not info or not info.get("fan_visible", True): return img
    hero = info["hero"]
    if hero and t < BRUMA - 0.1 and t < S5: intensidad = 0.35
    elif hero: intensidad = 1.0
    elif t > DROP + 0.4: intensidad = 0.5
    else: return img
    bx, by, bz = info["fan"]["tapa"]
    if bz <= 0: return img
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    escala = 1.0 if hero else 0.35
    for u, v, sp, dx in GOTAS:
        ph = (t * 0.35 * sp + u) % 1.0
        x = bx * W + (dx * 260 + (v - 0.5) * 120) * ph * escala * 1.6
        y = by * H - (40 + ph * 520) * escala
        r = (18 + ph * 90) * escala
        a = int(70 * intensidad * math.sin(ph * math.pi))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(225, 245, 255, a))
    capa = capa.filter(ImageFilter.GaussianBlur(18 * escala + 4))
    img.alpha_composite(capa); return img

def calor(arr, t):
    """Temblor de calor + viñeta cálida en el gancho y en la cama."""
    if t >= S3 + 1.2: return arr
    amp = 3.5 if t < S3 else 3.5 * max(0, 1 - (t - S3) / 1.2)
    if amp > 0.2:
        ys = np.arange(H)
        off = (amp * np.sin(ys / 38.0 + t * 9)).astype(np.int32)
        idx = (np.arange(W)[None, :] + off[:, None]) % W
        arr = arr[ys[:, None], idx]
    return arr

_vig = None
def vineta(img, t):
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        _vig = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6
    arr = np.asarray(img).astype(np.float32)
    calido = 1.0 if t < S3 + 0.9 else max(0.0, 1 - (t - S3 - 0.9) / 0.8)
    col = np.array([90, 8, 0], np.float32) * calido + np.array([0, 6, 30], np.float32) * (1 - calido)
    a = (_vig * (0.55 * calido + 0.45 * (1 - calido)))[..., None]
    arr[..., :3] = arr[..., :3] * (1 - a) + col * a
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")

def zzz(img, t):
    if not (S5 + 0.3 <= t < S6): return img
    d = ImageDraw.Draw(img)
    for i in range(3):
        ph = ((t - S5) * 0.6 + i / 3) % 1.0
        x = 300 + ph * 140 + i * 10; y = 860 - ph * 260
        a = int(255 * math.sin(ph * math.pi))
        f = font(int(46 + ph * 40))
        d.text((x, y), "Z", font=f, fill=(220, 240, 255, a), anchor="mm", stroke_width=4, stroke_fill=(10, 30, 70, a))
    return img

def cuadro(n):
    t = n / FPS
    p = os.path.join(FR, f"f{n:05d}.png")
    base = Image.open(p).convert("RGBA")
    if base.size != (W, H): base = base.resize((W, H), Image.LANCZOS)
    try: info = json.load(open(p[:-4] + ".json"))
    except Exception: info = None
    arr = np.asarray(base)
    arr = calor(arr, t)
    img = Image.fromarray(np.ascontiguousarray(arr), "RGBA")
    img = bruma(img, t, info)
    img = vineta(img, t)
    img = zzz(img, t)
    # destello de corte al llegar el ventilador
    if DROP + 0.3 <= t < DROP + 0.5:
        a = int(110 * (1 - (t - DROP - 0.3) / 0.2))
        img.alpha_composite(Image.new("RGBA", (W, H), (180, 240, 255, a)))
    img.alpha_composite(capa_titulos(t))
    s = capa_subtitulo(t)
    if s: img.alpha_composite(s)
    return img.convert("RGB")

# ── audio ──
def audio():
    sr = 48000
    os.makedirs(os.path.join(AQUI, "final"), exist_ok=True)
    voz = os.path.join(AQUI, "audio", "voz_linda.mp3")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", voz, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True).stdout
    v = np.frombuffer(raw, np.float32).copy()
    n = int(FIN * sr); mix = np.zeros(n, np.float32); mix[:min(n, len(v))] += v[:n]
    tt = np.arange(n) / sr
    # tic-tac del reloj en el gancho (suave, entre palabras)
    for k in np.arange(0.0, S2, 0.5):
        i = int(k * sr); L = int(0.03 * sr)
        if i + L < n: mix[i:i + L] += 0.05 * np.sin(2 * np.pi * 2400 * tt[:L]) * np.exp(-tt[:L] * 160)
    # zumbido grave de calor hasta que llega el ventilador
    hum = 0.018 * np.sin(2 * np.pi * 55 * tt) * (1 + 0.3 * np.sin(2 * np.pi * 0.5 * tt))
    hum *= np.clip((DROP + 0.4 - tt) / 0.4, 0, 1)
    mix += hum
    # whoosh al caer el ventilador (ruido filtrado)
    i0 = int((DROP - 0.15) * sr); L = int(0.6 * sr)
    rnd = np.random.default_rng(1).standard_normal(L).astype(np.float32)
    rnd = np.convolve(rnd, np.ones(40) / 40, mode="same")
    env = np.sin(np.linspace(0, np.pi, L)) ** 2
    mix[i0:i0 + L] += 0.25 * rnd * env
    # colchón musical tranquilo desde que llega el ventilador (acordes suaves)
    acordes = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
    pad = np.zeros(n, np.float32); dur = 2.4
    for j, k in enumerate(np.arange(DROP + 0.3, FIN, dur)):
        i = int(k * sr); L = min(int((dur + 0.6) * sr), n - i)
        if L <= 0: break
        tl = np.arange(L) / sr; e = np.minimum(1, tl / 0.6) * np.minimum(1, (L / sr - tl) / 0.8)
        for fq in acordes[j % 4]:
            pad[i:i + L] += (np.sin(2 * np.pi * fq * tl) + 0.3 * np.sin(2 * np.pi * fq * 2 * tl)) * e * 0.012
    mix += pad
    # «ding» suave al aparecer el descuento (en la pausa antes de «Toca»)
    i = int(22.42 * sr); L = int(0.5 * sr); tl = np.arange(L) / sr
    mix[i:i + L] += 0.07 * (np.sin(2 * np.pi * 1318.5 * tl) + 0.5 * np.sin(2 * np.pi * 1975.5 * tl)) * np.exp(-tl * 7)
    fade = int(0.25 * sr); mix[-fade:] *= np.linspace(1, 0, fade)
    crudo = os.path.join(AQUI, "audio", "mezcla.wav")
    import wave
    with wave.open(crudo, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    final = os.path.join(AQUI, "audio", "master.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", crudo, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", final], check=True)
    return final

def video():
    out = os.path.join(AQUI, "final"); os.makedirs(out, exist_ok=True)
    au = audio()
    v916 = os.path.join(out, "CR01_3am-sin-dormir_9x16.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", au,
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", v916]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(NF):
        pr.stdin.write(cuadro(n).tobytes())
        if n % 60 == 0: print("compuesto", n, flush=True)
    pr.stdin.close(); pr.wait()
    # base sin textos no aplica (3D propio); versión 4:5 con fondo difuminado
    v45 = os.path.join(out, "CR01_3am-sin-dormir_4x5.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v916, "-filter_complex",
                    "[0:v]scale=1080:1920,crop=1080:1350,boxblur=30:3,eq=brightness=-0.12[bg];[0:v]scale=-2:1350[fg];[bg][fg]overlay=(W-w)/2:0",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", v45], check=True)
    print("LISTO", v916, v45)

if __name__ == "__main__":
    if sys.argv[1] == "prueba":
        os.makedirs(os.path.join(AQUI, "prueba"), exist_ok=True)
        ims = []
        for s in sys.argv[2:]:
            n = int(round(float(s) * FPS)); ims.append(cuadro(n).resize((360, 640)))
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, im in enumerate(ims): hoja.paste(im, (i * 360, 0))
        hoja.save(os.path.join(AQUI, "prueba", "comp.jpg"), quality=88)
    elif sys.argv[1] == "audio":
        print(audio())
    else:
        video()
