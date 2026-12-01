#!/bin/bash
# Renderiza la escena 3D por bloques de 30 cuadros (no repite los que ya existen).
cd "$(dirname "$0")"
for a in $(seq 0 30 329); do
  b=$((a+29)); [ $b -gt 329 ] && b=329
  falta=0; for f in $(seq $a $b); do [ -f capas/f$(printf %04d $f).png ] || falta=1; done
  [ $falta = 0 ] && continue
  ~/.club-videos/bpyenv/bin/python escena3d.py capas --escala .75 --samples 10 --frames $a-$b 2>&1 | grep -E "^CUADRO|Error|Traceback" | tail -1
done
echo RENDER_FIN
