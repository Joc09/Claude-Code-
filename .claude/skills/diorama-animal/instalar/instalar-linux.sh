#!/usr/bin/env bash
# Instalador para la nube de Claude Code (Linux, sin GPU). blender.org está bloqueado aquí:
# Blender se instala como módulo (pip «bpy») y un envoltorio hace de comando «blender». Eevee corre en CPU (llvmpipe).
# Se puede repetir: sigue donde se quedó. Al final dice LISTO.
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
B="$HOME/.club-videos"; mkdir -p "$B/bin"
command -v uv >/dev/null || { python3 -m pip install -q uv || curl -LsSf https://astral.sh/uv/install.sh | sh; }
UV="$(command -v uv || echo "$HOME/.local/bin/uv")"
if command -v apt-get >/dev/null; then
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libegl1 libgl1-mesa-dri libgl1 libxkbcommon0 libsm6 libxi6 libxxf86vm1 libxfixes3 libxrender1 >/dev/null 2>&1 || true
fi
if ! "$B/blender-py/bin/python" -c "import bpy" 2>/dev/null; then
  "$UV" venv --seed --python 3.13 "$B/blender-py"
  "$UV" pip install --python "$B/blender-py/bin/python" "bpy==5.2.5"
fi
cp "$AQUI/blender-wrap.py" "$B/bin/blender-wrap.py"
printf '#!/usr/bin/env bash\nexec "%s/blender-py/bin/python" "%s/bin/blender-wrap.py" "$@"\n' "$B" "$B" > "$B/bin/blender"
chmod +x "$B/bin/blender"
export PATH="$B/bin:$PATH" UV_EXE="$UV" PY_REQ=3.13 UV_PYTHON_PREFERENCE=only-managed PYTHONUTF8=1 BLENDER="$B/bin/blender"
exec "$UV" run --quiet --no-project --python 3.13 "$AQUI/instalar.py" "$@"
