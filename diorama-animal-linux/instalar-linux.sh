#!/usr/bin/env bash
# Instala la skill «diorama-animal» en un contenedor Linux (Claude Code en la nube).
# blender.org está bloqueado aquí: se usa el módulo bpy de PyPI con una envoltura que imita al ejecutable de Blender.
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$AQUI/.." && pwd)"
SKILL_SRC="$REPO/.claude/skills/diorama-animal"
export DEBIAN_FRONTEND=noninteractive
apt-get install -y -qq libegl1 libegl-mesa0 libgl1-mesa-dri libglx-mesa0 libgbm1 libxkbcommon0 libsm6 libxi6 libxxf86vm1 libxfixes3 libxrender1 >/dev/null 2>&1 || true
UV="$(command -v uv || echo /root/.local/bin/uv)"
B="$HOME/.club-videos"; mkdir -p "$B/bin"
[ -x "$B/bpyenv/bin/python" ] || "$UV" venv -q --python 3.13 "$B/bpyenv"
"$B/bpyenv/bin/python" -c "import bpy" 2>/dev/null || "$UV" pip install -q --python "$B/bpyenv/bin/python" bpy==5.2.5
sed "1s|.*|#!$B/bpyenv/bin/python|" "$AQUI/blender-wrapper.py" > "$B/bin/blender"; chmod +x "$B/bin/blender"
# la API de ElevenLabs la autentica el proxy de la sesión: se guarda una clave de relleno (no es secreta)
mkdir -p "$B"; [ -f "$B/voz.json" ] || cp "$AQUI/voz.json" "$B/voz.json" 2>/dev/null || true
cd "$SKILL_SRC"
BLENDER="$B/bin/blender" UV_EXE="$UV" PY_REQ=3.12 UV_PYTHON_PREFERENCE=only-managed PYTHONUTF8=1 \
  "$UV" run --quiet --no-project --python 3.12 instalar/instalar.py
"$HOME/.venvs/diorama-animal/bin/python" "$HOME/.claude/skills/diorama-animal/instalar/voz_ia.py" --clave relleno_el_proxy_pone_la_clave_real_0000
