"""Línea de tiempo del diorama animal (Python puro: la importan la escena dentro de Blender y motor.py en skia). FPS 30.

Todo sale de guion.json:
  "eventos":   {"nombre": ANCLA, …}           cuadro en que empieza cada acción de la escena (la lista de nombres la pide la escena: REQ)
  "textos":    [[ANCLA, "TEXTO"], …]           término amarillo arriba; "" = quitarlo (cada uno se queda hasta que entra el siguiente)
  "tarjetas":  [{"de": ANCLA, "a": ANCLA, …}]  inserto con borde blanco al centro: "titulo", "grande", "chico",
                                               "icono" ("ojo" | "gota" | "termometro" | ""), "filas" [["NOMBRE", "detalle", 1|0], …]
  "checklist": {"items": [[ANCLA, "TEXTO", 1|0], …], "fin": ANCLA}   lista final con palomita (1) o tacha (0)
  "sfx":       [[ANCLA, "pop", 0.4], …]        opcional; si falta, la escena trae los suyos

ANCLA (se resuelve contra palabras.json, o contra tiempos inventados si aún no hay voz):
  "3:quieto"      la palabra «quieto» de la línea 3 del guion (líneas desde 1; sin acentos ni mayúsculas; prefijo de ≥4 letras vale)
  "3:se#2"        la 2.ª «se» de la línea 3
  "3:quieto>"     el FINAL de esa palabra (no el inicio)
  "3:^"  "3:$"    inicio de la línea 3 / final de su última palabra
  "…+0.3" "…-6f"  corrimiento en segundos o en cuadros
  "evento:corre+10f"  relativo a otro evento ya definido
  17              índice de palabra (0 = la primera del guion)
"""
import json, re, unicodedata
from pathlib import Path


def _leer(p):
    """guion.json / palabras.json en UTF-8 con o sin BOM, o UTF-16 (Bloc de notas / PowerShell en Windows). Como nucleo.rutas.leer_texto,
    sin importarlo: este archivo también corre dentro de Blender."""
    b = Path(p).read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("cp1252", errors="replace")

FPS = 30
COLA = .55


def norm(w):
    w = unicodedata.normalize("NFD", str(w).lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", w)


def palabras_sinteticas(guion, ritmo=1.0):
    """Tiempos INVENTADOS (sin voz), iguales a los del núcleo: para probar la escena antes de pagar la voz."""
    out = []; t = 0.0
    for n, l in enumerate(guion["lineas"], 1):
        for w in l["texto"].split():
            d = (.12 + .055 * len(w)) * ritmo; out.append(dict(w=w, s=round(t, 3), e=round(t + d * .92, 3), linea=n)); t += d
            if w[-1] in ",:;": t += .18
        t += .30
    return out


class Linea:
    def __init__(self, proy):
        self.proy = Path(proy)
        self.g = json.loads(_leer(self.proy / "guion.json"))
        pal = self.proy / "palabras.json"
        self.p = json.loads(_leer(pal)) if pal.exists() else palabras_sinteticas(self.g)
        if not self.p: raise SystemExit("guion.json no tiene líneas")
        self.n = [norm(x["w"]) for x in self.p]
        if "linea" not in self.p[0]:
            ids = [i for i, ln in enumerate(self.g["lineas"], 1) for _ in ln["texto"].split()]
            for k, x in enumerate(self.p): x["linea"] = ids[k] if k < len(ids) else ids[-1]
        self.nf = int(round((self.p[-1]["e"] + COLA) * FPS))
        self.escena = self.g.get("escena", "burro")
        self._ev = None

    def w(self, i): return int(round(self.p[i]["s"] * FPS))
    def we(self, i): return int(round(self.p[i]["e"] * FPS))

    # ------------------------------------------------------------ anclas
    def _indice(self, linea, q, n):
        idx = [i for i, x in enumerate(self.p) if x["linea"] == linea]
        if not idx: raise SystemExit(f"Ancla: el guion no tiene línea {linea}")
        if q == "^": return idx[0], False
        if q == "$": return idx[-1], True
        qq = norm(q); k = 0
        for exacto in (True, False):
            k = 0
            for i in idx:
                if (self.n[i] == qq) if exacto else (len(qq) >= 4 and self.n[i].startswith(qq)):
                    k += 1
                    if k == n: return i, False
        raise SystemExit(f"Ancla no encontrada: «{q}» (#{n}) en la línea {linea}: " + " ".join(self.p[i]["w"] for i in idx))

    def cuadro(self, ref, nombre="?"):
        if isinstance(ref, (int, float)): return self.w(int(ref))
        s = str(ref).strip()
        m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?f?)?$", s); b, off = m.group(1).strip(), m.group(2)
        d = 0.0
        if off: d = float(off[:-1]) if off.endswith("f") else float(off) * FPS
        if b.startswith("evento:"):
            ev = self.eventos(); nm = b[7:]
            if nm not in ev: raise SystemExit(f"«{nombre}» se ancla a evento:{nm}, que no está definido antes")
            return int(round(ev[nm] + d))
        mm = re.match(r"^(\d+):(.+)$", b)
        if not mm: raise SystemExit(f"Ancla mal escrita en «{nombre}»: {ref!r} (usa \"línea:palabra\", p. ej. \"3:sacude\")")
        q = mm.group(2); fin = q.endswith(">") and q not in ("$",); q = q.rstrip(">") if fin else q; n = 1
        if "#" in q: q, kk = q.rsplit("#", 1); n = int(kk)
        i, fin2 = self._indice(int(mm.group(1)), q, n)
        t = self.p[i]["e"] if (fin or fin2) else self.p[i]["s"]
        return int(round(t * FPS + d))

    # ------------------------------------------------------------ eventos, textos y efectos
    def eventos(self, requeridos=()):
        if self._ev is None:
            self._ev = {}
            for nm, ref in (self.g.get("eventos") or {}).items(): self._ev[nm] = self.cuadro(ref, nm)
        falta = [r for r in requeridos if r not in self._ev]
        if falta: raise SystemExit("A guion.json → eventos le faltan: " + ", ".join(falta) + "  (ver ejemplos/burro/guion.json)")
        return self._ev

    def textos(self):
        """[(cuadro, texto)] en orden."""
        return sorted(((self.cuadro(x[0], x[1]), x[1]) for x in (self.g.get("textos") or [])), key=lambda x: x[0])

    def tarjetas(self):
        """[(cuadro_de, cuadro_a, dict)] en orden."""
        out = []
        for j, d in enumerate(self.g.get("tarjetas") or []):
            out.append((self.cuadro(d["de"], f"tarjeta {j + 1}"), self.cuadro(d["a"], f"tarjeta {j + 1}") - 4, d))
        return sorted(out, key=lambda x: x[0])

    def checklist(self):
        """([(cuadro, texto, ok)], cuadro_fin) o ([], None)."""
        c = self.g.get("checklist") or {}
        it = [(self.cuadro(a, t), t, int(ok)) for a, t, ok in c.get("items", [])]
        return it, (self.cuadro(c["fin"], "checklist.fin") - 3 if it and c.get("fin") is not None else None)

    def sfx(self):
        return [(self.cuadro(a, s), s, float(v)) for a, s, v in (self.g.get("sfx") or [])]
